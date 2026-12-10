"""Statues: hold the dinosaur and dance! While the lights dance and it ticks, keep moving: the music
only plays while you move. When the eye turns orange, get ready; when it turns red everything stops:
FREEZE and keep it still. Move during the freeze and you are out. Every round the freezes get longer
and the warnings shorter. The lights count your rounds; touch the tail to play again."""
import math
import random

NAME = "Statues"
COLOUR = "red"
GRACE = 0.4                      # seconds after "freeze" to stop moving
WOBBLE = 0.15                    # g of change in tilt that counts as moving in a freeze
TWIST = 40.0                     # degrees per second of turning that counts as moving


def dance(dino):
    my = dino.my
    my.state = "dance"
    my.music = random.uniform(3, 8)                  # seconds of moving before the freeze


def init(dino):
    dino.my.round = 0
    dino.my.beat = 0.0
    dance(dino)


def moved(dino):
    a, r, s = dino.accel, dino.my.ref, dino.spin
    off = math.sqrt((a.x - r[0]) ** 2 + (a.y - r[1]) ** 2 + (a.z - r[2]) ** 2)
    turn = math.sqrt(s.x * s.x + s.y * s.y + s.z * s.z)
    return off > WOBBLE or turn > TWIST


def update(dino):
    my = dino.my
    rnd = my.round
    if my.state == "dance":
        if dino.still < 0.5:                         # moving: the music plays
            my.music -= dino.dt
            my.beat += dino.dt * 2.5
            if dino.every(0.4):
                dino.tone(3500, 0.015)
        dino.leds.fade(0.75)
        for k in range(3):
            dino.leds.dot((my.beat * 0.2 + k / 3.0) % 1.0, dino.hsv(my.beat * 0.05 + k / 3.0), 0.8)
        dino.eye = "off"
        if my.music <= 0:
            my.state, my.until = "warn", dino.time + max(1.0 - 0.1 * rnd, 0.3)
    elif my.state == "warn":                         # get ready: the lights keep going, the eye warns
        my.beat += dino.dt * 2.5
        dino.leds.fade(0.75)
        for k in range(3):
            dino.leds.dot((my.beat * 0.2 + k / 3.0) % 1.0, dino.hsv(my.beat * 0.05 + k / 3.0), 0.8)
        dino.eye = "orange"
        if dino.time >= my.until:
            my.state, my.began = "freeze", dino.time
            my.until = dino.time + GRACE + min(2.0 + 0.5 * rnd, 7.0)
            dino.eye = "red"
            dino.tone(2000, 0.15)
    elif my.state == "freeze":                       # lights stay just as they were
        dino.eye = "red"
        if dino.time - my.began < GRACE:
            my.ref = (dino.accel.x, dino.accel.y, dino.accel.z)
        elif moved(dino):
            my.state, my.out_at = "out", dino.time
            if rnd > dino.saved.get("best", 0):
                dino.saved["best"] = rnd
            dino.tone(1500, 0.6)
        elif dino.time >= my.until:
            my.round += 1
            dino.beep(0.1)
            dance(dino)
    else:                                            # out
        if dino.time - my.out_at < 1.0:
            dino.leds.fill("red" if int(dino.time * 8) % 2 == 0 else "off")
        else:
            dino.leds.bar(min(rnd, 18) / 18.0, "cyan")
            best = dino.saved.get("best", 0)
            if best > 0:
                dino.leds[min(best, 18) - 1] = "white"
        dino.eye = "off"
        if dino.tail.pressed:
            my.round = 0
            dino.leds.clear()
            dance(dino)
