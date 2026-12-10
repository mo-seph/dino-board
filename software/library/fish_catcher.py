"""Fish catcher: you are the mosasaur, the orange light. Tip the dinosaur to swim: nose down goes
to the head, tail down to the tail. Blue fish appear and swim away from you; catch them before they
reach an end. Three get away and the game is over and the lights show how many you ate (the white
light is your best). The eye shows your lives. Touch the tail to play again."""
import random

NAME = "Fish catcher"
COLOUR = "cyan"
STEER = 2.5                      # how far a tilt moves you: about 11 degrees reaches an end
LIVES = 3


def new_game(dino):
    my = dino.my
    my.state, my.score, my.lives = "play", 0, LIVES
    my.fish = []                 # each one [position, direction]
    my.next_fish = dino.time + 1.0


def init(dino):
    dino.my.me = 0.5
    new_game(dino)


def update(dino):
    my = dino.my
    best = dino.saved.get("best", 0)
    if my.state == "over":
        dino.leds.clear()
        dino.leds.bar(min(my.score, 18) / 18.0, "cyan")
        if my.score > 18:                            # more than a row: the extra in purple from the head
            for i in range(min(my.score - 18, 18)):
                dino.leds[i] = "purple"
        if best > 0:
            dino.leds[min(best, 18) - 1] = "white"
        dino.eye = "red" if dino.time - my.over_at < 1 else "off"
        if dino.time - my.over_at > 2 and dino.tail.pressed:
            new_game(dino)
        return
    want = min(max(0.5 + dino.accel.x * STEER, 0.0), 1.0)
    my.me += (want - my.me) * min(dino.dt * 5, 1)
    speed = 0.06 + 0.012 * min(my.score, 15)          # the fish get quicker as you eat
    if dino.time >= my.next_fish and len(my.fish) < 3:
        p = random.uniform(0.15, 0.85)
        if abs(p - my.me) < 0.3:                     # not right under your nose
            p = (p + 0.5) % 1.0
            p = min(max(p, 0.15), 0.85)
        my.fish.append([p, 1 if p > my.me else -1])
        my.next_fish = dino.time + max(3.0 - 0.15 * my.score, 1.0)
    keep = []
    for f in my.fish:
        f[0] += f[1] * speed * dino.dt
        if abs(f[0] - my.me) < 0.045:                # caught it
            my.score += 1
            dino.tone(3500, 0.04)
        elif f[0] <= 0 or f[0] >= 1:                 # it got away
            my.lives -= 1
            dino.tone(1500, 0.25)
        else:
            keep.append(f)
    my.fish = keep
    if my.lives <= 0:
        my.state, my.over_at = "over", dino.time
        if my.score > best:
            dino.saved["best"] = my.score
            dino.beep(0.5)
        return
    dino.leds.fade(0.5)
    for f in my.fish:
        dino.leds.dot(f[0], dino.mix("blue", "cyan", dino.wave(0.6)), 0.6)
    dino.leds.dot(my.me, "orange", 1.0)
    dino.eye = ("red", "yellow", "green")[min(max(my.lives, 1), 3) - 1]
