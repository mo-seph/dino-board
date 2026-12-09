"""Bench test for a new board. Shows every sensor on the serial console and the touch on the LEDs.

To run: open the serial console, press Ctrl-C, press a key to get the >>> prompt, then type
    import selftest
Ctrl-C stops it; Ctrl-D goes back to the normal program.

What to look for:
  - at the start, the six I2C addresses, and no "no ... sensor" lines
  - slide a finger along the back: one white light follows it, head to tail, with no jumps; the
    eight numbers under "back" are how hard each of the eight electrodes is touched, head first
  - snout, tail and the two flippers: each lights the eye its own colour and beeps once
  - the rest of the line: tilt, spin, compass, temperature, humidity, pressure, light, battery

Written 2026-12-08, first run by the owner."""
import time

from dino.core import Reading
from dino.hw_board import Board, ELECTRODE

EXPECTED = {0x29: "light", 0x2C: "compass", 0x44: "temperature", 0x46: "pressure", 0x5C: "touch", 0x6A: "motion"}
PAD_COLOUR = {"snout": (40, 0, 0), "tail": (0, 40, 0), "front_flipper": (0, 0, 40), "rear_flipper": (40, 30, 0)}
PAD_TONE = {"snout": 2000, "tail": 2500, "front_flipper": 3000, "rear_flipper": 4000}

board = Board()

while not board.i2c.try_lock():
    pass
found = board.i2c.scan()
board.i2c.unlock()
print()
print("I2C:", " ".join("0x%02X" % a for a in found))
for addr, name in sorted(EXPECTED.items()):
    print("  0x%02X %-12s %s" % (addr, name, "found" if addr in found else "MISSING"))
for addr in found:
    if addr not in EXPECTED:
        print("  0x%02X not expected" % addr)
print("battery %.2f V, USB %s" % (board.battery_volts(), "in" if board.vbus.value else "out"))
print()

filtered, baseline = bytearray(24), bytearray(12)


def deltas():
    """How far each of the 12 electrodes is below its baseline: bigger = touched harder."""
    with board.touch_raw as dev:
        dev.write_then_readinto(b"\x04", filtered)
        dev.write_then_readinto(b"\x1e", baseline)
    return [(baseline[i] << 2) - (filtered[2 * i] | (filtered[2 * i + 1] << 8)) for i in range(12)]


r = Reading()
was = {name: False for name in PAD_COLOUR}
beep_until = 0.0
frame = 0
while True:
    board.read(r)
    now = time.monotonic()

    pixels = [(0, 0, 0)] * 18
    if r.slider_touched:
        pixels[min(17, max(0, int(r.slider_pos * 17 + 0.5)))] = (30, 30, 30)
    eye = (0, 0, 0)
    for name, colour in PAD_COLOUR.items():
        if r.pads[name]:
            eye = colour
            if not was[name]:
                board.tone(PAD_TONE[name])
                beep_until = now + 0.08
        was[name] = r.pads[name]
    if beep_until and now > beep_until:
        board.quiet()
        beep_until = 0.0
    if not any(eye) and not r.slider_touched:
        pixels[0] = (1, 0, 0)                     # one dim light, so the LED rail stays up and the test is seen to run
    board.show(pixels, eye)

    frame += 1
    if frame % 10 == 0:
        try:
            d = deltas() if board.touch_raw is not None else [0] * 12
        except OSError:
            d = [0] * 12
        pads = " ".join(name for name in PAD_COLOUR if r.pads[name]) or "-"
        print("back %s  pos %s | snout %3d tail %3d rear %3d front %3d  %s"
              % (" ".join("%3d" % v for v in d[:8]), "%.2f" % r.slider_pos if r.slider_touched else " -- ",
                 d[ELECTRODE["snout"]], d[ELECTRODE["tail"]], d[ELECTRODE["rear_flipper"]],
                 d[ELECTRODE["front_flipper"]], pads))
    if frame % 30 == 0:
        print("   tilt %+.2f %+.2f %+.2f g | spin %+4.0f %+4.0f %+4.0f | compass %+4.0f %+4.0f %+4.0f uT | "
              "%.1f C %.0f %% | %.1f hPa | %.0f lux | battery %.2f V"
              % (r.accel + r.spin + r.mag + (r.temperature, r.humidity, r.pressure, r.lux, board.battery_volts())))
    time.sleep(0.03)
