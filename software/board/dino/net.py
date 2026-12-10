"""The board's own web page, for a phone or computer on the same Wi-Fi: see what is on each light, read
what it does, start one, put a new one on, take one off.

Web is a very small web server that the host polls once a frame. It is given a "pool" to make sockets
from: on the board that is socketpool.SocketPool(wifi.radio); in the tests it is Python's own socket
module, which has the same few calls. join() is the board-only part: get on the Wi-Fi and say the name.

Anyone on the same Wi-Fi can use the page: there is no password. It is for a home network."""
import json

PAGE = "/dino/page.html"
MAX_BODY = 24000                    # characters of Python the page may send: far more than a behaviour needs


def _unquote(text):
    out, i, text = bytearray(), 0, text.replace("+", " ")
    raw = text.encode("utf-8")
    while i < len(raw):
        if raw[i] == 37 and i + 2 < len(raw):      # %XX
            try:
                out.append(int(raw[i + 1:i + 3].decode(), 16))
                i += 3
                continue
            except ValueError:
                pass
        out.append(raw[i])
        i += 1
    return out.decode("utf-8")


def _query(text):
    found = {}
    for part in text.split("&"):
        if "=" in part:
            key, value = part.split("=", 1)
            found[key] = _unquote(value)
    return found


class Web:
    def __init__(self, host, pool, port=80, page=PAGE, info=None):
        self.host, self.pool, self.port, self.page = host, pool, port, page
        self.info = info or {}          # extra facts for the page: the board's name, its address
        self.sock = None
        self._buf = bytearray(1024)

    def open(self):
        pool = self.pool
        s = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
        try:
            s.setsockopt(pool.SOL_SOCKET, pool.SO_REUSEADDR, 1)
        except (OSError, AttributeError):
            pass
        s.bind(("0.0.0.0", self.port))
        s.listen(2)
        s.settimeout(0)                 # never wait for a visitor: the lights must keep going
        self.sock = s
        return self

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    # ---- once a frame ----------------------------------------------------------------------------------
    def poll(self):
        """Answer one visitor, if one is waiting."""
        if self.sock is None:
            return False
        try:
            conn, _ = self.sock.accept()
        except OSError:                 # nobody there
            return False
        try:
            conn.settimeout(1.0)
            self._serve(conn)
        except Exception as e:          # a visitor who hangs up or sends nonsense must not stop the board
            print("web:", e)
        try:
            conn.close()
        except OSError:
            pass
        return True

    def _read(self, conn):
        """(method, path, query, body) or None."""
        data = b""
        while b"\r\n\r\n" not in data:
            n = conn.recv_into(self._buf)
            if n <= 0 or len(data) > 4096:
                return None
            data += bytes(memoryview(self._buf)[:n])
        head, body = data.split(b"\r\n\r\n", 1)
        lines = head.decode("utf-8").split("\r\n")
        first = lines[0].split(" ")
        if len(first) < 2:
            return None
        length = 0
        for line in lines[1:]:
            if line.lower().startswith("content-length:"):
                length = int(line.split(":", 1)[1].strip())
        if length > MAX_BODY * 4:
            return None
        while len(body) < length:
            n = conn.recv_into(self._buf)
            if n <= 0:
                return None
            body += bytes(memoryview(self._buf)[:n])
        path, _, query = first[1].partition("?")
        return first[0], path, _query(query), body.decode("utf-8")

    def _send(self, conn, code, kind, body):
        body = body if isinstance(body, bytes) else body.encode("utf-8")
        head = "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n" % (
            code, kind, len(body))
        self._all(conn, head.encode("utf-8"))
        self._all(conn, body)

    def _all(self, conn, data):
        view = memoryview(data)
        while len(view):
            view = view[conn.send(view[:1024]):]

    def _json(self, conn, thing, code="200 OK"):
        self._send(conn, code, "application/json", json.dumps(thing))

    def _serve(self, conn):
        asked = self._read(conn)
        if asked is None:
            return self._send(conn, "400 Bad Request", "text/plain", "?")
        method, path, q, body = asked
        host = self.host
        number = 0
        try:
            number = int(q.get("n", "0"))
        except ValueError:
            pass
        needs_slot = path in ("/api/source", "/api/put", "/api/select", "/api/remove")
        if needs_slot and not 1 <= number <= len(host.slots):
            return self._json(conn, {"error": "which light? 1 to %d" % len(host.slots)}, "400 Bad Request")
        if path == "/" and method == "GET":
            try:
                with open(self.page, "rb") as f:
                    page = f.read()
            except OSError:
                page = b"<h1>Mosasauraboard</h1><p>The page file is missing from the board.</p>"
            return self._send(conn, "200 OK", "text/html; charset=utf-8", page)
        if path == "/api/status" and method == "GET":
            status = host.status()
            d = host.dino
            status.update(self.info)
            status["battery"], status["plugged_in"] = d.battery, d.plugged_in
            return self._json(conn, status)
        if path == "/api/source" and method == "GET":
            return self._send(conn, "200 OK", "text/plain; charset=utf-8", host.slots[number - 1].source or "")
        if method != "POST":
            return self._json(conn, {"error": "no such page"}, "404 Not Found")
        if path == "/api/put":
            if not body.strip() or len(body) > MAX_BODY:
                return self._json(conn, {"error": "nothing to save" if not body.strip() else "too long"}, "400 Bad Request")
            kept, error = host.install(number, body, q.get("name"))
            return self._json(conn, {"kept": kept, "error": error, "file": host.slots[number - 1].file})
        if path == "/api/select":
            slot = host.slots[number - 1]
            if slot.space is None and slot.error is None:
                return self._json(conn, {"error": "that light is empty"}, "400 Bad Request")
            host.select(number)
            return self._json(conn, {"error": slot.error})
        if path == "/api/remove":
            return self._json(conn, {"gone": host.remove(number)})
        return self._json(conn, {"error": "no such page"}, "404 Not Found")


def join(host, name, password, hostname="dino", timeout=10):
    """Board only. Get on the Wi-Fi, start the page and announce it as http://<hostname>.local
    Returns the Web (already given to the host) or raises ConnectionError / OSError."""
    import wifi
    import socketpool
    wifi.radio.enabled = True
    try:
        wifi.radio.hostname = hostname
    except Exception as e:
        print("wifi hostname:", e)
    wifi.radio.connect(name, password, timeout=timeout)
    address = str(wifi.radio.ipv4_address)
    web = Web(host, socketpool.SocketPool(wifi.radio), info={"hostname": hostname, "address": address}).open()
    try:
        import mdns
        server = mdns.Server(wifi.radio)
        server.hostname = hostname
        server.advertise_service(service_type="_http", protocol="_tcp", port=80)
        web.mdns = server               # keep it alive
    except Exception as e:              # the page still works by its number
        print("mdns:", e)
    print("Wi-Fi: http://%s.local or http://%s" % (hostname, address))
    host.net = web
    return web
