"""
UART protocol for Prop-Maker Wing-Over-UART communication.

Text-based, newline-terminated messages at 115200 baud.
Format: COMMAND:PARAM1:PARAM2:...\n
"""

# --- S3 -> RP2040 Commands ---
CMD_SERVO = "SERVO"
CMD_RGB = "RGB"
CMD_RGBN = "RGBN"
CMD_FILL = "FILL"
CMD_BRIGHT = "BRIGHT"
CMD_NPOFF = "NPOFF"
CMD_NCOUNT = "NCOUNT"
CMD_EFFECT = "EFFECT"
CMD_ESTOP = "ESTOP"
CMD_PLAY = "PLAY"
CMD_TONE = "TONE"
CMD_STOP = "STOP"
CMD_VOL = "VOL"
CMD_POWER = "POWER"
CMD_LED = "LED"
CMD_PIXEL = "PIXEL"
CMD_ACCELCFG = "ACCELCFG"
CMD_PING = "PING"
CMD_STATUS = "STATUS"
CMD_RESET = "RESET"

# --- RP2040 -> S3 Responses/Data ---
RSP_OK = "OK"
RSP_ERR = "ERR"
RSP_ACCEL = "ACCEL"
RSP_BTN = "BTN"
RSP_PONG = "PONG"
RSP_STATUS = "STATUS"
RSP_AUDIO = "AUDIO"
RSP_READY = "READY"

# --- Error Codes ---
ERR_PARSE = "PARSE"
ERR_PARAM = "PARAM"
ERR_NOFILE = "NOFILE"
ERR_BUSY = "BUSY"
ERR_NOPOW = "NOPOW"
ERR_UNKNOWN = "UNKNOWN"

# --- Constants ---
MAX_MSG_LEN = 128
BAUD_RATE = 115200
FIRMWARE_VERSION = "1.0"


def parse_message(line):
    """Parse a protocol message into (command, [params]).

    Returns (command_string, [param_strings]) or (None, []) on failure.
    """
    line = line.strip()
    if not line:
        return None, []
    parts = line.split(":")
    return parts[0], parts[1:]


def format_message(command, *params):
    """Format a protocol message as bytes ready for UART write.

    Returns bytes with newline terminator.
    """
    if params:
        msg = command + ":" + ":".join(str(p) for p in params)
    else:
        msg = command
    return (msg + "\n").encode("utf-8")


class MessageBuffer:
    """Accumulates UART bytes and yields complete newline-terminated lines.

    Handles partial reads across loop iterations. Discards lines exceeding
    MAX_MSG_LEN to prevent memory issues from corrupted data.
    """

    def __init__(self):
        self._buf = ""

    def feed(self, data):
        """Feed raw bytes or string into the buffer."""
        if isinstance(data, (bytes, bytearray)):
            try:
                data = data.decode("utf-8")
            except UnicodeError:
                # Discard garbled data
                return
        self._buf += data
        # Safety: if buffer grows too large without newlines, discard
        if len(self._buf) > MAX_MSG_LEN * 2:
            # Try to keep everything after the last newline
            idx = self._buf.rfind("\n")
            if idx >= 0:
                self._buf = self._buf[idx + 1:]
            else:
                self._buf = ""

    def get_lines(self):
        """Yield all complete lines from the buffer."""
        while "\n" in self._buf:
            idx = self._buf.index("\n")
            line = self._buf[:idx]
            self._buf = self._buf[idx + 1:]
            if len(line) <= MAX_MSG_LEN:
                yield line
            # Lines exceeding MAX_MSG_LEN are silently discarded
