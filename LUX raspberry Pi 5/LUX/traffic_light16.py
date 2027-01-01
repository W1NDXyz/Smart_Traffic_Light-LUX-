#!/usr/bin/env python3
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED
import json
import os
import socket

# ===== CONFIG =====
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 5.0,
    "yellow": 2.0,
    "red": 5.0
}

# Get Raspberry Pi IP address
def get_ip_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except:
        return "0.0.0.0"

RASPBERRY_IP = get_ip_address()
print("Raspberry Pi IP: 10.88.67.154")  # FIXED: Removed JSON syntax

# ==================

app = Flask(__name__)

# === File path for saving counts ===
COUNT_FILE = "/home/opac/LUX_code/vehicale_counts.json"

# ===== GPIO setup =====
try:
    led_red = LED(PIN_RED)
    led_yellow = LED(PIN_YELLOW)
    led_green = LED(PIN_GREEN)

    traffic_lights = [
        {"red": led_red, "yellow": led_yellow, "green": led_green},  # Group 1 - South
        {"red": LED(26),  "yellow": LED(19),  "green": LED(13)},     # Group 2 - West
        {"red": LED(16), "yellow": LED(20), "green": LED(21)},       # Group 3 - North
        {"red": LED(23), "yellow": LED(24), "green": LED(25)}        # Group 4 - East
    ]
    print("GPIO initialized successfully")
except Exception as e:
    print(f"GPIO init failed: {e}")
    class MockLED:
        def __init__(self, pin): self.pin = pin
        def on(self): print(f"LED {self.pin} ON")
        def off(self): print(f"LED {self.pin} OFF")
    
    traffic_lights = [
        {"red": MockLED(17), "yellow": MockLED(27), "green": MockLED(22)},
        {"red": MockLED(26), "yellow": MockLED(19), "green": MockLED(13)},
        {"red": MockLED(16), "yellow": MockLED(20), "green": MockLED(21)},
        {"red": MockLED(23), "yellow": MockLED(24), "green": MockLED(25)}
    ]

state_lock = threading.Lock()
mode = "normal"
forced_mode = {"color": None, "until": 0.0, "pattern": "steady", "direction": None}
stop_thread = False

# ======= Helper Functions =======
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
        group["red"].off(); group["yellow"].off(); group["green"].off()

def set_green_for_direction(direction):
    """Set specific direction to green and all others to red"""
    direction_map = {"south": 0, "west": 1, "north": 2, "east": 3}
    group_index = direction_map.get(direction, 0)
    
    # Set all to red first
    for g in range(4):
        set_group_color(g, "red")
    
    # Set the specified direction to green
    set_group_color(group_index, "green")
    
    print(f"[EMERGENCY] {direction.upper()} → GREEN, others → RED")

def sleep_and_check(duration):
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

        # Handle forced mode (including emergency)
        if current_mode == "forced" and (fm["until"] == 0 or now < fm["until"]):
            if fm["color"] == "green" and fm["direction"]:
                # Set specific direction to green, others to red
                set_green_for_direction(fm["direction"])
            elif fm["color"] == "red":
                # Set all to red
                for g in range(4):
                    set_group_color(g, "red")
            else:
                # Legacy behavior
                set_group_color(0, fm["color"])
            time.sleep(0.2)
            continue
        else:
            with state_lock:
                if mode == "forced" and (fm["until"] != 0 and time.time() >= fm["until"]):
                    mode = "normal"
                    forced_mode.update({"color": None, "until": 0.0, "pattern": "steady", "direction": None})
                    current_mode = "normal"

        # Normal cycling mode
        for i in range(4):
            with state_lock:
                if mode == "forced":
                    break

            for g in range(4):
                set_group_color(g, "red")

            set_group_color(i, "green")
            direction_name = ["south", "west", "north", "east"][i]
            print(f"[NORMAL] {direction_name.upper()} → GREEN")
            sleep_and_check(NORMAL_TIMINGS["green"])

            set_group_color(i, "yellow")
            print(f"[NORMAL] {direction_name.upper()} → YELLOW")
            sleep_and_check(NORMAL_TIMINGS["yellow"])

            set_group_color(i, "red")
            print(f"[NORMAL] {direction_name.upper()} → RED")
            sleep_and_check(0.5)

# ======= HTTP Routes =======
@app.route('/set', methods=['POST'])
def api_set_color():
    try:
        data = request.get_json(force=True, silent=True) or {}
        print(f"Received /set request: {data}")
        
        color = data.get("color", "").lower()
        direction = data.get("direction", "south").lower()
        req_mode = data.get("mode", "").lower() if data.get("mode") else ""
        duration = float(data.get("duration", 0)) if data.get("duration") is not None else 0

        if color not in ("red", "yellow", "green"):
            return jsonify({"status": "error", "message": "invalid color"}), 400

        if direction not in ("south", "west", "north", "east"):
            return jsonify({"status": "error", "message": "invalid direction"}), 400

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
                forced_mode["direction"] = direction
            
            # Immediately set the lights
            if color == "green":
                set_green_for_direction(direction)
            elif color == "red":
                for g in range(4):
                    set_group_color(g, "red")
            
            print(f"[FORCED] Mode activated for {direction}: {color}")
            return jsonify({
                "status": "ok", 
                "mode": "forced", 
                "color": color, 
                "direction": direction,
                "duration": duration
            })

        if color == last_color and (now - last_time) < 0.5:
            return jsonify({"status": "ignored", "reason": "same color too soon"})
        last_color = color
        last_time = now

        with state_lock:
            if mode != "forced":
                set_color(color)
        return jsonify({"status": "ok", "action": "set_once", "color": color})
    
    except Exception as e:
        print(f"Error in /set: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/detect', methods=['POST'])
def api_detect():
    """Trigger emergency detection - force green first"""
    try:
        data = request.get_json(force=True, silent=True) or {}
        print(f"Received /detect request: {data}")
        
        direction = data.get("direction", "south").lower()
        duration = float(data.get("duration", 30))

        if direction not in ("south", "west", "north", "east"):
            return jsonify({"status": "error", "message": "invalid direction"}), 400

        with state_lock:
            global mode, forced_mode
            mode = "forced"
            forced_mode["color"] = "green"
            forced_mode["until"] = time.time() + duration
            forced_mode["pattern"] = "steady"
            forced_mode["direction"] = direction

        # Immediately set the lights
        set_green_for_direction(direction)

        print(f"[DETECTION TRIGGERED] Emergency detected in {direction.upper()} - Forcing GREEN lane for {duration} seconds")
        return jsonify({
            "status": "ok", 
            "message": f"Emergency detection started for {direction}",
            "action": "forced_green",
            "duration": duration,
            "raspberry_ip": "10.88.67.154"
        })
    
    except Exception as e:
        print(f"Error in /detect: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/count', methods=['POST'])
def receive_count():
    """Receive detection counts from RoboRealm Count Program."""
    try:
        data = request.get_json(force=True, silent=True) or {}
        print(f"Received /count request: {data}")

        # Load existing data or create fresh
        if os.path.exists(COUNT_FILE):
            try:
                with open(COUNT_FILE, 'r') as f:
                    counts = json.load(f)
            except Exception:
                counts = {"ambulance": 0, "bomba": 0, "police": 0, "total": 0}
        else:
            counts = {"ambulance": 0, "bomba": 0, "police": 0, "total": 0}

        # Add new counts
        amb = int(data.get("AMBULANCE_COUNT", 0))
        bom = int(data.get("BOMBA_COUNT", 0))
        pol = int(data.get("POLICE_COUNT", 0))

        counts["ambulance"] += amb
        counts["bomba"] += bom
        counts["police"] += pol
        counts["total"] = counts["ambulance"] + counts["bomba"] + counts["police"]
        counts["time"] = time.strftime("%Y-%m-%d %H:%M:%S")

        # Save updated totals
        try:
            with open(COUNT_FILE, 'w') as f:
                json.dump(counts, f, indent=4)
            print("[COUNT] Updated:", counts)
            
            # If we get a count signal during forced mode, log it
            with state_lock:
                if mode == "forced" and forced_mode["color"] == "green":
                    print(f"[ROBOREALM CONFIRMED] Vehicle count received during emergency in {forced_mode['direction'].upper()}")
                    
            return jsonify({"status": "ok", "updated_counts": counts})
        except Exception as e:
            print("[COUNT] Save error:", e)
            return jsonify({"status": "error", "message": str(e)}), 500
    
    except Exception as e:
        print(f"Error in /count: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/status', methods=['GET'])
def api_status():
    with state_lock:
        return jsonify({
            "mode": mode,
            "forced_mode": forced_mode,
            "raspberry_ip": "10.88.67.154",
            "time": time.time()
        })

@app.route('/release', methods=['POST'])
def api_release():
    with state_lock:
        global mode, forced_mode
        mode = "normal"
        forced_mode = {"color": None, "until": 0.0, "pattern": "steady", "direction": None}
    print("[FORCED] Released → Back to normal")
    return jsonify({"status": "ok", "mode": "normal"})

if __name__ == '__main__':
    thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    thread.start()
    try:
        print("=" * 50)
        print("Starting Flask server on http://10.88.67.154:5000")  # FIXED: Removed f-string with IP
        print("Available endpoints:")
        print("  POST /detect - Trigger emergency detection")
        print("  POST /count  - Receive counts from RoboRealm") 
        print("  POST /set    - Manual control")
        print("  GET  /status - System status")
        print("=" * 50)
        
        app.run(host='0.0.0.0', port=5000, threaded=True)
    except Exception as e:
        print(f"Server error: {e}")
    finally:
        stop_thread = True
        thread.join(timeout=1)
        all_off()