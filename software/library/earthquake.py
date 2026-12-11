"""Earthquake detector: lay the dinosaur on a table and leave it alone. It feels the table shake:
thump the table, stamp on the floor, shut a door. Each tremor shows at the tail and slides towards
the head, like the paper in a real seismograph: green for a tiny tremble, yellow, then red for a big
one. How far away can you tap and still be felt? The eye keeps the colour of the biggest quake;
touch the tail to forget it."""
import math

NAME = "Earthquake detector"
COLOUR = "green"
STEP = 0.2                       # seconds each light stands for
FAINT, HUGE = 0.012, 0.5         # change in g from one moment to the next: below FAINT is the sensor's
                                 # own jitter (measured on a still board), HUGE is full red


def init(dino):
    my = dino.my
    my.last = (dino.accel.x, dino.accel.y, dino.accel.z)
    my.tape = [0.0] * 18         # tremor sizes 0 to 1, oldest first
    my.now = 0.0                 # the biggest in the step going on now
    my.next = dino.time + STEP
    my.biggest = 0.0
    my.settle = 0.5              # seconds to ignore at the start, and after a touch on the tail


def colour(dino, size):
    if size <= 0:
        return "off"
    return dino.hsv(0.33 * (1.0 - size), 1, 0.25 + 0.75 * size)      # green, through yellow, to red


def update(dino):
    my = dino.my
    a = (dino.accel.x, dino.accel.y, dino.accel.z)
    change = math.sqrt(sum((a[i] - my.last[i]) ** 2 for i in range(3)))
    my.last = a
    if dino.tail.touched:
        my.biggest, my.settle = 0.0, 0.5             # the finger itself shakes it
    if my.settle > 0:
        my.settle -= dino.dt
        change = 0.0
    size = 0.0
    if change > FAINT:
        size = min(math.log(change / FAINT) / math.log(HUGE / FAINT), 1.0)
    my.now = max(my.now, size)
    my.biggest = max(my.biggest, size)
    if dino.time >= my.next:
        my.next += STEP
        my.tape = my.tape[1:] + [my.now]
        my.now = 0.0
    for i in range(17):
        dino.leds[i] = colour(dino, my.tape[i + 1])
    dino.leds[17] = colour(dino, my.now)             # this moment, at the tail
    dino.eye = colour(dino, my.biggest)
