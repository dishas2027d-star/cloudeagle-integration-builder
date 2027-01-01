"""Runs an integration in a sealed process: no network, no files, no other programs. It can only talk to the gateway."""
from __future__ import annotations

import json
import os
import platform
import resource
import selectors
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from .gateway import Gateway

HERE = Path(__file__).resolve().parent
START = '''import sys, json, traceback
sys.path.insert(0, {root!r})
import cloudeagle_runtime as rt
class _Quiet:
    def write(self, s):
        s = s.strip()
        if s: rt._ask("log", message="printed: " + s[:300], details={{}})
    def flush(self): pass
sys.stdout = _Quiet()
try:
    from client import Client
    from users_and_usage import users_and_usage
    people = users_and_usage(Client(), days={days})
    rt._ask("done", people=[dict(p) for p in people])
except BaseException as e:
    if isinstance(e, SystemExit): raise
    frames = [f for f in traceback.extract_tb(e.__traceback__) if not f.filename.endswith(("_start.py", "cloudeagle_runtime.py"))]
    where = frames[-1] if frames else None
    rt._ask("crashed", error=type(e).__name__ + ": " + str(e)[:400], file=where.filename.rsplit("/", 1)[-1] if where else "", line=where.lineno if where else 0, code=(where.line or "")[:200] if where else "")
'''


@dataclass
class Outcome:
    ok: bool
    people: list[dict] = field(default_factory=list)
    error: str = ""
    where: str = ""
    seconds: float = 0.0                                        # counted time, including waits
    wall: float = 0.0                                           # time it really took


def _profile(root: str, python: str) -> str:
    """macOS seatbelt rules: everything is off except starting Python and reading what Python needs."""
    real = os.path.realpath(python)
    return f'''(version 1)
(deny default)
(allow process-exec (literal "{python}") (literal "{real}") (subpath "{os.path.realpath(sys.base_prefix)}"))
(allow sysctl-read)
(allow file-read-metadata)
(allow file-read* (subpath "/usr/lib") (subpath "/usr/share") (subpath "/System") (subpath "/Library/Apple") (subpath "/opt/homebrew") (subpath "/usr/local") (subpath "/private/var/db") (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random") (literal "/") (subpath "{os.path.realpath(sys.base_prefix)}") (subpath "{os.path.realpath(root)}"))
(deny network*)
(deny file-write*)
'''


def seal() -> str:
    """Which wall this computer offers. Shown in the app, so nobody assumes more protection than there is."""
    if platform.system() == "Darwin" and shutil.which("sandbox-exec"):
        return "seatbelt"
    if platform.system() == "Linux" and shutil.which("bwrap"):
        return "bubblewrap"
    return "process"


def _command(root: str, script: str) -> list[str]:
    python = sys.executable
    base = [python, "-I", "-S", "-B", script]
    kind = seal()
    if kind == "seatbelt":
        return ["sandbox-exec", "-p", _profile(root, python), *base]
    if kind == "bubblewrap":
        ro = [x for p in ("/usr", "/lib", "/lib64", "/bin", sys.base_prefix) if os.path.exists(p) for x in ("--ro-bind", p, p)]
        return ["bwrap", *ro, "--ro-bind", root, root, "--dev", "/dev", "--proc", "/proc", "--unshare-all", "--die-with-parent", "--clearenv", *base]
    return base


def _limits():
    for what, soft in ((resource.RLIMIT_CPU, 30), (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_CORE, 0), (resource.RLIMIT_NOFILE, 64)):
        try:
            resource.setrlimit(what, (soft, soft))
        except (ValueError, OSError):
            pass


def run(files: dict[str, str], gateway: Gateway, days: int = 30, wall: float = 60.0) -> Outcome:
    began = time.monotonic()
    root = os.path.realpath(tempfile.mkdtemp(prefix="pip-run-"))
    try:
        for name, code in files.items():
            if "/" in name or not name.endswith(".py"):
                raise ValueError(f"unexpected file name {name!r}")
            Path(root, name).write_text(code)
        Path(root, "cloudeagle_runtime.py").write_text((HERE / "runtime.py").read_text())
        script = Path(root, "_start.py")
        script.write_text(START.format(root=root, days=int(days)))
        proc = subprocess.Popen(_command(root, str(script)), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=root, env={"PATH": "/usr/bin:/bin", "LC_ALL": "en_US.UTF-8"}, preexec_fn=_limits, close_fds=True)
        out = Outcome(False, error="The integration stopped without finishing.")
        sel = selectors.DefaultSelector()
        sel.register(proc.stdout, selectors.EVENT_READ)
        buf = b""
        try:
            while True:
                left = wall - (time.monotonic() - began)
                if left <= 0:
                    out.error = f"The integration ran for more than {int(wall)} seconds and was stopped."
                    break
                if not sel.select(timeout=min(left, 1.0)):
                    if proc.poll() is not None:
                        break
                    continue
                chunk = os.read(proc.stdout.fileno(), 1 << 16)
                if not chunk:
                    break
                buf += chunk
                if len(buf) > 20_000_000:
                    out.error = "The integration sent back too much at once."
                    break
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    try:
                        ask = json.loads(line)
                    except ValueError:
                        continue
                    if ask.get("op") == "done":
                        out = Outcome(True, people=ask["people"])
                    elif ask.get("op") == "crashed":
                        out = Outcome(False, error=ask["error"], where=f"{ask['file']}, line {ask['line']}: {ask['code']}" if ask.get("file") else "")
                    reply = {"ok": True} if ask.get("op") in ("done", "crashed") else gateway.answer(ask)
                    proc.stdin.write(json.dumps(reply).encode() + b"\n")
                    proc.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        finally:
            sel.close()
            if proc.poll() is None:
                try:
                    proc.stdin.close()
                    proc.wait(timeout=2)
                except (OSError, subprocess.TimeoutExpired):
                    proc.kill()
                    proc.wait()
            err = proc.stderr.read().decode(errors="replace")[-600:]
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                try:
                    pipe.close()
                except OSError:
                    pass
        if not out.ok and out.error.startswith("The integration stopped") and err.strip():
            out.error = err.strip().splitlines()[-1][:400]
        out.seconds, out.wall = round(gateway.t, 1), round(time.monotonic() - began, 2)
        return out
    finally:
        shutil.rmtree(root, ignore_errors=True)
