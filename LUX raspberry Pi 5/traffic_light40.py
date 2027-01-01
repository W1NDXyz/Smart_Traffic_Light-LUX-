#!/usr/bin/env python3
from datetime import datetime
import time
import threading
from flask import Flask, request, jsonify
from gpiozero import LED
import json
import os
from datetime import datetime, timedelta
import sqlite3
import atexit

# ===== CONFIG =====
PIN_RED = 17
PIN_YELLOW = 27
PIN_GREEN = 22

NORMAL_TIMINGS = {
    "green": 8.0,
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

# === File paths for data - USING CURRENT DIRECTORY ===
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_FILE = os.path.join(SCRIPT_DIR, "traffic_emergency.db")

def init_database():
    """Initialize SQLite database with simple emergency_logs table"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    # Create emergency_logs table with TEXT timestamp (we'll store Malaysia time as string)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS emergency_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_type TEXT NOT NULL,
            timestamp TEXT,  -- Store as TEXT to preserve Malaysia time
            direction TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    print("[DATABASE] Database initialized successfully")
def save_emergency_to_db(vehicle_type, direction="unknown"):
    """Save emergency event to database using local Malaysia time"""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        # Get current local Malaysia time in ISO format
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute('''
            INSERT INTO emergency_logs (vehicle_type, timestamp, direction)
            VALUES (?, ?, ?)
        ''', (vehicle_type, timestamp, direction))
        
        conn.commit()
        conn.close()
        print(f"[DATABASE] Emergency saved to DB - Type: {vehicle_type}, Direction: {direction}, Time: {timestamp}")
        return True
    except Exception as e:
        print(f"[DATABASE] Error saving emergency to database: {e}")
        return False

def get_emergency_logs(limit=50):
    """Get emergency logs from database for dashboard display"""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                id,
                vehicle_type,
                timestamp,
                direction
            FROM emergency_logs 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (limit,))
        
        logs = cursor.fetchall()
        conn.close()
        
        # Convert to list of dictionaries
        log_list = []
        for log in logs:
            log_list.append({
                "id": log[0],
                "vehicle_type": log[1],
                "timestamp": log[2],
                "direction": log[3]
            })
        
        return log_list
    except Exception as e:
        print(f"[DATABASE] Error reading emergency logs: {e}")
        return []
    
@app.route('/notify-new-detection', methods=['POST'])
def notify_new_detection():
    """Notify dashboard that new detection occurred"""
    data = request.get_json(force=True, silent=True) or {}
    vehicle_type = data.get("vehicle_type", "unknown")
    direction = data.get("direction", "unknown")
    
    print(f"[DASHBOARD NOTIFICATION] New {vehicle_type} detected from {direction}")
    
    # You could implement WebSocket or SSE here for real-time updates
    # For now, we'll rely on the frontend polling
    
    return jsonify({
        "status": "ok",
        "message": "Notification sent",
        "vehicle_type": vehicle_type,
        "direction": direction,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })

def get_emergency_stats():
    """Get emergency statistics from database"""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        # Get current date in Malaysia time for today's count
        today_date = datetime.now().strftime("%Y-%m-%d")
        
        # Get total emergencies
        cursor.execute('SELECT COUNT(*) FROM emergency_logs')
        total_emergencies = cursor.fetchone()[0]
        
        # Get today's emergencies using Malaysia date
        cursor.execute('''
            SELECT COUNT(*) FROM emergency_logs 
            WHERE DATE(timestamp) = ?
        ''', (today_date,))
        today_emergencies = cursor.fetchone()[0]
        
        # Get counts by vehicle type
        cursor.execute('''
            SELECT vehicle_type, COUNT(*) 
            FROM emergency_logs 
            GROUP BY vehicle_type
        ''')
        type_counts = cursor.fetchall()
        
        type_stats = {}
        for vehicle_type, count in type_counts:
            type_stats[vehicle_type] = count
        
        conn.close()
        
        return {
            "total_emergencies": total_emergencies,
            "today_emergencies": today_emergencies,
            "type_stats": type_stats,
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Local Malaysia time
        }
    except Exception as e:
        print(f"[DATABASE] Error getting emergency stats: {e}")
        return {
            "total_emergencies": 0,
            "today_emergencies": 0,
            "type_stats": {},
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
# ===== GPIO setup =====
traffic_lights = [
    {"red": LED(17), "yellow": LED(27), "green": LED(22)},   # SOUTH
    {"red": LED(26), "yellow": LED(19), "green": LED(13)},   # WEST
    {"red": LED(16), "yellow": LED(20), "green": LED(21)},   # NORTH
    {"red": LED(23), "yellow": LED(24), "green": LED(25)}    # EAST
]

state_lock = threading.Lock()
mode = "normal"
forced_mode = {"color": None, "until": 0.0, "pattern": "blink", "direction": None}
stop_thread = False

# Emergency detection state
emergency_detected = False
emergency_direction = "south"
emergency_start_time = None

# Track detected vehicles to avoid duplicates
recently_detected_vehicles = {}

# ======= Traffic Light Control Functions =======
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

# ======= Emergency Detection Handler =======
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

# ======= API ENDPOINTS =======

# Emergency Log Endpoints
@app.route('/emergency-logs', methods=['GET'])
def get_emergency_logs_api():
    """Get emergency logs from database"""
    limit = request.args.get('limit', 50, type=int)
    logs = get_emergency_logs(limit)
    return jsonify({
        "status": "ok",
        "logs": logs,
        "count": len(logs)
    })

@app.route('/emergency-stats', methods=['GET'])
def get_emergency_stats_api():
    """Get emergency statistics"""
    stats = get_emergency_stats()
    return jsonify({
        "status": "ok",
        "stats": stats
    })

# RoboRealm Detection Endpoints
@app.route('/detect', methods=['POST'])
def api_detect():
    """Trigger emergency detection from RoboRealm"""
    data = request.get_json(force=True, silent=True) or {}
    direction = data.get("direction", "south").lower()

    if direction not in ("south", "west", "north", "east"):
        return jsonify({"status": "error", "message": "invalid direction"}), 400

    with state_lock:
        global emergency_detected, emergency_direction
        emergency_detected = True
        emergency_direction = direction

    print(f"[DETECTION TRIGGERED] Emergency detected in {direction.upper()}")
    return jsonify({
        "status": "ok", 
        "message": f"Emergency detection started for {direction}",
        "action": "forced_green"
    })

@app.route('/count', methods=['POST'])
def receive_count():
    """Receive REAL detection counts from RoboRealm - FIRST VBSCRIPT"""
    data = request.get_json(force=True, silent=True) or {}
    
    print(f"[VBSCRIPT1-COUNT] Received data: {data}")
    
    # Get REAL counts from RoboRealm
    ambulance_count = int(data.get("AMBULANCE_COUNT", 0))
    police_count = int(data.get("POLICE_COUNT", 0))
    fire_truck_count = int(data.get("BOMBA_COUNT", 0))
    
    # Get direction (default to south)
    direction = data.get("direction", "south").lower()
    if direction not in ("south", "west", "north", "east"):
        direction = "south"
    
    # Get client timestamp from dashboard (if provided)
    client_timestamp = data.get("timestamp")
    if client_timestamp:
        # Use the timestamp from dashboard
        timestamp = client_timestamp
        print(f"[VBSCRIPT1-COUNT] Using client timestamp: {timestamp}")
    else:
        # Fallback to server time
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[VBSCRIPT1-COUNT] Using server timestamp: {timestamp}")
    
    print(f"[VBSCRIPT1-COUNT] Counts - Ambulance: {ambulance_count}, Police: {police_count}, Fire Truck: {fire_truck_count}, Direction: {direction}")
    
    # ====== TRIGGER EMERGENCY MODE IF ANY VEHICLE DETECTED ======
    total_vehicles = ambulance_count + police_count + fire_truck_count
    emergency_was_triggered = False
    
    if total_vehicles > 0:
        with state_lock:
            if not emergency_detected:
                emergency_detected = True
                emergency_direction = direction
                emergency_was_triggered = True
                print(f"[EMERGENCY TRIGGERED] {total_vehicles} vehicle(s) detected from {direction.upper()}! Forcing GREEN")
    
    # Save each detected vehicle to database
    vehicles_saved = 0
    
    # Save ambulance detections
    for i in range(ambulance_count):
        vehicle_key = f"ambulance_{int(time.time())}_{i}"
        if vehicle_key not in recently_detected_vehicles:
            if save_emergency_to_db("ambulance", direction, timestamp):
                recently_detected_vehicles[vehicle_key] = time.time()
                vehicles_saved += 1
    
    # Save police detections
    for i in range(police_count):
        vehicle_key = f"police_{int(time.time())}_{i}"
        if vehicle_key not in recently_detected_vehicles:
            if save_emergency_to_db("police", direction, timestamp):
                recently_detected_vehicles[vehicle_key] = time.time()
                vehicles_saved += 1
    
    # Save fire truck detections
    for i in range(fire_truck_count):
        vehicle_key = f"fire_truck_{int(time.time())}_{i}"
        if vehicle_key not in recently_detected_vehicles:
            if save_emergency_to_db("fire_truck", direction, timestamp):
                recently_detected_vehicles[vehicle_key] = time.time()
                vehicles_saved += 1
    
    # Clean up old entries from recently_detected_vehicles (older than 10 seconds)
    current_time = time.time()
    for key in list(recently_detected_vehicles.keys()):
        if current_time - recently_detected_vehicles[key] > 10:
            del recently_detected_vehicles[key]
    
    print(f"[DATABASE] Saved {vehicles_saved} new emergency vehicles to database")
    
    return jsonify({
        "status": "ok", 
        "message": f"Real counts processed - Ambulance: {ambulance_count}, Police: {police_count}, Fire Truck: {fire_truck_count}",
        "saved_to_db": vehicles_saved,
        "emergency_triggered": emergency_was_triggered,
        "emergency_direction": direction,
        "timestamp_used": timestamp
    })
def save_emergency_to_db(vehicle_type, direction="unknown", timestamp=None):
    """Save emergency event to database using provided timestamp or current time"""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        # Use provided timestamp or get current time
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        cursor.execute('''
            INSERT INTO emergency_logs (vehicle_type, timestamp, direction)
            VALUES (?, ?, ?)
        ''', (vehicle_type, timestamp, direction))
        
        conn.commit()
        conn.close()
        print(f"[DATABASE] Emergency saved to DB - Type: {vehicle_type}, Direction: {direction}, Time: {timestamp}")
        return True
    except Exception as e:
        print(f"[DATABASE] Error saving emergency to database: {e}")
        return False
    
@app.route('/log-emergency', methods=['POST'])
def log_emergency_from_dashboard():
    """Direct endpoint for dashboard to log emergencies with client time"""
    data = request.get_json(force=True, silent=True) or {}
    
    vehicle_type = data.get("vehicle_type", "emergency")
    direction = data.get("direction", "unknown")
    client_timestamp = data.get("timestamp")
    
    if not client_timestamp:
        # Fallback to server time if no client timestamp
        client_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if save_emergency_to_db(vehicle_type, direction, client_timestamp):
        return jsonify({
            "status": "ok", 
            "message": "Emergency logged successfully",
            "timestamp": client_timestamp
        })
    else:
        return jsonify({"status": "error", "message": "Failed to save to database"}), 500
@app.route('/set', methods=['POST'])
def api_set_color():
    """Handle /set endpoint from SECOND VBSCRIPT (hysteresis)"""
    data = request.get_json(force=True, silent=True) or {}
    color = data.get("color", "").lower()
    req_mode = data.get("mode", "").lower() if data.get("mode") else ""
    duration = float(data.get("duration", 0)) if data.get("duration") is not None else 0

    print(f"[VBSCRIPT2-SET] Received: {data}")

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
            # For south direction only
            forced_mode["direction"] = "south"
        
        print(f"[VBSCRIPT2-SET] Forced mode activated: {color} for south direction")
        
        # Set south to green if color is green
        if color == "green":
            set_green_for_direction("south")
            
            # ====== SAVE TO DATABASE WITH CLIENT TIMESTAMP ======
            # Get client timestamp from request if available
            client_timestamp = data.get("timestamp")
            vehicle_key = f"detected_{int(time.time())}"
            if vehicle_key not in recently_detected_vehicles:
                if save_emergency_to_db("emergency", "south", client_timestamp):
                    recently_detected_vehicles[vehicle_key] = time.time()
                    print(f"[DATABASE] Emergency vehicle saved to database from hysteresis detection")
        
        return jsonify({"status": "ok", "mode": "forced", "color": color, "duration": duration})

    if color == last_color and (now - last_time) < 0.5:
        return jsonify({"status": "ignored", "reason": "same color too soon"})
    last_color = color
    last_time = now

    with state_lock:
        if mode != "forced":
            set_color(color)
    
    print(f"[VBSCRIPT2-SET] Color set to: {color}")
    return jsonify({"status": "ok", "action": "set_once", "color": color})
@app.route('/release', methods=['POST'])
def api_release():
    """Handle /release endpoint from SECOND VBSCRIPT (hysteresis)"""
    print(f"[VBSCRIPT2-RELEASE] Received release command")
    
    with state_lock:
        global mode, forced_mode
        mode = "normal"
        forced_mode = {"color": None, "until": 0.0, "pattern": "steady", "direction": None}
    
    print("[VBSCRIPT2-RELEASE] Released → Back to normal")
    return jsonify({"status": "ok", "mode": "normal"})

# Traffic Control Endpoints
@app.route('/status', methods=['GET'])
def api_status():
    with state_lock:
        # Build traffic light states
        traffic_states = {}
        for i, direction in enumerate(["south", "west", "north", "east"]):
            # Check which light is currently ON for this direction
            if traffic_lights[i]["red"].is_lit:
                traffic_states[direction] = "red"
            elif traffic_lights[i]["yellow"].is_lit:
                traffic_states[direction] = "yellow" 
            elif traffic_lights[i]["green"].is_lit:
                traffic_states[direction] = "green"
            else:
                traffic_states[direction] = "off"
        
        return jsonify({
            "mode": mode,
            "forced_mode": forced_mode,
            "emergency_detected": emergency_detected,
            "emergency_direction": emergency_direction,
            "traffic_lights": traffic_states
        })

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

@app.route('/test', methods=['GET'])
def test_connection():
    return jsonify({
        "status": "ok",
        "message": "Server is running",
        "timestamp": datetime.now().isoformat(),
        "database_file": DATABASE_FILE
    })

# ======= INITIALIZATION =======
def initialize_system():
    """Initialize system and database"""
    print(f"[SYSTEM] Data files location: {SCRIPT_DIR}")
    init_database()
    print("[SYSTEM] Database initialized")

# Cleanup function
def cleanup():
    """Cleanup function to run on exit"""
    print("[SYSTEM] Cleaning up...")
    all_off()
    print("[SYSTEM] Cleanup completed")

# Register cleanup function
atexit.register(cleanup)

if __name__ == '__main__':
    # Initialize system data
    initialize_system()
    
    # Start traffic light control thread
    thread = threading.Thread(target=normal_cycle_loop, daemon=True)
    thread.start()
    
    try:
        print("Starting Flask server on http://0.0.0.0:5000")
        print("VBScript 1 Endpoints (Count Detection):")
        print("  POST /count            - Receive vehicle counts with direction")
        print("VBScript 2 Endpoints (Hysteresis Control):")
        print("  POST /set              - Set traffic light color")
        print("  POST /release          - Release forced control")
        print("Emergency Log Endpoints:")
        print("  GET  /emergency-logs   - Get emergency logs from database")
        print("  GET  /emergency-stats  - Get emergency statistics")
        print("Traffic Control Endpoints:")
        print("  GET  /status           - Get system status")
        print("  POST /force-direction  - Force specific direction to green")
        print("  POST /force-all-red    - Force all directions to red")
        app.run(host='0.0.0.0', port=5000, threaded=True)
    except KeyboardInterrupt:
        print("\n[SYSTEM] Shutting down...")
    finally:
        stop_thread = True
        thread.join(timeout=1)
        all_off()