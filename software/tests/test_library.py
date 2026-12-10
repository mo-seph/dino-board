"""Checks that apply to every behaviour in software/library/: it loads, describes itself, and survives
five minutes of a pretend child doing everything at once. Tests of what each one actually does are in
test_library_*.py beside this file."""
import math
import os
import random

from test_dino import Rig, SOFTWARE, DT
from dino import colour

LIBRARY = os.path.join(SOFTWARE, "library")


def library_files():
    return sorted(f for f in os.listdir(LIBRARY) if f.endswith(".py"))


def library_rig(name, slot=9):
    """A rig with nothing but library/<name>.py, loaded in `slot` and started."""
    rig = Rig(copy_behaviours=False)
    with open(os.path.join(LIBRARY, name + ".py")) as f:
        rig.host.load_source(slot, f.read(), "%02d_%s.py" % (slot, name))
    s = rig.host.slots[slot - 1]
    assert s.error is None, (name, s.error)
    rig.host.select(slot)
    assert rig.host.running, (name, s.error)
    return rig


def test_library_files_describe_themselves():
    names = set()
    for f in library_files():
        assert f == f.lower() and " " not in f, f
        src = open(os.path.join(LIBRARY, f)).read()
        space = {}
        exec(compile(src, f, "exec"), space)
        doc = (space.get("__doc__") or "").strip()
        assert len(doc) >= 60, "%s: say what you do and what it does, at the top" % f
        assert len(doc) <= 600, "%s: the description is too long to read on a phone" % f
        assert ":" in doc.split("\n")[0], "%s: start the description 'Name: ...'" % f
        assert isinstance(space.get("NAME"), str) and 3 <= len(space["NAME"]) <= 24, f
        assert doc.lower().startswith(space["NAME"].lower()), "%s: description should start with its NAME" % f
        assert space["NAME"] not in names, "two behaviours called %s" % space["NAME"]
        names.add(space["NAME"])
        colour.parse(space.get("COLOUR"))
        assert callable(space.get("update")), f
        for banned in ("import time", "sleep(", "while True", "import os", "open("):
            assert banned not in src, "%s uses %r" % (f, banned)


def test_library_survives_random_handling():
    random.seed(2)
    for f in library_files():
        rig = library_rig(f[:-3])
        slot, i, notes = rig.host.current, rig.i, 0
        for frame in range(9000):
            t = frame / 30
            for pad in ("tail", "front_flipper", "rear_flipper"):
                if random.random() < 0.03:
                    i.pads[pad] = not i.pads[pad]
            if random.random() < 0.03:                             # never the snout and the slider together: the menu
                i.pads["snout"] = not i.pads["snout"] and not i.slider_touched
            if random.random() < 0.03:
                i.slider_touched = not i.slider_touched and not i.pads["snout"]
            i.slider_pos = min(max(i.slider_pos + random.uniform(-0.08, 0.08), 0), 1)
            mode = int(t / 20) % 5
            if mode == 0:                                          # turned slowly every way up
                i.accel = (math.sin(t / 3), math.cos(t / 3) * math.cos(t / 7), math.cos(t / 3) * math.sin(t / 7))
            elif mode == 1:                                        # shaken hard
                i.accel = (random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(-3, 3))
            elif mode == 2:                                        # dropped and caught, over and over
                i.accel = (0, 0, 0) if frame % 40 < 12 else (0, 0, 1)
            elif mode == 3:                                        # dead still, flat on a table
                i.accel = (0.0, 0.0, 1.0)
            else:                                                  # standing on its belly, knocked now and then
                i.accel = (0.0, 2.5 if random.random() < 0.02 else 1.0, 0.0)
            i.spin = (0.0, 0.0, 900 * math.sin(t / 11)) if mode != 3 else (0.0, 0.0, 0.0)
            i.temperature, i.humidity = 20 + 25 * math.sin(t / 50), 50 + 50 * math.sin(t / 17)
            i.pressure = 1013 + 3 * math.sin(t / 23)
            i.lux = max(0.0, 5000 * math.sin(t / 13)) if random.random() > 0.01 else 0.0
            ang = t / 9
            i.mag = (30 * math.cos(ang) + 800 * max(math.sin(t / 15), 0), 30 * math.sin(ang), -40)
            i.battery, i.plugged_in = 0.5 + 0.5 * math.sin(t / 60), int(t / 45) % 2 == 0
            rig.hw.tick(random.uniform(0.02, 0.06))
            rig.host.step()
            assert rig.host.running, (f, slot.error)
            assert all(0 <= v <= 255 for p in rig.hw.pixels for v in p), f
        assert rig.host.current is slot, f
        assert len(rig.hw.notes) < 9000 * 0.2, "%s beeps too much: %d notes in five minutes" % (f, len(rig.hw.notes))
        rig.close()


def test_library_index_matches_the_folder():
    import json
    assert json.load(open(os.path.join(LIBRARY, "index.json"))) == library_files()
