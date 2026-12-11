"""Heat recorder: a moving picture of warm and cold. Every 5 seconds a new light joins at the tail
and the others shuffle along, so the back shows the last minute and a half. Green is how warm it was
when you started; redder is warmer, bluer is colder (full red or blue is 5 degrees). Pinch the tail
tip, blow on it, wet it, hold it by a window. Touch the front flipper for slow (a light a minute:
for the fridge or outdoors). Touch the tail to start again."""
NAME = "Heat recorder"
COLOUR = "red"
QUICK, SLOW = 5.0, 60.0          # seconds for each light
FULL = 5.0                       # degrees warmer or colder than the start that give full red or blue


def start(dino):
    my = dino.my
    my.zero = dino.temperature   # "green": how warm it is now
    my.tape = [None] * 17        # the lights so far, oldest first; the 18th light is "now"
    my.next = dino.time + my.step


def init(dino):
    dino.my.step = QUICK
    start(dino)


def colour(dino, t):
    d = min(max((t - dino.my.zero) / FULL, -1.0), 1.0)
    return dino.hsv(0.33 - 0.33 * d, 1, 0.7)             # red is hue 0, green 0.33, blue 0.66


def update(dino):
    my = dino.my
    if dino.front_flipper.pressed:
        my.step = SLOW if my.step == QUICK else QUICK
        dino.tone(1500 if my.step == SLOW else 3000, 0.05)
        start(dino)
    if dino.tail.pressed:
        dino.tone(2500, 0.03)
        start(dino)
    if dino.time >= my.next:
        my.next += my.step
        my.tape = my.tape[1:] + [dino.temperature]
    for i in range(17):
        dino.leds[i] = "off" if my.tape[i] is None else colour(dino, my.tape[i])
    now = colour(dino, dino.temperature)
    dino.leds[17] = dino.mix("off", now, 0.5 + 0.5 * dino.wave(1))    # "now" breathes, at the tail
    dino.eye = (0, 0, 40) if my.step == SLOW else "off"               # blue eye: slow
