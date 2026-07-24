#!/usr/bin/env python3
import json
import requests
import time
from datetime import datetime
import os

# ======== CONFIG ========
SERVER_URL = "http://100.96.14.4/receive_data.php"  # e.g., http://100.96.14.4/receive_data.php
JSON_PATH = "/home/opac/LUX_code/vehicale_counts.json"  # path to Flask’s output file
SEND_INTERVAL = 10  # seconds between sends

# ======== Function to Read JSON File ========
def read_local_json():
    """Read the latest data from Flask's JSON output file."""
    if not os.path.exists(JSON_PATH):
        print(f"JSON file not found at {JSON_PATH}")
        return None

    try:
        with open(JSON_PATH, "r") as file:
            data = json.load(file)
        return data
    except json.JSONDecodeError:
        print("JSON file is being written right now — skipping this cycle.")
        return None
    except Exception as e:
        print("Error reading JSON file:", e)
        return None

# ======== Function to Send Data ========
def send_data():
    data = read_local_json()
    if not data:
        return  # skip this round if data unavailable

    # Optional: update timestamp if not provided
    if "time" not in data:
        data["time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        response = requests.post(SERVER_URL, json=data, timeout=5)
        if response.status_code == 200:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Data sent: {data}")
        else:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Server returned {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Failed to send data:", e)

# ======== Continuous Loop ========
if __name__ == "__main__":
    print("Starting automatic data push to server (reading from JSON)...")
    while True:
        send_data()
        time.sleep(SEND_INTERVAL)
