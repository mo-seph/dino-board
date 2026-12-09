"""Light the eye as early as possible, so switching on shows something at once. Used at the top of
boot.py and code.py, before the slow imports. Deliberately tiny: it must load fast."""
import time
import digitalio
import microcontroller
import neopixel_write

_held = []


def on(level=1.0, red=6, green=14, blue=10):
    """Light the eye; level 0 to 1. Called with rising levels as start-up goes on, so the eye fades up."""
    try:
        if not _held:
            rail = digitalio.DigitalInOut(microcontroller.pin.GPIO21)       # LED power
            rail.switch_to_output(value=True)
            eye = digitalio.DigitalInOut(microcontroller.pin.GPIO48)
            eye.switch_to_output(value=False)
            _held.extend((rail, eye))
            time.sleep(0.005)                                               # the rail takes about 2 ms to rise
        g, r, b = (max(1, int(v * level)) for v in (green, red, blue))      # this LED takes green first
        neopixel_write.neopixel_write(_held[1], bytes((g, r, b)))
    except Exception as e:                                                  # never stop the board starting
        print("glow:", e)


def fade(start, end, seconds=0.15, steps=8):
    for i in range(steps + 1):
        on(start + (end - start) * i / steps)
        time.sleep(seconds / steps)


def release():
    """Give the pins back (the main program is about to claim them). The eye goes out for a moment."""
    while _held:
        _held.pop().deinit()
