# file: receive_counts.py
from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

# ==== Running totals ====
total_ambulance = 0
total_bomba = 0
total_police = 0

@app.route('/count', methods=['POST'])
def receive_count():
    global total_ambulance, total_bomba, total_police
    
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "No data received"}), 400
    
    # Get counts from VBScript JSON
    amb_count = data.get("AMBULANCE_COUNT", 0)
    bom_count = data.get("BOMBA_COUNT", 0)
    pol_count = data.get("POLICE_COUNT", 0)
    
    # Get current timestamp
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Only print if there’s any new detection
    if amb_count > 0 or bom_count > 0 or pol_count > 0:
        # Update totals
        total_ambulance += amb_count
        total_bomba += bom_count
        total_police += pol_count
        
        print(f"🕒 {now} - ✅ New detection received!", flush=True)
        print(f"Current frame -> Ambulance: {amb_count}, Bomba: {bom_count}, Police: {pol_count}", flush=True)
        print(f"Total counts -> Ambulance: {total_ambulance}, Bomba: {total_bomba}, Police: {total_police}\n", flush=True)
    else:
        print(f"🕒 {now} - No new counts in this frame.", flush=True)
    
    return jsonify({"success": True, "message": "Counts received"})

if __name__ == '__main__':
    # Run Flask server accessible from the network
    app.run(host='0.0.0.0', port=5000)
