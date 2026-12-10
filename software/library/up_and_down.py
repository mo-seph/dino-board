"""Up and down: hold the dinosaur and do squats, or lift it from the floor to above your head. Every
big move down and up again (a ruler's length or more) adds a light and a tick. Fill all 18 for a
fanfare! Your score is how many in the first minute; the purple light is your best. Tail: start again."""
NAME = "Up and down"
COLOUR = "blue"
MOVE = 0.3                       # metres down, then up again, for one
MINUTE = 60
LAPS = ("green", "cyan", "yellow", "pink", "white")    # the row's colour each time round


def init(dino):
    dino.my.count = None         # start on the first update, when the sensors have been read


def restart(dino):
    my = dino.my
    dino.zero_height()
    my.h = 0.0                   # height, smoothed
    my.low = 0.0                 # lowest since it last went up
    my.high = 0.0                # highest since it last went down
    my.going = "down"            # so the first rise counts: lifting it off the floor scores at once
    my.count = 0
    my.clock = -1.0              # seconds since the first one; -1 = not started
    my.done = False              # the minute is over
    my.party = 0.0


def update(dino):
    my = dino.my
    if my.count is None or dino.tail.pressed:
        if my.count is not None:
            dino.beep(0.05)
        restart(dino)
        return
    my.h += (dino.height - my.h) * min(dino.dt / 0.4, 1)    # steady the noisy pressure reading
    if my.going == "up":
        my.high = max(my.high, my.h)
        my.low = min(my.low, my.h)
        if my.h < my.high - MOVE:
            my.going, my.low = "down", my.h
    else:
        my.low = min(my.low, my.h)
        if my.h > my.low + MOVE:
            my.going, my.high = "up", my.h
            score(dino)

    if my.clock >= 0 and not my.done:
        my.clock += dino.dt
        if my.clock >= MINUTE:
            my.done = True
            if my.count > dino.saved.get("best", 0):
                dino.saved["best"] = my.count
                my.party = 2.0
            dino.tone(2000, 0.3)

    if my.party > 0:
        my.party -= dino.dt
        for i in range(18):
            dino.leds[i] = dino.hsv(i / 18.0 - dino.time * 2)
        if dino.every(0.15) and my.party > 1.0:
            dino.tone(2000 + 2500 * (2.0 - my.party), 0.08)
    else:
        lap = (my.count - 1) // 18 if my.count > 0 else 0
        fill = my.count - 18 * lap
        back = LAPS[(lap - 1) % len(LAPS)] if lap > 0 else "off"
        dino.leds.bar(fill / 18.0, LAPS[lap % len(LAPS)], dino.mix("off", back, 0.3) if lap else "off")
        best = dino.saved.get("best", 0)
        if lap == 0 and fill < best <= 18:
            dino.leds[best - 1] = (60, 0, 120)
    if my.clock < 0:
        dino.eye = (0, 30, 0)                            # ready
    elif not my.done:
        dino.eye = dino.mix("green", "red", my.clock / MINUTE)
    else:
        dino.eye = "off"


def score(dino):
    my = dino.my
    my.count += 1
    if my.clock < 0:
        my.clock = 0.0
    if my.count % 18 == 0:
        my.party = 2.0
    else:
        dino.tone(3000 + 60 * (my.count % 18), 0.04)
