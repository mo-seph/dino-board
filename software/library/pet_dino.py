"""Pet dino: a pet with feelings. Stroke its back from head to tail and it glows warm and purrs; stroke
it the wrong way and it bristles red. Tickle a flipper and it wriggles and giggles. Shake it and it
gets dizzy. Leave it alone and it gets bored, then sleepy; in the dark it falls asleep. Tap it, or
touch its tail or a flipper, to wake it up."""
import math
import random

NAME = "Pet dino"
COLOUR = "pink"
STROKE = 0.25                    # lengths of the back a finger must travel to count as a stroke
BORED, SLEEPY, ASLEEP = 20, 60, 120      # seconds alone
DARK = 3                         # lux: below this it is night


def init(dino):
    my = dino.my
    my.warm = 0.3                # 0 cool and calm to 1 happy and warm
    my.alone = 0.0               # seconds since anyone played with it
    my.asleep = False
    my.purr = my.bristle = my.wriggle = my.dizzy = my.startle = 0.0
    my.start = 0.0               # where the finger was when this stroke began
    my.tune, my.tune_at = [], 0.0
    my.spikes = [0.0] * 18


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def wake(dino):
    my = dino.my
    my.asleep, my.alone, my.startle = False, 0.0, 1.0
    play(dino, ((4000, 0.06), (3000, 0.1)))


def update(dino):
    my = dino.my
    dt = dino.dt
    tune(dino)
    s = dino.slider
    pads = (dino.tail, dino.front_flipper, dino.rear_flipper)
    poked = s.pressed or dino.tapped or dino.shaken
    for p in pads:
        poked = poked or p.pressed
    busy = s.touched or dino.still < 0.5
    for p in pads:
        busy = busy or p.touched
    my.alone = 0.0 if busy else my.alone + dt
    dark = dino.lux < DARK

    if my.asleep:
        if poked:
            wake(dino)
        elif not dark and my.alone < 1:          # picked up in the light: wake gently
            my.asleep = False
    elif my.alone > ASLEEP or (dark and my.alone > 5):
        my.asleep = True
        play(dino, ((2000, 0.3), (1600, 0.5)))   # a yawn

    if not my.asleep:
        if s.pressed:
            my.start = s.pos
        if s.touched:
            moved = s.pos - my.start
            if moved > STROKE:                   # head to tail: lovely
                my.purr, my.start = 3.0, s.pos
                my.warm = min(my.warm + 0.15, 1)
            elif moved < -STROKE:                # tail to head: not nice
                if my.bristle <= 0:
                    play(dino, ((1500, 0.12), (1500, 0.12)))     # a grumble
                my.bristle, my.start, my.purr = 1.5, s.pos, 0.0
                my.warm = max(my.warm - 0.2, 0)
        if dino.front_flipper.pressed or dino.rear_flipper.pressed:
            if not my.tune:
                play(dino, ((3000, 0.05), (3600, 0.05), (4200, 0.08)))   # a giggle
            my.wriggle = 1.2
        if dino.front_flipper.touched or dino.rear_flipper.touched:
            my.wriggle = max(my.wriggle, 0.5)
        if dino.shaken:
            play(dino, ((3500, 0.1), (3000, 0.1), (2500, 0.1), (2000, 0.2)))   # wheee-oo
        if dino.shake > 0.4:
            my.dizzy = 3.0
        if my.purr > 0 and dino.every(0.5):
            dino.tone(1500, 0.02)                # purr: soft, slow ticks
    my.warm += (0.3 - my.warm) * dt / 60         # slowly back to calm
    my.purr, my.bristle = max(my.purr - dt, 0), max(my.bristle - dt, 0)
    my.wriggle, my.dizzy = max(my.wriggle - dt, 0), max(my.dizzy - dt, 0)
    my.startle = max(my.startle - dt * 2, 0)
    draw(dino)


def draw(dino):
    my = dino.my
    t = dino.time
    leds = dino.leds
    mood = dino.mix((0, 160, 140), (255, 90, 0), my.warm)       # teal when calm, orange when happy
    if my.asleep:
        v = 0.04 + 0.12 * dino.wave(5)                         # slow breathing
        leds.fill((60 * v, 0, 255 * v))
        dino.eye = "off"
        return
    if my.startle > 0:
        leds.fill(dino.mix("off", (255, 220, 80), my.startle))
        dino.eye = "white"
    elif my.dizzy > 0:
        for i in range(18):
            leds[i] = dino.hsv(i / 18.0 + t * 1.5, 1, 0.6)
        dino.eye = dino.hsv(t * 3)
    elif my.bristle > 0:
        if dino.every(0.08):
            my.spikes = [random.random() for _ in range(18)]
        for i in range(18):
            leds[i] = (255, 0, 0) if my.spikes[i] > 0.5 else (40, 0, 0)
        dino.eye = "red"
    elif my.wriggle > 0:
        for i in range(18):
            v = 0.5 + 0.5 * math.sin(i * 0.9 - t * 14)
            leds[i] = (255 * v, 60 * v, 150 * v)
        dino.eye = "pink"
    elif my.purr > 0:                                          # warm ripples running down the back
        for i in range(18):
            v = 0.55 + 0.45 * math.sin(i * 0.6 - t * 5)
            leds[i] = (mood[0] * v, mood[1] * v, mood[2] * v)
        dino.eye = dino.mix("yellow", "orange", my.warm)
    elif my.alone > SLEEPY:                                    # sleepy: slow, dim, heavy eyelids
        v = 0.08 + 0.2 * dino.wave(4)
        leds.fill((mood[0] * v * 0.5, mood[1] * v * 0.3, 200 * v))
        dino.eye = (30, 30, 10) if dino.wave(4) > 0.3 else "off"
    elif my.alone > BORED:                                     # bored: a dim light looks about
        leds.fill((mood[0] * 0.08, mood[1] * 0.08, mood[2] * 0.08))
        leds.dot(0.5 + 0.45 * math.sin(t * 0.7), mood)
        dino.eye = (40, 40, 0)
        if dino.every(12):
            dino.tone(1800, 0.3)                               # a sigh
    else:                                                      # content: gentle breathing, blinks now and then
        v = 0.35 + 0.25 * dino.wave(3)
        leds.fill((mood[0] * v, mood[1] * v, mood[2] * v))
        dino.eye = "off" if t % 4 < 0.15 else dino.mix("green", "yellow", my.warm)
