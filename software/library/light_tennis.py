"""Light tennis: for two. One plays the snout, one the tail (don't touch the back while holding the
snout: that opens the menu). A ball of light flies along the back. Tap your pad while it is on the
last three lights at your end to hit it back; too early or too late and the other player gets the
point. It gets faster with every hit. First to 5 wins. Playing alone? Tap the rear flipper: the tail
end becomes a white wall, and you see how long a rally you can keep up."""
NAME = "Light tennis"
COLOUR = "blue"
SNOUT, TAIL = (255, 0, 0), (0, 60, 255)
ZONE = 2.5 / 17                  # the last three lights at each end: where a hit counts
LATE = 0.04                      # a hit just past the end still counts
FIRST, FASTEST = 0.6, 1.6        # lengths per second
FASTER = 1.1                     # each hit
WIN = 5


def init(dino):
    my = dino.my
    my.wall = False
    my.tune, my.tune_at = [], 0.0
    best = dino.saved.get("rally", 0)
    my.best = best if isinstance(best, int) else 0
    new_match(dino)


def new_match(dino):
    my = dino.my
    my.score = [0, 0]
    my.rally = 0
    serve(dino, 0, 1.0)


def serve(dino, who, pause):
    """The ball waits at `who`'s end (0 snout, 1 tail), then flies off."""
    my = dino.my
    my.state, my.until = "serve", dino.time + pause
    my.server = 0 if my.wall else who
    my.pos = 0.0 if my.server == 0 else 1.0
    my.vel = FIRST if my.server == 0 else -FIRST
    my.rally = 0


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def point(dino, to):
    """The point goes to player `to`. Alone against the wall, a miss ends the rally."""
    my = dino.my
    my.loser = 1 - to
    if my.wall:
        if my.rally > my.best:
            my.best = my.rally
            dino.saved["rally"] = my.rally
            play(dino, ((3136, 0.1), (4186, 0.3)))
        else:
            dino.tone(1500, 0.3)
        my.state, my.until, my.shown = "point", dino.time + 2.0, my.rally
        return
    my.score[to] += 1
    my.state, my.until, my.shown = "point", dino.time + 1.5, None
    if my.score[to] >= WIN:
        my.state, my.until, my.winner = "won", dino.time + 2.0, to
        play(dino, ((2093, 0.12), (2637, 0.12), (3136, 0.12), (4186, 0.4)))
    else:
        dino.tone(1500, 0.3)


def hit(dino, me):
    """Player `me` (0 snout, 1 tail) tapped their pad."""
    my = dino.my
    coming = my.vel < 0 if me == 0 else my.vel > 0
    if not coming:
        return                                   # the ball is going away: no harm done
    dist = my.pos if me == 0 else 1 - my.pos
    if dist <= ZONE:
        speed = min(abs(my.vel) * FASTER, FASTEST)
        my.vel = speed if me == 0 else -speed
        my.rally += 1
        dino.tone(4000 if me == 0 else 3000, 0.04)
    else:
        point(dino, 1 - me)                      # too early


def update(dino):
    my = dino.my
    tune(dino)
    leds = dino.leds
    if dino.rear_flipper.pressed:
        my.wall = not my.wall
        dino.tone(3000 if my.wall else 2000, 0.1)
        new_match(dino)
    if my.state == "serve":
        if dino.time >= my.until:
            my.state = "play"
    elif my.state == "play":
        my.pos += my.vel * dino.dt
        if dino.snout.pressed:
            hit(dino, 0)
        if my.state == "play" and dino.tail.pressed and not my.wall:
            hit(dino, 1)
        if my.state == "play":
            if my.wall and my.pos >= 1:          # the wall sends it straight back
                my.pos, my.vel = 2 - my.pos, -abs(my.vel)
                dino.beep(0.02)
            elif my.pos < -LATE:
                point(dino, 1)                   # too late
            elif my.pos > 1 + LATE:
                point(dino, 0)
    elif my.state == "point":
        if dino.time >= my.until:
            serve(dino, my.loser, 0.8)     # the one who missed serves
    elif dino.time >= my.until and (dino.snout.pressed or dino.tail.pressed):   # "won"
        new_match(dino)

    if my.state in ("serve", "play"):
        leds.fade(0.55)                          # the ball leaves a short trail
        for k in range(3):                       # the hitting places, faintly
            leds[k] = dino.mix(leds[k], SNOUT, 0.08)
            leds[17 - k] = dino.mix(leds[17 - k], (255, 255, 255) if my.wall else TAIL, 0.08)
        if my.wall:
            leds[17] = (120, 120, 120)
        if my.state == "play" or dino.wave(0.4) > 0.5:
            leds.dot(my.pos, (255, 230, 120))
        dino.eye = (40, 40, 40) if my.wall else (SNOUT if my.vel < 0 else TAIL)
    elif my.state == "point":
        leds.clear()
        if my.shown is not None:                 # alone: the rally, one light for each hit
            leds.bar(min(my.shown, 18) / 18, "green")
            if 0 < my.best <= 18:
                leds[my.best - 1] = "white"
        else:
            for k in range(my.score[0]):
                leds[k] = SNOUT
            for k in range(my.score[1]):
                leds[17 - k] = TAIL
        dino.eye = "off"
    else:
        c = SNOUT if my.winner == 0 else TAIL
        leds.fill(c if dino.wave(0.6) > 0.3 else "off")
        dino.eye = c
