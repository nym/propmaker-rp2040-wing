"""
USB serial console interface for the Feather S3 controller.

Reads human-friendly commands from the USB serial console and
translates them to UART protocol messages for the RP2040 Prop-Maker.
"""

import supervisor
import protocol


HELP_TEXT = """
=== Prop-Maker Wing-Over-UART Console ===

Power & System:
  power on|off       Enable/disable external peripherals
  ping               Check connection (expect PONG)
  status             Request peripheral status
  reset              Reset all peripherals to defaults
  led on|off         Onboard red LED
  onboard R G B      Onboard NeoPixel color

Servo:
  servo ANGLE        Set servo angle (0-180)

NeoPixels:
  color R G B [BRT]  Set all pixels (brightness 0-100, optional)
  pixel N R G B      Set single pixel by index
  fill R G B         Fill all pixels with color
  bright 0-100       Set brightness
  off                Turn off all pixels
  npcount NUM        Set pixel strip length

Effects:
  effect NAME [SPD]  Start effect (speed 1-100, default 50)
                     Effects: rainbow, chase, pulse, sparkle, comet, cycle
  estop              Stop current effect

Audio:
  play FILENAME      Play WAV file from /sounds/
  tone FREQ [MS]     Play tone (Hz, optional duration in ms)
  stop               Stop audio playback
  vol 0-100          Set volume

Sensors:
  accel RATE_MS      Set accelerometer report rate (0=off, min 50)
  verbose on|off     Toggle accelerometer data display

Debug:
  raw MESSAGE        Send raw protocol message
  help               Show this help text
"""


class ConsoleHandler:
    """Non-blocking USB serial console that translates user commands to protocol messages."""

    def __init__(self):
        self._prompt_shown = False
        self.verbose = False  # Show accelerometer data

    def show_prompt(self):
        if not self._prompt_shown:
            print("> ", end="")
            self._prompt_shown = True

    def poll(self):
        """Check for console input. Returns protocol message bytes to send, or None."""
        self.show_prompt()

        if not supervisor.runtime.serial_bytes_available:
            return None

        try:
            line = input()
        except EOFError:
            return None

        self._prompt_shown = False
        return self._parse_command(line.strip())

    def _parse_command(self, line):
        """Parse a console command and return protocol message bytes, or None."""
        if not line:
            return None

        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd == "help":
            print(HELP_TEXT)
            return None

        if cmd == "verbose":
            if args and args[0].lower() in ("on", "1", "true"):
                self.verbose = True
                print("Accelerometer display: ON")
            else:
                self.verbose = False
                print("Accelerometer display: OFF")
            return None

        if cmd == "raw":
            # Send raw protocol message
            raw = line[4:].strip()
            if raw:
                return (raw + "\n").encode("utf-8")
            return None

        # Map console commands to protocol messages
        if cmd == "power":
            val = "1" if args and args[0].lower() in ("on", "1") else "0"
            return protocol.format_message(protocol.CMD_POWER, val)

        if cmd == "ping":
            return protocol.format_message(protocol.CMD_PING)

        if cmd == "status":
            return protocol.format_message(protocol.CMD_STATUS)

        if cmd == "reset":
            return protocol.format_message(protocol.CMD_RESET)

        if cmd == "led":
            val = "1" if args and args[0].lower() in ("on", "1") else "0"
            return protocol.format_message(protocol.CMD_LED, val)

        if cmd == "onboard":
            if len(args) < 3:
                print("Usage: onboard R G B")
                return None
            return protocol.format_message(protocol.CMD_PIXEL, args[0], args[1], args[2])

        if cmd == "servo":
            if len(args) < 1:
                print("Usage: servo ANGLE (0-180)")
                return None
            return protocol.format_message(protocol.CMD_SERVO, args[0])

        if cmd == "color":
            if len(args) < 3:
                print("Usage: color R G B [BRIGHTNESS]")
                return None
            if len(args) >= 4:
                return protocol.format_message(protocol.CMD_RGB, args[0], args[1], args[2], args[3])
            return protocol.format_message(protocol.CMD_RGB, args[0], args[1], args[2])

        if cmd == "pixel":
            if len(args) < 4:
                print("Usage: pixel INDEX R G B")
                return None
            return protocol.format_message(protocol.CMD_RGBN, args[0], args[1], args[2], args[3])

        if cmd == "fill":
            if len(args) < 3:
                print("Usage: fill R G B")
                return None
            return protocol.format_message(protocol.CMD_FILL, args[0], args[1], args[2])

        if cmd == "bright":
            if len(args) < 1:
                print("Usage: bright 0-100")
                return None
            return protocol.format_message(protocol.CMD_BRIGHT, args[0])

        if cmd == "off":
            return protocol.format_message(protocol.CMD_NPOFF)

        if cmd == "npcount":
            if len(args) < 1:
                print("Usage: npcount NUM")
                return None
            return protocol.format_message(protocol.CMD_NCOUNT, args[0])

        if cmd == "effect":
            if len(args) < 1:
                print("Usage: effect NAME [SPEED]")
                print("Effects: rainbow, chase, pulse, sparkle, comet, cycle")
                return None
            speed = args[1] if len(args) >= 2 else "50"
            return protocol.format_message(protocol.CMD_EFFECT, args[0], speed)

        if cmd == "estop":
            return protocol.format_message(protocol.CMD_ESTOP)

        if cmd == "play":
            if len(args) < 1:
                print("Usage: play FILENAME")
                return None
            return protocol.format_message(protocol.CMD_PLAY, args[0])

        if cmd == "tone":
            if len(args) < 1:
                print("Usage: tone FREQ [DURATION_MS]")
                return None
            duration = args[1] if len(args) >= 2 else "0"
            return protocol.format_message(protocol.CMD_TONE, args[0], duration)

        if cmd == "stop":
            return protocol.format_message(protocol.CMD_STOP)

        if cmd == "vol":
            if len(args) < 1:
                print("Usage: vol 0-100")
                return None
            return protocol.format_message(protocol.CMD_VOL, args[0])

        if cmd == "accel":
            if not args:
                print("Usage: accel RATE_MS (0=off)")
                return None
            val = "0" if args[0].lower() == "off" else args[0]
            return protocol.format_message(protocol.CMD_ACCELCFG, val)

        print(f"Unknown command: {cmd} (type 'help' for commands)")
        return None
