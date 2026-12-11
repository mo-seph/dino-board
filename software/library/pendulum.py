"""Pendulum: hang the dinosaur from a string (tie it round the tail) and let it swing. It blinks
and ticks once for every swing there and back, and the lights time that swing: one light for each
tenth of a second. Now find out: does a bigger swing take longer? A longer string? Something heavy
taped on? (Galileo wondered the same, watching a lamp swing in a cathedral.)"""
import math

NAME = "Pendulum"
COLOUR = "cyan"
PER_LIGHT = 0.1                  # seconds of swing shown by each light


def init(dino):
    my = dino.my
    my.energy = [0.0, 0.0, 0.0]  # how much turning there has been lately about each of x, y, z
    my.side = 0                  # which way it is swinging: 1 or -1, 0 before the first swing
    my.crossed = None            # when it last started swinging the +1 way
    my.period = 0.0              # seconds for one swing there and back; 0 = not known yet
    my.blink = 0.0


def update(dino):
    my = dino.my
    turn = (dino.spin.x, dino.spin.y, dino.spin.z)
    for i in range(3):
        my.energy[i] += (turn[i] * turn[i] - my.energy[i]) * min(dino.dt / 1.0, 1)
    axis = my.energy.index(max(my.energy))           # the direction it is swinging in
    size = math.sqrt(my.energy[axis])                # how hard, in degrees a second
    v = turn[axis]
    edge = max(10.0, 0.3 * size)                     # it must swing this hard each way to count
    if v > edge and my.side <= 0:                    # it has turned to come back this way
        if my.side < 0 and my.crossed is not None:
            took = dino.time - my.crossed
            if 0.25 <= took <= 4.0:                  # a real swing, not a wobble or a long pause
                my.period = took if my.period == 0 else my.period + (took - my.period) * 0.5
                my.blink = 0.12
                dino.tone(2500, 0.02)
        my.crossed, my.side = dino.time, 1
    elif v < -edge and my.side >= 0:
        my.side = -1
    resting = size < 12
    lit = my.period / PER_LIGHT
    if lit % 1 < 0.2:
        lit = int(lit)                               # no faint glimmer for a few hundredths over
    dino.leds.clear()
    for i in range(min(int(lit) + 1, 18)):
        k = min(lit - i, 1.0) * (0.3 if resting else 1.0)
        if k > 0:
            dino.leds[i] = dino.mix("off", "cyan" if i % 5 != 4 else "white", k)
    my.blink -= dino.dt                              # every fifth light is white, to make counting easy
    if my.period > 18 * PER_LIGHT:
        dino.eye = "purple"                          # too slow to show: more than 1.8 seconds
    else:
        dino.eye = "white" if my.blink > 0 else "off"
