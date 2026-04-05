"""
RP2040 Prop-Maker Wing-Over-UART Firmware

Main entry point. Runs a cooperative non-blocking loop that:
- Receives commands from the Feather S3 over UART
- Controls servo, NeoPixels, and audio based on commands
- Streams accelerometer data and button events back to the S3

UART: TX=GPIO0, RX=GPIO1, 115200 baud
"""

import board
import busio
import time
import gc

import protocol
import peripherals
from effects import EffectEngine
from audio_manager import AudioManager

# --- UART Setup ---
uart = busio.UART(
    board.TX, board.RX,
    baudrate=protocol.BAUD_RATE,
    timeout=0,
    receiver_buffer_size=256,
)
msg_buf = protocol.MessageBuffer()

# --- Audio (initialized once, persists across power gate changes) ---
audio = AudioManager()

# --- Effect Engine (created when NeoPixels are initialized) ---
effect_engine = None

# --- State ---
accel_rate_ms = 200  # ms between accel reports, 0 = disabled
last_accel_time = 0.0
last_btn_poll = 0.0
boot_time = time.monotonic()


def send(command, *params):
    """Send a protocol message over UART."""
    uart.write(protocol.format_message(command, *params))


def send_ok(*info):
    if info:
        send(protocol.RSP_OK, *info)
    else:
        send(protocol.RSP_OK)


def send_err(code, message=""):
    if message:
        send(protocol.RSP_ERR, code, message)
    else:
        send(protocol.RSP_ERR, code)


def require_power():
    """Check EXTERNAL_POWER is on. Sends ERR if not. Returns True if ok."""
    if not peripherals.power_enabled:
        send_err(protocol.ERR_NOPOW, "External power not enabled")
        return False
    return True


# --- Command Handlers ---

def handle_ping(params):
    uptime = int((time.monotonic() - boot_time) * 1000)
    send(protocol.RSP_PONG, uptime)


def handle_power(params):
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected 0 or 1")
        return
    val = params[0]
    if val == "1":
        peripherals.set_external_power(True)
        send_ok("Power ON")
    elif val == "0":
        global effect_engine
        audio.stop()
        if effect_engine:
            effect_engine.stop()
            effect_engine = None
        peripherals.set_external_power(False)
        send_ok("Power OFF")
    else:
        send_err(protocol.ERR_PARAM, "Expected 0 or 1")


def handle_led(params):
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected 0 or 1")
        return
    peripherals.set_led(params[0] == "1")
    send_ok()


def handle_pixel(params):
    if len(params) < 3:
        send_err(protocol.ERR_PARAM, "Expected r:g:b")
        return
    try:
        r, g, b = int(params[0]), int(params[1]), int(params[2])
        peripherals.set_onboard_pixel(r, g, b)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid RGB values")


def handle_servo(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected angle 0-180")
        return
    try:
        angle = int(params[0])
        if not 0 <= angle <= 180:
            send_err(protocol.ERR_PARAM, "Angle must be 0-180")
            return
        peripherals.set_servo_angle(angle)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid angle")


def _ensure_pixels():
    """Ensure NeoPixel strip and effect engine are initialized."""
    global effect_engine
    if peripherals.get_pixels() is None:
        peripherals.init_neopixels()
    if effect_engine is None:
        effect_engine = EffectEngine(peripherals.get_pixels())


def handle_rgb(params):
    if not require_power():
        return
    if len(params) < 3:
        send_err(protocol.ERR_PARAM, "Expected r:g:b[:brightness]")
        return
    try:
        r, g, b = int(params[0]), int(params[1]), int(params[2])
        _ensure_pixels()
        if effect_engine:
            effect_engine.stop()
        if len(params) >= 4:
            bright = max(0, min(100, int(params[3])))
            peripherals.set_brightness(bright / 100.0)
        peripherals.set_all_rgb(r, g, b)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid RGB values")


def handle_rgbn(params):
    if not require_power():
        return
    if len(params) < 4:
        send_err(protocol.ERR_PARAM, "Expected index:r:g:b")
        return
    try:
        idx = int(params[0])
        r, g, b = int(params[1]), int(params[2]), int(params[3])
        _ensure_pixels()
        peripherals.set_pixel(idx, r, g, b)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid values")


def handle_fill(params):
    if not require_power():
        return
    if len(params) < 3:
        send_err(protocol.ERR_PARAM, "Expected r:g:b")
        return
    try:
        r, g, b = int(params[0]), int(params[1]), int(params[2])
        _ensure_pixels()
        if effect_engine:
            effect_engine.stop()
        peripherals.set_all_rgb(r, g, b)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid RGB values")


def handle_bright(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected brightness 0-100")
        return
    try:
        bright = max(0, min(100, int(params[0])))
        peripherals.set_brightness(bright / 100.0)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid brightness")


def handle_npoff(params):
    if not require_power():
        return
    _ensure_pixels()
    if effect_engine:
        effect_engine.stop()
    peripherals.clear_pixels()
    send_ok()


def handle_ncount(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected pixel count")
        return
    try:
        global effect_engine
        count = int(params[0])
        if count < 1 or count > 1000:
            send_err(protocol.ERR_PARAM, "Count must be 1-1000")
            return
        if effect_engine:
            effect_engine.stop()
            effect_engine = None
        peripherals.init_neopixels(count)
        effect_engine = EffectEngine(peripherals.get_pixels())
        send_ok(f"{count} pixels")
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid count")


def handle_effect(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected effect name")
        return
    _ensure_pixels()
    name = params[0]
    speed = 50
    if len(params) >= 2:
        try:
            speed = int(params[1])
        except ValueError:
            pass
    if not effect_engine.set_effect(name, speed):
        send_err(protocol.ERR_PARAM, f"Unknown effect: {name}")
        return
    send_ok(name)


def handle_estop(params):
    if effect_engine:
        effect_engine.stop()
    send_ok()


def handle_play(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected filename")
        return
    filename = params[0]
    try:
        audio.play_wav(filename)
        send_ok(filename)
    except OSError:
        send_err(protocol.ERR_NOFILE, filename)
    except Exception as e:
        send_err(protocol.ERR_PARAM, str(e))


def handle_tone(params):
    if not require_power():
        return
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected frequency[:duration_ms]")
        return
    try:
        freq = float(params[0])
        if not 20 <= freq <= 20000:
            send_err(protocol.ERR_PARAM, "Frequency must be 20-20000")
            return
        duration = 0
        if len(params) >= 2:
            duration = int(params[1])
        audio.play_tone(freq, duration)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid frequency/duration")


def handle_stop(params):
    audio.stop()
    send_ok()


def handle_vol(params):
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected volume 0-100")
        return
    try:
        level = max(0, min(100, int(params[0])))
        audio.set_volume(level)
        send_ok()
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid volume")


def handle_accelcfg(params):
    global accel_rate_ms
    if len(params) < 1:
        send_err(protocol.ERR_PARAM, "Expected rate_ms (0=off, min 50)")
        return
    try:
        rate = int(params[0])
        if rate != 0 and rate < 50:
            rate = 50
        accel_rate_ms = rate
        send_ok(f"{rate}ms")
    except ValueError:
        send_err(protocol.ERR_PARAM, "Invalid rate")


def handle_status(params):
    pwr = 1 if peripherals.power_enabled else 0
    fx = effect_engine.active if effect_engine else "none"
    if fx is None:
        fx = "none"
    playing = "playing" if audio.is_wav_playing() else "idle"
    send(
        protocol.RSP_STATUS,
        f"pwr={pwr}",
        f"servo={peripherals.servo_angle}",
        f"vol={audio.volume}",
        f"fx={fx}",
        f"audio={playing}",
    )


def handle_reset(params):
    global effect_engine, accel_rate_ms
    audio.stop()
    if effect_engine:
        effect_engine.stop()
        effect_engine = None
    peripherals.set_external_power(False)
    peripherals.set_led(False)
    peripherals.set_onboard_pixel(0, 0, 0)
    accel_rate_ms = 200
    send_ok("Reset complete")


# --- Dispatch Table ---

HANDLERS = {
    protocol.CMD_PING: handle_ping,
    protocol.CMD_POWER: handle_power,
    protocol.CMD_LED: handle_led,
    protocol.CMD_PIXEL: handle_pixel,
    protocol.CMD_SERVO: handle_servo,
    protocol.CMD_RGB: handle_rgb,
    protocol.CMD_RGBN: handle_rgbn,
    protocol.CMD_FILL: handle_fill,
    protocol.CMD_BRIGHT: handle_bright,
    protocol.CMD_NPOFF: handle_npoff,
    protocol.CMD_NCOUNT: handle_ncount,
    protocol.CMD_EFFECT: handle_effect,
    protocol.CMD_ESTOP: handle_estop,
    protocol.CMD_PLAY: handle_play,
    protocol.CMD_TONE: handle_tone,
    protocol.CMD_STOP: handle_stop,
    protocol.CMD_VOL: handle_vol,
    protocol.CMD_ACCELCFG: handle_accelcfg,
    protocol.CMD_STATUS: handle_status,
    protocol.CMD_RESET: handle_reset,
}


# --- Main Loop Functions ---

def process_uart():
    """Read UART and dispatch any complete commands."""
    if uart.in_waiting:
        data = uart.read(uart.in_waiting)
        if data:
            msg_buf.feed(data)
    for line in msg_buf.get_lines():
        cmd, params = protocol.parse_message(line)
        if cmd is None:
            continue
        handler = HANDLERS.get(cmd)
        if handler:
            try:
                handler(params)
            except Exception as e:
                send_err(protocol.ERR_PARSE, str(e))
        else:
            send_err(protocol.ERR_UNKNOWN, cmd)


def poll_accelerometer(now):
    """Send accelerometer data at the configured rate."""
    global last_accel_time
    if accel_rate_ms == 0:
        return
    interval = accel_rate_ms / 1000.0
    if (now - last_accel_time) < interval:
        return
    last_accel_time = now
    try:
        x, y, z = peripherals.read_accel()
        # Convert m/s^2 to g
        send(protocol.RSP_ACCEL, f"{x / 9.806:.2f}", f"{y / 9.806:.2f}", f"{z / 9.806:.2f}")
    except Exception:
        pass  # Don't flood UART with accel errors


def poll_button(now):
    """Check button and send events on state change."""
    global last_btn_poll
    if (now - last_btn_poll) < 0.01:  # 10ms poll interval
        return
    last_btn_poll = now
    changed, pressed = peripherals.poll_button(now)
    if changed:
        send(protocol.RSP_BTN, 1 if pressed else 0)


def advance_effect(now):
    """Advance NeoPixel effect animation if active."""
    if effect_engine:
        effect_engine.animate(now)


def check_audio(now):
    """Check for audio completion events."""
    if audio.check_wav_completion():
        send(protocol.RSP_AUDIO, "done")
    if audio.check_tone_timeout(now):
        send(protocol.RSP_AUDIO, "tone_done")


# --- Boot ---

# Brief onboard pixel flash to indicate boot
peripherals.set_onboard_pixel(0, 32, 0)

# Send READY
send(protocol.RSP_READY, protocol.FIRMWARE_VERSION)

gc.collect()

# --- Main Loop ---

while True:
    now = time.monotonic()
    process_uart()
    poll_accelerometer(now)
    poll_button(now)
    advance_effect(now)
    check_audio(now)
