#!/usr/bin/env python3
"""Write software/board/files.json: the list of files that make up the board's own program, and a
version worked out from their contents. The website reads it to update a board over its cable, and to
tell whether a board is out of date. Run after changing anything in software/board (a test fails if not).

    python3 tools/board_files.py          write the file
    python3 tools/board_files.py --check  say whether it is up to date (exit 1 if not)"""
import hashlib
import json
import os
import sys

BOARD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "software", "board")


def manifest():
    files = ["boot.py", "code.py", "glow.py"] + sorted(
        "dino/" + f for f in os.listdir(os.path.join(BOARD, "dino")) if f.endswith((".py", ".html")))
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode() + b"\0" + open(os.path.join(BOARD, f), "rb").read() + b"\0")
    return {"version": h.hexdigest()[:10], "files": files}


if __name__ == "__main__":
    path, want = os.path.join(BOARD, "files.json"), json.dumps(manifest(), indent=1) + "\n"
    if "--check" in sys.argv:
        ok = os.path.exists(path) and open(path).read() == want
        print("files.json is", "up to date" if ok else "OUT OF DATE: run python3 tools/board_files.py")
        sys.exit(0 if ok else 1)
    open(path, "w").write(want)
    print(want)
