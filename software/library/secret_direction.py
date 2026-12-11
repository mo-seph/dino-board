"""Secret direction: the dinosaur is thinking of a secret direction. Hold it level and turn round
slowly: the lights grow and go red as its nose gets close, and it starts to tick when it is nearly
there. Keep it pointing there until it cheers. How many can you find in two minutes? Touch the tail
to play again."""
import math
import random

NAME = "Secret direction"
COLOUR = "pink"
ROUND = 120                      # seconds in a game
CLOSE = 15                       # degrees either side of the secret that count as found
WARM = 45                        # degrees either side at which it starts to tick
HOLD = 0.8                       # seconds to hold it there
PARTY = 1.2                      # seconds of cheering


def init(dino):
    my = dino.my
    my.s = math.sin(math.radians(dino.heading))       # smoothed heading, as a point on a circle
    my.c = math.cos(math.radians(dino.heading))
    my.near = 0.0
    my.tick = 0.0                # seconds until the next tick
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
    k = min(dino.dt / 0.2, 1)
    a = math.radians(dino.heading)
    my.s += (math.sin(a) - my.s) * k
    my.c += (math.cos(a) - my.c) * k
    heading = math.degrees(math.atan2(my.s, my.c)) % 360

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

    if my.party > 0:                                   # found one: a rainbow and two rising notes
        before = my.party
        my.party -= dino.dt
        for i in range(18):
            dino.leds[i] = dino.hsv(i / 18.0 + dino.time, 1, 0.8)
        dino.eye = dino.hsv(dino.time * 2)
        if before > PARTY - 0.2 >= my.party:
            dino.tone(3600, 0.15)
        if my.party <= 0:
            my.secret = pick(heading)
        return

    if abs(dino.accel.x) > 0.8:                        # nose straight up or down: it points nowhere. Wait
        dino.eye = (40, 20, 0)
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
    my.tick -= dino.dt
    if my.on >= HOLD:
        my.found += 1
        my.on = 0.0
        my.party = PARTY
        dino.tone(2600, 0.12)
    elif off < WARM and my.tick <= 0:                  # nearly there: a quiet tick, quicker when closer
        dino.tone(2000, 0.02)
        my.tick = 0.4 + 0.6 * off / WARM
