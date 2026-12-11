"""What the seven experiments added on 2026-12-11 actually do: light meter, pendulum, G-force meter, heat
recorder, earthquake detector, angle finder, step counter."""
import math

from test_library import library_rig


def lit(rig, above=0):
    return sum(1 for p in rig.hw.pixels if max(p) > above)


def test_library_light_meter():
    rig = library_rig("light_meter")
    try:
        rig.i.lux = 0.0
        rig.seconds(2)
        rig.tap("tail")                                              # forget how bright it was at the start
        assert lit(rig) == 1 and rig.hw.eye == (0, 0, 0)             # dark: one faint light says it is working
        rig.i.lux = 300.0                                            # a room
        rig.seconds(2)
        room = lit(rig)
        assert 9 <= room <= 11
        rig.i.lux = 600.0                                            # twice as bright: about one more light
        rig.seconds(2)
        assert lit(rig) - room in (1, 2)
        rig.i.lux = 20000.0                                          # out of doors
        rig.seconds(2)
        assert lit(rig) >= 17
        rig.i.lux = 5.0                                              # a finger over it
        rig.seconds(2)
        short = [i for i, p in enumerate(rig.hw.pixels) if max(p) > 0]
        assert short[:3] == [0, 1, 2] and short[-1] >= 16 and len(short) <= 6   # a short bar, and the brightest marked
        r, g, b = rig.hw.pixels[short[-1]]
        assert r == g == b                                           # in white
        rig.tap("tail")                                              # forget it
        assert lit(rig) <= 4
    finally:
        rig.close()


def swing(rig, seconds, period, size=120.0, axis=1):
    for _ in range(int(seconds * 30)):
        spin = [0.0, 0.0, 0.0]
        spin[axis] = size * math.sin(2 * math.pi * rig.host.dino.time / period)
        rig.i.spin = tuple(spin)
        rig.frames(1)


def test_library_pendulum():
    rig = library_rig("pendulum")
    try:
        my = rig.host.dino.my
        rig.i.spin = (1.5, -4.0, 1.3)                                # hanging still: the gyroscope is never quite at 0
        rig.seconds(3)
        assert lit(rig) == 0 and rig.hw.notes == []
        swing(rig, 10, 1.2)
        assert abs(my.period - 1.2) < 0.07 and lit(rig) == 12        # a light for each tenth of a second
        assert 7 <= len(rig.hw.notes) <= 9                           # one tick for each swing there and back
        swing(rig, 8, 1.2, size=300.0)                               # a bigger swing: the same time
        assert abs(my.period - 1.2) < 0.07
        swing(rig, 8, 0.8, axis=2)                                   # a shorter string, swinging another way
        assert abs(my.period - 0.8) < 0.07 and lit(rig) == 8
        rig.i.spin = (0.0, 0.0, 0.0)                                 # stopped: the time stays up, dimmer
        bright = sum(rig.hw.pixels[0])
        rig.seconds(4)
        assert lit(rig) == 8 and 0 < sum(rig.hw.pixels[0]) < bright
    finally:
        rig.close()


def test_library_g_force():
    rig = library_rig("g_force")
    try:
        rig.seconds(1)
        assert lit(rig) == 6 and rig.hw.eye == (0, 0, 0)             # 1 g: six lights
        rig.i.accel = (0.0, 2.0, 0.0)                                # pushed twice as hard
        rig.frames(2)
        assert lit(rig) == 12
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.seconds(1)
        assert lit(rig) == 7 and rig.hw.pixels[11][0] == rig.hw.pixels[11][2] > 0   # six, and a white mark at the most
        rig.i.accel = (0.0, 0.03, 0.0)                               # falling: weightless
        rig.seconds(0.5)
        assert lit(rig) == 2 and sum(rig.hw.eye) > 0                 # next to nothing (and the mark), eye lit
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.tap("tail")
        rig.seconds(1)
        assert lit(rig) == 6                                         # the mark is forgotten
        rig.i.accel = (3.5, 0.0, 0.0)                                # off the scale: full, never an error
        rig.frames(2)
        assert lit(rig) == 18
    finally:
        rig.close()


def test_library_heat_recorder():
    rig = library_rig("heat_recorder")
    try:
        hue = lambda i: max(range(3), key=lambda c: rig.hw.pixels[i][c])     # 0 red, 1 green, 2 blue
        rig.i.temperature = 20.0
        rig.tap("tail")                                              # start here
        rig.seconds(11)
        assert [i for i in range(17) if max(rig.hw.pixels[i]) > 0] == [15, 16]   # two readings so far, at the tail end
        assert hue(15) == hue(16) == 1                               # green: as it was at the start
        rig.i.temperature = 26.0                                     # pinched
        rig.seconds(1)
        assert hue(17) == 0 and hue(16) == 1                         # "now" is red at once
        rig.seconds(5)
        assert hue(16) == 0 and hue(15) == 1 and hue(14) == 1        # and the record follows, shuffling along
        rig.i.temperature = 14.0                                     # chilled
        rig.seconds(6)
        assert hue(16) == 2 and hue(15) == 0
        rig.tap("front_flipper")                                     # slow: a light a minute, starting again
        assert lit(rig) == 1 and rig.hw.eye[2] > 0
        rig.seconds(59)
        assert lit(rig) == 1
        rig.seconds(2)
        assert lit(rig) == 2
    finally:
        rig.close()


def test_library_earthquake():
    rig = library_rig("earthquake")
    try:
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.seconds(1)
        for n in range(90):                                          # lying still: only the sensor's own jitter
            rig.i.accel = (0.002 * (n % 3 - 1), 0.002 * (n % 2), 1.0)
            rig.frames(1)
        assert lit(rig) == 0 and rig.hw.eye == (0, 0, 0)
        rig.i.accel = (0.0, 0.0, 1.03)                               # a small thump on the table
        rig.frames(1)
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.frames(2)
        r, g, b = rig.hw.pixels[17]
        assert g > r and g > 0                                       # green, at the tail
        rig.seconds(1)
        marks = [i for i, p in enumerate(rig.hw.pixels) if max(p) > 0]
        assert 1 <= len(marks) <= 2 and all(10 <= m <= 13 for m in marks)    # sliding towards the head, 5 lights a second
        rig.seconds(3)
        assert lit(rig) == 0 and rig.hw.eye[1] > 0                   # gone off the end; the eye remembers
        rig.i.accel = (0.4, 0.3, 1.3)                                # a big one
        rig.frames(1)
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.frames(2)
        assert rig.hw.pixels[17][0] > rig.hw.pixels[17][1] and rig.hw.eye[0] > rig.hw.eye[1]   # red
        rig.i.pads["tail"] = True                                    # forget: and the touch itself is not a quake
        rig.i.accel = (0.02, 0.0, 1.0)
        rig.frames(3)
        rig.i.pads["tail"] = False
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.seconds(1)
        assert rig.hw.eye == (0, 0, 0)
    finally:
        rig.close()


def test_library_angle_finder():
    rig = library_rig("angle_finder")
    try:
        tip = lambda degrees: (math.sin(math.radians(degrees)), math.cos(math.radians(degrees)), 0.0)
        rig.i.accel = tip(0)
        rig.seconds(2)
        assert lit(rig) == 0 and rig.hw.eye[1] > 0                   # level: green eye
        rig.i.accel = tip(30)                                        # nose up 30 degrees: six green lights
        rig.seconds(2)
        assert lit(rig) == 6 and rig.hw.pixels[0][1] > 0 and rig.hw.pixels[0][2] == 0 and rig.hw.eye == (0, 0, 0)
        rig.i.accel = tip(45)
        rig.seconds(2)
        assert lit(rig) == 9 and min(rig.hw.eye) > 0 and len(rig.hw.notes) == 1   # 45: white eye, one beep
        rig.i.accel = tip(-20)                                       # nose down: blue
        rig.seconds(2)
        assert lit(rig) == 4 and rig.hw.pixels[0][2] > 0 and rig.hw.pixels[0][1] == 0
        rig.i.accel = (math.sin(math.radians(30)), 0.0, math.cos(math.radians(30)))   # lying on its side on the slope: the same
        rig.seconds(2)
        assert lit(rig) == 6
        rig.i.accel = (1.0, 0.0, 0.0)                                # straight up: 90, the whole back
        rig.seconds(2)
        assert lit(rig) == 18
    finally:
        rig.close()


def walk(rig, steps, pace=0.5):
    for _ in range(steps):
        rig.i.accel = (0.0, 1.6, 0.0)                                # the foot lands
        rig.frames(3)
        rig.i.accel = (0.0, 0.9, 0.0)
        rig.frames(int(pace * 30) - 3)


def test_library_step_counter():
    rig = library_rig("step_counter")
    try:
        my = rig.host.dino.my
        rig.seconds(2)
        assert my.steps == 0 and lit(rig) == 0                       # standing still counts nothing
        walk(rig, 34)
        assert my.steps == 34
        green = [i for i, p in enumerate(rig.hw.pixels) if p[1] > 0 and p[0] == 0]
        yellow = [i for i, p in enumerate(rig.hw.pixels) if p[0] > 0 and p[1] > 0]
        assert green == [0, 1, 2] and yellow == [14, 15, 16, 17]     # three tens at the head, four ones at the tail
        assert len(rig.hw.notes) == 3                                # a blip at 10, 20 and 30
        walk(rig, 20, pace=0.34)                                     # running
        assert my.steps == 54
        rig.i.accel = (0.0, 1.0, 0.0)
        for n in range(60):                                          # carried smoothly, or tilted: no steps
            rig.i.accel = (0.3 * math.sin(n / 10), 1.0, 0.1)
            rig.frames(1)
        assert my.steps == 54
        walk(rig, 46)
        assert my.steps == 0 and my.cheer > 0                        # a hundred: a cheer, and round again
        walk(rig, 3)
        rig.i.pads["tail"] = True
        rig.seconds(1.2)
        rig.i.pads["tail"] = False
        rig.frames(1)
        assert my.steps == 0
    finally:
        rig.close()
