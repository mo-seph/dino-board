"""Quick draw: a duel for two. One player rests a finger beside the snout, the other beside the tail:
near the pad, not on it. Wait... when the eye flashes white and it beeps, touch your pad (don't touch
the back while holding the snout: that opens the menu)! First to touch wins the round and their end
lights up (snout red, tail blue). Touch before the flash and you lose the round. First to win 3
rounds wins the duel. Touch a pad to duel again."""
import random

NAME = "Quick draw"
COLOUR = "white"
SNOUT, TAIL = (255, 0, 0), (0, 60, 255)
TO_WIN = 3                       # best of five


def init(dino):
    my = dino.my
    my.tune, my.tune_at = [], 0.0
    new_duel(dino)


def new_duel(dino):
    my = dino.my
    my.wins = [0, 0]
    my.state = "lift"


def play(dino, notes):
    dino.my.tune, dino.my.tune_at = list(notes), dino.time


def tune(dino):
    my = dino.my
    if my.tune and dino.time >= my.tune_at:
        hz, s = my.tune.pop(0)
        dino.tone(hz, s * 0.9)
        my.tune_at = dino.time + s


def result(dino, winner, early):
    my = dino.my
    my.winner, my.early = winner, early
    my.wins[winner] += 1
    my.state, my.until = "result", dino.time + 2.0
    if early:
        play(dino, ((1800, 0.15), (1500, 0.3)))
    else:
        dino.tone(4000 if winner == 0 else 3000, 0.15)


def scores(dino):
    my = dino.my
    for k in range(min(my.wins[0], TO_WIN)):
        dino.leds[k] = dino.mix("off", SNOUT, 0.4)
    for k in range(min(my.wins[1], TO_WIN)):
        dino.leds[17 - k] = dino.mix("off", TAIL, 0.4)


def update(dino):
    my = dino.my
    tune(dino)
    leds = dino.leds
    s, t = dino.snout, dino.tail
    if my.state == "lift":                       # wait until nobody is touching, so nobody can cheat
        leds.clear()
        scores(dino)
        dino.eye = (40, 0, 0)
        if not s.touched and not t.touched:
            my.state, my.draw_at = "wait", dino.time + random.uniform(2, 6)
    elif my.state == "wait":
        leds.clear()
        scores(dino)
        dino.eye = dino.mix("off", "red", 0.1 + 0.2 * dino.wave(1))
        if s.pressed:
            result(dino, 1, True)                # too soon: the other player wins it
        elif t.pressed:
            result(dino, 0, True)
        elif dino.time >= my.draw_at:
            my.state = "draw"
            dino.eye = "white"
            dino.beep(0.25)
    elif my.state == "draw":
        took = dino.time - my.draw_at
        leds.fill((255, 255, 255) if took < 0.1 else "off")
        dino.eye = "white"
        if s.pressed and t.pressed:              # a dead heat: nobody wins it
            my.state, my.until, my.winner = "result", dino.time + 2.0, None
            dino.tone(2500, 0.2)
        elif s.pressed:
            result(dino, 0, False)
        elif t.pressed:
            result(dino, 1, False)
        elif took > 5:                           # nobody drew: try again
            my.state = "lift"
    elif my.state == "result":
        leds.clear()
        if my.winner is None:
            leds[8] = leds[9] = "white"
        else:
            c = SNOUT if my.winner == 0 else TAIL
            on = not my.early or dino.wave(0.4) > 0.5   # a win by a foul blinks
            for i in range(9):
                leds[i if my.winner == 0 else 17 - i] = c if on else "off"
        scores(dino)
        dino.eye = "off"
        if dino.time >= my.until:
            if max(my.wins) >= TO_WIN:
                my.champ = 0 if my.wins[0] >= TO_WIN else 1
                my.state, my.until = "champion", dino.time + 2.0
                play(dino, ((2093, 0.12), (2637, 0.12), (3136, 0.12), (4186, 0.12), (3136, 0.12), (4186, 0.5)))
            else:
                my.state = "lift"
    else:                                        # "champion": the whole back in the winner's colour
        c = SNOUT if my.champ == 0 else TAIL
        leds.fill(dino.mix("off", c, 0.3 + 0.7 * dino.wave(1)))
        dino.eye = c
        if dino.time >= my.until and (s.pressed or t.pressed or dino.front_flipper.pressed
                                      or dino.rear_flipper.pressed):
            new_duel(dino)
