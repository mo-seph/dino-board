"""Compass: lay it flat, either way up, and turn it slowly round. Every direction has a colour: red
is north, yellow east, blue south, purple west. The back is a small window on them. Point the nose
north and the back glows red, brightest in the middle; the eye turns green and it beeps. Turn on and
the red slides off one end, then the next colour slides in at the other. On east, south and west the
eye lights in that colour with a lower beep. Halfway you see the edges of two.
If it seems wrong, pick it up and roll it slowly round every way for ten seconds: that teaches it."""
import math

NAME = "Compass"
COLOUR = "green"
WINDOW = 40.0                    # degrees of the compass the back shows, from one end to the other
GLOW = 55.0                      # degrees from a direction at which its glow has faded away
POINTS = ((0, (255, 0, 0)), (90, (255, 170, 0)), (180, (0, 40, 255)), (270, (150, 0, 255)))
EYES = ((0, 60, 0), (60, 40, 0), (0, 10, 60), (35, 0, 60))     # the eye on north (green: go), east, south, west
ON_POINT = 6                     # degrees either side of a direction that count as pointing at it,
OFF_POINT = 9                    # and how far it must turn away again before that stops


def init(dino):
    my = dino.my
    my.s = math.sin(math.radians(dino.heading))       # the heading, smoothed as a point on a circle
    my.c = math.cos(math.radians(dino.heading))       # so 359 and 1 average to 0, not 180
    my.at = None                 # which of POINTS the nose is on: 0 north, 1 east, 2 south, 3 west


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
        my.at = None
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
    at = None
    for n in range(4):
        away = abs((heading - POINTS[n][0] + 180) % 360 - 180)
        if away < (OFF_POINT if n == my.at else ON_POINT):      # a little slack, so it does not chatter at the edge
            at = n
    dino.eye = EYES[at] if at is not None else "off"
    if at is not None and at != my.at:
        dino.tone(3000 if at == 0 else 2200, 0.03)              # north has the higher note
    my.at = at
