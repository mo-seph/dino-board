"""G-force meter: how heavy do you feel? Six green lights are 1 g: just sitting on the Earth. Swing
the dinosaur round, or jump with it: more lights when you are pushed harder (12 lights is 2 g, twice
your weight; 3 g fills the back), fewer when you feel light, and none, with a white eye, when you are
falling: weightless! The white light marks the most so far; touch the tail to forget it. Try a
swing, a slide, a roundabout or a lift."""
import math

NAME = "G-force meter"
COLOUR = "red"
PER_G = 6                        # lights for each g


def init(dino):
    dino.my.g = 1.0              # what is shown: jumps up at once, falls back in a moment
    dino.my.most = 0.0


def update(dino):
    my = dino.my
    a = dino.accel
    g = math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z)
    my.g = g if g > my.g else my.g + (g - my.g) * min(dino.dt / 0.1, 1)
    if dino.tail.pressed:
        my.most = 0.0
    my.most = max(my.most, my.g)
    lit = my.g * PER_G
    dino.leds.clear()
    for i in range(int(lit) + 1 if lit < 18 else 18):
        colour = "green" if i < 6 else "yellow" if i < 9 else "orange" if i < 12 else "red"
        dino.leds[i] = colour if lit - i >= 1 else dino.mix("off", colour, lit - i)
    if my.most > 1.3:
        dino.leds[min(max(int(math.ceil(my.most * PER_G)) - 1, 0), 17)] = "white"    # the last light it reached
    dino.eye = "white" if my.g < 0.3 else "off"
