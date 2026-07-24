from flask import Flask, request, jsonify
from gpiozero import LED

app = Flask(__name__)

# Define your GPIO pins (BCM numbering)
red = LED(17)
yellow = LED(27)
green = LED(22)

def set_lights(red_on, yellow_on, green_on):
    red.value = red_on
    yellow.value = yellow_on
    green.value = green_on

@app.route('/set', methods=['POST'])
def set_light():
    data = request.get_json(force=True)
    color = data.get('color', '').lower()

    if color == 'red':
        set_lights(1, 0, 0)
    elif color == 'yellow':
        set_lights(0, 1, 0)
    elif color == 'green':
        set_lights(0, 0, 1)
    else:
        set_lights(0, 0, 0)

    return jsonify({"status": "ok", "color": color})

@app.route('/off', methods=['GET'])
def off():
    set_lights(0, 0, 0)
    return jsonify({"status": "off"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
