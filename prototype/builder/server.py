"""The small web server behind the prototype. It only listens on this computer."""
from __future__ import annotations

import json
import mimetypes
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import brain, guard
from .flow import Flow, Oops
from .sandbox import seal

ROOT = Path(__file__).resolve().parent.parent
RECORDING = ROOT / "recordings" / "calendly.json"
FOLDERS = {"/assets/": ROOT.parent / "design" / "assets", "/fonts/": ROOT.parent / "design" / "src" / "fonts", "/design/": ROOT.parent / "design" / "src", "/": ROOT / "web"}
KINDS = {".html", ".js", ".css", ".png", ".jpg", ".svg", ".woff2", ".json", ".ico"}
FLOWS: dict[str, Flow] = {}
DOOR = {"key": "", "hosts": {"localhost", "127.0.0.1"}}          # a key is only set when the prototype is opened to phones
LOCK = threading.Lock()


def new_flow(way: str | None = None) -> str:
    sid = secrets.token_urlsafe(12)
    with LOCK:
        if len(FLOWS) > 40:
            FLOWS.pop(next(iter(FLOWS)))
        FLOWS[sid] = Flow(brain.choose(RECORDING, way))
    return sid


def act(f: Flow, what: str, d: dict):
    """Everything a person can do. Anything else is refused."""
    steps = {
        "read": lambda: f.begin("read", f.read, str(d.get("url", ""))[:600]),
        "connect": lambda: f.begin("connect", f.connect, str(d.get("kind", "practice")), str(d.get("token", ""))[:4000]),
        "build": lambda: f.begin("build", f.build),
        "test": lambda: f.begin("test", f.test),
        "plant": lambda: f.begin("test", f.plant),
        "hint": lambda: f.begin("test", f.test, None, str(d.get("text", ""))[:400], "hint"),
        "wish": lambda: f.begin("wish", f.wish, str(d.get("text", ""))),
        "grant": lambda: f.begin("change", f.grant),
        "approve": lambda: f.begin("approve", f.approve),
        "sync": lambda: f.begin("sync", f.sync),
        "rehearse": lambda: f.begin("sync", f.rehearse),
        "mend": lambda: f.begin("mend", f.mend),
        "go-back": lambda: f.begin("sync", f.go_back, int(d.get("n", 1))),
    }
    quick = {
        "decide": lambda: f.decide(d.get("answers") or {}, d.get("off") or []),
        "send": lambda: f.send(str(d.get("kind", "new"))),
        "take-back": lambda: f.goto("passed" if f.s["request"]["what"] == "new" else "changed" if f.s["request"]["what"] == "change" else "mended", request=None),
        "stay": lambda: f.goto("access"),
        "disconnect": f.disconnect,
        "goto": lambda: f.goto(d["stage"]) if d.get("stage") in ("review", "access", "plan", "live", "passed") else (_ for _ in ()).throw(Oops("That page isn't available.")),
    }
    if what in quick:
        if f.busy:
            raise Oops("Pip is still working on the last step.")
        return quick[what]()
    if what not in steps:
        raise Oops("That isn't something you can do here.")
    steps[what]()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "pip"

    def log_message(self, *a):
        pass

    def _mine(self) -> bool:
        """Only this computer's own browser may talk to the server."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        origin = self.headers.get("Origin")
        if host not in DOOR["hosts"] or (origin and urlsplit(origin).hostname not in DOOR["hosts"]):
            return False
        if not DOOR["key"] or self.client_address[0] == "127.0.0.1":
            return True
        given = parse_qs(urlsplit(self.path).query).get("key", [""])[0] or next((c.split("=", 1)[1] for c in (self.headers.get("Cookie") or "").split("; ") if c.startswith("pip=")), "")
        return secrets.compare_digest(given, DOOR["key"])

    def _send(self, code: int, body: bytes, kind: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        if DOOR["key"] and "key=" in self.path:
            self.send_header("Set-Cookie", f"pip={DOOR['key']}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data):
        self._send(code, json.dumps(data).encode(), "application/json", {"Cache-Control": "no-store"})

    def do_GET(self):
        if not self._mine():
            return self._json(403, {"say": "Open this from the computer it runs on."})
        parts = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(parts.query).items()}
        if parts.path == "/api/info":
            try:
                way = brain.choose(RECORDING).way
            except brain.BrainError as e:
                return self._json(200, {"way": "none", "say": str(e), "seal": seal()})
            return self._json(200, {"way": way, "seal": seal(), "writer": brain.NAMES[brain.WRITER], "reader": brain.NAMES[brain.READER], "saved": RECORDING.exists()})
        if parts.path.startswith("/api/"):
            f = FLOWS.get(q.get("sid", ""))
            if not f:
                return self._json(404, {"say": "That session has ended. Start again."})
            if parts.path == "/api/state":
                return self._json(200, {"seq": len(f.events), "state": f.view()})
            if parts.path == "/api/events":
                return self._events(f, int(q.get("after", 0)))
            if parts.path == "/api/code":
                body = ("\n\n".join(f"# ---- {n}: {guard.PARTS[n]}\n{c}" for n, c in f.files.items())).encode()
                return self._send(200, body, "text/x-python; charset=utf-8", {"Content-Disposition": 'attachment; filename="calendly_integration.py.txt"'})
            return self._json(404, {"say": "Not found."})
        for prefix, folder in FOLDERS.items():
            if parts.path.startswith(prefix):
                name = unquote(parts.path[len(prefix):]) or "index.html"
                file = (folder / name).resolve()
                if folder.resolve() in file.parents and file.is_file() and file.suffix in KINDS:
                    kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
                    return self._send(200, file.read_bytes(), kind + ("; charset=utf-8" if kind.startswith("text") or kind.endswith("javascript") else ""), {"Cache-Control": "no-cache" if prefix == "/" else "max-age=600"})
                break
        self._json(404, {"say": "Not found."})

    def _events(self, f: Flow, after: int):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            while True:
                with f.bell:
                    if len(f.events) <= after:
                        f.bell.wait(15)
                    fresh = f.events[after:]
                if not fresh:
                    self.wfile.write(b": still here\n\n")
                for e in fresh:
                    self.wfile.write(f"data: {json.dumps(e)}\n\n".encode())
                    after = e["seq"]
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(min(size, 100_000))
        if not self._mine() or self.headers.get("X-Pip") != "1" or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._json(403, {"say": "Open this from the computer it runs on."})
        try:
            d = json.loads(raw or b"{}")
        except ValueError:
            return self._json(400, {"say": "That request couldn't be read."})
        try:
            if self.path == "/api/new":
                return self._json(200, {"sid": new_flow(d.get("way"))})
            if self.path == "/api/do":
                f = FLOWS.get(str(d.get("sid", "")))
                if not f:
                    return self._json(404, {"say": "That session has ended. Start again."})
                act(f, str(d.get("what", "")), d)
                return self._json(200, {"ok": True})
        except (Oops, brain.BrainError) as e:
            return self._json(409, {"say": str(e)})
        self._json(404, {"say": "Not found."})


def _address() -> str:
    """This computer's address on the local network. Nothing is sent."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return ""


def serve(port: int = 4321, phone: bool = False):
    ThreadingHTTPServer.daemon_threads = True
    here = _address() if phone else ""
    if here:
        DOOR.update(key=secrets.token_urlsafe(9), hosts={"localhost", "127.0.0.1", here})
    server = ThreadingHTTPServer(("0.0.0.0" if here else "127.0.0.1", port), Handler)
    print(f"Integration builder is running at http://localhost:{port}   (Ctrl+C to stop)", flush=True)
    if here:
        print(f"On a phone using the same Wi-Fi, open http://{here}:{port}/?key={DOOR['key']}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
