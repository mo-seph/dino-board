"""Shake to charge: shake the dinosaur hard to charge it up. The lights fill from the head like a
battery; stop and it slowly runs down. Fill it right up and the eye flashes, it beeps, and the lights
show how many seconds it took, one light a second. A white light races you at your best speed."""
NAME = "Shake to charge"
COLOUR = "yellow"
RATE = 0.25                      # charge a second when shaken flat out: about five seconds to fill
DRAIN = 0.06                     # charge lost a second when not shaken


def init(dino):
    dino.my.charge = 0.0
    dino.my.start = None         # when this charge began
    dino.my.took = 0.0
    dino.my.show_until = 0.0
    dino.my.tenth = 0


def update(dino):
    my = dino.my
    best = dino.saved.get("best", 0.0)
    if dino.time < my.show_until:                    # showing the result
        flash = dino.time - my.show_until + 4.0 < 1.5 and int(dino.time * 8) % 2 == 0
        dino.eye = "white" if flash else my.result_eye
        secs = min(int(my.took + 0.5), 18)
        dino.leds.bar(secs / 18.0, "cyan")
        if best > 0:
            dino.leds[min(int(best + 0.5), 18) - 1 if best >= 0.5 else 0] = "white"
        if dino.time + dino.dt >= my.show_until:
            my.charge, my.start, my.tenth = 0.0, None, 0
        return
    push = max(dino.shake - 0.1, 0.0)
    if push > 0:
        my.charge += push * RATE * dino.dt
        if my.start is None:
            my.start = dino.time
    else:
        my.charge -= DRAIN * dino.dt
    if my.charge <= 0:
        my.charge, my.start, my.tenth = 0.0, None, 0
    tenth = int(my.charge * 10)
    if tenth > my.tenth:                             # a click for each tenth charged
        dino.tone(2000 + 200 * tenth, 0.02)
    my.tenth = tenth
    if my.charge >= 1 and my.start is not None:
        my.took = dino.time - my.start
        if best == 0 or my.took < best:
            dino.saved["best"] = round(my.took, 2)
            my.result_eye = "green"
            dino.beep(0.5)
        else:
            my.result_eye = "orange"
            dino.beep(0.15)
        my.show_until = dino.time + 4.0
        return
    c = my.charge
    dino.leds.bar(c, dino.mix("red", "yellow", c * 2) if c < 0.5 else dino.mix("yellow", "green", c * 2 - 1))
    if best > 0 and my.start is not None:            # the racer: where your best was by now
        dino.leds.dot(min((dino.time - my.start) / best, 1.0), "white", 0.6)
    dino.eye = "off"
