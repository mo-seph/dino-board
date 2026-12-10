"""Compass: lay it flat, picture side up, and turn it slowly round. The red light is north: it sits in
the middle of the back when the nose points north, and the eye turns green. If the red light is towards
the head, turn left; towards the tail, turn right. Yellow is east, blue is south, purple is west."""
import math

NAME = "Compass"
COLOUR = "green"
SPOTS = ((0, (120, 0, 0)), (90, (40, 30, 0)), (180, (0, 0, 45)), (270, (25, 0, 40)))   # dim: LEDs upset the compass
ON_NORTH = 8                     # degrees either side of north that count as "pointing north"


def init(dino):
    my = dino.my
    my.s = math.sin(math.radians(dino.heading))       # the heading, smoothed as a point on a circle
    my.c = math.cos(math.radians(dino.heading))       # so 359 and 1 average to 0, not 180
    my.north = False
    dino.brightness = 0.3


def update(dino):
    my = dino.my
    k = min(dino.dt / 0.3, 1)
    a = math.radians(dino.heading)
    my.s += (math.sin(a) - my.s) * k
    my.c += (math.cos(a) - my.c) * k
    heading = math.degrees(math.atan2(my.s, my.c)) % 360

    flat = dino.accel.z > 0.85 and dino.shake < 0.3
    dino.leds.clear()
    if not flat:                                      # tipped up: the reading means nothing
        dino.eye = dino.mix("off", "orange", 0.3 * dino.wave(1.5))
        my.north = False
        return
    for direction, c in SPOTS:
        off = (direction - heading + 180) % 360 - 180     # -180 to 180: negative is to the left
        pos = 0.5 + off / 360.0                           # the whole row is one turn round
        if 0 <= pos <= 1:
            dino.leds.dot(pos, c, 1.5 if direction == 0 else 1)
    near = abs((heading + 180) % 360 - 180) < ON_NORTH
    dino.eye = (0, 60, 0) if near else "off"
    if near and not my.north:
        dino.tone(3000, 0.03)
    my.north = near
