#!/usr/bin/env python3
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED
import json
import os
import requests  # For push to server

# ===== CONFIG =====
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 5.0,
    "yellow": 2.0,
    "red": 5.0
}

# Forced green blink timings (if needed)
FORCED_GREEN_BLINK_ON = 2.0
FORCED_GREEN_BLINK_OFF = 0.5

# ===== SERVER CONFIG =====
PC_IP = "100.74.241.30"  # PC Tailscale IP
POST_URL = f"http://{PC_IP}/Project3/receive_data.php"
SEND_INTERVAL = 5  # seconds

# ===== FILE PATHS =====
COUNT_FILE = "/home/opac/LUX_code/vehicle_counts.json"  # make sure this exists

# ===== GPIO setup =====
led_red = LED(PIN_RED)
led_yellow = LED(PIN_YELLOW)
led_green = LED(PIN_GREEN)

traffic_lights = [
    {"red": led_red, "yellow": led_yellow, "green": led_green},  # Group 1
    {"red": LED(26),  "yellow": LED(19),  "green": LED(13)},     # Group 2
    {"red": LED(16), "yellow": LED(20), "green": LED(21)},       # Group 3
    {"red": LED(23), "yellow": LED(24), "green": LED(25)}        # Group 4
]

# ===== GLOBALS =====
state_lock = threading.Lock()
mode = "normal"
forced_mode = {"color": None, "until": 0.0, "pattern": "steady"}
stop_thread = False

app = Flask(__name__)

# ===== HELPER FUNCTIONS =====
def all_off():
    for group in traffic_lights:
        group["red"].off()
        group["yellow"].off()
        group["green"].off()

def set_color(color):
    if color == "red":
        led_red.on(); led_yellow.off(); led_green.off()
    elif color == "yellow":
        led_red.off(); led_yellow.on(); led_green.off()
    elif color == "green":
        led_red.off(); led_yellow.off(); led_green.on()
    else:
        all_off()

def set_group_color(group_index, color):
    group = traffic_lights[group_index]
    if color == "red":
        group["red"].on(); group["yellow"].off(); group["green"].off()
    elif color == "yellow":
        group["red"].off(); group["yellow"].on(); group["green"].off()
    elif color == "green":
        group["red"].off(); group["yellow"].off(); group["green"].on()
    else:
        all_off()

def sleep_and_check(duration):
    intervals = int(max(1, duration / 0.25))
    for _ in range(intervals):
        time.sleep(duration / intervals)
        with state_lock:
            if mode == "forced":
                return

def current_light_color():
    """Return the currently active main light color."""
    if led_green.is_lit:
        return "green"
    elif led_yellow.is_lit:
        return "yellow"
    elif led_red.is_lit:
        return "red"
    else:
        return "off"

def get_vehicle_count():
    """Read latest total vehicle count from JSON file."""
    if os.path.exists(COUNT_FILE):
        try:
            with open(COUNT_FILE, "r") as f:
                data = json.load(f)
            return int(data.get("total", 0))
        except Exception as e:
            print(f"[COUNT] Error reading count file: {e}")
            return 0
    else:
        return 0

def push_data_to_server():
    """Send current traffic light status and count data to server periodically."""
    while not stop_thread:
        try:
            payload = {
                "light": current_light_color(),
                "count": get_vehicle_count()
            }
            r = requests.post(POST_URL, json=payload, timeout=5)
            print(f"[PUSH] Sent {payload} → {r.status_code} {r.text}")
        except Exception as e:
            print(f"[PUSH] Error sending data: {e}")
        time.sleep(SEND_INTERVAL)

# ===== NORMAL TRAFFIC CYCLE =====
def normal_cycle_loop():
    global mode, forced_mode, stop_thread
    while not stop_thread:
        with state_lock:
            current_mode = mode
            fm = forced_mode.copy()
        now = time.time()

        if current_mode == "forced" and (fm["until"] == 0 or now < fm["until"]):
            # Forced green or other color
            if fm["color"] == "green":
                for g in range(4):
                    set_group_color(g, "green" if g==0 else "red")
                time.sleep(0.2)
                continue
            else:
                set_group_color(0, fm["color"])
                time.sleep(0.2)
                continue
        else:
            with state_lock:
                if mode == "forced" and (fm["until"] != 0 and now >= fm["until"]):
                    mode = "normal"
                    forced_mode.update({"color": None, "until": 0.0, "pattern": "steady"})
                    current_mode = "normal"

        for i in range(4):
            with state_lock:
                if mode == "forced":
                    break

            # All red before green
            for g in range(4):
                set_group_color(g, "red")

            set_group_color(i, "green")
            print(f"[NORMAL] Group {i+1} → GREEN")
            sleep_and_check(NORMAL_TIMINGS["green"])

            set_group_color(i, "yellow")
            print(f"[NORMAL] Group {i+1} → YELLOW")
            sleep_and_check(NORMAL_TIMINGS["yellow"])

            set_group_color(i, "red")
            print(f"[NORMAL] Group {i+1} → RED")
            sleep_and_check(0.5)

# ===== FLASK ENDPOINTS =====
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

@app.route('/count', methods=['POST'])
def receive_count():
    """Receive counts from RoboRealm."""
    data = request.get_json(force=True, silent=True) or {}

    if os.path.exists(COUNT_FILE):
        try:
            with open(COUNT_FILE, 'r') as f:
                counts = json.load(f)
        except Exception:
            counts = {"ambulance": 0, "bomba": 0, "police": 0, "total": 0}
    else:
        counts = {"ambulance": 0, "bomba": 0, "police": 0, "total": 0}

    amb = int(data.get("AMBULANCE_COUNT", 0))
    bom = int(data.get("BOMBA_COUNT", 0))
    pol = int(data.get("POLICE_COUNT", 0))

    counts["ambulance"] += amb
    counts["bomba"] += bom
    counts["police"] += pol
    counts["total"] = counts["ambulance"] + counts["bomba"] + counts["police"]
    counts["time"] = time.strftime("%Y-%m-%d %H:%M:%S")

    try:
        with open(COUNT_FILE, 'w') as f:
            json.dump(counts, f, indent=4)
        print("[COUNT] Updated:", counts)
        return jsonify({"status": "ok", "updated_counts": counts})
    except Exception as e:
        print("[COUNT] Save error:", e)
        return jsonify({"status": "error", "message": str(e)}), 500

# ===== MAIN =====
if __name__ == '__main__':
    cycle_thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    cycle_thread.start()

    push_thread = threading.Thread(target=push_data_to_server, daemon=True)
    push_thread.start()

    try:
        app.run(host='0.0.0.0', port=5000, threaded=True)
    finally:
        stop_thread = True
        cycle_thread.join(timeout=1)
        push_thread.join(timeout=1)
        all_off()
