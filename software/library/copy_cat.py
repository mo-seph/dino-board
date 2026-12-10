"""Copy cat: watch and listen. Each pad has its own colour, note and patch of the back: snout red, front
flipper yellow, rear flipper green, tail blue. The dinosaur plays a tune of pads; when the eye turns
green, touch the same pads in the same order (don't touch the back while holding the snout: that
opens the menu). Each round the tune grows by one. One wrong pad and the game is over: the lights
show your score, and the white light is your best. Touch any pad to play again."""
import random

NAME = "Copy cat"
COLOUR = "green"
PADS = ("snout", "front_flipper", "rear_flipper", "tail")
COLOURS = ("red", "yellow", "green", "blue")
TONES = (4186, 3136, 2637, 2093)             # a C major chord, high at the head
PATCH = ((0, 4), (5, 8), (10, 13), (14, 18))  # the LEDs that light for each pad, head to tail
WAIT = 5.0                                   # seconds to find the next pad before it counts as wrong


def init(dino):
    my = dino.my
    my.state = "start"
    my.until = dino.time + 2.0                   # starts by itself after a moment
    my.seq = []
    my.flash, my.flash_until = None, 0.0
    my.tune, my.tune_at = [], 0.0
    my.score = 0
    best = dino.saved.get("best", 0)
    my.best = best if isinstance(best, int) else 0


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def light(dino, k, level=1.0):
    a, b = PATCH[k]
    c = dino.mix("off", COLOURS[k], level)
    for i in range(a, b):
        dino.leds[i] = c


def new_round(dino):
    my = dino.my
    my.seq.append(random.randint(0, 3))
    my.state, my.start, my.step = "show", dino.time + 0.8, -1
    my.on = max(0.22, 0.5 - 0.02 * len(my.seq))  # longer tunes are played faster
    dino.eye = "off"


def pressed(dino):
    """The pad that was just touched, 0 to 3, or None."""
    for k in range(4):
        if getattr(dino, PADS[k]).pressed:
            return k
    return None


def game_over(dino):
    my = dino.my
    my.state, my.until = "over", dino.time + 1.0
    my.score = len(my.seq) - 1
    if my.score > my.best:
        my.best = my.score
        dino.saved["best"] = my.score
        play(dino, ((2093, 0.12), (2637, 0.12), (3136, 0.12), (4186, 0.3)))
    else:
        play(dino, ((2000, 0.25), (1800, 0.25), (1600, 0.5)))      # sad, falling
    dino.eye = "red"


def update(dino):
    my = dino.my
    tune(dino)
    k = pressed(dino)
    dino.leds.clear()
    if my.state in ("start", "over"):
        if my.state == "over":
            dino.leds.bar(min(my.score, 18) / 18, (0, 160, 40))
            if 0 < my.best <= 18:
                dino.leds[my.best - 1] = "white"
            if dino.time > my.until + 1.5:
                dino.eye = dino.mix("off", "green", 0.1 + 0.3 * dino.wave(2))
        else:
            for p in range(4):
                light(dino, p, 0.15 + 0.15 * dino.wave(2))
        if dino.time >= my.until and (k is not None or my.state == "start"):
            my.seq = []
            new_round(dino)
    elif my.state == "show":                    # play the tune: each pad on for a while, then a gap
        period = my.on * 1.4
        t = dino.time - my.start
        step = int(t / period) if t >= 0 else -1
        if step >= len(my.seq):
            my.state, my.i, my.deadline = "listen", 0, dino.time + WAIT
            dino.eye = "green"
        elif step >= 0:
            if step != my.step:
                my.step = step
                dino.tone(TONES[my.seq[step]], my.on)
            if t - step * period < my.on:
                light(dino, my.seq[step])
    elif my.state == "listen":
        if k is not None:
            my.flash, my.flash_until = k, dino.time + 0.3
            if k == my.seq[my.i]:
                dino.tone(TONES[k], 0.25)
                my.i += 1
                my.deadline = dino.time + WAIT
                if my.i >= len(my.seq):
                    my.state, my.until = "well done", dino.time + 0.9
                    dino.eye = "off"
            else:
                game_over(dino)
        elif dino.time > my.deadline:
            game_over(dino)
    elif dino.time >= my.until:                   # "well done": a moment's pause, then a longer tune
        new_round(dino)
    if my.flash is not None and dino.time < my.flash_until and my.state != "over":
        light(dino, my.flash)
