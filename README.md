# propmaker-rp2040-wing

Small project to allow a Feather S3 (or other Feathers) to treat the Prop-Maker RP2040 as a wing-over-UART since you're not supposed to stack them.

The RP2040 Prop-Maker runs as a command-driven peripheral — the S3 sends text commands over UART to control servo, NeoPixels, and audio, while the RP2040 streams back accelerometer data and button events.

## Features

- **Servo control** — set angle 0-180 degrees
- **NeoPixel strip** — solid colors, per-pixel control, brightness, configurable strip length
- **6 NeoPixel effects** — rainbow, chase, pulse, sparkle, comet, color cycle (non-blocking, adjustable speed)
- **WAV audio playback** — play sound files from the RP2040 filesystem through the MAX98357 I2S amp
- **Tone generation** — synthesized tones 20-20000 Hz with optional duration, can play simultaneously with WAV
- **Volume control** — 0-100% for both WAV and tone output
- **LIS3DH accelerometer** — streams x/y/z readings in g at configurable rate (default 5 Hz)
- **External button** — debounced press/release events sent automatically
- **Power gate management** — explicit enable/disable of external peripherals to save battery
- **Onboard indicators** — control the red LED and onboard NeoPixel independently
- **Human-readable protocol** — text-based `COMMAND:PARAM\n` format at 115200 baud for easy debugging
- **Interactive console** — type commands on the S3's USB serial port with tab-friendly syntax

## Hardware

| Board | Role |
|---|---|
| [Adafruit Feather ESP32-S3](https://www.adafruit.com/product/5477) | Controller — sends commands, receives sensor data, provides USB console |
| [Adafruit Feather RP2040 Prop-Maker](https://www.adafruit.com/product/5768) | Peripheral — drives servo, NeoPixels, audio, reads sensors |

## Wiring

| RP2040 Prop-Maker | Wire | Feather S3 |
|---|---|---|
| TX (GPIO0) | yellow | RX (GPIO38) |
| RX (GPIO1) | green | TX (GPIO39) |
| GND | black | GND |

Both boards are 3.3 V logic — no level shifting needed.

## Setup

### 1. Flash CircuitPython

Install CircuitPython on both boards from [circuitpython.org](https://circuitpython.org/downloads).

### 2. Install libraries on the RP2040

Download the [Adafruit CircuitPython Bundle](https://circuitpython.org/libraries) matching your CircuitPython version. Copy these into the RP2040's `CIRCUITPY/lib/` folder:

- `adafruit_lis3dh.mpy`
- `adafruit_bus_device/` (entire folder)
- `adafruit_motor/` (entire folder)

The Feather S3 needs no additional libraries.

### 3. Deploy firmware

Copy the contents of each directory to the corresponding board's `CIRCUITPY` drive:

```
propmaker_rp2040/*  -->  RP2040 CIRCUITPY/
feather_s3/*        -->  S3 CIRCUITPY/
```

### 4. Add sound files (optional)

Place WAV files in the RP2040's `CIRCUITPY/sounds/` directory. Files must be:

- **22050 Hz, 16-bit, mono, signed PCM**

Convert with ffmpeg:
```
ffmpeg -i input.wav -ar 22050 -ac 1 -sample_fmt s16 sounds/output.wav
```

Or sox:
```
sox input.wav -r 22050 -b 16 -c 1 -e signed-integer sounds/output.wav
```

### 5. Connect and go

Wire the three UART lines between the boards, then open the S3's USB serial console (115200 baud). You should see:

```
============================================
 Prop-Maker Wing-Over-UART Controller
============================================
Waiting for RP2040 connection...
Type 'help' for commands.

[RP2040] Connected - firmware v1.0
>
```

## Console Commands

### Power & System

| Command | Description |
|---|---|
| `power on\|off` | Enable/disable external peripherals (servo, NeoPixels, amp) |
| `ping` | Check connection (responds with RP2040 uptime) |
| `status` | Request full peripheral status report |
| `reset` | Reset all peripherals to defaults and power off |
| `led on\|off` | Toggle the onboard red LED |
| `onboard R G B` | Set onboard NeoPixel color (0-255 each) |

### Servo

| Command | Description |
|---|---|
| `servo ANGLE` | Set servo angle (0-180) |

### NeoPixels

| Command | Description |
|---|---|
| `color R G B [BRIGHT]` | Set all pixels to color, optional brightness 0-100 |
| `pixel N R G B` | Set a single pixel by index |
| `fill R G B` | Fill all pixels with color |
| `bright 0-100` | Set brightness without changing color |
| `off` | Turn off all pixels |
| `npcount NUM` | Set pixel strip length (re-initializes strip) |

### Effects

| Command | Description |
|---|---|
| `effect NAME [SPEED]` | Start a NeoPixel effect (speed 1-100, default 50) |
| `estop` | Stop current effect, freeze pixels |

Available effects: `rainbow`, `chase`, `pulse`, `sparkle`, `comet`, `cycle`

### Audio

| Command | Description |
|---|---|
| `play FILENAME` | Play a WAV file from `/sounds/` |
| `tone FREQ [MS]` | Play a tone in Hz, optional duration in ms (0 = continuous) |
| `stop` | Stop all audio playback |
| `vol 0-100` | Set volume |

WAV and tone can play simultaneously through the mixer.

### Sensors

| Command | Description |
|---|---|
| `accel RATE_MS` | Set accelerometer report rate in ms (0 or `off` to disable, min 50) |
| `verbose on\|off` | Toggle display of accelerometer readings |

### Debug

| Command | Description |
|---|---|
| `raw MESSAGE` | Send a raw protocol message to the RP2040 |
| `help` | Show command reference |

## UART Protocol

All messages are ASCII text, colon-separated, newline-terminated at 115200 baud 8N1.

### Commands (S3 to RP2040)

```
SERVO:90
RGB:255:0:128:50
RGBN:0:255:0:0
FILL:0:255:0
BRIGHT:80
NPOFF
NCOUNT:60
EFFECT:rainbow:75
ESTOP
PLAY:alert.wav
TONE:440:1000
STOP
VOL:50
POWER:1
LED:1
PIXEL:0:32:0
ACCELCFG:100
PING
STATUS
RESET
```

### Responses (RP2040 to S3)

```
OK
OK:info message
ERR:CODE:description
ACCEL:0.12:-0.98:0.05
BTN:1
PONG:12345
STATUS:pwr=1:servo=90:vol=50:fx=rainbow:audio=idle
AUDIO:done
READY:1.0
```

### Error Codes

| Code | Meaning |
|---|---|
| `PARSE` | Could not parse command |
| `PARAM` | Invalid parameter value or count |
| `NOFILE` | WAV file not found |
| `BUSY` | Resource busy |
| `NOPOW` | External power not enabled |
| `UNKNOWN` | Unknown command |

## Project Structure

```
propmaker_rp2040/
  code.py           Main firmware — cooperative loop, command dispatch
  protocol.py       UART protocol constants, parser, MessageBuffer
  peripherals.py    Hardware abstraction — servo, NeoPixels, accel, button, power gate
  effects.py        Non-blocking NeoPixel effect engine (6 effects)
  audio_manager.py  WAV + tone playback via I2S audiomixer
  sounds/           WAV files (22050 Hz, 16-bit, mono)

feather_s3/
  code.py           Controller firmware — UART bridge + USB console
  protocol.py       Protocol module (identical copy)
  console.py        Console command parser + help text
```

## Notes

- `power on` must be sent before servo, NeoPixel, or audio commands will work. This is intentional to prevent unexpected battery drain.
- The RP2040 sends `READY:1.0` on boot. If the S3 boots after the RP2040, use `ping` to verify the link.
- Accelerometer values are in g (Earth gravity). Default report rate is 200 ms (5 Hz).
- NeoPixel strip defaults to 30 pixels. Change with `npcount`.
- The effect engine is lightweight and custom — no `adafruit_led_animation` dependency needed.
