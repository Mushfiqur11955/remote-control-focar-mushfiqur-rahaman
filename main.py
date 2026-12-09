# Assaignment 6
# Name: Mushfiqur Rahman
# Student No. amk1020635

import network
import socket
import time
from machine import Pin, PWM

# =====================================
# 1. WIFI SETTINGS
# =====================================

SSID = "Raahim5Ghz"
PASSWORD = "Raahim2555"

# =====================================
# 2. MOTOR SETTINGS
# Previous FoCar GPIO configuration
# =====================================

e1 = PWM(Pin(28))
m1 = Pin(27, Pin.OUT)

e2 = PWM(Pin(26))
m2 = Pin(22, Pin.OUT)

e1.freq(1000)
e2.freq(1000)

SPEED = 32768  # Approximately 50% speed

# Adjust these if your motors run in
# the opposite direction.
FORWARD_A = 1
FORWARD_B = 1

# =====================================
# 3. MOTOR FUNCTIONS
# =====================================

def motor_a(direction):
    if direction == 0:
        e1.duty_u16(0)
    else:
        if direction == 1:
            m1.value(FORWARD_A)
        else:
            m1.value(1 - FORWARD_A)

        e1.duty_u16(SPEED)


def motor_b(direction):
    if direction == 0:
        e2.duty_u16(0)
    else:
        if direction == 1:
            m2.value(FORWARD_B)
        else:
            m2.value(1 - FORWARD_B)

        e2.duty_u16(SPEED)


def stop():
    e1.duty_u16(0)
    e2.duty_u16(0)


def forward():
    motor_a(1)
    motor_b(1)


def backward():
    motor_a(-1)
    motor_b(-1)


def left():
    motor_a(-1)
    motor_b(1)


def right():
    motor_a(1)
    motor_b(-1)


def execute_command(command):
    if command == "forward":
        forward()

    elif command == "backward":
        backward()

    elif command == "left":
        left()

    elif command == "right":
        right()

    elif command == "stop":
        stop()


# =====================================
# 4. AUTOMATIC RECTANGULAR ROUTE
# =====================================

route_steps = [
    ("forward", 1200),
    ("right", 550),

    ("forward", 1200),
    ("right", 550),

    ("forward", 1200),
    ("right", 550),

    ("forward", 1200),
    ("right", 550)
]

route_running = False
route_index = 0
route_start_time = 0


def start_route():
    global route_running
    global route_index
    global route_start_time

    stop()

    route_index = 0
    route_running = True
    route_start_time = time.ticks_ms()

    execute_command(route_steps[0][0])

    print("Automatic route started")


def update_route():
    global route_running
    global route_index
    global route_start_time

    if not route_running:
        return

    command, duration = route_steps[route_index]

    elapsed = time.ticks_diff(
        time.ticks_ms(),
        route_start_time
    )

    if elapsed >= duration:

        route_index += 1

        if route_index >= len(route_steps):
            route_running = False
            stop()
            print("Route completed")
            return

        route_start_time = time.ticks_ms()

        next_command = route_steps[route_index][0]

        execute_command(next_command)

        print("Route step:", next_command)


# =====================================
# 5. CONNECT TO WIFI
# =====================================

wlan = network.WLAN(network.STA_IF)

wlan.active(True)

print("Connecting to Wi-Fi...")

wlan.connect(SSID, PASSWORD)

timeout = 20
start_time = time.time()

while not wlan.isconnected():

    if time.time() - start_time > timeout:
        stop()
        raise RuntimeError("Wi-Fi connection failed")

    time.sleep(1)

ip = wlan.ifconfig()[0]

print("Wi-Fi connected!")
print("IP address:", ip)


# =====================================
# 6. CREATE HTTP SERVER
# =====================================

addr = socket.getaddrinfo(
    "0.0.0.0", 80
)[0][-1]

server = socket.socket()

server.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

server.bind(addr)

server.listen(1)

server.settimeout(0.05)

print("HTTP server started!")
print("Open this address in your browser:")
print("http://" + ip)


# =====================================
# 7. HTML CONTROL PAGE
# =====================================

html = """<!DOCTYPE html>
<html>
<head>
    <title>FoCar Remote Control</title>

    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <style>
        body {
            font-family: Arial;
            text-align: center;
            background: #eeeeee;
            margin: 20px;
        }

        h1 {
            color: #222222;
        }

        button {
            width: 120px;
            height: 65px;
            margin: 8px;
            font-size: 18px;
            font-weight: bold;
            border: none;
            border-radius: 12px;
            background: #2878d0;
            color: white;
        }

        .stop {
            background: #e53935;
        }

        .route {
            width: 260px;
            background: #16834a;
        }
    </style>
</head>

<body>

    <h1>FoCar Remote Control</h1>

    <p>Control your FoCar using HTTP</p>

    <div>
        <button
            onpointerdown="start('forward')"
            onpointerup="stop()"
            onpointerleave="stop()">
            Forward
        </button>
    </div>

    <div>
        <button
            onpointerdown="start('left')"
            onpointerup="stop()"
            onpointerleave="stop()">
            Left
        </button>

        <button class="stop"
            onclick="stop()">
            STOP
        </button>

        <button
            onpointerdown="start('right')"
            onpointerup="stop()"
            onpointerleave="stop()">
            Right
        </button>
    </div>

    <div>
        <button
            onpointerdown="start('backward')"
            onpointerup="stop()"
            onpointerleave="stop()">
            Backward
        </button>
    </div>

    <hr>

    <h3>Automatic Movement</h3>

    <button class="route"
        onclick="sendCommand('route')">
        Start Rectangular Route
    </button>

    <script>

        function sendCommand(command) {

            fetch('/' + command)
                .catch(error => console.log(error));

        }

        function start(command) {
            sendCommand(command);
        }

        function stop() {
            sendCommand('stop');
        }

    </script>

</body>
</html>
"""


# =====================================
# 8. HTTP REQUEST HANDLING
# =====================================

def send_response(conn, content):

    response = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Connection: close\r\n"
        "\r\n"
        + content
    )

    conn.send(response.encode())


# =====================================
# 9. MAIN SERVER LOOP
# =====================================

stop()

while True:

    update_route()

    try:

        conn, client_address = server.accept()

        try:

            request = conn.recv(1024).decode()

            print("HTTP request received:")
            print(request.split("\r\n")[0])

            first_line = request.split("\r\n")[0]

            parts = first_line.split(" ")

            path = "/"

            if len(parts) >= 2:
                path = parts[1].split("?")[0]

            if path == "/":

                send_response(conn, html)

            elif path == "/route":

                start_route()

                send_response(
                    conn,
                    "<h1>Automatic route started!</h1>"
                    '<a href="/">Back to control panel</a>'
                )

            elif path in [
                "/forward",
                "/backward",
                "/left",
                "/right",
                "/stop"
            ]:

                command = path[1:]

                # Manual command cancels automatic route
                global_route = route_running

                if command == "stop":
                    route_running = False
                    stop()

                else:
                    route_running = False
                    execute_command(command)

                send_response(
                    conn,
                    "<h1>Command received: "
                    + command
                    + "</h1>"
                    '<a href="/">Back to control panel</a>'
                )

            else:

                send_response(
                    conn,
                    "<h1>Unknown command</h1>"
                )

        finally:

            conn.close()

    except OSError:
        # No client connection yet
        pass

    except Exception as error:

        stop()
        route_running = False

        print("Error:", error)

    time.sleep_ms(10)
