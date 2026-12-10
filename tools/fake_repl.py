#!/usr/bin/env python3
"""A stand-in for CircuitPython's raw REPL on stdin / stdout, for tools/test_board_js.js. It answers the
way the board does: ctrl-A gives the raw prompt; code then ctrl-D runs it and replies OK, output, ctrl-D,
error, ctrl-D, '>'. Only as faithful as my reading of the protocol: the real test is a real board."""
import contextlib, io, os, sys, traceback
import types
sys.modules["microcontroller"] = types.SimpleNamespace(nvm=bytearray(16), reset=lambda: sys.exit(0))
out, space, code, raw = sys.stdout.buffer, {}, b"", False
while True:
    c = os.read(0, 1)
    if not c:
        break
    if c == b"\x03":
        code = b""
    elif c == b"\x01":
        raw, code = True, b""
        out.write(b"\r\nraw REPL; CTRL-B to exit\r\n>")
    elif c == b"\x02":                 # ctrl-B: back to the ordinary prompt
        raw, code = False, b""
        out.write(b"\r\n>>> ")
    elif c == b"\x04" and not raw:      # ctrl-D at the ordinary prompt: the board restarts and runs code.py
        out.write(b"\r\nsoft reboot\r\n\r\ncode.py output:\r\n")
        out.flush()
        break
    elif c == b"\x04" and raw:
        text, err = io.StringIO(), ""
        try:
            with contextlib.redirect_stdout(text):
                exec(compile(code.decode().replace("\r", "\n"), "<stdin>", "exec"), space)
        except ImportError:         # supervisor.reload() from the raw prompt: the real board comes back to
            code = b""              # the raw prompt WITHOUT running code.py, so that is not a restart
            out.write(b"OKsoft reboot\r\nraw REPL; CTRL-B to exit\r\n>")
            out.flush()
            continue
        except SystemExit:          # microcontroller.reset(): a real reset
            break
        except Exception:
            err = traceback.format_exc()
        code = b""
        out.write(b"OK" + text.getvalue().replace("\n", "\r\n").encode() + b"\x04" + err.replace("\n", "\r\n").encode() + b"\x04>")
    elif raw:
        code += c
    out.flush()
