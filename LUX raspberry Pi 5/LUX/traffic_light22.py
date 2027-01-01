#!/usr/bin/env python3
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED
import json
import os
from datetime import datetime, timedelta

# ===== CONFIG =====
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 5.0,
    "yellow": 2.0,
    "red": 5.0
}

FORCED_GREEN_BLINK_ON = 2.0
FORCED_GREEN_BLINK_OFF = 0.5
# ==================

app = Flask(__name__)

# Manual CORS headers
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# ... rest of your Python code remains the same ...

# === File paths for data - USING CURRENT DIRECTORY ===
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COUNT_FILE = os.path.join(SCRIPT_DIR, "vehicle_counts.json")
EMERGENCY_LOG_FILE = os.path.join(SCRIPT_DIR, "emergency_logs.json")
DASHBOARD_DATA_FILE = os.path.join(SCRIPT_DIR, "dashboard_data.json")

# ===== GPIO setup =====
# Traffic light groups: 0=south, 1=west, 2=north, 3=east
traffic_lights = [
    {"red": LED(17), "yellow": LED(27), "green": LED(22)},  # Group 1 - SOUTH
    {"red": LED(26), "yellow": LED(19), "green": LED(13)},  # Group 2 - WEST
    {"red": LED(16), "yellow": LED(20), "green": LED(21)},  # Group 3 - NORTH
    {"red": LED(23), "yellow": LED(24), "green": LED(25)}   # Group 4 - EAST
]

state_lock = threading.Lock()
mode = "normal"
forced_mode = {"color": None, "until": 0.0, "pattern": "blink", "direction": None}
stop_thread = False

# Emergency detection state
emergency_detected = False
emergency_direction = "south"
emergency_start_time = None

# Statistics
emergency_stats = {
    "total_emergencies": 0,
    "today_emergencies": 0,
    "vehicles_cleared": 0,
    "avg_response_time": 0,
    "last_updated": None
}

# ======= Helper Functions =======
def all_off():
    for group in traffic_lights:
        group["red"].off()
        group["yellow"].off()
        group["green"].off()

def set_color(color):
    if color == "red":
        for group in traffic_lights:
            group["red"].on()
            group["yellow"].off()
            group["green"].off()
    elif color == "yellow":
        for group in traffic_lights:
            group["red"].off()
            group["yellow"].on()
            group["green"].off()
    elif color == "green":
        for group in traffic_lights:
            group["red"].off()
            group["yellow"].off()
            group["green"].on()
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

def load_data(file_path, default_data):
    """Load JSON data from file, return default if file doesn't exist"""
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"[DATA] Error loading {file_path}: {e}")
    return default_data.copy()

def save_data(file_path, data):
    """Save data to JSON file"""
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=4)
        return True
    except Exception as e:
        print(f"[DATA] Error saving {file_path}: {e}")
        return False

def update_emergency_stats(vehicle_count=0):
    """Update emergency statistics"""
    global emergency_stats
    
    # Load current stats
    dashboard_data = load_data(DASHBOARD_DATA_FILE, {
        "total_emergencies": 0,
        "today_emergencies": 0,
        "vehicles_cleared": 0,
        "avg_response_time": 0,
        "last_updated": None,
        "daily_logs": []
    })
    
    # Update counts
    dashboard_data["total_emergencies"] += 1
    dashboard_data["today_emergencies"] += 1
    dashboard_data["vehicles_cleared"] += vehicle_count
    dashboard_data["last_updated"] = datetime.now().isoformat()
    
    # Save updated stats
    if save_data(DASHBOARD_DATA_FILE, dashboard_data):
        emergency_stats = dashboard_data.copy()
        return True
    return False

def log_emergency_event(direction, vehicle_count, duration=30):
    """Log emergency event details"""
    emergency_logs = load_data(EMERGENCY_LOG_FILE, [])
    
    event = {
        "timestamp": datetime.now().isoformat(),
        "direction": direction,
        "vehicle_count": vehicle_count,
        "duration": duration,
        "status": "completed"
    }
    
    emergency_logs.append(event)
    
    # Keep only last 100 logs
    if len(emergency_logs) > 100:
        emergency_logs = emergency_logs[-100:]
    
    save_data(EMERGENCY_LOG_FILE, emergency_logs)
    return event

def get_daily_summary():
    """Get today's emergency vehicle summary"""
    today = datetime.now().date().isoformat()
    emergency_logs = load_data(EMERGENCY_LOG_FILE, [])
    
    today_vehicles = {
        "ambulance": 0,
        "bomba": 0,
        "police": 0,
        "total": 0
    }
    
    for log in emergency_logs:
        log_date = datetime.fromisoformat(log["timestamp"]).date().isoformat()
        if log_date == today:
            # Count vehicles from that emergency (simplified - you might want to track per emergency)
            counts = load_data(COUNT_FILE, {"ambulance": 0, "bomba": 0, "police": 0, "total": 0})
            today_vehicles["ambulance"] += counts.get("ambulance", 0)
            today_vehicles["bomba"] += counts.get("bomba", 0)
            today_vehicles["police"] += counts.get("police", 0)
            today_vehicles["total"] += counts.get("total", 0)
    
    return today_vehicles

def normal_cycle_loop():
    global mode, forced_mode, stop_thread, emergency_detected, emergency_direction, emergency_start_time
    while not stop_thread:
        with state_lock:
            current_mode = mode
            fm = forced_mode.copy()
            emergency_active = emergency_detected
            emergency_dir = emergency_direction

        now = time.time()

        # Handle emergency detection first
        if emergency_active:
            emergency_start_time = time.time()
            with state_lock:
                mode = "forced"
                forced_mode["color"] = "green"
                forced_mode["until"] = time.time() + 30  # 30 seconds emergency
                forced_mode["pattern"] = "steady"
                forced_mode["direction"] = emergency_dir
            
            # Set the emergency direction to green
            set_green_for_direction(emergency_dir)
            print(f"[EMERGENCY ACTIVE] {emergency_dir.upper()} lane → GREEN")
            
            # Wait for emergency duration
            sleep_and_check(30)
            
            # Log the emergency event and update stats
            vehicle_counts = load_data(COUNT_FILE, {"ambulance": 0, "bomba": 0, "police": 0, "total": 0})
            total_vehicles = vehicle_counts.get("total", 0)
            
            log_emergency_event(emergency_dir, total_vehicles, 30)
            update_emergency_stats(total_vehicles)
            
            # Reset emergency state
            with state_lock:
                emergency_detected = False
                emergency_start_time = None
                mode = "normal"
                forced_mode.update({"color": None, "until": 0.0, "pattern": "steady", "direction": None})
            continue

        # Handle forced mode (manual control)
        if current_mode == "forced" and (fm["until"] == 0 or now < fm["until"]):
            if fm["color"] == "green" and fm["direction"]:
                # Set specific direction to green, others to red
                set_green_for_direction(fm["direction"])
                time.sleep(0.2)
                continue
            elif fm["color"] == "red":
                # Set all to red
                for g in range(4):
                    set_group_color(g, "red")
                time.sleep(0.2)
                continue
            else:
                # Default forced behavior
                set_group_color(0, fm["color"])
                time.sleep(0.2)
                continue
        else:
            with state_lock:
                if mode == "forced" and (fm["until"] != 0 and time.time() >= fm["until"]):
                    mode = "normal"
                    forced_mode.update({"color": None, "until": 0.0, "pattern": "steady", "direction": None})
                    current_mode = "normal"

        # Normal traffic light cycling
        for i in range(4):
            with state_lock:
                if mode == "forced" or emergency_detected:
                    break

            # Set all to red first
            for g in range(4):
                set_group_color(g, "red")

            # Set current direction to green
            set_group_color(i, "green")
            
            # Determine direction name for logging
            direction_names = {0: "SOUTH", 1: "WEST", 2: "NORTH", 3: "EAST"}
            print(f"[NORMAL] {direction_names[i]} → GREEN")
            sleep_and_check(NORMAL_TIMINGS["green"])

            # Yellow transition
            set_group_color(i, "yellow")
            print(f"[NORMAL] {direction_names[i]} → YELLOW")
            sleep_and_check(NORMAL_TIMINGS["yellow"])

            # Back to red
            set_group_color(i, "red")
            print(f"[NORMAL] {direction_names[i]} → RED")
            sleep_and_check(0.5)

# ======= HTTP Routes =======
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

@app.route('/force-direction', methods=['POST'])
def api_force_direction():
    """Force a specific direction to green"""
    data = request.get_json(force=True, silent=True) or {}
    direction = data.get("direction", "").lower()
    duration = float(data.get("duration", 30)) if data.get("duration") is not None else 30

    if direction not in ("south", "west", "north", "east"):
        return jsonify({"status": "error", "message": "invalid direction"}), 400

    with state_lock:
        global mode, forced_mode
        mode = "forced"
        forced_mode["color"] = "green"
        forced_mode["direction"] = direction
        forced_mode["until"] = time.time() + duration
        forced_mode["pattern"] = "steady"
    
    # Set the specific direction to green
    set_green_for_direction(direction)
    
    print(f"[FORCED DIRECTION] {direction.upper()} → GREEN for {duration} seconds")
    return jsonify({
        "status": "ok", 
        "mode": "forced", 
        "direction": direction, 
        "color": "green", 
        "duration": duration
    })

@app.route('/force-all-red', methods=['POST'])
def api_force_all_red():
    """Force all directions to red"""
    data = request.get_json(force=True, silent=True) or {}
    duration = float(data.get("duration", 10)) if data.get("duration") is not None else 10

    with state_lock:
        global mode, forced_mode
        mode = "forced"
        forced_mode["color"] = "red"
        forced_mode["direction"] = None
        forced_mode["until"] = time.time() + duration
        forced_mode["pattern"] = "steady"
    
    # Set all to red
    for g in range(4):
        set_group_color(g, "red")
    
    print(f"[FORCED ALL RED] All directions → RED for {duration} seconds")
    return jsonify({
        "status": "ok", 
        "mode": "forced", 
        "color": "red", 
        "duration": duration
    })

@app.route('/release', methods=['POST'])
def api_release():
    with state_lock:
        global mode, forced_mode
        mode = "normal"
        forced_mode = {"color": None, "until": 0.0, "pattern": "steady", "direction": None}
    print("[FORCED] Released → Back to normal")
    return jsonify({"status": "ok", "mode": "normal"})

@app.route('/status', methods=['GET'])
def api_status():
    with state_lock:
        # Build traffic light states - return the actual color for each direction
        traffic_states = {}
        for i, direction in enumerate(["south", "west", "north", "east"]):
            # Check which light is currently ON for this direction
            if traffic_lights[i]["red"].value == 1:
                traffic_states[direction] = "red"
            elif traffic_lights[i]["yellow"].value == 1:
                traffic_states[direction] = "yellow"
            elif traffic_lights[i]["green"].value == 1:
                traffic_states[direction] = "green"
            else:
                traffic_states[direction] = "off"  # All lights are off
        
        # Determine current green direction
        current_green_direction = None
        for direction, state in traffic_states.items():
            if state == "green":
                current_green_direction = direction
                break
        
        return jsonify({
            "mode": mode,
            "forced_mode": forced_mode,
            "current_green_direction": current_green_direction,
            "emergency_detected": emergency_detected,
            "emergency_direction": emergency_direction,
            "emergency_start_time": emergency_start_time,
            "time": time.time(),
            "traffic_lights": traffic_states  # This is what the dashboard needs
        })# Add a simple test endpoint
@app.route('/test', methods=['GET'])
def test_connection():
    return jsonify({
        "status": "ok",
        "message": "Server is running",
        "timestamp": datetime.now().isoformat()
    })

# ======= EMERGENCY ENDPOINTS =======
@app.route('/detect', methods=['POST'])
def api_detect():
    """Trigger emergency detection - force green first, then wait for RoboRealm signal"""
    data = request.get_json(force=True, silent=True) or {}
    direction = data.get("direction", "south").lower()

    if direction not in ("south", "west", "north", "east"):
        return jsonify({"status": "error", "message": "invalid direction"}), 400

    with state_lock:
        global emergency_detected, emergency_direction
        emergency_detected = True
        emergency_direction = direction

    print(f"[DETECTION TRIGGERED] Emergency detected in {direction.upper()} - Forcing GREEN lane")
    return jsonify({
        "status": "ok", 
        "message": f"Emergency detection started for {direction}",
        "action": "forced_green"
    })

@app.route('/count', methods=['POST'])
def receive_count():
    """Receive detection counts from RoboRealm Count Program."""
    data = request.get_json(force=True, silent=True) or {}

    # Load existing data or create fresh
    counts = load_data(COUNT_FILE, {"ambulance": 0, "bomba": 0, "police": 0, "total": 0})

    # Add new counts
    amb = int(data.get("AMBULANCE_COUNT", 0))
    bom = int(data.get("BOMBA_COUNT", 0))
    pol = int(data.get("POLICE_COUNT", 0))

    counts["ambulance"] += amb
    counts["bomba"] += bom
    counts["police"] += pol
    counts["total"] = counts["ambulance"] + counts["bomba"] + counts["police"]
    counts["last_updated"] = datetime.now().isoformat()

    # Save updated totals
    if save_data(COUNT_FILE, counts):
        print("[COUNT] Updated:", counts)
        
        # If we get a count signal during emergency, log it
        with state_lock:
            if emergency_detected:
                print(f"[ROBOREALM CONFIRMED] Vehicle count received during emergency in {emergency_direction.upper()}")
                
        return jsonify({"status": "ok", "updated_counts": counts})
    else:
        return jsonify({"status": "error", "message": "Failed to save counts"}), 500

@app.route('/debug-lights', methods=['GET'])
def debug_lights():
    """Debug endpoint to check actual GPIO states"""
    light_states = {}
    for i, direction in enumerate(["south", "west", "north", "east"]):
        light_states[direction] = {
            "red": traffic_lights[i]["red"].value,
            "yellow": traffic_lights[i]["yellow"].value, 
            "green": traffic_lights[i]["green"].value
        }
    
    return jsonify({
        "gpio_states": light_states,
        "timestamp": datetime.now().isoformat()
    })

# ======= DASHBOARD ENDPOINTS =======
@app.route('/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """Get dashboard statistics"""
    dashboard_data = load_data(DASHBOARD_DATA_FILE, {
        "total_emergencies": 0,
        "today_emergencies": 0,
        "vehicles_cleared": 0,
        "avg_response_time": 0,
        "last_updated": None,
        "daily_logs": []
    })
    
    # Get current vehicle counts
    vehicle_counts = load_data(COUNT_FILE, {"ambulance": 0, "bomba": 0, "police": 0, "total": 0})
    
    # Get today's summary
    today_vehicles = get_daily_summary()
    
    # Get recent emergency logs (last 10)
    emergency_logs = load_data(EMERGENCY_LOG_FILE, [])
    recent_emergencies = emergency_logs[-10:] if emergency_logs else []
    
    return jsonify({
        "emergency_stats": dashboard_data,
        "vehicle_counts": vehicle_counts,
        "today_vehicles": today_vehicles,
        "recent_emergencies": recent_emergencies,
        "current_time": datetime.now().isoformat(),
        "system_status": {
            "mode": mode,
            "emergency_detected": emergency_detected,
            "emergency_direction": emergency_direction
        }
    })

@app.route('/dashboard/emergency-logs', methods=['GET'])
def get_emergency_logs():
    """Get all emergency logs"""
    emergency_logs = load_data(EMERGENCY_LOG_FILE, [])
    return jsonify({
        "emergency_logs": emergency_logs,
        "count": len(emergency_logs)
    })

@app.route('/dashboard/reset-counts', methods=['POST'])
def reset_counts():
    """Reset vehicle counts (admin function)"""
    counts = {"ambulance": 0, "bomba": 0, "police": 0, "total": 0, "last_updated": datetime.now().isoformat()}
    
    if save_data(COUNT_FILE, counts):
        return jsonify({"status": "ok", "message": "Counts reset successfully"})
    else:
        return jsonify({"status": "error", "message": "Failed to reset counts"}), 500

@app.route('/dashboard/clear-logs', methods=['POST'])
def clear_logs():
    """Clear emergency logs (admin function)"""
    if save_data(EMERGENCY_LOG_FILE, []):
        return jsonify({"status": "ok", "message": "Logs cleared successfully"})
    else:
        return jsonify({"status": "error", "message": "Failed to clear logs"}), 500

@app.route('/dashboard/current-status', methods=['GET'])
def get_current_status():
    """Get real-time system status"""
    with state_lock:
        status = {
            "mode": mode,
            "forced_mode": forced_mode,
            "emergency_detected": emergency_detected,
            "emergency_direction": emergency_direction,
            "emergency_start_time": emergency_start_time,
            "current_time": time.time(),
            "timestamp": datetime.now().isoformat()
        }
    
    return jsonify(status)

# ======= INITIALIZATION =======
def initialize_system():
    """Initialize system data files"""
    # Initialize data files with default values if they don't exist
    print(f"[SYSTEM] Data files location: {SCRIPT_DIR}")
    load_data(COUNT_FILE, {"ambulance": 0, "bomba": 0, "police": 0, "total": 0, "last_updated": datetime.now().isoformat()})
    load_data(EMERGENCY_LOG_FILE, [])
    load_data(DASHBOARD_DATA_FILE, {
        "total_emergencies": 0,
        "today_emergencies": 0,
        "vehicles_cleared": 0,
        "avg_response_time": 0,
        "last_updated": datetime.now().isoformat(),
        "daily_logs": []
    })
    
    print("[SYSTEM] Data files initialized")

if __name__ == '__main__':
    # Initialize system data
    initialize_system()
    
    # Start traffic light control thread
    thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    thread.start()
    
    try:
        print("Starting Flask server on http://0.0.0.0:5000")
        print("Traffic Control endpoints:")
        print("  POST /force-direction - Force specific direction to green")
        print("  POST /force-all-red   - Force all directions to red")
        print("  POST /release         - Release forced control")
        print("Emergency detection endpoints:")
        print("  POST /detect - Trigger emergency detection")
        print("  POST /count  - Receive counts from RoboRealm")
        print("Dashboard endpoints:")
        print("  GET  /dashboard/stats - Get all dashboard statistics")
        print("  GET  /dashboard/emergency-logs - Get emergency logs")
        print("  GET  /dashboard/current-status - Get real-time status")
        print("  POST /dashboard/reset-counts - Reset vehicle counts")
        print("  POST /dashboard/clear-logs - Clear emergency logs")
        app.run(host='0.0.0.0', port=5000, threaded=True)
    finally:
        stop_thread = True
        thread.join(timeout=1)
        all_off()