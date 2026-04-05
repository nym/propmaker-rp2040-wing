"""
Feather S3 Controller Firmware for Prop-Maker Wing-Over-UART

Connects to the RP2040 Prop-Maker over UART and provides a USB serial
console for interactive control. Receives sensor data (accelerometer,
button events) and displays them.

UART: TX=GPIO39, RX=GPIO38, 115200 baud
Wiring: S3 TX -> RP2040 RX, S3 RX -> RP2040 TX, GND <-> GND
"""

import board
import busio
import time

import protocol
from console import ConsoleHandler

# --- UART to RP2040 ---
uart = busio.UART(
    board.TX, board.RX,
    baudrate=protocol.BAUD_RATE,
    timeout=0,
    receiver_buffer_size=256,
)
msg_buf = protocol.MessageBuffer()

# --- Console ---
console = ConsoleHandler()

# --- State tracking ---
connected = False
last_accel = (0.0, 0.0, 0.0)
button_state = False
last_ping = 0.0
HEARTBEAT_INTERVAL = 30.0  # seconds


# --- RP2040 Message Handlers ---

def handle_rp2040_message(cmd, params):
    """Process a message received from the RP2040."""
    global connected, last_accel, button_state

    if cmd == protocol.RSP_READY:
        connected = True
        version = params[0] if params else "?"
        print(f"\n[RP2040] Connected - firmware v{version}")
        return

    if cmd == protocol.RSP_OK:
        info = ":".join(params) if params else ""
        if info:
            print(f"[OK] {info}")
        else:
            print("[OK]")
        return

    if cmd == protocol.RSP_ERR:
        code = params[0] if params else "?"
        msg = ":".join(params[1:]) if len(params) > 1 else ""
        print(f"[ERR:{code}] {msg}")
        return

    if cmd == protocol.RSP_ACCEL:
        if len(params) >= 3:
            try:
                x, y, z = float(params[0]), float(params[1]), float(params[2])
                last_accel = (x, y, z)
                if console.verbose:
                    print(f"[ACCEL] x={x:+.2f}g  y={y:+.2f}g  z={z:+.2f}g")
            except ValueError:
                pass
        return

    if cmd == protocol.RSP_BTN:
        if params:
            pressed = params[0] == "1"
            button_state = pressed
            state_str = "PRESSED" if pressed else "RELEASED"
            print(f"[BTN] {state_str}")
        return

    if cmd == protocol.RSP_PONG:
        uptime = params[0] if params else "?"
        uptime_s = int(uptime) // 1000 if uptime.isdigit() else "?"
        print(f"[PONG] RP2040 uptime: {uptime_s}s")
        return

    if cmd == protocol.RSP_STATUS:
        status_str = "  ".join(params)
        print(f"[STATUS] {status_str}")
        return

    if cmd == protocol.RSP_AUDIO:
        event = params[0] if params else "?"
        print(f"[AUDIO] {event}")
        return

    # Unknown message type
    full = cmd + (":" + ":".join(params) if params else "")
    print(f"[RP2040] {full}")


def process_rp2040_uart():
    """Read and process messages from the RP2040."""
    if uart.in_waiting:
        data = uart.read(uart.in_waiting)
        if data:
            msg_buf.feed(data)
    for line in msg_buf.get_lines():
        cmd, params = protocol.parse_message(line)
        if cmd:
            handle_rp2040_message(cmd, params)


def process_console():
    """Read console input and send commands to RP2040."""
    msg = console.poll()
    if msg is not None:
        uart.write(msg)


def periodic_tasks(now):
    """Optional heartbeat ping."""
    global last_ping
    if connected and (now - last_ping) >= HEARTBEAT_INTERVAL:
        last_ping = now
        # Silent heartbeat — only prints if PONG is received
        uart.write(protocol.format_message(protocol.CMD_PING))


# --- Boot ---

print()
print("=" * 44)
print(" Prop-Maker Wing-Over-UART Controller")
print("=" * 44)
print("Waiting for RP2040 connection...")
print("Type 'help' for commands.")
print()

# Wait for READY with timeout
start = time.monotonic()
while (time.monotonic() - start) < 5.0:
    if uart.in_waiting:
        data = uart.read(uart.in_waiting)
        if data:
            msg_buf.feed(data)
    for line in msg_buf.get_lines():
        cmd, params = protocol.parse_message(line)
        if cmd == protocol.RSP_READY:
            connected = True
            version = params[0] if params else "?"
            print(f"[RP2040] Connected - firmware v{version}")
            break
    if connected:
        break

if not connected:
    print("[WARN] No READY from RP2040 (may have booted first).")
    print("       Use 'ping' to check connection.\n")

# --- Main Loop ---

while True:
    now = time.monotonic()
    process_rp2040_uart()
    process_console()
    periodic_tasks(now)
