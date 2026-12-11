"""Light meter: how bright is it? The lights show how much light falls on the dinosaur's nose: each
extra light means nearly twice as bright. Its light sensor looks out of the back of its nose (the
side without the picture), so point that side at a lamp, a window or the sky, then cover it with a
finger. The white light marks the brightest it has seen and the purple one the darkest; touch the
tail to forget them."""
NAME = "Light meter"
COLOUR = "yellow"
DARK, BRIGHT = (0, 40, 255), (255, 200, 40)      # the colours of the two ends of the scale


def init(dino):
    dino.my.level = dino.light       # 0 (dark) to 1 (bright daylight), smoothed a little
    dino.my.hi = dino.my.lo = None
    dino.brightness = 0.2            # its own lights are near the sensor: keep them low
    dino.my.colours = [dino.mix(DARK, BRIGHT, i / 17.0) for i in range(18)]      # worked out once: it saves time


def update(dino):
    my = dino.my
    my.level += (dino.light - my.level) * min(dino.dt / 0.15, 1)
    if my.hi is None or dino.tail.pressed:
        my.hi = my.lo = my.level
    my.hi, my.lo = max(my.hi, my.level), min(my.lo, my.level)
    lit = my.level * 18
    dino.leds.clear()
    for i in range(int(lit) + 1 if lit < 18 else 18):
        k = min(lit - i, 1.0)
        if i == 0:
            k = max(k, 0.15)                             # one faint light even in the dark: it is working
        dino.leds[i] = my.colours[i] if k >= 1 else dino.mix("off", my.colours[i], k)
    if (my.hi - my.level) * 18 >= 1:
        dino.leds[min(int(my.hi * 18), 17)] = "white"
    if (my.level - my.lo) * 18 >= 1:
        dino.leds[min(int(my.lo * 18), 17)] = (120, 0, 160)
    dino.eye = "off"                                     # the eye is right beside the sensor
