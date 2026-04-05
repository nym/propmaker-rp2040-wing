"""
Hardware abstraction for all RP2040 Prop-Maker peripherals.

Manages servo, NeoPixels, accelerometer, button, power gate,
onboard LED, and onboard NeoPixel. External peripherals (servo,
NeoPixel strip, audio amp) require EXTERNAL_POWER to be enabled.
"""

import board
import busio
import digitalio
import neopixel
import pwmio
import time

# LIS3DH and servo are external libraries
import adafruit_lis3dh
from adafruit_motor import servo as servo_lib


# --- Power Gate ---

_power_pin = digitalio.DigitalInOut(board.EXTERNAL_POWER)
_power_pin.direction = digitalio.Direction.OUTPUT
_power_pin.value = False
power_enabled = False


def set_external_power(on):
    """Enable or disable the external power gate (GPIO23).

    Controls power to NeoPixel terminal, servo header, and I2S amp.
    When turning off, deinits external peripherals first.
    """
    global power_enabled
    if on and not power_enabled:
        _power_pin.value = True
        power_enabled = True
    elif not on and power_enabled:
        deinit_servo()
        deinit_neopixels()
        _power_pin.value = False
        power_enabled = False


# --- Onboard LED ---

_led = digitalio.DigitalInOut(board.LED)
_led.direction = digitalio.Direction.OUTPUT
_led.value = False


def set_led(on):
    _led.value = on


# --- Onboard NeoPixel ---

_onboard_pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=0.3, auto_write=True)


def set_onboard_pixel(r, g, b):
    _onboard_pixel[0] = (r, g, b)


# --- Accelerometer ---

_i2c = busio.I2C(board.SCL, board.SDA)
_lis3dh = adafruit_lis3dh.LIS3DH_I2C(_i2c, address=0x18)
_lis3dh.range = adafruit_lis3dh.RANGE_2_G


def read_accel():
    """Read accelerometer. Returns (x, y, z) in m/s^2."""
    return _lis3dh.acceleration


# --- External Button ---

_button = digitalio.DigitalInOut(board.EXTERNAL_BUTTON)
_button.direction = digitalio.Direction.INPUT
_button.pull = digitalio.Pull.UP

# Debounce state
_btn_last_stable = False
_btn_last_raw = False
_btn_last_change = 0.0
_BTN_DEBOUNCE_S = 0.05  # 50ms


def poll_button(now):
    """Poll button with debounce. Returns (changed, pressed) tuple.

    changed is True when state transitions. pressed is the new stable state.
    """
    global _btn_last_stable, _btn_last_raw, _btn_last_change

    raw = not _button.value  # Active low with pull-up
    if raw != _btn_last_raw:
        _btn_last_raw = raw
        _btn_last_change = now
        return False, _btn_last_stable

    if raw != _btn_last_stable and (now - _btn_last_change) >= _BTN_DEBOUNCE_S:
        _btn_last_stable = raw
        return True, raw

    return False, _btn_last_stable


# --- Servo ---

_servo_pwm = None
_servo = None
servo_angle = 0


def init_servo():
    """Initialize the servo PWM and driver. Requires EXTERNAL_POWER."""
    global _servo_pwm, _servo
    if _servo is not None:
        return
    _servo_pwm = pwmio.PWMOut(board.EXTERNAL_SERVO, frequency=50)
    _servo = servo_lib.Servo(_servo_pwm, min_pulse=500, max_pulse=2500)


def set_servo_angle(angle):
    """Set servo angle (0-180). Initializes servo on first call."""
    global servo_angle
    if _servo is None:
        init_servo()
    _servo.angle = angle
    servo_angle = angle


def deinit_servo():
    """Release servo PWM resources."""
    global _servo_pwm, _servo, servo_angle
    if _servo is not None:
        try:
            _servo_pwm.deinit()
        except Exception:
            pass
        _servo = None
        _servo_pwm = None
        servo_angle = 0


# --- External NeoPixels ---

_pixels = None
pixel_count = 0
pixel_brightness = 0.3


def init_neopixels(count=30):
    """Initialize external NeoPixel strip. Requires EXTERNAL_POWER."""
    global _pixels, pixel_count
    deinit_neopixels()
    _pixels = neopixel.NeoPixel(
        board.EXTERNAL_NEOPIXELS, count,
        brightness=pixel_brightness, auto_write=False
    )
    pixel_count = count


def get_pixels():
    """Return the NeoPixel object, or None if not initialized."""
    return _pixels


def set_all_rgb(r, g, b):
    """Set all external NeoPixels to a color."""
    if _pixels is None:
        init_neopixels()
    _pixels.fill((r, g, b))
    _pixels.show()


def set_pixel(index, r, g, b):
    """Set a single NeoPixel by index."""
    if _pixels is None:
        init_neopixels()
    if 0 <= index < pixel_count:
        _pixels[index] = (r, g, b)
        _pixels.show()


def set_brightness(value):
    """Set NeoPixel brightness (0.0 to 1.0)."""
    global pixel_brightness
    pixel_brightness = value
    if _pixels is not None:
        _pixels.brightness = value
        _pixels.show()


def clear_pixels():
    """Turn off all external NeoPixels."""
    if _pixels is not None:
        _pixels.fill((0, 0, 0))
        _pixels.show()


def deinit_neopixels():
    """Release NeoPixel resources."""
    global _pixels, pixel_count
    if _pixels is not None:
        try:
            _pixels.fill((0, 0, 0))
            _pixels.show()
            _pixels.deinit()
        except Exception:
            pass
        _pixels = None
        pixel_count = 0
