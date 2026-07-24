import requests
import time
import random

# Replace with your PC's Tailscale IP
PC_IP = "100.74.241.30"  # your PC’s Tailscale IP
URL = f"http://{PC_IP}/dashboard/receive_data.php"

while True:
    payload = {
        "light": random.choice(["red", "yellow", "green"]),
        "count": random.randint(0, 10)
    }

    try:
        r = requests.post(URL, json=payload)
        print(f"[SEND] {payload} → {r.text}")
    except Exception as e:
        print(f"[ERROR] {e}")

    time.sleep(5)
