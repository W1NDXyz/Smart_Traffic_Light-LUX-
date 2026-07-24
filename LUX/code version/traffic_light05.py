from flask import Flask, request, jsonify
import RPi.GPIO as GPIO
import threading
import time

app = Flask(__name__)

# --- GPIO SETUP ---
RED = 11
YELLOW = 13
GREEN = 25
GPIO.setmode(GPIO.BCM)
GPIO.setup(RED, GPIO.OUT)
GPIO.setup(YELLOW, GPIO.OUT)
GPIO.setup(GREEN, GPIO.OUT)

# --- Global states ---
current_color = None
object_detected = False
stop_thread = False


def set_led(color):
    """Update LED color only if changed"""
    global current_color
    if color == current_color:
        return
    current_color = color

    GPIO.output(RED, GPIO.LOW)
    GPIO.output(YELLOW, GPIO.LOW)
    GPIO.output(GREEN, GPIO.LOW)

    if color == 'red':
        GPIO.output(RED, GPIO.HIGH)
    elif color == 'yellow':
        GPIO.output(YELLOW, GPIO.HIGH)
    elif color == 'green':
        GPIO.output(GREEN, GPIO.HIGH)


def traffic_cycle():
    """Normal traffic light cycle"""
    global stop_thread
    while not stop_thread:
        if not object_detected:  # Only cycle when object not detected
            set_led('red')
            time.sleep(3)
 
            set_led('yellow')
            time.sleep(1)
            set_led('green')
            time.sleep(3)
        else:
            # If object detected → force green continuously
            set_led('green')
            time.sleep(0.5)  # small delay to prevent tight loop


@app.route('/set', methods=['POST'])
def set_signal():
    """Receive signal from RoboRealm"""
    global object_detected
    data = request.get_json()
    status = data.get('status')

    if status == 'detected':
        object_detected = True
    elif status == 'none':
        object_detected = False

    return jsonify({'status': 'ok'})


def start_flask():
    app.run(host='0.0.0.0', port=5000)


if __name__ == '__main__':
    try:
        thread_cycle = threading.Thread(target=traffic_cycle)
        thread_cycle.start()

        start_flask()
    except KeyboardInterrupt:
        stop_thread = True
        GPIO.cleanup()
