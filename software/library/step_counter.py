"""Step counter: hold the dinosaur and walk. It counts your steps: yellow lights at the tail end
are ones, green lights at the head end are tens, so 3 green and 4 yellow is 34. At 100 it cheers and
starts again. Hold the tail for a second to go back to 0. How many steps across your room? Measure
ten steps with a tape, work out how long one step is, and you can measure anything by walking."""
import math

NAME = "Step counter"
COLOUR = "yellow"
UP, DOWN = 1.2, 1.05             # a step: the push goes over UP (in g), after being under DOWN
APART = 0.28                     # seconds, at least, between two steps


def init(dino):
    my = dino.my
    my.steps = 0
    my.push = 1.0                # how hard it is being pushed, in g, smoothed a little
    my.ready = True              # it has been under DOWN since the last step
    my.since = 1.0               # seconds since the last step
    my.cheer = 0.0
    my.cleared = False


def update(dino):
    my = dino.my
    a = dino.accel
    g = math.sqrt(a.x * a.x + a.y * a.y + a.z * a.z)
    my.push += (g - my.push) * min(dino.dt / 0.06, 1)
    my.since += dino.dt
    if my.push < DOWN:
        my.ready = True
    elif my.push > UP and my.ready and my.since > APART:
        my.ready, my.since = False, 0.0
        my.steps += 1
        if my.steps >= 100:
            my.steps, my.cheer = 0, 1.5
            dino.beep(0.4)
        elif my.steps % 10 == 0:
            dino.tone(3000, 0.04)                    # a blip for every ten
    if dino.tail.held > 1 and not my.cleared:
        my.steps, my.cleared = 0, True
        dino.tone(2000, 0.1)
    if not dino.tail.touched:
        my.cleared = False
    if my.cheer > 0:
        my.cheer -= dino.dt
        for i in range(18):
            dino.leds[i] = dino.hsv(i / 18.0 + dino.time, 1, 0.8)
        dino.eye = "white"
        return
    tens, ones = my.steps // 10, my.steps % 10
    for i in range(9):
        dino.leds[i] = "green" if i < tens else "off"            # tens, from the head
        dino.leds[17 - i] = "yellow" if i < ones else "off"      # ones, from the tail
    dino.eye = "white" if my.since < 0.1 else "off"              # a blink for each step
