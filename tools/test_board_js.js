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
  await assert.rejects(board.exec("1/0"), e => e.code === "python" && /ZeroDivisionError/.test(e.message));
  assert.strictEqual(await board.restart(), true, "the board must say it is restarting, and not come back to the raw prompt");
  console.log("board.js: all checks pass");
})().catch(e => { console.error(e); process.exitCode = 1; }).finally(() => { py.kill(); fs.rmSync(root, {recursive: true}); });
