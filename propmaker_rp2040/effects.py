"""
Lightweight non-blocking NeoPixel effect engine.

Each effect is a function that takes (pixels, step, color) and writes
one frame. The EffectEngine manages timing and step advancement so
effects cooperate with the main loop without blocking.
"""

import random


def colorwheel(pos):
    """Map 0-255 to an (R, G, B) tuple cycling through the rainbow."""
    pos = pos % 256
    if pos < 85:
        return (255 - pos * 3, pos * 3, 0)
    elif pos < 170:
        pos -= 85
        return (0, 255 - pos * 3, pos * 3)
    else:
        pos -= 170
        return (pos * 3, 0, 255 - pos * 3)


def _effect_rainbow(pixels, step, color):
    n = len(pixels)
    for i in range(n):
        hue = (step + i * 256 // n) % 256
        pixels[i] = colorwheel(hue)
    pixels.show()


def _effect_chase(pixels, step, color):
    n = len(pixels)
    for i in range(n):
        if (i + step) % 6 < 3:
            pixels[i] = color
        else:
            pixels[i] = (0, 0, 0)
    pixels.show()


def _effect_pulse(pixels, step, color):
    # Simple triangle wave for brightness: ramps 0->1->0 over 100 steps
    phase = step % 100
    if phase < 50:
        factor = phase / 50.0
    else:
        factor = (100 - phase) / 50.0
    r = int(color[0] * factor)
    g = int(color[1] * factor)
    b = int(color[2] * factor)
    pixels.fill((r, g, b))
    pixels.show()


def _effect_sparkle(pixels, step, color):
    n = len(pixels)
    # Dim base
    dr = color[0] // 8
    dg = color[1] // 8
    db = color[2] // 8
    pixels.fill((dr, dg, db))
    # Random bright sparkles
    for _ in range(max(1, n // 10)):
        idx = random.randint(0, n - 1)
        pixels[idx] = (255, 255, 255)
    pixels.show()


def _effect_comet(pixels, step, color):
    n = len(pixels)
    tail_len = min(8, n // 2)
    pixels.fill((0, 0, 0))
    head = step % n
    for t in range(tail_len):
        idx = (head - t) % n
        fade = 1.0 - (t / tail_len)
        fade = fade * fade  # Exponential falloff
        if t == 0:
            pixels[idx] = (255, 255, 255)
        else:
            pixels[idx] = (
                int(color[0] * fade),
                int(color[1] * fade),
                int(color[2] * fade),
            )
    pixels.show()


_CYCLE_COLORS = [
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (255, 255, 0),
    (0, 255, 255),
    (255, 0, 255),
]


def _effect_cycle(pixels, step, color):
    # Change color every 60 steps
    idx = (step // 60) % len(_CYCLE_COLORS)
    pixels.fill(_CYCLE_COLORS[idx])
    pixels.show()


EFFECTS = {
    "rainbow": _effect_rainbow,
    "chase": _effect_chase,
    "pulse": _effect_pulse,
    "sparkle": _effect_sparkle,
    "comet": _effect_comet,
    "cycle": _effect_cycle,
}


class EffectEngine:
    """Non-blocking NeoPixel animation engine.

    Call animate() from the main loop each iteration. It checks timing
    internally and returns immediately if no frame is due.
    """

    def __init__(self, pixels):
        self._pixels = pixels
        self._effect_fn = None
        self._effect_name = None
        self._step = 0
        self._interval = 0.05  # seconds between frames
        self._last_frame = 0.0
        self._color = (255, 255, 255)  # default effect color

    @property
    def active(self):
        return self._effect_name

    def set_color(self, r, g, b):
        """Set the base color used by effects like chase, pulse, comet."""
        self._color = (r, g, b)

    def set_effect(self, name, speed=50):
        """Start an effect by name. Speed 1-100 controls frame rate."""
        if name not in EFFECTS:
            return False
        self._effect_fn = EFFECTS[name]
        self._effect_name = name
        self._step = 0
        # Speed 1 = 500ms interval, speed 100 = 10ms interval
        speed = max(1, min(100, speed))
        self._interval = 0.5 - (speed - 1) * (0.49 / 99)
        self._last_frame = 0.0  # Force immediate first frame
        return True

    def stop(self):
        """Stop the current effect (freeze current pixel state)."""
        self._effect_fn = None
        self._effect_name = None
        self._step = 0

    def animate(self, now):
        """Advance one frame if the interval has elapsed. Call from main loop."""
        if self._effect_fn is None:
            return
        if self._pixels is None:
            return
        if (now - self._last_frame) < self._interval:
            return
        self._last_frame = now
        self._effect_fn(self._pixels, self._step, self._color)
        self._step += 1
