"""Rain stick: tip the dinosaur and grains of light pour down its back with soft pattering clicks,
piling up at the low end. Tip it steeper and they pour faster; hold it level and they stop and
everything goes quiet. Turn it over and pour them back. The colours drift slowly as you play."""
import random

NAME = "Rain stick"
COLOUR = "blue"
GRAINS = 40
PER_LIGHT = 4                    # grains in each light of a pile
FLAT = 0.1                       # tilts less than this (about 6 degrees) are level: nothing moves


def init(dino):
    dino.my.piles = [0, GRAINS]  # grains lying at the head and at the tail
    dino.my.flying = []          # each one [position, speed, hue offset]
    dino.my.pour = 0.0           # grains waiting to come loose
    dino.my.last_tick = 0.0


def update(dino):
    my = dino.my
    tilt = dino.accel.x                              # nose down is negative: the head is low
    steep = min(abs(tilt), 1.0)
    hue = dino.time / 90.0                           # one trip round the rainbow every minute and a half
    if steep > FLAT:
        low = 0 if tilt < 0 else 1
        high = 1 - low
        way = -1 if low == 0 else 1
        my.pour += steep * 12 * dino.dt              # up to 12 grains a second when it is upright
        while my.pour >= 1 and my.piles[high] > 0 and len(my.flying) < 24:
            my.pour -= 1
            my.piles[high] -= 1
            start = my.piles[high] / float(PER_LIGHT) / 17.0
            my.flying.append([start if high == 0 else 1.0 - start, random.uniform(0.6, 1.4),
                              random.uniform(-0.12, 0.12)])
        if my.piles[high] == 0:
            my.pour = 0.0
        top = min(my.piles[low] / float(PER_LIGHT) / 17.0, 1.0)
        landed = 0
        keep = []
        for g in my.flying:
            if random.random() < 0.08:               # caught on a pin for a moment
                keep.append(g)
                continue
            g[0] += way * steep * 1.5 * g[1] * dino.dt
            if (low == 0 and g[0] <= top) or (low == 1 and g[0] >= 1.0 - top):
                my.piles[low] += 1
                landed += 1
            else:
                keep.append(g)
        my.flying = keep
        if landed and dino.time - my.last_tick > 0.1 and random.random() < 0.7:
            my.last_tick = dino.time
            dino.tone(random.randint(2500, 4500), 0.006)
    dino.leds.fade(0.5)
    for end in (0, 1):
        lights = (my.piles[end] + PER_LIGHT - 1) // PER_LIGHT
        for k in range(min(lights, 18)):
            dino.leds[k if end == 0 else 17 - k] = dino.hsv(hue + k * 0.02, 0.8, 0.25)
    for g in my.flying:
        dino.leds.dot(g[0], dino.hsv(hue + g[2], 0.7), 0.6)
