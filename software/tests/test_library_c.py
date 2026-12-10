"""What ten of the library behaviours actually do, the ones that use the world around the board (light,
compass, air pressure, humidity, temperature): guard dino, night light, shadow music, compass, secret
direction, up and down, dragon breath, warm hands, candle, aurora."""
import math
import random

from test_library import library_rig


def lit(rig, above=0):
    return sum(1 for p in rig.hw.pixels if max(p) > above)


def brightest(rig):
    return max(range(18), key=lambda i: sum(rig.hw.pixels[i]))


def facing(rig, degrees):
    """Lying flat, picture side up, nose pointing at this compass direction."""
    a = math.radians(degrees)
    rig.i.accel = (0.0, 0.0, 1.0)
    rig.i.mag = (20 * math.cos(a), -20 * math.sin(a), -43)


def metres(m):
    """The air pressure (hPa) this many metres above sea level: about 0.12 hPa a metre down here."""
    return 1013.25 * (1 - m / 44330.0) ** (1 / 0.1903)


def test_library_guard_dino():
    rig = library_rig("guard_dino")
    try:
        rig.i.lux, rig.i.accel = 274.0, (0.0, 0.0, 1.0)              # flat on a table, by day
        rig.seconds(1)
        my = rig.host.dino.my
        assert my.state == "idle"
        rig.tap("tail")
        assert my.state == "arming" and lit(rig) >= 15                 # the countdown
        rig.seconds(7)
        assert my.state == "armed" and lit(rig) == 0
        for n in range(60):                                           # the afternoon wears on: no alarm
            rig.i.lux = 274.0 * (1 - 0.5 * n / 60)
            rig.seconds(1)
        assert my.state == "armed" and rig.hw.notes[-1][0] < 10
        n = len(rig.hw.notes)
        rig.i.lux = 5.0                                               # a hand over its nose
        rig.seconds(0.5)
        assert my.state == "alarm"
        rig.seconds(1)
        assert any(p[0] > 0 for p in rig.hw.pixels) or rig.hw.eye[0] > 0
        assert len(rig.hw.notes) - n >= 4                             # beeping
        rig.i.pads["tail"] = True                                     # the secret: hold the tail
        rig.seconds(1.2)
        rig.i.pads["tail"] = False
        rig.frames(2)
        assert my.state == "idle"
        rig.i.pads["tail"] = True                                     # arm again, with a long touch: that
        rig.seconds(1.5)                                              # touch arms it and does not disarm it
        rig.i.pads["tail"] = False
        rig.frames(2)
        assert my.state == "arming"
        rig.tap("tail")                                               # a quick touch does not switch it off
        assert my.state == "arming"
        rig.seconds(7)
        assert my.state == "armed"
        rig.i.accel = (0.3, 0.0, 0.95)
        rig.frames(2)
        assert my.state == "alarm"
    finally:
        rig.close()


def test_library_night_light():
    rig = library_rig("night_light")
    try:
        rig.i.lux = 274.0
        rig.seconds(3)
        assert lit(rig) == 0                                          # day: asleep
        rig.i.lux = 20.0                                              # dusk, between the two thresholds
        rig.seconds(5)
        assert lit(rig) == 0
        rig.i.lux = 2.0                                               # dark
        rig.seconds(1)
        assert lit(rig) == 0                                          # not at once ...
        rig.seconds(6)
        assert lit(rig) == 18                                         # ... but soon, and all along
        r, g, b = rig.hw.pixels[9]
        assert r > g > b                                              # warm
        rig.i.lux = 30.0                                              # its own glow on its nose: stays on
        rig.seconds(10)
        assert lit(rig) == 18
        rig.i.slider_touched, rig.i.slider_pos = True, 0.6            # choose blue
        rig.seconds(0.5)
        rig.i.slider_touched = False
        rig.seconds(1)
        r, g, b = rig.hw.pixels[9]
        assert b > r and rig.host.dino.saved["hue"] > 0.5
        rig.tap("tail")                                               # bedtime
        rig.seconds(60)
        a = sum(rig.hw.pixels[9])
        rig.seconds(7 * 60)
        b = sum(rig.hw.pixels[9])
        assert 0 < b < a                                              # fading very slowly
        rig.seconds(8 * 60)
        assert lit(rig) == 0                                          # asleep
        rig.i.lux = 300.0                                             # morning
        rig.seconds(4)
        assert rig.host.dino.my.bed < 0 and not rig.host.dino.my.on
    finally:
        rig.close()


def test_library_shadow_music():
    rig = library_rig("shadow_music")
    try:
        rig.i.lux = 274.0
        rig.seconds(2)
        assert rig.hw.notes == [] and lit(rig) == 0                   # open air: silence
        rig.i.lux = 30.0                                              # a hand some way off
        rig.seconds(1)
        mid_lit, mid_hz = lit(rig), rig.hw.notes[-1][1]
        assert 3 <= mid_lit <= 15
        rig.i.lux = 1.0                                               # right over the nose
        rig.seconds(1)
        assert lit(rig) > mid_lit and rig.hw.notes[-1][1] > mid_hz
        rig.i.lux = 274.0
        rig.seconds(1)
        assert lit(rig) == 0 and rig.hw.hz == 0                       # hand away: quiet
        # a dim room: it scales itself
        rig.i.lux = 15.0
        rig.seconds(70)
        n = len(rig.hw.notes)
        rig.i.lux = 0.5
        rig.seconds(1)
        assert lit(rig) >= 12 and len(rig.hw.notes) > n
        rig.i.lux = 0.0                                               # total darkness for a long time
        rig.seconds(120)
        n = len(rig.hw.notes)
        rig.seconds(5)
        assert len(rig.hw.notes) == n                                 # nothing to play: it rests quietly
    finally:
        rig.close()


def test_library_compass():
    rig = library_rig("compass")
    try:
        facing(rig, 0)
        rig.seconds(2)
        assert sum(rig.hw.eye) > 0 and rig.hw.eye[1] > rig.hw.eye[0]  # green: pointing north
        red = max(range(18), key=lambda i: rig.hw.pixels[i][0] - rig.hw.pixels[i][2])
        assert red in (8, 9)                                          # north in the middle
        facing(rig, 355)                                              # across the 0/360 line: still north
        rig.seconds(1)
        assert rig.hw.eye[1] > 0
        facing(rig, 60)                                               # turned right: north towards the head
        rig.seconds(2)
        assert rig.hw.eye == (0, 0, 0)
        red = max(range(18), key=lambda i: rig.hw.pixels[i][0] - rig.hw.pixels[i][2])
        assert red in (5, 6)
        facing(rig, 300)                                              # turned left: towards the tail
        rig.seconds(2)
        red = max(range(18), key=lambda i: rig.hw.pixels[i][0] - rig.hw.pixels[i][2])
        assert red in (11, 12)
        facing(rig, 0)                                                # south is blue, at the ends
        rig.seconds(2)
        assert rig.hw.pixels[0][2] > 0 or rig.hw.pixels[17][2] > 0
        assert sum(sum(p) for p in rig.hw.pixels) < 18 * 40           # few and dim, for the compass's sake
        rig.i.accel = (0.0, 1.0, 0.0)                                 # stood up: no reading
        rig.frames(2)
        assert lit(rig) == 0
    finally:
        rig.close()


def test_library_secret_direction():
    random.seed(4)
    rig = library_rig("secret_direction")
    try:
        facing(rig, 0)
        rig.seconds(1)
        my = rig.host.dino.my
        secret = my.secret
        assert 80 < abs((secret + 180) % 360 - 180)                   # never where it points already
        far = lit(rig)
        facing(rig, secret + 40)                                      # warmer
        rig.seconds(0.5)
        assert lit(rig) > far and my.found == 0
        rig.seconds(1.5)                                              # close but not there: no find
        assert my.found == 0
        facing(rig, secret + 3)                                       # on it: hold
        rig.seconds(1.5)
        assert my.found == 1 and my.party > 0
        n = len(rig.hw.notes)
        rig.seconds(2)
        assert my.secret != secret and len(rig.hw.notes) > n
        rig.seconds(120)                                              # time is up
        assert my.over and rig.host.dino.saved["best"] == 1
        rig.tap("tail")                                               # again
        assert not my.over and my.found == 0
    finally:
        rig.close()


def test_library_up_and_down():
    rig = library_rig("up_and_down")
    try:
        rig.i.pressure = metres(1.0)                                  # held at the waist
        rig.seconds(1)
        my = rig.host.dino.my
        for n in range(5):                                            # noise of 15 cm: not counted
            rig.i.pressure = metres(1.0 + (0.15 if n % 2 else -0.15))
            rig.seconds(1)
        assert my.count == 0
        for n in range(3):                                            # three squats, half a metre
            rig.i.pressure = metres(0.5)
            rig.seconds(1.5)
            rig.i.pressure = metres(1.0)
            rig.seconds(1.5)
        assert my.count == 3 and lit(rig) == 3 and len(rig.hw.notes) == 3
        for n in range(15):
            rig.i.pressure = metres(0.5)
            rig.seconds(1.5)
            rig.i.pressure = metres(1.0)
            rig.seconds(1.5)
        assert my.count == 18 and my.party > 0                        # the fanfare
        rig.seconds(10)                                               # the minute ends
        assert rig.host.dino.saved["best"] == 18
        rig.tap("tail")
        rig.frames(2)
        assert my.count == 0 and lit(rig) == 1                        # the purple mark: the best is 18
        rig.i.pressure = metres(2.5)                                  # off the floor to above the head
        rig.seconds(2)
        assert my.count == 1
    finally:
        rig.close()


def test_library_dragon_breath():
    random.seed(3)
    rig = library_rig("dragon_breath")
    try:
        rig.i.humidity = 45.0
        rig.seconds(2)
        assert lit(rig) == 1                                          # the pilot light
        rig.i.humidity = 52.0                                         # a little breath
        rig.seconds(1)
        assert 6 <= lit(rig) <= 14 and sum(rig.hw.pixels[17]) > sum(rig.hw.pixels[10])
        assert sum(rig.hw.pixels[0]) == 0                             # from the tail
        my = rig.host.dino.my
        assert not my.roaring
        rig.i.humidity = 70.0                                         # a big one
        rig.seconds(1)
        assert my.roaring and lit(rig) >= 17
        rig.seconds(4)
        rig.i.humidity = 66.0                                         # stopped: falling back
        rig.seconds(1.5)
        assert not my.roaring and my.last >= 4 and rig.host.dino.saved["best"] == my.last
        for n in range(20):                                           # drying slowly
            rig.i.humidity -= 1
            rig.seconds(0.5)
        assert lit(rig) == my.last + 1                                # the roar's seconds, and the pilot
    finally:
        rig.close()


def test_library_warm_hands():
    rig = library_rig("warm_hands")
    try:
        rig.i.temperature = 22.0
        rig.seconds(1)
        assert lit(rig) == 0 and rig.hw.eye[2] > 0                    # blue eye
        rig.i.pads["tail"] = True                                     # pinched: the clock starts
        for n in range(10):
            rig.i.temperature += 0.05
            rig.seconds(1)
        assert 4 <= lit(rig) <= 5
        for n in range(30):
            rig.i.temperature += 0.05
            rig.seconds(1)
        my = rig.host.dino.my
        assert my.won > 30 and rig.host.dino.saved["best"] == my.won  # won, and timed
        assert lit(rig) >= 10                                         # the time, 3 s a light
        rig.tap("front_flipper")                                      # start again from the warm temperature
        rig.seconds(1)
        assert my.won < 0 and lit(rig) == 0
    finally:
        rig.close()


def test_library_candle():
    random.seed(5)
    rig = library_rig("candle")
    try:
        rig.i.lux, rig.i.humidity = 200.0, 50.0
        rig.seconds(2)
        assert 3 <= lit(rig) <= 8 and brightest(rig) in (8, 9)        # a flame in the middle
        rig.i.accel = (0.7, 0.7, 0.0)                                 # nose tipped up: leans to the head
        rig.seconds(1)
        assert brightest(rig) < 7
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.seconds(1)
        my = rig.host.dino.my
        rig.i.humidity = 62.0                                         # a puff
        rig.frames(6)
        assert not my.lit
        rig.seconds(3)
        assert lit(rig, 10) == 0                                      # out: only a faint ember
        rig.tap("front_flipper")                                      # light it again
        rig.seconds(1.5)
        assert my.lit and lit(rig, 10) >= 3
        rig.seconds(3)
        for n in range(20):                                           # a shake puts it out too
            rig.i.accel = (0.0, 3.0, 0.0) if n % 2 else (0.0, -1.0, 0.0)
            rig.frames(1)
        rig.i.accel = (0.0, 1.0, 0.0)
        assert not my.lit
    finally:
        rig.close()


def test_library_aurora():
    rig = library_rig("aurora")
    try:
        rig.i.lux = 274.0
        rig.seconds(2)
        assert lit(rig) >= 12
        before = list(rig.hw.pixels)
        rig.seconds(1)
        assert rig.hw.pixels != before                                # drifting
        my = rig.host.dino.my
        rig.i.accel = (-0.8, 0.6, 0.0)                                # nose down: flows to the head
        rig.seconds(4)
        a = my.phase
        rig.seconds(1)
        assert my.phase < a
        rig.i.accel = (0.8, 0.6, 0.0)
        rig.seconds(4)
        a = my.phase
        rig.seconds(1)
        assert my.phase > a
        rig.i.lux = 2.0                                               # nose covered
        rig.seconds(3)
        assert my.deep > 0.8
        rig.i.tapped = True
        rig.frames(1)
        rig.i.tapped = None
        assert len(my.ripples) == 1
        rig.i.slider_touched, rig.i.slider_pos = True, 0.0            # dimmer
        rig.frames(3)
        rig.i.slider_touched = False
        rig.frames(3)
        assert rig.host.dino.saved["bright"] < 0.1 and rig.host.dino.brightness < 0.1
        assert rig.hw.notes == []                                     # never a sound
    finally:
        rig.close()
