"""Angle finder: how steep is it? Each light is 5 degrees of slope from level: green lights when
the nose points up, blue when it points down. Lay its belly along a ramp, a slide or a propped-up
book. To measure a tree, look along its back at the treetop and walk backwards until 9 lights are lit
and the eye turns white: that is 45 degrees, and the tree is as tall as you are far from it (plus
your own height). When it is level the eye is green."""
import math

NAME = "Angle finder"
COLOUR = "blue"
PER_LIGHT = 5.0                  # degrees for each light


def init(dino):
    dino.my.angle = 0.0          # degrees the nose points above level (below: negative)
    dino.my.on45 = False


def update(dino):
    my = dino.my
    a = dino.accel
    if a.x * a.x + a.y * a.y + a.z * a.z > 0.25:                 # not while it is falling
        angle = math.degrees(math.atan2(a.x, math.sqrt(a.y * a.y + a.z * a.z)))
        my.angle += (angle - my.angle) * min(dino.dt / 0.2, 1)   # steadied a little
    lit = abs(my.angle) / PER_LIGHT
    dino.leds.bar(lit / 18, "green" if my.angle > 0 else "blue")
    on45 = abs(abs(my.angle) - 45) < 1.5
    if on45 and not my.on45:
        dino.tone(3000, 0.05)
    my.on45 = on45
    dino.eye = "white" if on45 else "green" if abs(my.angle) < 1.5 else "off"
