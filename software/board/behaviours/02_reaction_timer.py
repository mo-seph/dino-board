"""Reaction timer: when the eye turns green, touch the tail as fast as you can. The quicker you are,
the more lights you get. The white light is your best."""
import random

NAME = "Reaction timer"
COLOUR = "green"
SLOW = 0.6                       # seconds: as slow as this, or slower, gets one light


def lights(took):
    """How many of the 18 lights a time earns: one for each 1/30 of a second under SLOW."""
    return min(max(int(round((1 - took / SLOW) * 18)), 1), 18)


def get_ready(dino):
    dino.my.state = "wait"
    dino.my.go_at = dino.time + random.uniform(2, 5)
    dino.eye = "red"
    dino.leds.clear()


def init(dino):
    get_ready(dino)


def update(dino):
    my = dino.my
    if my.state == "wait":
        if dino.tail.pressed:                    # too early: start again
            dino.tone(300, 0.3)
            get_ready(dino)
        elif dino.time >= my.go_at:
            my.state = "go"
            dino.eye = "green"
            dino.beep()
    elif my.state == "go":
        if dino.tail.pressed:
            took = dino.time - my.go_at
            best = dino.saved.get("best", took)
            if took <= best:
                best = took
                dino.saved["best"] = took
            dino.leds.bar(lights(took) / 18, "yellow")
            dino.leds[lights(best) - 1] = "white"    # the best so far
            dino.eye = "off"
            my.state = "show"
            my.until = dino.time + 4
    elif dino.time >= my.until:                  # "show": leave the result up, then go again
        get_ready(dino)
