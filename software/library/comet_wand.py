"""Comet wand: hold the dinosaur by its tail and swing it. The comet is flung out along its back
towards the nose: the faster you swing, the further it flies and the hotter it glows. Slow down and
it slides back to your hand, down to a glowing ember. Fling it right to the nose for a spark."""
import math
import random

NAME = "Comet wand"
COLOUR = "orange"
SLOW, FAST = 60.0, 500.0         # degrees per second: below SLOW it rests, FAST throws it to the nose


def init(dino):
    dino.my.power = 0.0          # 0 = an ember at the tail, 1 = out at the nose
    dino.my.top = False          # it has reached the nose (so the spark sounds once)


def update(dino):
    my = dino.my
    swing = math.sqrt(dino.spin.y ** 2 + dino.spin.z ** 2)     # swung round end over end; twisting does not count
    want = min(max((swing - SLOW) / (FAST - SLOW), 0.0), 1.0)
    rate = 8.0 if want > my.power else 2.0                     # flies out fast, slides back slowly
    my.power += (want - my.power) * min(rate * dino.dt, 1.0)
    p = my.power
    if p < 0.04:                                               # resting: one flickering ember at the tail
        dino.leds.fade(0.6)
        dino.leds[17] = dino.mix("off", "red", 0.35 + 0.25 * random.random())
        dino.eye = "off"
        my.top = False
        return
    hot = dino.mix("red", "orange", p * 2) if p < 0.5 else dino.mix("orange", "white", (p - 0.5) * 1.6)
    head = 17.0 * (1.0 - p)                                    # the light the comet's head is at
    length = 2.0 + 6.0 * p                                     # lights of tail behind it
    for i in range(18):
        behind = i - head                                      # lights from the head, towards the hand
        if behind < 0:
            k = max(1.0 + behind, 0.0)                         # a soft front edge
        else:
            k = max(1.0 - behind / length, 0.0) ** 2           # the tail, fading
        dino.leds[i] = dino.mix("off", hot, k)
    dino.eye = dino.mix("off", hot, p)
    if p > 0.93 and not my.top:                                # right to the nose: a spark
        my.top = True
        dino.beep(0.03)
    elif p < 0.7:
        my.top = False
