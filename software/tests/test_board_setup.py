"""Settings the website changes over the cable, and the list of files it uses to update a board."""
import json
import os
import subprocess
import sys

from test_dino import Rig, SOFTWARE, with_rig


@with_rig
def test_quiet_setting_silences_everything(rig):
    rig.hw.settings["quiet"] = True
    rig.host.start()
    assert rig.host.quiet and rig.host.status()["quiet"] is True
    for number in range(1, 9):                       # every starting behaviour, handled roughly, and the menu's own beeps
        rig.choose(number)
        for pad in ("tail", "front_flipper", "rear_flipper"):
            rig.tap(pad)
        rig.i.accel = (0.6, 0.8, 0.0)
        rig.seconds(3)
    assert rig.hw.notes == [] and rig.hw.hz == 0


@with_rig
def test_sound_is_on_unless_told_otherwise(rig):
    rig.host.start()
    assert rig.host.quiet is False
    rig.choose(2)                                    # the menu beeps
    assert rig.hw.notes


def test_board_file_list_is_up_to_date():
    tool = os.path.join(os.path.dirname(SOFTWARE), "tools", "board_files.py")
    r = subprocess.run([sys.executable, tool, "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    listed = json.load(open(os.path.join(SOFTWARE, "board", "files.json")))
    assert "dino/host.py" in listed["files"] and "boot.py" in listed["files"] and len(listed["version"]) == 10
    for f in listed["files"]:
        assert os.path.exists(os.path.join(SOFTWARE, "board", f)), f


@with_rig
def test_welcome_rainbow_is_short_colourful_and_ends_dark(rig):
    seen, show = [], rig.hw.show

    def watch(pixels, eye):
        seen.append((list(pixels), eye))
        show(pixels, eye)
    rig.hw.show = watch
    began = rig.hw.now()
    rig.host.welcome()
    assert 0.4 <= rig.hw.now() - began <= 0.8
    fullest = max(seen, key=lambda s: sum(sum(p) for p in s[0]))[0]
    assert all(any(p) for p in fullest)                                  # every light is on at its fullest
    assert len(set(max(range(3), key=lambda c: p[c]) for p in fullest)) == 3     # red, green and blue all lead somewhere
    assert max(max(p) for s in seen for p in s[0]) <= 80                 # gentle: under a third of full
    assert sum(sum(p) for p in fullest) * 0.02 / 255 < 0.5               # well inside what the LED rail can give
    assert not any(any(p) for p in seen[-1][0]) and not any(seen[-1][1])  # and it ends dark
    lit = [sum(1 for p in s[0] if any(p)) for s in seen[:8]]
    assert lit == sorted(lit) and lit[0] < lit[-1]                       # it runs along the back, not all at once


@with_rig
def test_welcome_only_when_asked_for(rig):
    rig.host.start()
    assert rig.hw.now() < 0.01                                           # tests and the simulator start at once
