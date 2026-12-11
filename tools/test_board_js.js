#!/usr/bin/env node
// Checks web/board.js against tools/fake_repl.py (a stand-in for the board's raw REPL) in a scratch folder.
const fs = require("fs"), os = require("os"), path = require("path"), assert = require("assert"), { spawn } = require("child_process");
const DinoBoard = require(path.join(__dirname, "..", "web", "board.js"));
const root = fs.mkdtempSync(path.join(os.tmpdir(), "dino-")), dir = path.join(root, "behaviours"), saved = path.join(root, "saved");
const src = path.join(__dirname, "..", "software", "board", "behaviours");
fs.mkdirSync(dir);
for (const f of fs.readdirSync(src)) fs.copyFileSync(path.join(src, f), path.join(dir, f));
const py = spawn("python3", ["-u", path.join(__dirname, "fake_repl.py")], {stdio: ["pipe", "pipe", "inherit"]});
const board = new DinoBoard(async b => { py.stdin.write(Buffer.from(b)); }, {behaviours: dir, saved});
py.stdout.on("data", d => board.feed(d));
(async () => {
  const files = await board.list();
  assert.strictEqual(files.length, 8);
  for (const f of files) assert.strictEqual(f.source, fs.readFileSync(path.join(src, f.file), "utf8"), f.file);
  const d = DinoBoard.describe(files[2].source, files[2].file);
  assert.strictEqual(d.name, "Jump height"); assert.strictEqual(d.colour, "yellow"); assert.ok(d.about.startsWith("Jump height: hold the dinosaur and jump") && d.about.includes("\n"));
  const text = '"""Snow: café ☃ test."""\nNAME = "Snow"\nCOLOUR = (10, 20, 255)\n\ndef update(dino):\n    pass\n' + "# padding\n".repeat(300);
  assert.strictEqual(await board.put(3, "my snow!.py", text), "03_my_snow_.py");                 // replaces 03_jump_height.py
  assert.deepStrictEqual(fs.readdirSync(dir).filter(f => f.startsWith("03")), ["03_my_snow_.py"]);
  assert.strictEqual(fs.readFileSync(path.join(dir, "03_my_snow_.py"), "utf8"), text);
  assert.strictEqual(fs.readFileSync(path.join(saved, "_host.json"), "utf8"), '{"slot": 3}');
  assert.ok(!fs.existsSync(path.join(dir, "_upload.tmp")));
  assert.strictEqual(await board.put(12, "12_snow.py", text), "12_snow.py");
  const again = await board.list();
  assert.strictEqual(again.length, 9); assert.strictEqual(again.find(f => f.number === 3).source, text);
  assert.strictEqual(DinoBoard.describe(text).colour, "rgb(10,20,255)");
  const toml = path.join(root, "settings.toml");
  fs.writeFileSync(toml, '# mine\nOTHER = 1\nDINO_WIFI_NAME = "old"\nDINO_WIFI_PASSWORD = "old"\n');
  board.readFile = (orig => p => orig.call(board, p === "/settings.toml" ? toml : p))(board.readFile);
  board.writeFile = (orig => (p, t) => orig.call(board, p === "/settings.toml" ? toml : p, t))(board.writeFile);
  assert.strictEqual(await board.wifi('My "home" net\\5G', 'p@ss "word"\\', "Rex 2!"), "rex2");
  assert.strictEqual(fs.readFileSync(toml, "utf8"), '# mine\nOTHER = 1\nDINO_WIFI_NAME = "My \\"home\\" net\\\\5G"\nDINO_WIFI_PASSWORD = "p@ss \\"word\\"\\\\"\nDINO_NAME = "rex2"\n');
  await board.wifi("", "", "");
  assert.strictEqual(fs.readFileSync(toml, "utf8"), "# mine\nOTHER = 1\n");
  let info = await board.info();
  assert.deepStrictEqual(info, {writable: true, drive: 0, quiet: false, version: ""});
  await board.sound(false); await board.drive(true);
  info = await board.info(); assert.strictEqual(info.quiet, true); assert.strictEqual(info.drive, 1);
  await board.sound(true); await board.drive(false);
  info = await board.info(); assert.strictEqual(info.quiet, false); assert.strictEqual(info.drive, 2);
  await board.remove(12); assert.ok(!fs.existsSync(path.join(dir, "12_snow.py")));
  // Setting up the compass: a pretend board that plays back a real one being rolled about (software/tests/data/tumble.txt:
  // seconds, accel, spin, compass), with a clock that moves a frame for every reading so that nothing waits.
  const pretend = (how) => board.exec(`
import sys, types, time
sys.path.insert(0, ${JSON.stringify(path.join(__dirname, "..", "software", "board"))})
_rows = [[float(v) for v in l.split()] for l in open(${JSON.stringify(path.join(__dirname, "..", "software", "tests", "data", "tumble.txt"))}) if l.strip() and l[0] != "#"]
_clock, _shown = [0.0], []
time.monotonic, time.sleep = (lambda: _clock[0]), (lambda s: None)
class Board:
    compass_start = (0.0, 0.0, 0.0)
    def __init__(self):
        self.compass, self.at = True, 0
    def read(self, r):
        row = _rows[min(self.at, len(_rows) - 1)]
        self.at += 1
        _clock[0] += 1 / 34.8
        r.spin, r.mag = tuple(row[4:7]), tuple(row[7:10])
        ${how}
    def show(self, pixels, eye):
        _shown.append((sum(1 for p in pixels if any(p)), eye))
sys.modules["dino.hw_board"] = types.SimpleNamespace(Board=Board)
try:
    del _hw
except NameError:
    pass
`);
  fs.writeFileSync(path.join(saved, "_host.json"), '{"slot": 3}');
  assert.strictEqual(await board.compassKept(), null);
  await pretend("pass");
  const steps = [];
  let c = await board.compass(r => steps.push(r));
  assert.ok(c.ok && c.seen >= 5 && c.n >= 120 && c.err <= 4, JSON.stringify(c));
  assert.ok(Math.abs(c.strength - 46.9) < 3 && Math.hypot(c.centre[0] + 28.5, c.centre[1] - 26.2, c.centre[2] + 2.5) < 5, JSON.stringify(c));   // what the whole recording gives
  assert.ok(steps.length > 10 && steps[0].seen === 0 && steps[0].n === 0, "it lay still for the first nine seconds");
  const kept = JSON.parse(fs.readFileSync(path.join(saved, "_host.json"), "utf8"));
  assert.strictEqual(kept.slot, 3); assert.deepStrictEqual(kept.compass, [...c.centre, c.strength]);
  assert.deepStrictEqual(await board.compassKept(), {strength: c.strength});
  assert.strictEqual((await board.exec("print(_shown[-1], max(n for n, e in _shown))")).trim().startsWith("(0, (0, 0, 0))"), true, "lights out at the end");
  await pretend("r.spin = (1.5, -4.0, 1.3)");                                   // lying still
  c = await board.compass(null, 0.4);
  assert.ok(!c.ok && c.why === "still", JSON.stringify(c));
  await pretend("r.mag = (r.mag[0] + 60 * ((self.at // 40) % 2), r.mag[1], r.mag[2] - 45 * ((self.at // 55) % 2))");   // a magnet coming and going
  c = await board.compass(null, 1.5);
  assert.ok(!c.ok && c.why === "magnet", JSON.stringify(c));
  await pretend("import math; a = self.at / 20; r.spin = (90.0, 0.0, 0.0); r.mag = (-28.5 + 9, 26.2 + 46 * math.cos(a), -2.5 + 46 * math.sin(a))");   // only ever rolled about its own length
  c = await board.compass(null, 1.5);
  assert.ok(!c.ok && c.seen === 4 && c.why === "part", JSON.stringify(c));
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(path.join(saved, "_host.json"), "utf8")), kept, "a failed go changes nothing");
  await assert.rejects(board.exec("1/0"), e => e.code === "python" && /ZeroDivisionError/.test(e.message));
  assert.strictEqual(await board.restart(), true, "the board must say it is restarting, and not come back to the raw prompt");
  // the helpers the behaviours page and the simulator share
  {
    const src = '"""Glow: it glows."""\nNAME = "Glow"\nCOLOUR = "white"\n\ndef update(dino):\n    dino.leds.fill("white")\n';
    assert.ok(DinoBoard.withColour(src, "pink").includes('NAME = "Glow"\nCOLOUR = "pink"\n'));
    assert.ok(DinoBoard.withColour(src.replace('COLOUR = "white"\n', ""), "pink").includes('NAME = "Glow"\nCOLOUR = "pink"\n'));   // none: added after the name
    assert.strictEqual(DinoBoard.fileName("Jump height"), "jump_height.py"); assert.strictEqual(DinoBoard.fileName("  G-force meter! "), "g_force_meter.py"); assert.strictEqual(DinoBoard.fileName("???"), "behaviour.py");
    assert.ok(DinoBoard.same(src, DinoBoard.withColour(src, "blue")));                 // only the colour differs: the same behaviour
    assert.ok(DinoBoard.same(src, src.replace(/\n/g, " \r\n")));                       // or the line endings
    assert.ok(!DinoBoard.same(src, src.replace('fill("white")', 'fill("red")')));     // an edit is not
    assert.strictEqual(DinoBoard.COLOURS.length, 9);
  }
  console.log("board.js: all checks pass");
})().catch(e => { console.error(e); process.exitCode = 1; }).finally(() => { py.kill(); fs.rmSync(root, {recursive: true}); });
