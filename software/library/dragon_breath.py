"""Dragon breath: breathe slowly on the tip of its tail, like misting up a window. Fire grows along
its back from the tail, and dies down when you stop. Keep it roaring (fire past the middle) as long as
you can! Afterwards the yellow lights at the head count your roar in seconds; purple is your best.
If it burns when nobody is breathing, touch the front flipper."""
import random

NAME = "Dragon breath"
COLOUR = "orange"
START = 5                        # humidity points above the room before any fire shows: a real breath
FULL = 30                        # humidity points above the room that light the whole row
ROAR_ON, ROAR_OFF = 0.65, 0.5    # how much fire starts and ends a roar (two numbers: no stutter)


def init(dino):
    my = dino.my
    my.base = None               # the room's humidity, moving slowly; set on the first update
    my.fire = 0.0                # 0 to 1, shown
    my.roar = 0.0                # seconds of the roar going on now
    my.roaring = False
    my.last = 0                  # whole seconds of the last roar
    my.flick = [0.8] * 18        # each LED's flicker


def update(dino):
    my = dino.my
    h = dino.humidity
    if my.base is None or dino.front_flipper.pressed:  # the front flipper: "the room is like this now"
        my.base, my.peak = h, h
    # the room's humidity: falls back quickly, creeps up only slowly, so breath does not count as room
    my.base += (h - my.base) * min(dino.dt / (3.0 if h < my.base else 60.0), 1)
    # the highest just now: once it falls more than a little below, you have stopped, so the fire dies at
    # once instead of waiting the many seconds the sensor takes to dry out
    my.peak = h if h > my.peak else my.peak + (h - my.peak) * min(dino.dt / 6.0, 1)
    stopped = min(max(my.peak - h - 1.5, 0.0) / 3.0, 1.0)
    want = min(max((h - my.base - START) / (FULL - START), 0.0), 1.0) * (1.0 - stopped)
    my.fire += (want - my.fire) * min(dino.dt / 0.2, 1)

    if not my.roaring and my.fire > ROAR_ON:
        my.roaring, my.roar = True, 0.0
    elif my.roaring and my.fire < ROAR_OFF:
        my.roaring = False
        my.last = int(my.roar)
        if my.last > dino.saved.get("best", 0):
            dino.saved["best"] = my.last
            dino.tone(3500, 0.3)                       # a new record
    if my.roaring:
        my.roar += dino.dt
        if random.random() < 0.1:                      # crackle
            dino.tone(random.uniform(1500, 2500), 0.03)

    lit = my.fire * 18
    dino.leds.clear()
    if lit < 4 and not my.roaring:                     # resting: show the last roar and the best from the head
        for i in range(min(my.last, 14)):
            dino.leds[i] = (90, 70, 0)
        best = dino.saved.get("best", 0)
        if 0 < best <= 14 and best > my.last:
            dino.leds[best - 1] = (60, 0, 120)
    for n in range(int(lit) + 1):                      # n = 0 is the tail tip
        i = 17 - n
        if i < 0:
            break
        my.flick[i] += (random.uniform(0.4, 1.0) - my.flick[i]) * 0.5
        k = my.flick[i] * min(lit - n, 1.0)            # the last LED only partly lit
        hot = n / max(lit, 1.0)                        # 0 at the tail (hottest) to 1 at the tip of the flame
        dino.leds[i] = dino.mix((255, 200, 40), (255, 20, 0), hot)
        dino.leds[i] = dino.mix("off", dino.leds[i], k)
    dino.leds[17] = dino.mix((40, 4, 0), dino.leds[17], my.fire * 4)   # a pilot light always glows
    dino.eye = dino.mix("off", "orange", my.flick[17]) if my.roaring else (30, 0, 0)
