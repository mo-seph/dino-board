"""Comet wand: swing, twirl or wave the dinosaur through the air. A comet streaks along its back:
the faster you turn it, the longer and hotter its tail and the higher it hums. Twirl the other
way and the comet turns round. Hold it still and the comet shrinks to a glowing ember."""
import math
import random

NAME = "Comet wand"
COLOUR = "orange"
SLOW, FAST = 40.0, 600.0         # degrees per second: below SLOW is resting, FAST is flat out


def init(dino):
    dino.my.pos = 0.0            # where the comet's head is, 0 = head to 1 = tail
    dino.my.way = 1              # 1 runs towards the tail, -1 towards the head
    dino.my.power = 0.0          # 0 = ember, 1 = blazing


def update(dino):
    my = dino.my
    s = dino.spin
    turning = math.sqrt(s.x * s.x + s.y * s.y + s.z * s.z)
    want = min(max((turning - SLOW) / (FAST - SLOW), 0.0), 1.0)
    rate = 6.0 if want > my.power else 1.5           # flares up fast, dies down slowly
    my.power += (want - my.power) * min(rate * dino.dt, 1.0)
    big = s.x if abs(s.x) >= max(abs(s.y), abs(s.z)) else s.y if abs(s.y) >= abs(s.z) else s.z
    if turning > SLOW:
        my.way = 1 if big >= 0 else -1
    p = my.power
    last = my.pos
    my.pos = (my.pos + my.way * 2.2 * p * dino.dt) % 1.0          # up to 2.2 lengths a second
    hot = dino.mix("red", "orange", p * 2) if p < 0.5 else dino.mix("orange", "white", (p - 0.5) * 1.6)
    if p < 0.05:                                     # an ember: one flickering light
        dino.leds.fade(0.6)
        dino.leds.dot(my.pos, dino.mix("off", "red", 0.35 + 0.25 * random.random()), 0.6)
        dino.eye = "off"
        return
    dino.leds.fade(0.55 + 0.4 * p)                   # faster: the tail lasts longer
    gap = my.pos - last
    if abs(gap) < 0.5:                               # fill in when it jumps more than one light
        dino.leds.dot(last + gap / 2, hot, 0.8)
    dino.leds.dot(my.pos, hot, 0.8)
    dino.eye = dino.mix("off", hot, p)
    if p > 0.15 and dino.every(0.25):                # the hum rises with the speed
        dino.tone(1500 + 3000 * p, 0.3)
