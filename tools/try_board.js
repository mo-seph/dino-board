#!/usr/bin/env node
// Run web/board.js (the code the website uses over Web Serial) against a real board from a terminal.
//   node tools/try_board.js /dev/cu.usbmodemXXXX list
//   node tools/try_board.js /dev/cu.usbmodemXXXX put 9 path/to/09_name.py
//   node tools/try_board.js /dev/cu.usbmodemXXXX file software/board/code.py /code.py
//   node tools/try_board.js /dev/cu.usbmodemXXXX sync          (the board's own program, not the behaviours)
//   node tools/try_board.js /dev/cu.usbmodemXXXX drive show|hide
// The board's program is stopped and started again. Close any serial terminal first.
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const DinoBoard = require(path.join(__dirname, "..", "web", "board.js"));
const [dev, what, ...args] = process.argv.slice(2);
if (!dev || !what) { console.error("usage: try_board.js <device> list | put <light> <file> | drive show|hide"); process.exit(2); }

const fd = fs.openSync(dev, fs.constants.O_RDWR | fs.constants.O_NOCTTY | fs.constants.O_NONBLOCK);
execFileSync("stty", ["-f", dev, "raw", "-echo", "clocal"]);
const board = new DinoBoard(async bytes => { let at = 0;
  while (at < bytes.length) { try { at += fs.writeSync(fd, bytes, at); } catch (e) { if (e.code !== "EAGAIN") throw e; await new Promise(r => setTimeout(r, 5)); } } });
const buf = Buffer.alloc(4096);
const pump = setInterval(() => { for (;;) { let n = 0; try { n = fs.readSync(fd, buf, 0, buf.length, null); } catch (e) { if (e.code === "EAGAIN") return; throw e; }
  if (n <= 0) return; board.feed(buf.subarray(0, n)); } }, 10);

(async () => {
  if (what === "list") {
    for (const f of await board.list()) { const d = DinoBoard.describe(f.source, f.file);
      console.log(`${String(f.number).padStart(2)}  ${f.file}  (${f.source.length} characters)  ${d.name} [${d.colour}]\n      ${d.about.replace(/\n/g, "\n      ")}`); }
  } else if (what === "put") {
    console.log("wrote", await board.put(+args[0], path.basename(args[1]), fs.readFileSync(args[1], "utf8")));
  } else if (what === "file") {                          // file <local> </path/on/board> [more pairs]
    for (let i = 0; i < args.length; i += 2) { await board.writeFile(args[i + 1], fs.readFileSync(args[i])); console.log("wrote", args[i + 1]); }
  } else if (what === "sync") {                          // the board's own program: everything in software/board but the behaviours
    const from = path.join(__dirname, "..", "software", "board");
    const files = ["boot.py", "code.py", "glow.py", ...fs.readdirSync(path.join(from, "dino")).filter(f => /\.(py|html)$/.test(f)).map(f => "dino/" + f)];
    for (const f of files) { await board.writeFile("/" + f, fs.readFileSync(path.join(from, f))); console.log("wrote /" + f); }
  } else if (what === "drive") { await board.drive(args[0] === "show"); console.log("done: takes effect when the board is next plugged in or reset");
  } else throw new Error("unknown command " + what);
})().catch(e => { console.error("FAILED" + (e.code ? " (" + e.code + ")" : "") + ": " + e.message); process.exitCode = 1; })
  .finally(async () => { try { await board.restart(); } catch (e) {} clearInterval(pump); fs.closeSync(fd); });
