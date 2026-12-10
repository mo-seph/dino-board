"""Secret direction: the dinosaur is thinking of a secret direction. Hold it flat, picture side up,
and turn round slowly: the lights grow and go red and the ticks speed up as its nose gets close. Keep
it pointing there until it cheers. How many can you find in two minutes? Touch the tail to play again."""
import math
import random

NAME = "Secret direction"
COLOUR = "pink"
ROUND = 120                      # seconds in a game
CLOSE = 12                       # degrees either side of the secret that count as found
HOLD = 1.0                       # seconds to hold it there
PARTY = 1.5                      # seconds of cheering


def init(dino):
    my = dino.my
    my.s = math.sin(math.radians(dino.heading))       # smoothed heading, as a point on a circle
    my.c = math.cos(math.radians(dino.heading))
    my.near = 0.0
    my.secret = None             # chosen on the first update, when the compass has been read


def new_game(dino):
    my = dino.my
    my.found = 0
    my.clock = 0.0               # seconds into the game
    my.on = 0.0                  # seconds held on target
    my.party = 0.0               # seconds of cheering left
    my.over = False
    my.secret = pick(dino.heading)


def pick(heading):
    return (heading + random.uniform(90, 270)) % 360  # never close to where it points now


def update(dino):
    my = dino.my
    if my.secret is None or dino.tail.pressed:
        if my.secret is not None:
            dino.beep(0.05)
        new_game(dino)
    k = min(dino.dt / 0.3, 1)
    a = math.radians(dino.heading)
    my.s += (math.sin(a) - my.s) * k
    my.c += (math.cos(a) - my.c) * k
    heading = math.degrees(math.atan2(my.s, my.c)) % 360
    dino.brightness = 0.2                              # dim lights keep the compass steady

    if my.over:                                        # show the score until the tail is touched
        dino.leds.bar(my.found / 18.0, "green")
        best = dino.saved.get("best", 0)
        if 0 < best <= 18 and best != my.found:
            dino.leds[best - 1] = "purple"             # the best ever, to beat next time
        dino.eye = "green" if (my.found >= best and dino.wave(1) > 0.5) else "off"
        return

    my.clock += dino.dt
    if my.clock >= ROUND:
        my.over = True
        if my.found > dino.saved.get("best", 0):
            dino.saved["best"] = my.found
        dino.tone(2000, 0.4)
        return

    if my.party > 0:
        my.party -= dino.dt
        for i in range(18):
            dino.leds[i] = dino.hsv(i / 18.0 + dino.time, 1, 0.8)
        dino.eye = dino.hsv(dino.time * 2)
        if dino.every(0.2) and my.party > PARTY - 0.7:
            dino.tone(2500 + 2000 * (1 - my.party / PARTY), 0.08)
        if my.party <= 0:
            my.secret = pick(heading)
        return

    flat = dino.accel.z > 0.85 and dino.shake < 0.3
    if not flat:
        dino.leds.clear()
        dino.eye = dino.mix("off", "orange", 0.4 * dino.wave(1.5))     # "lay me flat"
        my.on = 0.0
        return
    off = abs((heading - my.secret + 180) % 360 - 180)                  # 0 on target, 180 facing away
    near = 1.0 - off / 180.0
    my.near += (near * near - my.near) * min(dino.dt / 0.2, 1)          # squared: changes most when close
    dino.leds.bar(0.1 + 0.9 * my.near, dino.mix("blue", "red", my.near))
    if off < CLOSE:
        my.on += dino.dt
        dino.eye = "green"
    else:
        my.on = 0.0
        dino.eye = "off"
    if my.on >= HOLD:
        my.found += 1
        my.on = 0.0
        my.party = PARTY
    elif dino.every(0.8 - 0.65 * my.near):
        dino.tone(1500 + 2500 * my.near, 0.02)
