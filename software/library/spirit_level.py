"""Spirit level: stand the dinosaur on its belly or lay it flat. A bubble of light floats to the
higher end, like the bubble in a builder's level. When it is dead level the bubble sits in the
middle, turns green and gives one soft beep. Hold the tail for two seconds to say "this is level"."""
NAME = "Spirit level"
COLOUR = "green"
RANGE = 0.17                     # tilt (sin of the angle) that puts the bubble at an end: about 10 degrees
LEVEL, UNLEVEL = 0.012, 0.03     # under about 0.7 degrees is level; it must pass 1.7 degrees to stop being


def init(dino):
    dino.my.tilt = dino.accel.x
    dino.my.level = False
    dino.my.since = 0.0          # when it became level
    dino.my.beeped = False
    dino.my.set = False


def update(dino):
    my = dino.my
    my.tilt += (dino.accel.x - my.tilt) * min(dino.dt * 6, 1)       # smooth out the jitter
    if dino.tail.held > 2 and not my.set:
        dino.saved["zero"] = round(my.tilt, 4)
        my.set = True
        dino.tone(2500, 0.1)
    if not dino.tail.touched:
        my.set = False
    tilt = my.tilt - dino.saved.get("zero", 0.0)
    pos = min(max(0.5 - tilt / (2 * RANGE), 0.0), 1.0)              # nose up: the bubble goes to the head
    if my.level and abs(tilt) > UNLEVEL:
        my.level = False
    elif not my.level and abs(tilt) < LEVEL:
        my.level, my.since, my.beeped = True, dino.time, False
    if my.level and not my.beeped and dino.time - my.since > 0.3:   # level and staying level: one beep
        my.beeped = True
        dino.tone(3000, 0.06)
    dino.leds.fill((25, 30, 0))                      # the liquid
    dino.leds[8] = dino.leds[9] = (60, 60, 20)       # the marks in the middle
    if my.level:
        dino.leds.dot(0.5, "green", 1.2)
        dino.eye = "green"
    else:
        dino.leds.dot(pos, dino.mix("white", "yellow", min(abs(tilt) / RANGE, 1)), 1.2)
        dino.eye = "off"
