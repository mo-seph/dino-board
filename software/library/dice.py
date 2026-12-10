"""Dice: shake the dinosaur (or touch the tail) and the lights tumble, then settle on a roll: count
the lights. The eye flashes on the top number. Touch the back to choose the dice: the light under
your finger is the biggest number, so touch light 6 for a normal dice, or up to 18."""
import random

NAME = "Dice"
COLOUR = "white"
FACE_COLOURS = ("red", "orange", "yellow", "green", "cyan", "purple")


def init(dino):
    dino.my.size = int(dino.saved.get("size", 6))
    dino.my.roll = 0
    dino.my.rolling = 0.0        # seconds of tumbling left
    dino.my.next_tick = 0.0


def show(dino, n, size):
    dino.leds.clear()
    if size <= 6:
        c = FACE_COLOURS[n - 1]
    else:                                            # bigger dice: a rainbow from red at 1 to purple at the top
        c = dino.hsv((n - 1) / (size - 1) * 0.8)
    for k in range(n):                               # n lights spread evenly along the back
        dino.leds[min(int((k + 0.5) * 18 / n), 17)] = c


def update(dino):
    my = dino.my
    if dino.slider.touched:
        my.size = min(max(dino.slider.led + 1, 2), 18)
        dino.saved["size"] = my.size
        dino.leds.bar(my.size / 18.0, (60, 60, 60))
        dino.eye = "off"
        my.roll = 0
        return
    if dino.shake > 0.3 or dino.tail.pressed:
        my.rolling = 1.0
    if my.rolling > 0:
        my.rolling -= dino.dt
        if dino.time >= my.next_tick:                # slower and slower as it settles
            my.next_tick = dino.time + 0.15 + 0.2 * (1.0 - min(my.rolling, 1.0))
            dino.leds.clear()
            for _ in range(random.randint(1, 3)):
                dino.leds[random.randint(0, 17)] = dino.hsv(random.random())
            dino.tone(random.randint(2500, 4000), 0.01)
        dino.eye = "off"
        if my.rolling <= 0:
            my.roll = random.randint(1, my.size)
            show(dino, my.roll, my.size)
            dino.beep(0.08)
        return
    if my.roll == my.size:                           # top number: the eye flashes
        dino.eye = "white" if int(dino.time * 4) % 2 == 0 else "off"
