"""Firefly catch: a firefly glows somewhere on the back. Tap that spot quickly, before it fades away, to
catch it. Every catch makes the next firefly quicker. The eye shows your lives: green, yellow, red.
Let three get away and the game is over: the lights show how many you caught and the white light is
your best. Touch the tail to play again."""
import random

NAME = "Firefly catch"
COLOUR = "yellow"
FLY = (160, 255, 0)              # firefly green-yellow
FIRST = 3.0                      # seconds the first firefly glows for
QUICKER = 0.9                    # each catch: the next one glows for this much of the time
QUICKEST = 0.8
REACH = 1.3                      # LEDs: how near the finger must be (the slider is good to about one)
LIVES = ("red", "yellow", "green")


def init(dino):
    my = dino.my
    best = dino.saved.get("best", 0)
    my.best = best if isinstance(best, int) else 0
    my.tune, my.tune_at = [], 0.0
    my.burst, my.burst_at = 0, -1.0
    start(dino)


def start(dino):
    my = dino.my
    my.state, my.score, my.misses = "play", 0, 0
    my.life = FIRST
    my.fly = None                # the LED it is on, while there is one
    my.where = -10               # where the last one was
    my.next_at = dino.time + 1.5


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def update(dino):
    my = dino.my
    tune(dino)
    dino.leds.fade(0.6)
    if my.state == "play":
        if my.fly is None and dino.time >= my.next_at:
            led = random.randint(0, 17)
            while abs(led - my.where) < 4:           # somewhere else this time
                led = random.randint(0, 17)
            my.fly, my.where, my.born = led, led, dino.time
        if my.fly is not None:
            age = dino.time - my.born
            s = dino.slider
            if s.touched and s.held < 0.3 and abs(s.pos * 17 - my.fly) <= REACH:   # a fresh tap, near it
                my.score += 1
                my.burst, my.burst_at = my.fly, dino.time
                my.life = max(my.life * QUICKER, QUICKEST)
                my.fly, my.next_at = None, dino.time + random.uniform(0.4, 1.2)
                play(dino, ((3000, 0.05), (4000, 0.08)))
            elif age >= my.life:                     # it got away
                my.misses += 1
                my.fly, my.next_at = None, dino.time + 1.0
                if my.misses >= 3:
                    my.state, my.over_at = "over", dino.time
                    if my.score > my.best:
                        my.best = my.score
                        dino.saved["best"] = my.score
                        play(dino, ((2093, 0.12), (2637, 0.12), (3136, 0.12), (4186, 0.4)))
                    else:
                        play(dino, ((1800, 0.2), (1500, 0.4)))
                else:
                    dino.tone(1500, 0.25)
            else:
                rise = min(age / 0.2, 1)
                glow = rise * (1 - age / my.life) * (0.75 + 0.25 * dino.wave(0.3))
                dino.leds[my.fly] = (FLY[0] * glow, FLY[1] * glow, FLY[2] * glow)
        t = dino.time - my.burst_at
        if t < 0.3:                                  # a catch: sparks fly out both ways
            for side in (-1, 1):
                dino.leds.dot((my.burst + side * t * 20) / 17.0, (255, 255, 120))
        dino.eye = dino.mix("off", LIVES[min(max(2 - my.misses, 0), 2)], 0.4)
    else:
        dino.leds.bar(min(my.score, 18) / 18, (255, 120, 0))
        if 0 < my.best <= 18:
            dino.leds[my.best - 1] = "white"
        dino.eye = dino.mix("off", FLY, 0.1 + 0.3 * dino.wave(2))
        if dino.tail.pressed and dino.time - my.over_at > 1:
            start(dino)
