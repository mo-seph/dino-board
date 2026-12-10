"""Spinning top: lay the dinosaur flat on a smooth table, picture up, and spin it like a top. The
lights whirl the way it turns, faster and redder the faster it spins, and tick once a turn. When it
stops, the lights show your top speed and the white light shows the best spin ever."""
NAME = "Spinning top"
COLOUR = "purple"
FULL = 1500.0                    # degrees per second shown by the whole row (about four turns a second)
MOVING, STOPPED = 60.0, 30.0     # degrees per second


def init(dino):
    dino.my.phase = 0.0
    dino.my.peak = 0.0           # fastest in this spin
    dino.my.last = 0.0           # fastest in the last spin, shown when it stops
    dino.my.turns = 0.0
    dino.my.calm = 0.0           # seconds it has been nearly stopped
    dino.my.ticked = 0.0
    dino.my.new_best = False


def update(dino):
    my = dino.my
    z = dino.spin.z
    fast = abs(z)
    if fast > MOVING:
        my.peak = max(my.peak, fast)
        my.calm = 0.0
    elif fast < STOPPED:
        my.calm += dino.dt
    if my.peak > 0 and my.calm > 0.7:                # it has stopped: that was a spin
        my.last = my.peak
        my.peak = 0.0
        if my.last > dino.saved.get("best", 0.0):
            dino.saved["best"] = round(my.last)
            dino.beep(0.4)
            my.new_best = True
        else:
            dino.tone(2500, 0.1)
            my.new_best = False
    if my.peak > 0:                                  # spinning: whirl
        my.phase = (my.phase + z / 360.0 * 0.6 * dino.dt) % 1.0      # 0.6 lengths of the row a turn
        k = min(fast / FULL, 1.0)
        c = dino.hsv(0.66 - 0.66 * k)                                # blue when slow to red when fast
        dino.leds.fade(0.6)
        for n in range(3):
            dino.leds.dot((my.phase + n / 3.0) % 1.0, c, 0.7)
        dino.eye = dino.mix("off", c, 0.5)
        my.turns += fast / 360.0 * dino.dt
        if my.turns >= 1:                            # a tick a turn, never more than about 7 a second
            my.turns = 0.0
            if dino.time - my.ticked > 0.14:
                my.ticked = dino.time
                dino.tone(3000 + 1500 * k, 0.01)
        return
    best = dino.saved.get("best", 0.0)
    dino.leds.bar(min(my.last / FULL, 1.0), dino.mix("blue", "red", min(my.last / FULL, 1.0)))
    if best > 0:
        dino.leds.dot(min(best / FULL, 1.0), "white", 0.6)
    dino.eye = "green" if my.last > 0 and my.new_best and int(dino.time * 3) % 2 == 0 else "off"
