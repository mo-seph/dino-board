"""Candle: a little flame flickers on its back. Stand it on its belly and tip it: the flame leans to stay
upright. Blow on the tip of its tail, or give it a shake, and the flame goes out in a puff of smoke.
Touch the front flipper to light it again. In a dark room it burns lower and calmer."""
import random

NAME = "Candle"
COLOUR = "yellow"
PUFF = 4                         # humidity points jump that blows it out (a breath gives 10 or more)


def init(dino):
    my = dino.my
    my.lit = True
    my.size = 0.0                # 0 to 1: grows when lit, so lighting it is gentle
    my.lean = 0.5                # where the flame is, 0 head to 1 tail
    my.flick = 1.0               # brightness wobble
    my.h = None                  # humidity, following slowly: a sudden rise above it is a puff
    my.smoke = -1.0              # where the smoke is; -1 = none
    my.grace = 1.0               # seconds to ignore puffs (a match just struck)


def update(dino):
    my = dino.my
    if my.h is None:
        my.h = dino.humidity
    puff = dino.humidity - my.h
    my.h += puff * min(dino.dt / 3.0, 1)
    my.grace -= dino.dt
    dark = dino.light < 0.25     # about 10 lux: a dim room

    if my.lit and my.grace < 0 and (puff > PUFF or dino.shake > 0.5):
        my.lit, my.smoke = False, my.lean
        dino.tone(1500, 0.08)
    elif not my.lit and dino.front_flipper.pressed:
        my.lit, my.size, my.grace = True, 0.0, 1.5
        my.h = dino.humidity
        dino.beep(0.02)                                # strike!

    target = 0.5 - 0.45 * min(max(dino.accel.x, -1.0), 1.0)    # nose up: the flame leans towards the head
    my.lean += (target - my.lean) * min(dino.dt / 0.3, 1)
    dino.leds.clear()
    if my.lit:
        my.size += (1.0 - my.size) * min(dino.dt / 0.7, 1)
        wild = 0.1 if dark else 0.35                   # flicker: calm in the dark
        if puff > 1.5:
            wild = 0.7                                 # a breath on it: it gutters
        my.flick += (random.uniform(1 - wild, 1.0) - my.flick) * 0.4
        k = my.size * my.flick * (0.6 if dark else 1.0)
        wobble = random.uniform(-0.01, 0.01) * wild * 4
        pos = min(max(my.lean + wobble, 0.0), 1.0)
        dino.leds.dot(pos, dino.mix("off", (255, 40, 0), k), 2.5 if not dark else 1.8)    # red edges
        dino.leds.dot(pos, dino.mix("off", (255, 150, 10), k), 1.5)                         # orange
        dino.leds.dot(pos, dino.mix("off", (255, 230, 120), k), 0.7)                        # bright heart
        dino.eye = dino.mix("off", (120, 50, 0), k)    # the flame's glow on its face
    else:
        dino.eye = "off"
        if my.smoke >= 0:                              # the smoke drifts off towards the head and fades
            my.smoke -= dino.dt * 0.15
            fade = min(max(my.smoke - my.lean + 0.3, 0.0) / 0.3, 1.0)
            dino.leds.dot(max(my.smoke, 0.0), dino.mix("off", (70, 70, 80), fade), 1.5)
            if fade <= 0:
                my.smoke = -1.0
        dino.leds[min(max(int(round(my.lean * 17)), 0), 17)] = (25, 2, 0)        # an ember on the wick
