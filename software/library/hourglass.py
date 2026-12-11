"""Hourglass: stand the dinosaur on its nose or its tail and sand made of light trickles down, two
minutes from top to bottom: time to brush your teeth. Turn it over to fill it again; lay it down to
pause. While it lies down, slide a finger along the back to choose how long: one light for every
10 seconds, up to 3 minutes. When the sand runs out it beeps and flashes."""
NAME = "Hourglass"
COLOUR = "orange"
SAND = (255, 140, 10)
HALF = 9                         # LEDs in each half of the glass
STEADY = 0.3                     # seconds it must stay the same way up before we believe it
PER_LIGHT = 10                   # seconds of sand for each light chosen


def whole(v, lo, hi, default):
    if not isinstance(v, (int, float)):
        return default
    return min(max(int(v), lo), hi)


def init(dino):
    my = dino.my
    my.lights = whole(dino.saved.get("lights", 12), 1, 18, 12)        # 12 lights: two minutes
    my.pose, my.pose_for = dino.up, 0.0
    my.top = None                # "nose" or "tail": the end that was up when the glass was filled
    my.left = 1.0                # how much sand is still in the top half, 0 to 1
    my.alarm = 0.0               # seconds of beeping and flashing still to go
    my.choosing = 0.0            # seconds left to show the chosen time
    my.tick_at = 0.0             # no clicks before this time


def put(dino, j, a):
    """Light j counted from the top end, with a share `a` (0 to 1) of a full LED of sand."""
    i = 17 - j if dino.my.top == "tail" else j
    dino.leds[i] = (SAND[0] * a, SAND[1] * a, SAND[2] * a)


def draw(dino, running, level):
    """Sand piled against the neck in the top half, and piled at the bottom of the lower half."""
    my = dino.my
    top_sand, bottom_sand = my.left * HALF, (1 - my.left) * HALF
    for k in range(HALF):        # k counts out from the neck above, and up from the bottom below
        put(dino, HALF - 1 - k, min(max(top_sand - k, 0), 1) * level)
        put(dino, 17 - k, min(max(bottom_sand - k, 0), 1) * level)
    land = 17 - int(bottom_sand)                  # where a falling grain lands
    if running and land > HALF:
        j = HALF + (land - HALF) * ((dino.time % 0.5) / 0.5)
        pos = j / 17 if my.top != "tail" else 1 - j / 17
        dino.leds.dot(pos, (SAND[0] * 0.6, SAND[1] * 0.6, SAND[2] * 0.6))


def update(dino):
    my = dino.my
    if dino.up == my.pose:
        my.pose_for += dino.dt
    else:
        my.pose, my.pose_for = dino.up, 0.0
    standing = my.pose_for >= STEADY and my.pose in ("nose", "tail")
    if standing and my.pose != my.top:           # stood up for the first time, or turned over: fill it
        my.top, my.left, my.alarm, my.choosing = my.pose, 1.0, 0.0, 0.0
        if dino.time >= my.tick_at:
            dino.tone(3000, 0.05)
            my.tick_at = dino.time + 0.5
    running = standing and my.left > 0
    if running:
        my.left -= dino.dt / (my.lights * PER_LIGHT)
        if my.left <= 0:
            my.left, my.alarm = 0.0, 2.0
    if not standing and dino.slider.touched:     # lying down: choose how long, start afresh
        m = min(max(dino.slider.led + 1, 1), 18)
        if m != my.lights:
            my.lights = m
            dino.saved["lights"] = m
            if dino.time >= my.tick_at:
                dino.tone(1500 + 150 * m, 0.02)
                my.tick_at = dino.time + 0.12
        my.top, my.left, my.alarm, my.choosing = None, 1.0, 0.0, 2.0

    if my.alarm > 0:                             # the sand has run out
        my.alarm -= dino.dt
        flash = int(my.alarm * 4) % 2 == 0
        draw(dino, False, 1.0)
        if flash:
            dino.leds.fill((255, 220, 150))
        dino.eye = "white" if flash else "off"
        if dino.every(0.5):
            dino.beep(0.15)
    elif my.choosing > 0 or my.top is None:      # show the time chosen: one light for 10 seconds
        my.choosing -= dino.dt
        dino.leds.bar(my.lights / 18, "cyan")
        dino.eye = (0, 60, 60)
    else:
        draw(dino, running, 1.0 if running else 0.35)
        if running:
            dino.eye = dino.mix("off", SAND, 0.15 + 0.35 * dino.wave(2))
        else:
            dino.eye = (0, 0, 40) if dino.wave(3) > 0.5 else "off"
