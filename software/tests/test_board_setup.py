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
