import network
import uasyncio
import time
import ujson
from machine import Pin, ADC, I2C, time_pulse_us
from picozero import LED, pico_led
import config

# Pin Initiations
rmr = LED(10) # Right Motor Reverse
rmf = LED(11) # Right Motor Forward
lmf = LED(12) # Left Motor Forward
lmr = LED(13) # Left Motor Reverse

# Front Ultrasonic Sensor
TRIG_F = Pin(17, Pin.OUT)
ECHO_F = Pin(16, Pin.IN)

# Back Ultrasonic Sensor (NEW)
TRIG_B = Pin(18, Pin.OUT)
ECHO_B = Pin(19, Pin.IN)

SOUND_SPEED = 340

# CO Sensor (Digital )
co_digital = Pin(26, Pin.IN)

gr = 0.35  # Gear Ratio

# Wi Fi
SSID = config.ssid 
PASSWORD = config.password
wlan = network.WLAN(network.STA_IF)
wlan.active(True)


# Sensor set up
# Oxygen Sensor 
try:
    o2 = I2C(1, scl=Pin(15), sda=Pin(14), freq=100000)
except Exception as e:
    print("O2 Setup Error:", e)

# Gyroscope 
try:
    gyro = I2C(0, scl=Pin(1), sda=Pin(0), freq=400000)
    gyro.writeto_mem(0x68, 0x6B, b'\x00')     # Wake Up Command
except Exception as e:
    print("Gyro Setup Error:", e)

# Data Dictionary 
sensor_data = {
    "o2": "Reading...",
    "co": "Reading...",
    "tilt": "Level",
    "alert": "Path Clear",
    "override": False
}

#  Movement Functions

def stop_motors():
    rmr.off()
    rmf.off()
    lmf.off()
    lmr.off()

def forward():
    if sensor_data["override"]: return
    stop_motors() 
    rmf.on(gr)
    lmf.on(gr)

def backward(): 
    if sensor_data["override"]: return
    stop_motors()
    rmr.on(gr)
    lmr.on(gr)

def left():
    if sensor_data["override"]: return
    stop_motors()
    rmf.on(gr)
    lmf.off()

def right():
    if sensor_data["override"]: return
    stop_motors()
    rmf.off()
    lmf.on(gr)


# Sensor Functions

def get_distance(trig_pin, echo_pin):
    trig_pin.value(0)
    time.sleep_us(5)
    trig_pin.value(1)
    time.sleep_us(10)
    trig_pin.value(0)
    
    duration = time_pulse_us(echo_pin, 1, 30000)
    
    if duration < 0:
        return 999 # Timeout / Out of range
    
    return (duration * SOUND_SPEED) / 20000

async def ultrasonic_task(): 
    while True:
        # Check both sensors
        dist_f = get_distance(TRIG_F, ECHO_F)
        dist_b = get_distance(TRIG_B, ECHO_B)
        
        # Check Front Sensor
        if dist_f < 10.0: 
            sensor_data["alert"] = "FRONT OBSTACLE! Reversing."
            sensor_data["override"] = True
            
            # Obstacle Avoidance 
            stop_motors()
            rmr.on(gr)
            lmr.on(gr)
            await uasyncio.sleep(1)
            stop_motors()
            
            while get_distance(TRIG_F, ECHO_F) < 10.0:
                await uasyncio.sleep(0.5)
                
            sensor_data["alert"] = "Path Clear"
            sensor_data["override"] = False

        # Check Back Sensor
        elif dist_b < 10.0: 
            sensor_data["alert"] = "REAR OBSTACLE! Moving Forward."
            sensor_data["override"] = True
            
            # Obstacle Avoidance 
            stop_motors()
            rmf.on(gr)
            lmf.on(gr)
            await uasyncio.sleep(1)
            stop_motors()
            
            while get_distance(TRIG_B, ECHO_B) < 10.0:
                await uasyncio.sleep(0.5)
                
            sensor_data["alert"] = "Path Clear"
            sensor_data["override"] = False
            
        await uasyncio.sleep(0.1) 
            

async def env_sensors_task(): 
    while True:
        # Read Carbon Monoxide
        co_state = co_digital.value() 
        
        if co_state == 0:
            sensor_data["co"] = "CO Detected - DANGER"
        else:
            sensor_data["co"] = "Clean Air - SAFE"

        # Read Oxygen (Address = 0x73)
        try:
            o2_data = o2.readfrom(0x73, 1)[0]

            if o2_data > 150: 
                sensor_data["o2"] = f" O2 Level = {o2_data} Safe"
            elif o2_data > 50:
                sensor_data["o2"] = f"O2 Level = {o2_data} Slightly lower level of Oxygen"
            else:
                sensor_data["o2"] = f"O2 Level = {o2_data} Danger"
        except:
            sensor_data["o2"] = "Error"
            
        # Read Gyroscope 
        try:
            data = gyro.readfrom_mem(0x68, 0x3B, 4)
            accel_x = (data[0] << 8 | data[1])
            if accel_x > 32767: accel_x -= 65536
            accel_y = (data[2] << 8 | data[3])
            if accel_y > 32767: accel_y -= 65536
            
            abs_x = abs(accel_x)
            abs_y = abs(accel_y)
            max_tilt = max(abs_x, abs_y)
            
            # Tilt Direction
            tilt_dir = "Level"
            if max_tilt > 4000: 
                if abs_x > abs_y:
                    tilt_dir = "Tilted Right" if accel_x > 0 else "Tilted Left"
                else:
                    tilt_dir = "Tilted Forward" if accel_y > 0 else "Tilted Back"
                    
            sensor_data["tilt"] = tilt_dir 
            
        except:
            sensor_data["tilt"] = "Error/Missing"
            
        await uasyncio.sleep(2) 


#  Web Server & Wi-Fi

def wifi_connect():
    attempt = 0
    while True:
        attempt += 1
        if not wlan.isconnected():
            print(f"Connecting to Wi-Fi... Attempt {attempt}")
            wlan.connect(SSID, PASSWORD)
            max_wait = 10
            while max_wait > 0:
                if wlan.isconnected():
                    print("Connected! IP:", wlan.ifconfig()[0])
                    return  
                max_wait -= 1
                time.sleep(1)
            time.sleep(5)
        else:
            return

async def wifi_monitor_task():
    while True:
        if not wlan.isconnected():
            try: wifi_connect()
            except Exception as e: print("Reconnect failed:", e)
        await uasyncio.sleep(10)

def web_page():
    html = """
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=0">
  <style>
    body { font-family: 'Segoe UI', Tahoma, sans-serif; background-color: #1e272e; color: #d2dae2; text-align: center; margin: 0; padding-top: 20px; }
    h1 { color: #0fbcf9; margin-bottom: 5px; }
    p { color: #808e9b; font-size: 14px; margin-bottom: 20px; }
    
    .dashboard { background: #2d3436; padding: 15px; margin: 0 auto 20px auto; width: 80%; max-width: 350px; border-radius: 10px; border: 1px solid #576574; text-align: left; font-size: 14px;}
    .alert-box { background: #ff3f34; color: white; padding: 10px; font-weight: bold; border-radius: 5px; text-align: center; margin-bottom: 10px; display: none; }
    .alert-active { display: block; }
    
    .control-pad { display: grid; grid-template-columns: 80px 80px 80px; grid-template-rows: 80px 80px 80px; gap: 15px; justify-content: center; margin: 0 auto; }
    .btn { background-color: #485460; border: 2px solid #0fbcf9; color: white; font-size: 16px; font-weight: bold; border-radius: 12px; cursor: pointer; user-select: none; -webkit-tap-highlight-color: transparent; }
    .btn:active { background-color: #0fbcf9; transform: scale(0.95); }
    .btn-stop { background-color: #ff3f34; border-color: #ff3f34; }
    .btn-stop:active { background-color: #ef5777; }
    .logo { max-width: 120px; margin-bottom: 10px; border-radius: 8px; }
  </style>
  <script>
    let stopTimer;

    function sendCommand(action) {
      fetch('/?action=' + action).catch(err => console.error(err));
    }

    function moveAutoStop(action) {
      clearTimeout(stopTimer);
      sendCommand(action);
      stopTimer = setTimeout(() => { sendCommand('stop'); }, 3000);
    }

    function immediateStop() {
      clearTimeout(stopTimer);
      sendCommand('stop');
    }

    function fetchSensorData() {
      fetch('/api/data')
        .then(response => response.json())
        .then(data => {
            document.getElementById('co-val').innerText = data.co;
            document.getElementById('o2-val').innerText = data.o2;
            document.getElementById('tilt-val').innerText = data.tilt;
            
            const alertBox = document.getElementById('alert-box');
            if (data.alert !== "Path Clear") {
                alertBox.innerText = data.alert;
                alertBox.className = "alert-box alert-active";
            } else {
                alertBox.className = "alert-box";
            }
        });
    }

    setInterval(fetchSensorData, 2000);
    window.onload = fetchSensorData;
  </script>
</head>
<body>
  
  <div id="alert-box" class="alert-box">OBSTACLE DETECTED!</div>

  <div class="dashboard">
    <b>Sensors (Updates 2s)</b><br><br>
    CO Level: <span id="co-val">Loading...</span><br>
    O2 Level: <span id="o2-val">Loading...</span><br>
    Terrain: <span id="tilt-val">Loading...</span>
  </div>
  
  <div class="control-pad">
    <div style="grid-column: 2; grid-row: 1;"><button class="btn" onclick="moveAutoStop('forward')">Front</button></div>
    <div style="grid-column: 1; grid-row: 2;"><button class="btn" onclick="moveAutoStop('left')">Left</button></div>
    <div style="grid-column: 2; grid-row: 2;"><button class="btn btn-stop" onclick="immediateStop()">STOP</button></div>
    <div style="grid-column: 3; grid-row: 2;"><button class="btn" onclick="moveAutoStop('right')">Right</button></div>
    <div style="grid-column: 2; grid-row: 3;"><button class="btn" onclick="moveAutoStop('backward')">Back</button></div>
  </div>
</body>
</html>
"""
    return html

async def handle_client(reader, writer):
    try:
        request = await reader.read(1024)
    except Exception as e:
        return

    request_str = request.decode() if request else ""
    
    if "GET /api/data" in request_str:
        response_json = ujson.dumps(sensor_data)
        writer.write("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n")
        writer.write(response_json)
        await writer.drain()
        await writer.wait_closed()
        return

    if "/?action=backward" in request_str: backward()
    elif "/?action=forward" in request_str: forward()
    elif "/?action=left" in request_str: left()
    elif "/?action=right" in request_str: right()
    elif "/?action=stop" in request_str: stop_motors()

    resp = web_page()
    writer.write("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n")
    writer.write(resp)
    await writer.drain()
    await writer.wait_closed()

async def webserver_task():
    server = await uasyncio.start_server(handle_client, "0.0.0.0", 80)
    print("Web server active on http://{}:80".format(wlan.ifconfig()[0]))
    return server


# Main loop

async def main():
    wifi_connect()
    
    uasyncio.create_task(wifi_monitor_task())
    uasyncio.create_task(ultrasonic_task())   
    uasyncio.create_task(env_sensors_task())  
    
    server = await webserver_task()

    while True:
        pico_led.on()
        await uasyncio.sleep(0.1)
        pico_led.off()
        await uasyncio.sleep(1)

import sys
try:
    uasyncio.run(main())
except Exception as e:
    with open("error.log", "a") as f:
        sys.print_exception(e, f)
    print("An error occurred and has been logged to error.log.")


