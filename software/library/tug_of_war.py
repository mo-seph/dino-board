"""Tug of war: for two players. One taps the snout, the other taps the tail, as fast as they can
(don't touch the back while holding the snout: that opens the menu). Every tap pulls the yellow knot
of light a little their way. Drag it all the way to your own end to win: your half lights up in your
colour (snout red, tail blue). The lights at each end count the rounds you have won. When the middle
light blinks, touch any pad to start the next round."""
NAME = "Tug of war"
COLOUR = "red"
STEP = 0.035                     # of the length, for each tap: about 14 taps ahead to win from the middle
SNOUT, TAIL = (255, 0, 0), (0, 60, 255)


def init(dino):
    my = dino.my
    my.wins = [0, 0]             # rounds won by the snout player and the tail player
    my.tune, my.tune_at = [], 0.0
    ready(dino, 1.0)


def ready(dino, pause):
    my = dino.my
    my.state, my.until = "ready", dino.time + pause
    my.pos, my.led = 0.5, 8


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def scores(dino):
    """Rounds won: red lights from the head, blue from the tail."""
    my = dino.my
    for k in range(min(my.wins[0], 6)):
        dino.leds[k] = SNOUT
    for k in range(min(my.wins[1], 6)):
        dino.leds[17 - k] = TAIL


def update(dino):
    my = dino.my
    tune(dino)
    leds = dino.leds
    any_pad = dino.snout.pressed or dino.tail.pressed or dino.front_flipper.pressed or dino.rear_flipper.pressed
    if my.state == "ready":
        leds.clear()
        scores(dino)
        if dino.time >= my.until:
            if dino.wave(0.8) > 0.5:
                leds[8] = leds[9] = (255, 200, 0)
            if any_pad:                          # this touch starts it; it does not pull
                my.state = "pull"
                dino.beep(0.1)
        dino.eye = "off"
    elif my.state == "pull":
        if dino.snout.pressed:
            my.pos -= STEP
        if dino.tail.pressed:
            my.pos += STEP
        led = int(round(min(max(my.pos, 0), 1) * 17))
        if led != my.led:                        # a creak each time the knot moves a light: higher near the ends
            my.led = led
            dino.tone(2000 + 4000 * abs(my.pos - 0.5), 0.03)
        if my.pos <= 0 or my.pos >= 1:
            my.winner = 0 if my.pos <= 0 else 1
            my.wins[my.winner] += 1
            my.state, my.until = "won", dino.time + 2.5
            play(dino, ((2093, 0.12), (2637, 0.12), (3136, 0.12), (4186, 0.4)))
        p = min(max(my.pos, 0), 1)
        for i in range(18):                      # the rope: reddish on the snout's side, bluish on the tail's
            side = SNOUT if i / 17.0 < p else TAIL
            leds[i] = (side[0] * 0.1, side[1] * 0.1, side[2] * 0.1)
        leds.dot(p, (255, 200, 0), 1.5)
        dino.eye = dino.mix(SNOUT, TAIL, p)
    else:                                        # "won": the winner's half flashes in their colour
        c = SNOUT if my.winner == 0 else TAIL
        leds.clear()
        if dino.wave(0.5) > 0.3:
            for i in range(9):
                leds[i if my.winner == 0 else 17 - i] = c
        dino.eye = c
        if dino.time >= my.until:
            ready(dino, 0.5)
