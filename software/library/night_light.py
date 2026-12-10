"""Night light: in a bright room it sleeps. When the room gets dark it slowly lights up with a soft
warm glow (cover its nose to try it). Slide a finger along the back to choose the colour; it remembers.
Touch the tail for bedtime: over 15 minutes it fades away to nothing, very slowly."""
NAME = "Night light"
COLOUR = "white"
DARK, LIGHT = 8, 40              # lux: glow when the room is darker than DARK, sleep when lighter than LIGHT
WAIT = 2.0                       # seconds the room must stay that way before it changes its mind
BEDTIME = 15 * 60                # seconds
GLOW = 0.6                       # how bright the glow is, of the colour's full strength


def init(dino):
    my = dino.my
    my.on = False                # the room is dark: we should glow
    my.level = 0.0               # 0 off to 1 full glow, changes slowly
    my.doubt = 0.0               # seconds the room has disagreed with my.on
    my.own = 0.0                 # lux our own light adds at the nose, learnt when we light up
    my.before = dino.lux         # lux just before we lit up
    my.learn = -1.0              # seconds until we measure my.own (-1: not waiting)
    my.bed = -1.0                # seconds into bedtime (-1: no bedtime)
    my.show = 0.0                # seconds left showing the colour after a slide
    dino.brightness = 0.25


def colour(dino, k):
    hue = dino.saved.get("hue", 0.07)                                # 0.07 is a warm amber
    return dino.hsv(hue, 0.85, k)


def update(dino):
    my = dino.my
    room = max(dino.lux - my.own * my.level, 0.0)                    # the room alone, without our own glow
    want = room < DARK if not my.on else room < LIGHT                # two thresholds: no flicker between them
    my.doubt = my.doubt + dino.dt if want != my.on else 0.0
    if my.doubt > WAIT:
        my.on, my.doubt = want, 0.0
        if my.on:
            my.before, my.learn = dino.lux, 4.0                      # lit up fully in about 3 s: then measure
        else:
            my.bed = -1.0                                            # morning: bedtime is over

    if dino.slider.touched:
        dino.saved["hue"] = round((0.07 + dino.slider.pos) % 1.0, 3)
        my.show = 3.0
        my.before, my.learn = room, 4.0                              # a new colour shines differently
    if dino.tail.pressed:
        my.bed = 0.0
        dino.tone(2000, 0.03)

    target = 1.0 if my.on else 0.0
    if my.bed >= 0:
        my.bed += dino.dt
        target *= max(1.0 - my.bed / BEDTIME, 0.0)
    my.level += (target - my.level) * min(dino.dt / 1.0, 1)          # fade, never jump

    if my.learn >= 0:
        my.learn -= dino.dt
        if my.learn < 0 and my.on and my.level > 0.9:
            my.own = min(max(dino.lux - my.before, 0.0) / my.level, 200.0)

    k = GLOW * my.level
    if my.show > 0:                                                  # let you see the colour even by day
        my.show -= dino.dt
        k = max(k, GLOW)
    if k < 0.01:
        dino.leds.clear()
    else:
        dino.leds.fill(colour(dino, k))
        dino.leds[0] = colour(dino, k * 0.4)                         # softer at the ends
        dino.leds[17] = colour(dino, k * 0.4)
    dino.eye = "off"                                                 # next to the light sensor: keep it dark
