// Talking to a real Mosasauraboard over its USB cable, from a web page (Chrome or Edge on a computer:
// they have Web Serial; Safari, Firefox and phones do not).
//
// It uses CircuitPython's own "raw REPL", the same door Thonny and ampy use: stop the program, send
// small pieces of Python that read or write files, then restart the program. Nothing extra has to run
// on the board. The board can only write its own files while its USB drive is hidden (see boot.py);
// with the drive showing, put() fails with err.code === "readonly".
//
// The class does not know about Web Serial: it is given a function that sends bytes and is fed the
// bytes that arrive, so the same code is run against a board from Node in tools/try_board.js.
(function (root) {
"use strict";

const HELPER = `
import os, binascii
def _ls(d):
    for n in sorted(os.listdir(d)):
        if n.endswith('.py') and n[:2].isdigit():
            print('F', n)
            with open(d + '/' + n, 'rb') as f:
                while True:
                    b = f.read(192)
                    if not b:
                        break
                    print('D', binascii.b2a_base64(b).decode().strip())
def _begin(d):
    global _f
    try:
        _f = open(d + '/_upload.tmp', 'wb')
        print('READY')
    except OSError as e:
        print('READONLY' if e.args and e.args[0] == 30 else 'ERROR %r' % (e,))
def _piece(s):
    _f.write(binascii.a2b_base64(s))
def _finish(d, saved, number, name):
    _f.close()
    for o in os.listdir(d):
        if o.endswith('.py') and o[:2] == '%02d' % number:
            os.remove(d + '/' + o)
    os.rename(d + '/_upload.tmp', d + '/' + name)
    try:
        try:
            os.mkdir(saved)
        except OSError:
            pass
        with open(saved + '/_host.json', 'w') as f:
            f.write('{"slot": %d}' % number)
    except OSError:
        pass
    print('DONE')
def _move(d, path):
    _f.close()
    try:
        os.remove(path)
    except OSError:
        pass
    os.rename(d + '/_upload.tmp', path)
    print('DONE')
def _remove(d, number):
    try:
        for o in os.listdir(d):
            if o.endswith('.py') and o[:2] == '%02d' % number:
                os.remove(d + '/' + o)
        print('DONE')
    except OSError as e:
        print('READONLY' if e.args and e.args[0] == 30 else 'ERROR %r' % (e,))
def _drive(show):
    try:
        if show:
            open('/KEEP_USB_DRIVE', 'w').close()
        else:
            os.remove('/KEEP_USB_DRIVE')
        print('DONE')
    except OSError as e:
        print('READONLY' if e.args and e.args[0] == 30 else 'DONE' if e.args and e.args[0] == 2 else 'ERROR %r' % (e,))
`;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const enc = new TextEncoder();
const RAW_PROMPT = "raw REPL; CTRL-B to exit\r\n>";

function b64(bytes) {
  let s = ""; for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]);
  return btoa(s);
}
function unb64(text) {
  const s = atob(text), out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}
function fail(code, message) { const e = new Error(message); e.code = code; return e; }

class DinoBoard {
  // send: async function taking a Uint8Array. Call feed(bytes) with whatever arrives.
  constructor(send, dirs) {
    this._send = send; this._in = ""; this._raw = false; this._helped = false; this.onclose = null;
    this.dir = (dirs && dirs.behaviours) || "/behaviours"; this.saved = (dirs && dirs.saved) || "/saved";
  }
  feed(bytes) { for (let i = 0; i < bytes.length; i++) this._in += String.fromCharCode(bytes[i]); }   // one char per byte: decoded later

  async _write(text) {
    const bytes = typeof text === "string" ? enc.encode(text) : text;
    for (let i = 0; i < bytes.length; i += 256) await this._send(bytes.subarray(i, i + 256));
  }
  async _until(test, ms, what) {
    const end = Date.now() + ms;
    while (Date.now() < end) { const r = test(this._in); if (r !== undefined && r !== null && r !== false) return r; await sleep(15); }
    throw fail("timeout", "The board did not answer (" + what + ").");
  }

  // Stop whatever is running and get to the raw prompt. Safe to call when already there.
  async stop() {
    if (this._raw) return;
    for (let attempt = 0; attempt < 12; attempt++) {
      this._in = "";
      await this._write("\x03"); await sleep(200);        // stop the program (or clear a half-typed line)
      await this._write("\x01"); await sleep(350);        // "any key" to reach the prompt, or raw mode if already there
      if (this._in.includes(RAW_PROMPT)) { await sleep(120); this._in = ""; this._raw = true; return; }
    }
    throw fail("timeout", "The board did not answer. Is it switched on, and is another program (a serial terminal) using it?");
  }

  // Run a piece of Python on the board; gives back what it printed.
  async exec(code, ms) {
    await this.stop();
    this._in = "";
    await this._write(code); await this._write("\x04");
    const m = await this._until(s => { const at = s.indexOf("OK"); if (at < 0) return null;
      const a = s.indexOf("\x04", at), b = a < 0 ? -1 : s.indexOf("\x04", a + 1);
      return b < 0 ? null : [s.slice(at + 2, a), s.slice(a + 1, b)]; }, ms || 10000, "running a command");
    if (m[1].trim()) throw fail("python", m[1].trim().split("\r\n").pop());
    return m[0].replace(/\r\n/g, "\n");
  }
  async _help() { if (!this._helped) { await this.exec(HELPER); this._helped = true; } }

  // Every behaviour file on the board: [{number, file, source}]
  async list() {
    await this._help();
    const out = await this.exec(`_ls(${JSON.stringify(this.dir)})`, 30000), files = [];
    let parts = null;
    const close = () => { if (!parts) return; const f = files[files.length - 1];
      const all = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); let at = 0;
      for (const p of parts) { all.set(p, at); at += p.length; }
      f.source = new TextDecoder().decode(all); };
    for (const line of out.split("\n")) {
      if (line.startsWith("F ")) { close(); parts = []; const file = line.slice(2).trim(); files.push({number: parseInt(file, 10), file, source: ""}); }
      else if (line.startsWith("D ") && parts) parts.push(unb64(line.slice(2).trim()));
    }
    close();
    return files;
  }

  // Put this Python text on the board as the behaviour for light `number`, replacing what was there.
  // The board will start with it after restart().
  async put(number, file, source) {
    if (!(number >= 1 && number <= 18)) throw fail("bad", "Lights are numbered 1 to 18.");
    file = String(file || "").replace(/[^A-Za-z0-9_.]/g, "_");
    const nn = String(number).padStart(2, "0");
    if (!/\.py$/.test(file)) file += ".py";
    if (file.slice(0, 3) !== nn + "_") file = nn + "_" + file.replace(/^\d+_?/, "");
    await this._help();
    const said = (await this.exec(`_begin(${JSON.stringify(this.dir)})`)).trim();
    if (said === "READONLY") throw fail("readonly", "The board is showing its drive to the computer, so it cannot change its own files.");
    if (said !== "READY") throw fail("python", said);
    const bytes = enc.encode(source);
    for (let i = 0; i < bytes.length; i += 384) await this.exec(`_piece(${JSON.stringify(b64(bytes.subarray(i, i + 384)))})`);
    const done = (await this.exec(`_finish(${JSON.stringify(this.dir)}, ${JSON.stringify(this.saved)}, ${number}, ${JSON.stringify(file)})`)).trim();
    if (done !== "DONE") throw fail("python", done);
    return file;
  }

  // Any file, by its full path on the board (for the board's own program, not behaviours).
  async writeFile(path, source) {
    await this._help();
    this._check((await this.exec(`_begin(${JSON.stringify(this.dir)})`)).replace("READY", "DONE"));
    const bytes = typeof source === "string" ? enc.encode(source) : source;
    for (let i = 0; i < bytes.length; i += 384) await this.exec(`_piece(${JSON.stringify(b64(bytes.subarray(i, i + 384)))})`);
    this._check(await this.exec(`_move(${JSON.stringify(this.dir)}, ${JSON.stringify(path)})`));
  }

  async remove(number) { await this._help(); this._check(await this.exec(`_remove(${JSON.stringify(this.dir)}, ${number})`)); }
  // Show or hide the board's USB drive. Takes effect the next time the board is unplugged and plugged in (or RESET is pressed).
  async drive(show) { await this._help(); this._check(await this.exec(`_drive(${show ? "True" : "False"})`)); }
  _check(said) {
    said = said.trim();
    if (said === "READONLY") throw fail("readonly", "The board is showing its drive to the computer, so it cannot change its own files.");
    if (said !== "DONE") throw fail("python", said);
  }

  // Start the board's program again (as if it had just been switched on, but without a power cycle).
  async restart() {
    if (!this._raw) return;
    await this._write("import supervisor\rsupervisor.reload()\r\x04");
    await sleep(300);
    this._raw = false; this._helped = false;
  }
}

// Ask the person to pick the board (the browser shows its own list) and open it.
DinoBoard.supported = () => typeof navigator !== "undefined" && "serial" in navigator;
DinoBoard.connect = async function () {
  if (!DinoBoard.supported()) throw fail("unsupported", "This browser cannot talk to USB devices. Use Chrome or Edge on a computer.");
  const port = await navigator.serial.requestPort({filters: [{usbVendorId: 0x303A}, {usbVendorId: 0x239A}]});   // Espressif, Adafruit
  await port.open({baudRate: 115200});
  const writer = port.writable.getWriter(), reader = port.readable.getReader();
  const board = new DinoBoard(bytes => writer.write(bytes));
  board.close = async () => { try { await reader.cancel(); } catch (e) {} try { writer.releaseLock(); } catch (e) {} try { await port.close(); } catch (e) {} };
  (async () => { try { for (;;) { const {value, done} = await reader.read(); if (done) break; board.feed(value); } } catch (e) {}
    board.gone = true; if (board.onclose) board.onclose(); })();
  return board;
};

// What a behaviour file says about itself, without running it: {name, colour, about}
DinoBoard.describe = function (source, file) {
  const doc = /^\s*(?:#[^\n]*\n\s*)*(?:"""([\s\S]*?)"""|'''([\s\S]*?)''')/.exec(source);
  const name = /^NAME\s*=\s*(["'])(.*?)\1/m.exec(source), col = /^COLOUR\s*=\s*(?:(["'])(.*?)\1|[(\[]\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+))/m.exec(source);
  return {
    name: name ? name[2] : String(file || "").replace(/^\d+_/, "").replace(/\.py$/, "").replace(/_/g, " "),
    colour: !col ? "white" : col[2] !== undefined ? col[2] : `rgb(${Math.round(col[3])},${Math.round(col[4])},${Math.round(col[5])})`,
    about: doc ? (doc[1] !== undefined ? doc[1] : doc[2]).trim() : "",
  };
};

if (typeof module !== "undefined" && module.exports) module.exports = DinoBoard; else root.DinoBoard = DinoBoard;
})(typeof self !== "undefined" ? self : this);
