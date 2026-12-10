"""Guard dino: put it next to your treasure and touch the tail. It counts down, then goes dark and
watches with one sleepy eye. If anyone moves it, touches it, or a shadow crosses its nose, it flashes
red and beeps. To switch it off, hold the tail again for a whole second: that is your secret."""
import math

NAME = "Guard dino"
COLOUR = "red"
COUNTDOWN = 5                    # seconds to put it down and step away
SETTLE = 1.0                     # seconds after lights-out to learn the room
JUMP = 0.08                      # change in dino.light (0 to 1) that counts as a sudden change: about 2x the lux
MOVED = 0.12                     # g of tilt or knock that counts as being moved
TURNED = 25                      # degrees per second of turning
DISARM = 1.0                     # seconds on the tail
LOUD_FOR = 20                    # seconds of beeping; after that it only flashes


def init(dino):
    my = dino.my
    my.state = "idle"            # idle, arming, armed, alarm
    my.since = 0.0               # seconds in this state
    my.fast = dino.light         # light, smoothed a little (ignores one-frame blips)
    my.slow = dino.light         # light, smoothed a lot: the room
    my.rest = (dino.accel.x, dino.accel.y, dino.accel.z)
    my.caught = 0
    my.lift = False              # the finger that armed it has not let go yet


def go(my, state):
    my.state, my.since = state, 0.0


def update(dino):
    my = dino.my
    my.since += dino.dt
    my.fast += (dino.light - my.fast) * min(dino.dt / 0.15, 1)
    my.slow += (dino.light - my.slow) * min(dino.dt / 20, 1)        # slow daylight changes are followed

    if not dino.tail.touched:
        my.lift = False
    if my.state != "idle" and not my.lift and dino.tail.held >= DISARM:
        go(my, "idle")
        dino.tone(3000, 0.05)
    elif my.state == "idle":
        dino.leds.clear()
        dino.leds.dot(1.0, dino.mix("off", "green", 0.2 + 0.4 * dino.wave(2)), 2)   # "touch my tail"
        dino.eye = (0, 40, 0)
        if dino.tail.pressed:
            go(my, "arming")
            my.lift = True
            dino.beep(0.05)
    elif my.state == "arming":
        left = 1 - my.since / COUNTDOWN
        dino.leds.bar(left, "yellow")
        dino.eye = "yellow"
        if dino.every(1):
            dino.tone(2500, 0.03)
        if my.since >= COUNTDOWN:
            go(my, "armed")
            dino.leds.clear()
    elif my.state == "armed":
        dino.leds.clear()
        dino.eye = (0, 0, 25) if dino.wave(3) > 0.7 else "off"        # a dim, slow blink
        if my.since < SETTLE:                                        # learn the room with the lights out
            my.slow = my.fast
            my.rest = (dino.accel.x, dino.accel.y, dino.accel.z)
        elif alarmed(dino, my) and not (dino.tail.touched and dino.tail.held < DISARM):
            go(my, "alarm")
            my.caught += 1
    else:                                                            # alarm
        on = int(my.since * 6) % 2 == 0
        dino.leds.fill("red" if on else "off")
        dino.eye = "red" if on else "off"
        if my.since < LOUD_FOR and dino.every(0.25):
            dino.tone(4000 if on else 3000, 0.12)


def alarmed(dino, my):
    rx, ry, rz = my.rest
    moved = math.sqrt((dino.accel.x - rx) ** 2 + (dino.accel.y - ry) ** 2 + (dino.accel.z - rz) ** 2)
    turning = abs(dino.spin.x) + abs(dino.spin.y) + abs(dino.spin.z)
    touched = dino.tail.touched or dino.front_flipper.touched or dino.rear_flipper.touched or dino.slider.touched
    return (moved > MOVED or turning > TURNED or dino.tapped or touched
            or abs(my.fast - my.slow) > JUMP)
