#!/usr/bin/env python3
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED

# ===== CONFIG =====
# Set these to the pins you're using (BOARD numbering if that's what you used).
# If you used BCM numbering, change accordingly in your gpiozero setup.
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 5.0,   # seconds green on in normal cycle
    "yellow": 2.0,  # seconds yellow on
    "red": 5.0      # seconds red on
}

FORCED_GREEN_BLINK_ON = 2.0   # the "redundant" 2s you mentioned (green on time)
FORCED_GREEN_BLINK_OFF = 0.5  # short off time between blinks (adjust as you like)
# ==================

app = Flask(__name__)

led_red = LED(PIN_RED)
led_yellow = LED(PIN_YELLOW)
led_green = LED(PIN_GREEN)

state_lock = threading.Lock()
# Modes: "normal" or "forced"
mode = "normal"
forced_mode = {
    "color": None,        # e.g. "green"
    "until": 0.0,         # epoch time until forced mode remains active (0 = indefinite)
    "pattern": "blink"    # could be "steady" or "blink" (we'll use blink for visibility)
}
stop_thread = False

def all_off():
    led_red.off()
    led_yellow.off()
    led_green.off()

def set_color(color):
    """Turn on one color and turn off others."""
    if color == "red":
        led_red.on(); led_yellow.off(); led_green.off()
    elif color == "yellow":
        led_red.off(); led_yellow.on(); led_green.off()
    elif color == "green":
        led_red.off(); led_yellow.off(); led_green.on()
    else:
        all_off()

def normal_cycle_loop():
    """Main loop running normal fixed traffic light cycle but respecting forced override."""
    global mode, forced_mode, stop_thread
    while not stop_thread:
        with state_lock:
            current_mode = mode
            fm = forced_mode.copy()
        now = time.time()
        if current_mode == "forced" and (fm["until"] == 0 or now < fm["until"]):
            # Forced behavior: implement green blinking (on FORCED_GREEN_BLINK_ON, off FORCED_GREEN_BLINK_OFF)
            if fm["color"] == "green":
                # blink green until duration expires
                set_color("green")
                time.sleep(FORCED_GREEN_BLINK_ON)
                # check if still forced
                with state_lock:
                    still_forced = (mode == "forced") and (forced_mode["until"] == 0 or time.time() < forced_mode["until"])
                if not still_forced:
                    continue
                # short off
                all_off()
                time.sleep(FORCED_GREEN_BLINK_OFF)
                continue
            else:
                # fallback: if user forced another color, hold that color steadily
                set_color(fm["color"])
                time.sleep(1.0)
                continue
        else:
            # if forced expired, revert to normal
            with state_lock:
                if mode == "forced" and (fm["until"] != 0 and time.time() >= fm["until"]):
                    mode = "normal"
                    forced_mode.update({"color": None, "until": 0.0, "pattern": "blink"})
                    current_mode = "normal"

        # Normal cycling:
        set_color("green")
        sleep_and_check(NORMAL_TIMINGS["green"])
        set_color("yellow")
        sleep_and_check(NORMAL_TIMINGS["yellow"])
        set_color("red")
        sleep_and_check(NORMAL_TIMINGS["red"])

def sleep_and_check(duration):
    """Sleep but wake up more often to respond quickly to forced requests."""
    intervals = int(max(1, duration / 0.25))
    for _ in range(intervals):
        time.sleep(duration / intervals)
        with state_lock:
            if mode == "forced":
                # break early to let forced mode take effect
                return

@app.route('/set', methods=['POST'])
def api_set_color():
    """
    Basic endpoint (backwards compatible with your working curl).
    Example: {"color":"green"} -> sets the light once (instant).
    To force RoboRealm override: {"color":"green", "mode":"force", "duration":10}
    """
    data = request.get_json(force=True, silent=True) or {}
    color = data.get("color", "").lower()
    req_mode = data.get("mode", "").lower()
    duration = float(data.get("duration", 0)) if data.get("duration") is not None else 0

    if color not in ("red", "yellow", "green"):
        return jsonify({"status": "error", "message": "invalid color"}), 400

    # --- Debounce mechanism ---
    now = time.time()
    global last_color, last_time
    try:
        last_color
    except NameError:
        last_color = None
        last_time = 0

    # Only react if color changed OR at least 1 second passed
    if color == last_color and (now - last_time) < 1.0:
        return jsonify({"status": "ignored", "reason": "same color too soon"})

    last_color = color
    last_time = now
    # --------------------------

    if req_mode == "force":
        with state_lock:
            global mode, forced_mode
            mode = "forced"
            forced_mode["color"] = color
            forced_mode["until"] = time.time() + duration if duration > 0 else 0.0
        return jsonify({"status": "ok", "mode": "forced", "color": color, "duration": duration})
    else:
        with state_lock:
            set_color(color)
        return jsonify({"status": "ok", "action": "set_once", "color": color})

@app.route('/release', methods=['POST'])
def api_release():
    """Release forced mode and go back to normal cycling immediately."""
    with state_lock:
        global mode, forced_mode
        mode = "normal"
        forced_mode = {"color": None, "until": 0.0, "pattern": "blink"}
    return jsonify({"status": "ok", "mode": "normal"})

@app.route('/status', methods=['GET'])
def api_status():
    with state_lock:
        return jsonify({
            "mode": mode,
            "forced_mode": forced_mode,
            "time": time.time()
        })

if __name__ == '__main__':
    # Start the traffic loop in a background thread
    thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    thread.start()
    try:
        # Flask will respond on all interfaces to allow your laptop/RoboRealm to reach it
        app.run(host='0.0.0.0', port=5000, threaded=True)
    finally:
        stop_thread = True
        thread.join(timeout=1)
        all_off()
