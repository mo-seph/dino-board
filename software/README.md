# Software for the Mosasauraboard

Started 2026-11-26, before the boards arrived. Everything that does not need the real hardware is
written and tested; the one file that talks to the hardware is a draft that has never run.

## What is here

| Where | What |
|---|---|
| `API.md` | What a behaviour can read and control: the `dino` object. Change it here first |
| `IDEAS.md` | What the board can do, for people thinking up behaviours |
| `PROMPT.md` | The page to give an AI model, with an idea, to get a behaviour written |
| `BROKERS.md` | Notes on message services for boards in different places |
| `board/` | Everything that goes on the board's drive |
| `board/dino/` | The library: `colour`, `leds`, `touch`, `core` (the `dino` object), `host` (main loop, menu, errors), `hw_board` (the real hardware) |
| `board/behaviours/` | One file for each light: `NN_name.py`, NN = the number printed beside the LED |
| `board/code.py`, `board/boot.py` | CircuitPython's start-up files |
| `sim/hw_fake.py` | A pretend board, used by the tests and the web simulator |
| `tests/` | `python3 software/tests/run_tests.py` |
| `../web/` | The website: a landing page, the simulator, the write-with-an-AI page, and a documentation page (`docs.html`) that shows `IDEAS.md` and `API.md` as they are in this folder, so editing those files updates the site |

## How it fits together

A behaviour is a file with `init(dino)` and `update(dino)`. The **host** calls `update` about 30 times a
second and does everything else: reads the hardware, runs the menu (hold the snout, slide along the
back), catches a behaviour's errors and blinks its light red, limits the LED current to 0.3 A, stops
sounds when their time is up, and saves what behaviours put in `dino.saved`.

The host reaches the hardware through five calls (`now`, `read`, `show`, `tone` / `quiet`, `sleep`).
`hw_board.Board` answers them on the real board and `hw_fake.FakeHardware` in the tests and the
simulator, so the same library and the same behaviours run in all three places. Keep `board/dino/`
(apart from `hw_board.py`) to plain Python that CircuitPython has: no `typing`, `dataclasses` or
`colorsys`.

## Testing

```bash
python3 software/tests/run_tests.py
```

45 tests, nothing to install. They cover the library, the host (menu, errors with line numbers, the
current limit, saving, a read-only drive), each of the eight behaviours doing its job, twenty minutes of
random handling for each, every code example in `PROMPT.md` and `API.md`, and the Python that the
simulator page runs.

## The simulator

It is live at https://mo-seph.github.io/dino-board/web/sim/ (GitHub Pages serves this repository's top
folder; `.nojekyll` there is what lets it serve `dino/__init__.py`). A push to `main` updates it within
a minute or two.

To run it from a copy on your own computer it needs a web server, because the page fetches the Python
files:

```bash
python3 -m http.server 8765
```

Run that in the repository's top folder and open `http://localhost:8765/web/sim/`. The page loads
Pyodide (Python in the browser) from the jsDelivr network, so it needs the internet the first time.

Seen working on GitHub Pages on 2026-11-26, by the owner and by the assistant (pages load, the
behaviours run). Not tried: a tablet's own movement sensor, which is marked experimental on the page
because browsers disagree about signs.

## Putting it on a board

Not done yet. When the boards arrive, after the checks in `NOTES.md`, "When the boards arrive":

1. Install CircuitPython. The module is an ESP32-S3-MINI-1-N4R2 (4 MB flash, 2 MB PSRAM). The build to
   try first is `generic_esp32s3_supermini`: its status LED is GPIO48, which is the eye, and it claims
   no LED power pin. Avoid the Adafruit Feather ESP32-S3 4 MB / 2 MB build: it drives GPIO21 as its
   LED power pin, and GPIO21 here is the LED rail's switch. (Read from the builds' board files on
   2026-11-26; no build has been tried on this board.)
2. Copy into `/lib` on the drive: `adafruit_bus_device`, `adafruit_register`, `adafruit_mpr121`,
   `adafruit_lsm6ds`, `adafruit_sht4x`, `adafruit_ltr329_ltr303`, `adafruit_bmp5xx`, `adafruit_qmc5883p`.
3. Copy the contents of `software/board/` to the drive.
4. Work through every line marked `CHECK` in `board/dino/hw_board.py`: LED colour order, the signs of
   the three movement directions, the compass against a real one, the slider's ends, the light
   sensor's scale, sleep on a flat battery.
5. Only then delete `KEEP_USB_DRIVE` from the drive (or press "Put it back to normal" on the website's
   behaviours page). The drive is then hidden unless the snout is held at switch-on, and the board can
   save scores and take behaviours from the website.

## The website and the board, over the USB cable

This is the main way to manage a board. The behaviours page (`web/behaviours.html`) is written for
someone who does not program: **Connect to my dinosaur** reads what is on each of the 18 lights (name,
colour, description); the list underneath is every behaviour in `software/library/` and the starting
eight, each with its description, a link to try it in the simulator, and **Put it on my dinosaur** with a
choice of light and colour. The simulator's **Put it on my dinosaur** does the same for code being written:
the same choice of light (showing what the board has on each) and colour, and a question before replacing a
different behaviour. Both pages use the same helpers in `web/board.js` (`COLOURS`, `withColour`, `fileName`,
`same`). The simulator marks a behaviour that differs from its original with a star on its light and a note
by its name; the behaviours page tags one on the board that differs from the list ("changed, or an older
version"), or is not in the list at all ("your own").

**Compass set-up** (behaviours page, under "Looking after the board"): every board's compass chip has its
own offset, as big as the Earth's field, and has to learn it. The board does that by itself whenever it is
rolled about (`dino/core.py`, `Compass`), but the page's **Set up the compass** does it in one go:
`board.compass()` in `web/board.js` runs the same fit on the board while the person rolls it, lights the
back as the directions are covered, stops when five of the board's six directions have been covered and
the answer has settled, and keeps it in `saved/_host.json` where the host looks at start-up. It says so if
the board was not turned, not turned every way, or the readings do not fit (a magnet nearby).

How it works: Web Serial (Chrome or Edge on a computer; not Safari, Firefox or phones). `web/board.js`
stops the board's program, uses CircuitPython's raw REPL to read or write files, and restarts the
program. Nothing extra runs on the board. A behaviour is written as `behaviours/NN_name.py`, replacing
whatever had that number; the colour chosen on the page is written into its `COLOUR =` line.

Three things the page can also do:

- **Sound on or off.** One byte in the chip's non-volatile memory (`microcontroller.nvm[1]`, 1 = quiet),
  read by `hw_board.Board.setting("quiet")`; the host then starts no sound at all, its own menu beeps
  included.
- **Drive mode.** The board either looks after its own files (normal: the page can change it, scores are
  saved) or shows them to the computer as the CIRCUITPY drive (for copying files by hand). The choice is
  `microcontroller.nvm[0]` (1 show, 2 hide), read by `boot.py`, so the page can switch either way and
  then resets the board. If it has never been set, a file called `KEEP_USB_DRIVE` decides, as before.
  Holding the snout while plugging in always shows the drive.
- **Update the board's own program.** `software/board/files.json` lists the program's files with a version
  worked out from their contents (`python3 tools/board_files.py`; a test fails if it is stale). The page
  compares it with `/version.txt` on the board and offers to send the files. The libraries in `/lib` and
  CircuitPython itself are not part of this: those still need drive mode or `esptool`.

`node tools/test_board_js.js` checks `board.js` against `tools/fake_repl.py`, a stand-in for the raw
REPL. `node tools/try_board.js <device> list` runs the same code against a real board from a terminal.
Run on a board on 2026-12-09 with `try_board.js` (list, and a put with the drive hidden; the board's
USB vendor number is 0x303A). `node tools/try_board.js <device> sync` sends the board's own program.
After a reset the board took about 30 seconds to reappear on USB.

## The board's own page, over Wi-Fi

First version, 2026-12-10. `board/dino/net.py` is a very small web server that the host polls once a
frame; `board/dino/page.html` is the page it serves. On the same Wi-Fi, a phone or computer opens
`http://dino.local` (or the board's address) and sees every light with its name and description, can start
one, change one, paste or upload a new one, take one off, and add any behaviour from `software/library/`
(the page fetches those from the website, so that part needs the internet too).

- The network's name and password are kept in the board's `settings.toml` as `DINO_WIFI_NAME` and
  `DINO_WIFI_PASSWORD`; `DINO_NAME` changes `dino` to something else when there are two boards. The
  website's behaviours page has a "Set up Wi-Fi" box that writes them over the USB cable.
- `code.py` joins at start-up if a name is set and the board is on USB power or its cell is above 3.6 V.
  Joining blocks for up to 10 seconds. The eye shows blue for a moment when it is on the network.
- Not from the website itself: a page served over https may not call a plain-http device on the home
  network, which is why the board serves its own page.
- No password on the page: anyone on the same Wi-Fi can change the board's behaviours.
- Wi-Fi stays on while the board is on, which will shorten battery life a lot. Not measured.

The server is tested on a desktop with real web requests (`run_tests.py web`), Python's sockets standing
in for the board's. NOT YET RUN ON A BOARD: the Wi-Fi and mDNS calls in `net.join` are from memory of
CircuitPython's API, and the power question (a Wi-Fi burst on a low cell) is open.

## Not written yet

- Messages between boards (`dino.herd`) and to a phone (`dino.show`, `dino.inbox`). See `BROKERS.md`.
- Sleep: after a while untouched, and waking on movement.
- The motion sensor's own tap and free-fall detectors (the library does not expose them; for now both
  are worked out in `core.py` from the frame-by-frame readings, which is coarser).
