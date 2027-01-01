# file: receive_counts.py
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/count', methods=['POST'])
def receive_count():
    data = request.get_json()  # get JSON sent from VBScript
    if not data:
        return jsonify({"success": False, "message": "No data received"}), 400
    
    # Extract counts (default 0 if key not present)
    amb_count = data.get("AMBULANCE_COUNT", 0)
    bom_count = data.get("BOMBA_COUNT", 0)
    pol_count = data.get("POLICE_COUNT", 0)
    
    # Print info to console
    print(f"✅ New detection received!")
    print(f"Ambulance: {amb_count}, Bomba: {bom_count}, Police: {pol_count}\n")
    
    # Optional: respond back to VBScript
    return jsonify({"success": True, "message": "Counts received"})

if __name__ == '__main__':
    # Run Flask app on all network interfaces so VBScript can reach it
    app.run(host='0.0.0.0', port=5000)
