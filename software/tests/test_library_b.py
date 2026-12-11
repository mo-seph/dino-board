"""What ten of the library's behaviours actually do: hourglass, back_piano, copy_cat, paint_the_back,
pet_dino, firefly_catch, tug_of_war, light_tennis, quick_draw and binary_counter."""
import os
import random

from test_library import library_rig, LIBRARY


def until(rig, check, seconds=30):
    """Run frames until check() is true; fail if it takes longer than `seconds`."""
    for _ in range(int(seconds * 30)):
        if check():
            return
        rig.frames(1)
    assert check(), "waited %s s" % seconds


def bright(p):
    return sum(p)


def slide(rig, a, b, seconds):
    """A finger along the back from a to b (0 head, 1 tail), then off."""
    n = max(int(seconds * 30), 1)
    rig.i.slider_touched = True
    for k in range(n + 1):
        rig.i.slider_pos = a + (b - a) * k / n
        rig.frames(1)
    rig.i.slider_touched = False
    rig.frames(1)


def touch_back(rig, pos):
    rig.i.slider_touched, rig.i.slider_pos = True, pos
    rig.frames(2)
    rig.i.slider_touched = False
    rig.frames(2)


def hz_since(rig, start):
    return [hz for _, hz in rig.hw.notes[start:]]


# ---- Hourglass -----------------------------------------------------------------------------------------
def test_library_hourglass_trickles_pauses_and_turns():
    rig = library_rig("hourglass")
    try:
        my, px = rig.host.dino.my, lambda: rig.hw.pixels
        rig.i.accel = (0, 0, 1)                                    # lying flat: it shows the time, a light for 10 s
        rig.frames(5)
        assert rig.lit() == 12 and my.lights == 12                 # two minutes
        rig.i.accel = (1, 0, 0)                                    # stood on its nose: the head is the top
        rig.seconds(1)
        assert my.top == "nose" and my.left > 0.99
        top, bottom = sum(bright(p) for p in px()[:9]), sum(bright(p) for p in px()[9:])
        assert top > 4 * bottom
        rig.seconds(59)
        assert 0.47 < my.left < 0.52                               # half way after a minute
        assert bright(px()[17]) > 0 and bright(px()[0]) == 0      # sand piled at the bottom, gone from the top
        rig.i.accel = (0, 0, 1)                                    # lying down pauses it
        rig.seconds(10)
        assert 0.47 < my.left < 0.52
        rig.i.accel = (1, 0, 0)
        notes = len(rig.hw.notes)
        rig.seconds(64)
        assert my.left == 0 and len(rig.hw.notes) >= notes + 3     # ran out: beeping
        rig.i.accel = (-1, 0, 0)                                   # turned over: full again, the tail on top
        rig.seconds(1)
        assert my.top == "tail" and my.left > 0.99 and my.alarm == 0
        assert sum(bright(p) for p in px()[9:]) > 4 * sum(bright(p) for p in px()[:9])
        rig.i.accel = (0, 0, 1)                                    # lie it down and choose fifty seconds
        rig.seconds(0.5)
        touch_back(rig, 4 / 17)
        assert my.lights == 5 and rig.host.dino.saved["lights"] == 5 and rig.lit() == 5
        rig.i.accel = (1, 0, 0)
        rig.seconds(31)
        assert 0.37 < my.left < 0.41                               # 30 s of 50 gone
        notes = len(rig.hw.notes)
        rig.seconds(21)
        assert my.left == 0 and len(rig.hw.notes) > notes          # and it runs out on time
    finally:
        rig.close()


# ---- Back piano ----------------------------------------------------------------------------------------
def test_library_back_piano_plays_the_scale():
    rig = library_rig("back_piano")
    try:
        n = len(rig.hw.notes)
        touch_back(rig, 1.0)                                       # the tail end: C6
        assert [round(h) for h in hz_since(rig, n)] == [1046]
        assert bright(rig.hw.pixels[17]) > 3 * bright(rig.hw.pixels[10])
        r, g, b = rig.hw.pixels[17]
        assert r > g and r > b                                     # C is red
        n = len(rig.hw.notes)
        touch_back(rig, 0.0)                                       # the head end: F8
        assert [round(h) for h in hz_since(rig, n)] == [5588]
        rig.i.pads["front_flipper"] = True                         # an octave up
        rig.frames(1)
        n = len(rig.hw.notes)
        touch_back(rig, 1.0)
        assert [round(h) for h in hz_since(rig, n)] == [2093]
        rig.i.pads["front_flipper"] = False
        rig.i.pads["rear_flipper"] = True                          # an octave down
        rig.frames(1)
        n = len(rig.hw.notes)
        touch_back(rig, 1.0)
        assert [round(h) for h in hz_since(rig, n)] == [523]
        rig.i.pads["rear_flipper"] = False
        n = len(rig.hw.notes)
        rig.tap("tail")                                            # the drum
        assert hz_since(rig, n) == [4000]
        n = len(rig.hw.notes)
        slide(rig, 1.0, 0.0, 1.0)                                  # a run up the scale
        run = hz_since(rig, n)
        assert 8 <= len(run) <= 11 and run == sorted(run)
        n = len(rig.hw.notes)
        rig.i.slider_touched, rig.i.slider_pos = True, 8 / 17      # a resting finger plays once ...
        rig.frames(30)
        for wobble in (8.6, 7.4, 8.5, 7.5):                        # ... and does not stutter as the reading wobbles
            rig.i.slider_pos = wobble / 17
            rig.frames(10)
        assert len(hz_since(rig, n)) == 1
    finally:
        rig.close()


# ---- Copy cat ------------------------------------------------------------------------------------------
PADS = ("snout", "front_flipper", "rear_flipper", "tail")


def test_library_copy_cat_grows_and_ends():
    random.seed(5)
    rig = library_rig("copy_cat")
    try:
        my = rig.host.dino.my
        until(rig, lambda: my.state == "show" and my.step == 0, 5)   # it starts by itself
        rig.frames(2)
        k = my.seq[0]
        patch = ((0, 4), (5, 8), (10, 13), (14, 18))[k]
        assert all(bright(rig.hw.pixels[i]) > 0 for i in range(*patch))
        assert rig.lit() == patch[1] - patch[0]                    # only that pad's patch
        for rnd in range(3):
            until(rig, lambda: my.state == "listen", 20)
            assert rig.hw.eye[1] > 0                               # green: your turn
            for k in list(my.seq):
                rig.tap(PADS[k])
            assert my.state == "well done", my.state
        until(rig, lambda: my.state == "listen", 20)
        assert len(my.seq) == 4
        rig.tap(PADS[(my.seq[0] + 1) % 4])                          # the wrong pad
        assert my.state == "over" and my.score == 3 and rig.host.dino.saved["best"] == 3
        rig.seconds(2)
        assert rig.lit() == 3
        rig.tap("tail")                                            # play again
        assert my.state == "show" and len(my.seq) == 1
    finally:
        rig.close()


# ---- Paint the back ------------------------------------------------------------------------------------
def test_library_paint_the_back_paints_and_keeps_it():
    rig = library_rig("paint_the_back")
    try:
        my = rig.host.dino.my
        rig.tap("front_flipper")                                   # red -> orange
        assert my.brush == 2 and rig.hw.eye[0] > rig.hw.eye[2]
        slide(rig, 0.0, 5 / 17, 0.5)
        assert rig.lit() == 6 and all(rig.hw.pixels[i][0] > rig.hw.pixels[i][2] for i in range(6))
        rig.tap("rear_flipper")                                    # the rubber
        touch_back(rig, 2 / 17)
        assert rig.lit() == 5 and bright(rig.hw.pixels[2]) == 0
        rig.tap("rear_flipper")                                    # back to orange
        assert my.brush == 2 and not my.rubber
        assert rig.host.dino.saved["pic"] == "220222" + "0" * 12
        rig.seconds(6)                                             # long enough for the host to save it
        src = open(os.path.join(LIBRARY, "paint_the_back.py")).read()
        rig.new_host()                                             # switched off and on
        rig.host.load_source(9, src, "09_paint_the_back.py")
        rig.host.select(9)
        rig.frames(2)
        assert rig.lit() == 5 and bright(rig.hw.pixels[2]) == 0
        my = rig.host.dino.my
        random.seed(1)
        before = sorted(my.pic)
        for k in range(20):                                        # shaken: the same paint, jumbled
            rig.i.accel = ((k % 2) * 3 - 1.5, 1, 0)
            rig.frames(1)
        rig.i.accel = (0, 1, 0)
        rig.frames(2)
        assert sorted(my.pic) == before
        rig.i.pads["tail"] = True                                  # hold the tail: wiped clean
        rig.seconds(1.2)
        rig.i.pads["tail"] = False
        rig.seconds(1)
        assert rig.lit() == 0 and rig.host.dino.saved["pic"] == "0" * 18
    finally:
        rig.close()


# ---- Pet dino ------------------------------------------------------------------------------------------
def test_library_pet_dino_moods():
    rig = library_rig("pet_dino")
    try:
        my = rig.host.dino.my
        warm = my.warm
        n = len(rig.hw.notes)
        slide(rig, 0.0, 1.0, 1.0)                                  # stroked head to tail
        assert my.purr > 0 and my.warm > warm
        rig.seconds(1.5)
        assert 1500 in hz_since(rig, n)                            # purring
        slide(rig, 1.0, 0.0, 1.0)                                  # the wrong way
        assert my.bristle > 0 and my.purr == 0
        r, g, b = rig.hw.eye
        assert r > 0 and g == 0 and b == 0
        rig.seconds(2)
        n = len(rig.hw.notes)
        rig.tap("front_flipper")                                   # tickled
        assert my.wriggle > 0
        rig.seconds(0.5)
        assert 4200 in hz_since(rig, n)                            # a giggle
        rig.seconds(25)                                            # left alone
        assert my.alone > 20 and not my.asleep
        rig.seconds(100)
        assert my.asleep and rig.hw.eye == (0, 0, 0)
        rig.tap("rear_flipper")                                    # woken with a start
        assert not my.asleep and rig.hw.eye == (76, 76, 76)
        rig.i.lux = 0                                              # lights out
        rig.seconds(7)
        assert my.asleep
    finally:
        rig.close()


# ---- Firefly catch ---------------------------------------------------------------------------------------
def test_library_firefly_catch():
    random.seed(3)
    rig = library_rig("firefly_catch")
    try:
        my = rig.host.dino.my
        until(rig, lambda: my.fly is not None, 3)
        rig.frames(8)
        assert max(range(18), key=lambda i: bright(rig.hw.pixels[i])) == my.fly
        touch_back(rig, 1.0 if my.fly < 9 else 0.0)                # the wrong place: still there
        assert my.score == 0 and my.fly is not None
        touch_back(rig, (my.fly + 1) / 17)                         # one light out still catches it
        assert my.score == 1 and my.fly is None and my.life < 3
        until(rig, lambda: my.fly is not None, 3)
        touch_back(rig, my.fly / 17)
        assert my.score == 2
        until(rig, lambda: my.state == "over", 20)                 # three get away
        assert my.misses == 3 and rig.host.dino.saved["best"] == 2
        rig.seconds(1.5)
        assert rig.lit() == 2 and rig.hw.pixels[1] == (76, 76, 76)   # two caught; the best is white
        rig.tap("tail")
        assert my.state == "play" and my.score == 0
    finally:
        rig.close()


# ---- Tug of war ----------------------------------------------------------------------------------------
def test_library_tug_of_war():
    rig = library_rig("tug_of_war")
    try:
        my = rig.host.dino.my
        rig.seconds(1.2)
        rig.tap("snout")                                           # starts the round; does not pull
        assert my.state == "pull" and my.pos == 0.5
        for _ in range(3):
            rig.tap("snout")
        assert abs(my.pos - (0.5 - 3 * 0.035)) < 1e-6
        assert max(range(18), key=lambda i: bright(rig.hw.pixels[i])) in (6, 7)
        for _ in range(30):
            rig.tap("tail")
            if my.state != "pull":
                break
        assert my.state == "won" and my.winner == 1 and my.wins == [0, 1]
        rig.seconds(3)
        assert my.state == "ready"
        p = rig.hw.pixels
        assert p[17][2] > 0 and p[17][0] == 0 and bright(p[0]) == 0   # one round won by the tail
    finally:
        rig.close()


# ---- Light tennis ---------------------------------------------------------------------------------------
def test_library_light_tennis():
    rig = library_rig("light_tennis")
    try:
        my = rig.host.dino.my
        until(rig, lambda: my.state == "play", 2)
        assert my.vel > 0                                          # served from the snout
        until(rig, lambda: my.pos >= 0.9, 3)
        rig.tap("tail")                                            # hit back
        assert my.vel < 0 and abs(my.vel) > 0.6 and my.rally == 1
        until(rig, lambda: my.state == "point", 4)                 # the snout misses it
        assert my.score == [0, 1]
        until(rig, lambda: my.state == "play", 3)
        assert my.vel > 0                                          # the snout serves, having missed
        rig.frames(5)
        rig.tap("tail")                                            # far too early
        assert my.score == [1, 1]
        while my.score[0] < 5:                                     # the snout hits each serve; the tail misses
            until(rig, lambda: my.state == "play", 3)
            assert my.vel < 0                                      # the tail serves, having missed
            until(rig, lambda: my.pos <= 0.08, 4)
            rig.tap("snout")
            until(rig, lambda: my.state != "play", 6)
        assert my.score == [5, 1] and my.state == "won"
        assert rig.hw.eye[0] > 0 and rig.hw.eye[2] == 0            # red won
        rig.tap("rear_flipper")                                    # alone, against the wall
        assert my.wall and my.score == [0, 0]
        until(rig, lambda: my.state == "play", 2)
        until(rig, lambda: my.vel < 0, 3)                          # the wall sent it back by itself
        until(rig, lambda: my.pos <= 0.08, 3)
        rig.tap("snout")
        assert my.rally == 1 and my.vel > 0
        until(rig, lambda: my.state == "point", 8)                 # then missed
        assert rig.host.dino.saved["rally"] == 1
    finally:
        rig.close()


# ---- Quick draw ----------------------------------------------------------------------------------------
def test_library_quick_draw():
    random.seed(4)
    rig = library_rig("quick_draw")
    try:
        my = rig.host.dino.my
        rig.frames(2)
        assert my.state == "wait" and 2 <= my.draw_at <= 6.1
        rig.tap("snout")                                           # too soon: the tail wins it
        assert my.state == "result" and my.winner == 1 and my.early and my.wins == [0, 1]
        for _ in range(2):
            until(rig, lambda: my.state == "draw", 10)
            assert rig.hw.eye == (76, 76, 76) and rig.hw.notes[-1][1] == 4000
            rig.tap("tail")
            assert my.state == "result" and my.winner == 1 and not my.early
        p = rig.hw.pixels
        assert p[17][2] > 0 and p[9][2] > 0 and bright(p[8]) == 0  # the tail's half
        assert my.wins == [0, 3]
        rig.seconds(2.5)
        assert my.state == "champion" and rig.hw.eye[2] > rig.hw.eye[0]
        rig.seconds(2)
        rig.tap("snout")
        assert my.state in ("lift", "wait") and my.wins == [0, 0]       # a new duel
    finally:
        rig.close()


# ---- Binary counter --------------------------------------------------------------------------------------
def test_library_binary_counter():
    rig = library_rig("binary_counter")
    try:
        my = rig.host.dino.my

        def lit():
            return "".join("1" if max(p) > 20 else "0" for p in rig.hw.pixels)

        for _ in range(5):
            rig.tap("tail")
        assert my.n == 5 and lit().endswith("000101") and lit().count("1") == 2
        assert sum(1 for p in rig.hw.pixels if max(p) > 0) == 2    # the empty places are dark, not dim
        rig.tap("front_flipper")
        assert my.n == 10 and lit().endswith("001010")
        rig.tap("rear_flipper")
        assert my.n == 9 and rig.host.dino.saved["n"] == 9
        rig.i.pads["tail"] = True                                  # held: it counts on by itself
        rig.seconds(3)
        rig.i.pads["tail"] = False
        rig.frames(1)
        assert my.n > 30
        n = my.n
        rig.i.pads["rear_flipper"] = True                          # one flipper alone does not clear it
        rig.seconds(0.3)
        rig.i.pads["rear_flipper"] = False
        rig.frames(1)
        assert 0 < my.n < n
        rig.i.pads["front_flipper"] = rig.i.pads["rear_flipper"] = True    # both held for a second: back to 0
        rig.seconds(1.2)
        rig.i.pads["front_flipper"] = False                        # letting go one at a time counts nothing
        rig.seconds(1)
        rig.i.pads["rear_flipper"] = False
        rig.frames(1)
        assert my.n == 0 and lit() == "0" * 18
        rig.tap("rear_flipper")                                    # below 0: round to the top, the eye blinks
        assert my.n == (1 << 18) - 1 and lit() == "1" * 18 and my.blink > 0
        rig.tap("tail")                                            # past the top: back to 0
        assert my.n == 0
        rig.seconds(2)
        assert all(max(p) == 0 for p in rig.hw.pixels)             # 0: every light out,
        assert rig.hw.eye[0] == 0 and rig.hw.eye[1] > 0            # and a faint green eye to show it is alive
    finally:
        rig.close()
