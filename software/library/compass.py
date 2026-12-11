"""Compass: lay it flat, picture side up, and turn it slowly round. Every direction has a colour: red
is north, yellow east, blue south, purple west. The back is a small window on them. Point the nose
north and the back glows red, brightest in the middle, and the eye turns green. Turn on and the red
slides off one end; then the next colour slides in at the other. Halfway you see the edges of two.
If it seems wrong, pick it up and roll it slowly round every way for ten seconds: that teaches it."""
import math

NAME = "Compass"
COLOUR = "green"
WINDOW = 40.0                    # degrees of the compass the back shows, from one end to the other
GLOW = 55.0                      # degrees from a direction at which its glow has faded away
POINTS = ((0, (255, 0, 0)), (90, (255, 170, 0)), (180, (0, 40, 255)), (270, (150, 0, 255)))
ON_NORTH = 6                     # degrees either side of north that count as "pointing north"


def init(dino):
    my = dino.my
    my.s = math.sin(math.radians(dino.heading))       # the heading, smoothed as a point on a circle
    my.c = math.cos(math.radians(dino.heading))       # so 359 and 1 average to 0, not 180
    my.north = False


def update(dino):
    my = dino.my
    k = min(dino.dt / 0.25, 1)
    a = math.radians(dino.heading)
    my.s += (math.sin(a) - my.s) * k
    my.c += (math.cos(a) - my.c) * k
    heading = math.degrees(math.atan2(my.s, my.c)) % 360

    if abs(dino.accel.x) > 0.8:                       # nose straight up or down: it points nowhere
        dino.leds.fade(0.8)
        dino.eye = (40, 20, 0)
        my.north = False
        return
    for i in range(18):
        looking = heading + (i / 17.0 - 0.5) * WINDOW     # the direction this light stands for
        r = g = b = 0.0
        for direction, c in POINTS:
            away = abs((looking - direction + 180) % 360 - 180)
            if away < GLOW:
                glow = math.cos(away / GLOW * math.pi / 2) ** 4
                r, g, b = r + c[0] * glow, g + c[1] * glow, b + c[2] * glow
        dino.leds[i] = (r, g, b)
    near = abs((heading + 180) % 360 - 180) < ON_NORTH
    dino.eye = (0, 60, 0) if near else "off"
    if near and not my.north:
        dino.tone(3000, 0.03)
    my.north = near
