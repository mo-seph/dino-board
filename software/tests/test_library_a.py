"""What ten of the library behaviours actually do: comet wand, spirit level, shake to charge, dice, egg and
spoon, statues, spinning top, fish catcher, knock knock, rain stick."""
import random

from test_library import library_rig


def lit(rig, above=0):
    return sum(1 for p in rig.hw.pixels if max(p) > above)


def brightest(rig):
    return max(range(18), key=lambda i: sum(rig.hw.pixels[i]))


def shake(rig, seconds):
    """Shaken hard: the acceleration jumps about every frame."""
    for n in range(int(seconds * 30)):
        rig.i.accel = (0.0, 3.0, 0.0) if n % 2 else (0.0, -1.0, 0.0)
        rig.frames(1)
    rig.i.accel = (0.0, 1.0, 0.0)


def test_library_comet_wand():
    random.seed(1)
    rig = library_rig("comet_wand")
    try:
        rig.seconds(1)
        assert lit(rig) <= 2 and brightest(rig) == 17                # still: one ember, at the tail
        rig.i.spin = (0.0, 0.0, 280.0)                               # swung gently: flung half way along
        rig.seconds(2)
        assert 7 <= brightest(rig) <= 10 and rig.hw.eye[0] > 0
        assert max(rig.hw.pixels[0]) == 0 and max(rig.hw.pixels[11]) > 0     # dark ahead of it, a tail behind
        assert rig.hw.notes == []                                    # and silent
        rig.i.spin = (0.0, -700.0, 0.0)                              # swung hard, either way: out to the nose
        rig.seconds(2)
        assert brightest(rig) <= 1 and lit(rig) >= 6
        assert len(rig.hw.notes) == 1                                # one spark as it gets there
        rig.seconds(4)
        assert len(rig.hw.notes) == 1                                # no hum, however long it is swung
        rig.i.spin = (0.0, 0.0, 0.0)
        rig.seconds(4)
        assert lit(rig) <= 2 and brightest(rig) == 17                # it slides back to an ember
        rig.i.spin = (900.0, 0.0, 0.0)                               # twisted about its own length: nothing is flung
        rig.seconds(2)
        assert lit(rig) <= 2 and brightest(rig) == 17
    finally:
        rig.close()


def test_library_spirit_level():
    rig = library_rig("spirit_level")
    try:
        rig.i.accel = (0.15, 0.99, 0.0)                              # nose up: the bubble goes to the head
        rig.seconds(1)
        assert brightest(rig) <= 3 and rig.hw.eye == (0, 0, 0)
        rig.i.accel = (-0.15, 0.99, 0.0)                              # tail up
        rig.seconds(1)
        assert brightest(rig) >= 14
        assert rig.hw.notes == []
        rig.i.accel = (0.0, 1.0, 0.0)                                # dead level, standing on its belly
        rig.seconds(1)
        assert brightest(rig) in (8, 9) and rig.hw.eye[1] > 0 and rig.hw.eye[0] == 0
        assert len(rig.hw.notes) == 1                                # one soft beep
        rig.seconds(2)
        assert len(rig.hw.notes) == 1
        rig.i.accel = (0.15, 0.0, 0.99)                               # lying flat works the same way
        rig.seconds(1)
        assert brightest(rig) <= 3
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.seconds(1)
        assert brightest(rig) in (8, 9) and len(rig.hw.notes) == 2
        rig.i.accel = (0.05, 0.0, 1.0)                               # a table that is not quite level ...
        rig.i.pads["tail"] = True                                    # ... can be called level
        rig.seconds(2.5)
        rig.i.pads["tail"] = False
        rig.seconds(1)
        assert brightest(rig) in (8, 9) and rig.hw.eye[1] > 0
        assert abs(rig.host.dino.saved["zero"] - 0.05) < 0.005
    finally:
        rig.close()


def test_library_shake_to_charge():
    rig = library_rig("shake_to_charge")
    try:
        shake(rig, 2)
        my = rig.host.dino.my
        assert 0.2 < my.charge < 0.9 and 4 <= lit(rig) <= 16         # filling from the head
        assert brightest(rig) < 9
        charge = my.charge
        rig.seconds(2)
        assert my.charge < charge - 0.05                             # runs down when you stop
        for _ in range(30):
            if my.show_until > rig.host.dino.time:
                break
            shake(rig, 1)
        assert my.show_until > rig.host.dino.time                    # full
        best = rig.host.dino.saved["best"]
        assert 4 < best < 20 and abs(best - my.took) < 0.02
        assert rig.hw.notes[-1][1] == 4000                           # the full beep
        rig.frames(1)
        eyes = set()
        for _ in range(20):
            rig.frames(1)
            eyes.add(rig.hw.eye)
        assert len(eyes) >= 2                                        # the eye flashes
        assert lit(rig) == min(int(my.took + 0.5), 18)              # a light a second
        rig.seconds(4)
        assert my.charge == 0 and lit(rig) == 0                      # ready to go again
    finally:
        rig.close()


def test_library_dice():
    rig = library_rig("dice")
    try:
        rolls = set()
        for seed in range(12):
            random.seed(seed)
            shake(rig, 0.5)
            assert rig.host.dino.my.rolling > 0
            rig.seconds(2)
            my = rig.host.dino.my
            assert 1 <= my.roll <= 6 and lit(rig) == my.roll         # count the lights
            rolls.add(my.roll)
            if my.roll == 6:                                         # the top number: the eye flashes
                eyes = set()
                for _ in range(10):
                    rig.frames(1)
                    eyes.add(rig.hw.eye)
                assert len(eyes) == 2
            else:
                assert rig.hw.eye == (0, 0, 0)
        assert len(rolls) >= 4
        rig.i.slider_touched, rig.i.slider_pos = True, 11 / 17.0     # touch light 12: a dice up to 12
        rig.frames(3)
        rig.i.slider_touched = False
        rig.frames(2)
        assert rig.host.dino.my.size == 12 and rig.host.dino.saved["size"] == 12
        big = 0
        for seed in range(20):
            random.seed(seed)
            rig.tap("tail")                                          # the tail rolls it too
            rig.seconds(2)
            big = max(big, rig.host.dino.my.roll)
            assert lit(rig) == rig.host.dino.my.roll
        assert big > 6
    finally:
        rig.close()


def test_library_egg_and_spoon():
    random.seed(3)
    rig = library_rig("egg_and_spoon")
    try:
        rig.i.accel = (0.0, 0.0, 1.0)                                # flat on a hand
        rig.seconds(1)
        my = rig.host.dino.my
        assert my.state == "ready"
        rig.tap("tail")
        assert my.state == "walk"
        for _ in range(300):                                         # ten seconds, tipping back to keep it in the middle
            rig.i.accel = (max(min((0.5 - my.pos) * 0.6 - my.speed * 0.3, 0.1), -0.1), 0.0, 1.0)
            rig.frames(1)
        assert my.state == "walk" and 6 <= brightest(rig) <= 11
        assert len(rig.hw.notes) >= 3                                # a tick for every light earned: every 3 s
        rig.i.accel = (-0.3, 0.0, 0.95)                              # nose down: it rolls off the head end
        n = 0
        while my.state == "walk" and n < 90:
            rig.frames(1)
            n += 1
        rig.frames(1)
        assert my.state == "cracked"
        assert rig.hw.eye[0] > 0 and rig.hw.eye[1] == 0              # red
        best = rig.host.dino.saved["best"]
        assert 10 < best < 14
        rig.seconds(1.2)
        assert 4 <= lit(rig) <= 5                                    # a light for each three seconds
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.tap("tail")
        rig.tap("tail")
        assert my.state == "walk"
        rig.seconds(1)
        shake(rig, 0.3)                                              # a jolt cracks it
        assert my.state == "cracked"
        assert rig.host.dino.saved["best"] == best                   # not the best
        lasted = []
        for game in range(6):                                        # held perfectly level, it still gets away:
            rig.i.accel = (0.0, 0.0, 1.0)                            # the egg wanders by itself, more and more
            rig.seconds(1.5)
            rig.tap("tail")
            if my.state != "walk":
                rig.tap("tail")
            assert my.state == "walk"
            n = 0
            while my.state == "walk" and n < 30 * 90:
                rig.frames(1)
                n += 1
            lasted.append(n / 30)
        assert max(lasted) < 45 and min(lasted) > 5, lasted          # (it used to sit there for ever)
    finally:
        rig.close()


def test_library_statues():
    random.seed(4)
    rig = library_rig("statues")
    try:
        my = rig.host.dino.my
        rig.seconds(10)
        assert my.state == "dance"                                   # held still, the music waits
        n = 0
        while my.state in ("dance", "warn") and n < 600:              # dancing
            rig.i.accel = (0.1 if n % 2 else -0.1, 1.0, 0.0)
            rig.frames(1)
            n += 1
        assert my.state == "freeze" and rig.hw.eye[0] > 0 and rig.hw.eye[1] == 0
        assert len(rig.hw.notes) >= 5                                # it ticked
        rig.i.accel = (0.0, 1.0, 0.0)                                # stand still
        frozen = list(rig.hw.pixels)
        rig.seconds(1)
        assert rig.hw.pixels == frozen                               # everything stops
        while my.state == "freeze":
            rig.frames(1)
        assert my.state == "dance" and my.round == 1
        n = 0
        while my.state in ("dance", "warn"):
            rig.i.accel = (0.1 if n % 2 else -0.1, 1.0, 0.0)
            rig.frames(1)
            n += 1
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.seconds(1)
        rig.i.accel = (0.6, 0.8, 0.0)                                # moved in the freeze: out
        rig.frames(2)
        assert my.state == "out"
        assert rig.host.dino.saved["best"] == 1
        rig.seconds(2)
        assert lit(rig) == 1
        rig.tap("tail")
        assert my.state == "dance" and my.round == 0
    finally:
        rig.close()


def test_library_spinning_top():
    rig = library_rig("spinning_top")
    try:
        rig.i.accel = (0.0, 0.0, 1.0)
        rig.i.spin = (0.0, 0.0, 720.0)                               # two turns a second, clockwise
        rig.seconds(0.5)
        my = rig.host.dino.my
        a = my.phase
        rig.frames(2)
        assert 0 < (my.phase - a) % 1.0 < 0.5                        # whirling towards the tail
        rig.seconds(2)
        assert 3 <= len(rig.hw.notes) <= 6                           # a tick a turn
        assert 3 <= lit(rig, 20) <= 12
        rig.i.spin = (0.0, 0.0, -720.0)                              # anticlockwise: the other way
        rig.frames(2)
        a = my.phase
        rig.frames(2)
        assert 0 < (a - my.phase) % 1.0 < 0.5
        rig.i.spin = (0.0, 0.0, 0.0)                                 # it stops
        rig.seconds(1.5)
        assert rig.host.dino.saved["best"] == 720
        assert 8 <= lit(rig) <= 10                                   # 720 of 1500: about half the row
        rig.i.spin = (0.0, 0.0, 300.0)                               # a slower spin
        rig.seconds(1)
        rig.i.spin = (0.0, 0.0, 0.0)
        rig.seconds(1.5)
        assert rig.host.dino.saved["best"] == 720
        assert brightest(rig) == 8 or rig.hw.pixels[8] == max(rig.hw.pixels, key=sum)   # the best, in white
        assert 4 <= lit(rig) <= 9
    finally:
        rig.close()


def test_library_fish_catcher():
    random.seed(5)
    rig = library_rig("fish_catcher")
    try:
        my = rig.host.dino.my
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.seconds(1.2)
        assert len(my.fish) == 1
        n = 0
        while my.score < 4 and n < 3000:                             # chase the first fish
            if my.fish:
                rig.i.accel = ((my.fish[0][0] - 0.5) / 2.5, 1.0, 0.0)
            rig.frames(1)
            n += 1
        assert my.score == 4 and my.lives == 3
        assert rig.hw.eye[1] > 0 and rig.hw.eye[0] == 0              # green: three lives
        rig.i.accel = (-0.2, 1.0, 0.0)                               # sulk at the head: the fish get away
        rig.seconds(40)
        assert my.state == "over" and rig.host.dino.saved["best"] == 4
        rig.seconds(2)
        assert lit(rig) == 4
        rig.tap("tail")
        assert my.state == "play" and my.score == 0
    finally:
        rig.close()


def test_library_knock_knock():
    rig = library_rig("knock_knock")
    try:
        gaps = (0, 9, 9, 18, 6)                                      # frames between taps on the tail pad
        for g in gaps:
            rig.frames(g)
            rig.i.pads["tail"] = True
            rig.frames(1)
            rig.i.pads["tail"] = False
        assert lit(rig) == 5                                         # a light for each tap
        heard = len(rig.hw.notes)
        assert heard == 5
        rig.seconds(4)
        played = rig.hw.notes[heard:]
        assert len(played) == 5                                      # played back ...
        times = [t for t, hz in played]
        for k in range(1, 5):                                        # ... in the same rhythm
            assert abs((times[k] - times[k - 1]) * 30 - (gaps[k] + 1)) < 1.5
        rig.tap("front_flipper")                                     # again
        rig.seconds(3)
        assert len(rig.hw.notes) == heard + 10
        rig.i.tapped = True                                          # a knock on the board counts too
        rig.frames(1)
        rig.i.tapped = False
        rig.seconds(3)
        assert len(rig.hw.notes) == heard + 12
        assert rig.host.dino.my.song == [0.0]
    finally:
        rig.close()


def test_library_rain_stick():
    random.seed(6)
    rig = library_rig("rain_stick")
    try:
        my = rig.host.dino.my
        rig.i.accel = (0.0, 1.0, 0.0)                                # level: all in the tail, quiet
        rig.seconds(2)
        assert my.piles == [0, 40] and rig.hw.notes == []
        assert brightest(rig) >= 8
        rig.i.accel = (-0.5, 0.87, 0.0)                              # nose down, 30 degrees
        rig.seconds(1)
        assert my.flying and sum(my.piles) + len(my.flying) == 40
        rig.seconds(8)
        assert my.piles[0] >= 36                                     # poured to the head
        assert len(rig.hw.notes) >= 10                               # pattering
        assert lit(rig) >= 9 and max(rig.hw.pixels[0]) > 0
        quick = []
        rig.i.accel = (0.0, 1.0, 0.0)
        rig.seconds(0.5)
        notes = len(rig.hw.notes)
        rig.seconds(3)
        assert len(rig.hw.notes) == notes                            # level: silence
        rig.i.accel = (1.0, 0.0, 0.0)                                # tail down, steep: quicker
        began = rig.host.dino.time
        while my.piles[1] < 36:
            rig.frames(1)
        quick.append(rig.host.dino.time - began)
        assert quick[0] < 6
    finally:
        rig.close()
