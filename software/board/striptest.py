"""A timed capture of the eight touch electrodes along the back, ten lines a second, then it stops.

To keep the output, start the console with logging from the project folder:
    screen -L /dev/cu.usbmodemXXXX 115200          (writes screenlog.0 in the folder you ran it from)
then Ctrl-C, a key for the >>> prompt, and
    import striptest

The eye says what to do:
  red    5 s   do not touch
  green  5 s   one fingertip flat on the middle of the back, and hold
  blue  12 s   slide slowly from the head to the tail
  off          finished

Each line, electrodes head first: phase letter, time, then
  delta     baseline minus reading: how hard the chip thinks each one is touched (it calls 12 a touch).
            Untouched it sits at -3 to 0, because the chip only gives the baseline to the nearest 4.
  reading   the filtered reading itself (0 to 1023; a finger makes it go down)
  base      the chip's slowly-moving idea of "not touched"
  T         the electrodes the chip itself reports as touched, head first

Written 2026-12-08."""
import time

from dino.hw_board import Board

PHASES = (("R", (40, 0, 0), 5.0), ("G", (0, 40, 0), 5.0), ("B", (0, 0, 40), 12.0))
DARK = [(0, 0, 0)] * 18

board = Board()
raw = board.touch_raw
filtered, baseline, one = bytearray(16), bytearray(8), bytearray(1)


def reg(addr):
    with raw as dev:
        dev.write_then_readinto(bytes([addr]), one)
    return one[0]


print()
print("STRIPTEST START")
print("settings: touch threshold %d, release %d, charge current %d uA, config2 0x%02X, ECR 0x%02X"
      % (reg(0x41), reg(0x42), reg(0x5C) & 0x3F, reg(0x5D), reg(0x5E)))
print("battery %.2f V, USB %s" % (board.battery_volts(), "in" if board.vbus.value else "out"))
print("ph    t | delta (8)                       | reading (8)                             | base (8)                                | T")

start = time.monotonic()
try:
    for letter, colour, seconds in PHASES:
        board.show(DARK, colour)
        peak = [-99] * 8
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            with raw as dev:
                dev.write_then_readinto(b"\x04", filtered)
                dev.write_then_readinto(b"\x1e", baseline)
            mask = board.touch.touched()
            f = [filtered[2 * i] | (filtered[2 * i + 1] << 8) for i in range(8)]
            b = [baseline[i] << 2 for i in range(8)]
            d = [b[i] - f[i] for i in range(8)]
            for i in range(8):
                peak[i] = max(peak[i], d[i])
            print("%s %5.1f | %s | %s | %s | %s"
                  % (letter, time.monotonic() - start, " ".join("%3d" % v for v in d),
                     " ".join("%4d" % v for v in f), " ".join("%4d" % v for v in b),
                     "".join("#" if mask & (1 << i) else "." for i in range(8))))
            time.sleep(0.1)
        print("%s biggest delta, head first: %s" % (letter, " ".join("%3d" % v for v in peak)))
finally:
    board.show(DARK, (0, 0, 0))
print("STRIPTEST END")
