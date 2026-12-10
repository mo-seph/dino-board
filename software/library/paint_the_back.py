"""Paint the back: slide a finger along the back to paint the lights. Tap the front flipper for the next
colour (the eye shows it). Tap the rear flipper for the rubber, and again to get your colour back. Hold
the tail for a second to wipe it all clean. Shake it to jumble the colours up. Your picture is kept
for next time: a night light you made yourself."""
import random

NAME = "Paint the back"
COLOUR = "purple"
PAINTS = ("off", "red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink", "white")
DIGITS = "0123456789"            # the picture is saved as 18 of these, one for each light


def init(dino):
    my = dino.my
    pic = dino.saved.get("pic", "")
    if not isinstance(pic, str) or len(pic) != 18 or any(ch not in DIGITS for ch in pic):
        pic = "0" * 18
    my.pic = [int(ch) for ch in pic]
    brush = dino.saved.get("brush", 1)
    my.brush = brush if isinstance(brush, int) and 1 <= brush <= 9 else 1
    my.rubber = False
    my.last = None               # the LED painted last, while the finger stays down
    my.wiped = False             # the tail has wiped it: wait for the finger to lift
    my.wipe = -1.0               # time the wipe started, for its sweep
    my.tick_at = 0.0


def paint(dino, i, c):
    my = dino.my
    if my.pic[i] != c:
        my.pic[i] = c
        if dino.time >= my.tick_at:              # a little click as the paint goes on
            dino.tone(3000, 0.01)
            my.tick_at = dino.time + 0.15


def update(dino):
    my = dino.my
    if dino.front_flipper.pressed:
        my.brush = 1 if my.rubber else my.brush % 9 + 1
        my.rubber = False
        dino.saved["brush"] = my.brush
        dino.tone(1500 + 300 * my.brush, 0.05)
    if dino.rear_flipper.pressed:
        my.rubber = not my.rubber
        dino.tone(1500 if my.rubber else 3000, 0.05)
    c = 0 if my.rubber else my.brush

    s = dino.slider
    if s.touched:
        led = min(max(s.led, 0), 17)
        a = led if my.last is None else my.last  # fill in any lights a fast finger jumped over
        step = 1 if led >= a else -1
        for i in range(a, led + step, step):
            paint(dino, i, c)
        my.last = led
    else:
        my.last = None

    if dino.tail.held >= 1 and not my.wiped:
        my.pic = [0] * 18
        my.wiped, my.wipe = True, dino.time
        dino.tone(1500, 0.3)
    if not dino.tail.touched:
        my.wiped = False

    if dino.shaken:
        if max(my.pic) == 0:                     # nothing to jumble: splash some paint about
            for _ in range(5):
                my.pic[random.randint(0, 17)] = random.randint(1, 9)
        else:
            for i in range(17, 0, -1):           # shuffle the lights about
                j = random.randint(0, i)
                my.pic[i], my.pic[j] = my.pic[j], my.pic[i]
        dino.tone(2500, 0.1)

    pic = "".join(DIGITS[v] for v in my.pic)
    if dino.saved.get("pic") != pic:
        dino.saved["pic"] = pic

    for i in range(18):
        dino.leds[i] = PAINTS[my.pic[i]]
    if my.rubber and s.touched:                  # show where the rubber is
        dino.leds[min(max(s.led, 0), 17)] = (40, 40, 40)
    t = dino.time - my.wipe
    if 0 <= t < 0.5:                             # the wipe sweeps from head to tail
        dino.leds.dot(t / 0.5, "white", 2)
    if my.rubber:
        dino.eye = (60, 60, 60) if dino.wave(1) > 0.5 else "off"
    else:
        dino.eye = PAINTS[my.brush]
