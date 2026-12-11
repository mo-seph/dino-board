"""Magnet hunt: someone hides a magnet. Sweep the dinosaur about: lights grow from its tail, turn red
and tick faster as it gets near. Its magnet sensor is in its tail, so the tail finds it first. Touch
the front flipper, away from any magnet, to set "nothing here"."""
import math

NAME = "Magnet hunt"
COLOUR = "purple"
QUIET = 4.0                      # microtesla of change that is ignored: turning the board does that much
FULL = 1500.0                    # microtesla that lights every light: the magnet is touching the tail


def init(dino):
    dino.my.rest = None          # the field with no magnet about: the Earth's own
    dino.my.near = 0.0           # 0 = nothing, 1 = right on top of it


def update(dino):
    my = dino.my
    if my.rest is None or dino.front_flipper.pressed:
        my.rest = dino.magnet
    extra = abs(dino.magnet - my.rest)                               # microtesla more or less than the Earth's
    if extra < QUIET * 1.5:                                          # nothing about: let "nothing" drift
        my.rest += (dino.magnet - my.rest) * min(dino.dt / 10, 1)
    extra = max(extra - QUIET, 0.0)
    near = min(math.log(1 + extra / QUIET) / math.log(1 + FULL / QUIET), 1)
    my.near += (near - my.near) * min(dino.dt * 8, 1)
    colour = dino.mix("blue", "red", my.near)
    lit = my.near * 18
    for i in range(18):                                              # a bar from the tail, where the sensor is
        dino.leds[17 - i] = dino.mix("off", colour, min(max(lit - i, 0), 1))
    dino.eye = "white" if my.near > 0.9 else "off"
    if my.near > 0.1 and dino.every(0.6 - 0.5 * my.near):
        dino.tone(2000 + 2000 * my.near, 0.02)
