"""Egg and spoon: lay the dinosaur flat on your hand, picture up, and touch the tail to start. Walk
about without dropping the egg: it rolls when you tip, and cracks if it reaches an end, if you jolt
it or tip it over. It soon gets wobbly, and the egg starts to wander by itself. Then the lights show
how long you lasted, one light for 3 seconds; the white light is your best. Touch the tail to go again."""
import random

NAME = "Egg and spoon"
COLOUR = "pink"
EGG = (255, 225, 170)
PER_LIGHT = 3.0                  # seconds shown by each light of the result
HARDER = 8.0                     # seconds for it to get as lively again as it was at the start


def ready(dino):
    dino.my.state = "ready"
    dino.my.pos, dino.my.speed = 0.5, 0.0


def init(dino):
    ready(dino)
    dino.my.lasted = 0.0
    dino.my.tipped = 0.0


def crack(dino):
    my = dino.my
    my.state, my.cracked_at = "cracked", dino.time
    my.lasted = dino.time - my.start
    if my.lasted > dino.saved.get("best", 0.0):
        dino.saved["best"] = round(my.lasted, 1)
    dino.tone(1500, 0.5)


def update(dino):
    my = dino.my
    best = dino.saved.get("best", 0.0)
    if my.state == "ready":
        dino.leds.clear()
        dino.leds[0] = dino.leds[17] = (40, 0, 0)    # the ends of the spoon
        dino.leds.dot(0.5, dino.mix("off", EGG, 0.4 + 0.6 * dino.wave(2)), 0.8)
        dino.eye = "off"
        if dino.tail.pressed:
            my.state, my.start, my.tipped = "walk", dino.time, 0.0
            my.push, my.push_until = 0.0, 0.0
            my.next_tick = dino.time + PER_LIGHT
            dino.beep(0.05)
        return
    if my.state == "cracked":
        since = dino.time - my.cracked_at
        if since < 1.0:                              # red flash
            dino.leds.fill("red" if int(since * 8) % 2 == 0 else "off")
            dino.eye = "red"
        else:
            dino.leds.bar(min(my.lasted / PER_LIGHT, 18) / 18.0, "yellow")
            if best > 0:
                dino.leds[min(int(best / PER_LIGHT), 17)] = "white"
            dino.eye = "off"
            if dino.tail.pressed:
                ready(dino)
        return
    # walking
    t = dino.time - my.start
    twitch = 1.0 + t / HARDER                        # twice as lively after 8 seconds, three times after 16
    if dino.time >= my.push_until:                   # the egg leans one way for a moment, then another
        my.push = random.uniform(-1, 1) * 0.025 * (twitch - 1.0)
        my.push_until = dino.time + random.uniform(0.4, 1.0)
    my.speed += (dino.accel.x + my.push) * 2.0 * twitch * dino.dt
    my.speed *= 0.97
    my.pos += my.speed * dino.dt
    my.tipped = my.tipped + dino.dt if dino.accel.z < 0.5 else 0.0
    jolt = dino.shake > max(0.55 - t / 200.0, 0.3) or dino.tapped
    if my.pos <= 0 or my.pos >= 1 or jolt or my.tipped > 0.3:
        crack(dino)
        return
    if dino.time >= my.next_tick:                    # a tick for every light earned
        my.next_tick += PER_LIGHT
        dino.tone(3000, 0.02)
    dino.leds.clear()
    dino.leds[0] = dino.leds[17] = (40, 0, 0)
    danger = min(abs(my.pos - 0.5) * 2, 1)
    dino.leds.dot(my.pos, dino.mix(EGG, "orange", danger * danger), 0.8)
    dino.eye = dino.mix("off", "yellow", 0.3)
