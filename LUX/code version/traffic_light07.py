#!/usr/bin/env python3
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED
import json
from flask import request

# ===== CONFIG =====
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 5.0,   # seconds green on in normal cycle
    "yellow": 2.0,  # seconds yellow on
    "red": 5.0      # seconds red on
}

FORCED_GREEN_BLINK_ON = 2.0
FORCED_GREEN_BLINK_OFF = 0.5
# ==================

app = Flask(__name__)

# Main (Group 1)
led_red = LED(PIN_RED)
led_yellow = LED(PIN_YELLOW)
led_green = LED(PIN_GREEN)

# ===== 4 Traffic Light Groups (each has red, yellow, green) =====
# Adjust pins for your wiring setup
traffic_lights = [
    {"red": led_red, "yellow": led_yellow, "green": led_green},  # Group 1 (main)
    {"red": LED(26),  "yellow": LED(19),  "green": LED(13)},       # Group 2
    {"red": LED(16), "yellow": LED(20), "green": LED(21)},       # Group 3
    {"red": LED(23), "yellow": LED(24), "green": LED(25)}        # Group 4
]

state_lock = threading.Lock()
mode = "normal"
forced_mode = {
    "color": None,
    "until": 0.0,
    "pattern": "blink"
}
stop_thread = False


def all_off():
    for group in traffic_lights:
        group["red"].off()
        group["yellow"].off()
        group["green"].off()


def set_color(color):
    """Turn on one color in main light only (Group 1)."""
    if color == "red":
        led_red.on(); led_yellow.off(); led_green.off()
    elif color == "yellow":
        led_red.off(); led_yellow.on(); led_green.off()
    elif color == "green":
        led_red.off(); led_yellow.off(); led_green.on()
    else:
        all_off()


def set_group_color(group_index, color):
    """Turn on one color in the selected traffic light group, others off."""
    group = traffic_lights[group_index]
    if color == "red":
        group["red"].on(); group["yellow"].off(); group["green"].off()
    elif color == "yellow":
        group["red"].off(); group["yellow"].on(); group["green"].off()
    elif color == "green":
        group["red"].off(); group["yellow"].off(); group["green"].on()
    else:
        group["red"].off(); group["yellow"].off(); group["green"].off()


def sleep_and_check(duration):
    """Sleep but wake up periodically to respond to forced requests quickly."""
    intervals = int(max(1, duration / 0.25))
    for _ in range(intervals):
        time.sleep(duration / intervals)
        with state_lock:
            if mode == "forced":
                return


def normal_cycle_loop():
    global mode, forced_mode, stop_thread
    while not stop_thread:
        with state_lock:
            current_mode = mode
            fm = forced_mode.copy()
        now = time.time()

        # ===== Forced Mode =====
        if current_mode == "forced" and (fm["until"] == 0 or now < fm["until"]):
            if fm["color"] == "green":
                # Force Group 1 to green, others to red immediately
                for g in range(4):
                    if g == 0:
                        set_group_color(0, "green")
                    else:
                        set_group_color(g, "red")
                time.sleep(0.2)
                continue
            else:
                # Hold other forced colors steady for main only
                set_group_color(0, fm["color"])
                time.sleep(0.2)
                continue
        else:
            # Check for forced expiry
            with state_lock:
                if mode == "forced" and (fm["until"] != 0 and time.time() >= fm["until"]):
                    mode = "normal"
                    forced_mode.update({"color": None, "until": 0.0, "pattern": "steady"})
                    current_mode = "normal"

        # ===== Normal Cycle for 4-way Intersection =====
        for i in range(4):
            with state_lock:
                if mode == "forced":
                    break  # stop if forced mode activated

            # Step 1: all red
            for g in range(4):
                set_group_color(g, "red")

            # Step 2: one green
            set_group_color(i, "green")
            print(f"[NORMAL] Group {i+1} → GREEN")
            sleep_and_check(NORMAL_TIMINGS["green"])

            # Step 3: yellow
            set_group_color(i, "yellow")
            print(f"[NORMAL] Group {i+1} → YELLOW")
            sleep_and_check(NORMAL_TIMINGS["yellow"])

            # Step 4: red before moving on
            set_group_color(i, "red")
            print(f"[NORMAL] Group {i+1} → RED")
            sleep_and_check(0.5)


@app.route('/set', methods=['POST'])
def api_set_color():
    data = request.get_json(force=True, silent=True) or {}
    color = data.get("color", "").lower()
    req_mode = data.get("mode", "").lower() if data.get("mode") else ""
    duration = float(data.get("duration", 0)) if data.get("duration") is not None else 0

    if color not in ("red", "yellow", "green"):
        return jsonify({"status": "error", "message": "invalid color"}), 400

    now = time.time()

    global last_color, last_time
    if 'last_color' not in globals():
        last_color = None
        last_time = 0

    if req_mode == "force":
        with state_lock:
            global mode, forced_mode
            mode = "forced"
            forced_mode["color"] = color
            forced_mode["until"] = time.time() + duration if duration > 0 else 0.0
            forced_mode["pattern"] = "steady"
        print(f"[FORCED] Mode activated: {color}")
        return jsonify({"status": "ok", "mode": "forced", "color": color, "duration": duration})

    if color == last_color and (now - last_time) < 0.5:
        return jsonify({"status": "ignored", "reason": "same color too soon"})
    last_color = color
    last_time = now

    with state_lock:
        if mode != "forced":
            set_color(color)
    return jsonify({"status": "ok", "action": "set_once", "color": color})


@app.route('/release', methods=['POST'])
def api_release():
    with state_lock:
        global mode, forced_mode
        mode = "normal"
        forced_mode = {"color": None, "until": 0.0, "pattern": "steady"}
    print("[FORCED] Released → Back to normal")
    return jsonify({"status": "ok", "mode": "normal"})


@app.route('/status', methods=['GET'])
def api_status():
    with state_lock:
        return jsonify({
            "mode": mode,
            "forced_mode": forced_mode,
            "time": time.time()
        })

@app.route('/update_counts', methods=['POST'])
def update_counts():
    data = request.get_json(force=True, silent=True) or {}
    # Ensure ints
    ambulance = int(data.get("ambulance", 0))
    police = int(data.get("police", 0))
    bomba = int(data.get("bomba", 0))
    total = ambulance + police + bomba

    # Save to JSON file for dashboard
    counts = {"ambulance": ambulance, "police": police, "bomba": bomba, "total": total, "time": time.time()}
    try:
        with open("/home/opac/LUX_code/vehicle_counts.json", "w") as f:
            json.dump(counts, f)
    except Exception as e:
        print("[COUNTS] Save error:", e)

    print("[COUNTS] Received:", counts)
    return jsonify({"status": "ok", "saved": True, "counts": counts})



if __name__ == '__main__':
    thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    thread.start()
    try:
        app.run(host='0.0.0.0', port=5000, threaded=True)
    finally:
        stop_thread = True
        thread.join(timeout=1)
        all_off()
