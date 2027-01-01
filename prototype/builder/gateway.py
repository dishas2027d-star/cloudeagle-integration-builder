"""CloudEagle's side of the wall. The integration asks; the gateway decides, does it, and keeps a record.

The rules here hold whatever the generated code does, because the code has no other way out."""
from __future__ import annotations

import json
import re
import secrets
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable
from urllib.parse import parse_qsl, urlencode, urlsplit

from .practice import Drop, Practice


@dataclass
class Rules:
    hosts: tuple[str, ...]
    blocked_paths: tuple[str, ...] = ()                       # regular expressions
    hidden_fields: tuple[str, ...] = ()                       # removed from every answer before the integration sees it
    max_requests: int = 2000

    def refuse(self, method: str, url: str) -> str | None:
        parts = urlsplit(url)
        if method.upper() != "GET":
            return f"{method.upper()} requests can change data. This integration can only read."
        if parts.scheme != "https" or parts.hostname not in self.hosts or parts.port not in (None, 443) or parts.username:
            return f"This integration may only contact {', '.join(self.hosts)}."
        if ".." in parts.path or "%2e" in parts.path.lower() or any(re.search(p, parts.path) for p in self.blocked_paths):
            return "That address holds details this integration is not allowed to read."
        return None

    def strip(self, value):
        """Take hidden fields out of an answer, however deep they sit. Returns the clean copy and how many were removed."""
        if isinstance(value, dict):
            out, n = {}, 0
            for k, v in value.items():
                if k in self.hidden_fields:
                    n += len(v) if isinstance(v, list) else 1
                    continue
                out[k], m = self.strip(v)
                n += m
            return out, n
        if isinstance(value, list):
            pairs = [self.strip(v) for v in value]
            return [p[0] for p in pairs], sum(p[1] for p in pairs)
        return value, 0


def shape(value, depth: int = 0):
    """What an answer looks like, without anything that was in it. This is all Pip gets to see when something breaks."""
    if isinstance(value, dict):
        return {k: shape(v, depth + 1) for k, v in list(value.items())[:40]} if depth < 5 else "object"
    if isinstance(value, list):
        return [shape(value[0], depth + 1)] if value else []
    return {bool: "true or false", int: "number", float: "number", str: "text", type(None): "empty"}.get(type(value), "value")


class PracticeApp:
    """Sends requests to the practice Calendly. Time is counted, not waited for."""
    real_time = False

    def __init__(self, practice: Practice):
        self.p = practice

    def fetch(self, url, token, t, timeout):
        status, head, body = self.p.get(url, token, t)
        return status, head, body

    def token(self):
        return self.p.token.replace("-expired", "")

    def renew(self):
        self.p.token = self.p.token.replace("-expired", "")
        return self.p.renew()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class RealApp:
    """Sends requests to the real app with the customer's own token, which stays in memory on this side of the wall."""
    real_time = True

    def __init__(self, token: str):
        self._token = token
        self._open = urllib.request.build_opener(_NoRedirect).open

    def fetch(self, url, token, t, timeout):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": "integration-builder-prototype"})
        try:
            with self._open(req, timeout=min(float(timeout or 30), 30)) as r:
                return r.status, dict(r.headers), json.loads(r.read(8_000_000) or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read(200_000)
            try:
                body = json.loads(raw)
            except ValueError:
                body = {"message": "The app sent an answer that isn't JSON."}
            return e.code, dict(e.headers), body
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise Drop from e

    def token(self):
        return self._token

    def renew(self):
        return self._token                                      # a personal token can't be renewed; the next answer will say so


@dataclass
class Entry:
    t: float
    kind: str                                                   # request | sleep | borrow | renew | log
    path: str = ""
    params: dict = field(default_factory=dict)
    status: int = 0
    rows: int = 0
    note: str = ""
    seconds: float = 0.0


class Gateway:
    LATENCY = 0.3                                               # seconds counted for each practice request

    def __init__(self, app, rules: Rules, now: datetime | None = None, watch: Callable[[dict], None] | None = None):
        self.app, self.rules, self.watch = app, rules, watch or (lambda e: None)
        self.start = now or datetime.now(timezone.utc)
        self.t0 = time.monotonic()
        self.t = 0.0
        self.entries: list[Entry] = []
        self.logs: list[dict] = []
        self.refused: list[dict] = []
        self.hidden = 0
        self.records = 0
        self.shapes: dict[str, object] = {}
        self.stand_ins: dict[str, str] = {}                     # stand-in -> real token
        self._stand_in = ""

    # ---- time
    def _tick(self, seconds: float):
        if self.app.real_time:
            self.t = time.monotonic() - self.t0
        else:
            self.t += seconds

    # ---- everything the integration can ask for
    def answer(self, ask: dict) -> dict:
        op = ask.get("op")
        if op == "request":
            return self._request(ask)
        if op in ("borrow", "renew"):
            real = self.app.renew() if op == "renew" else self.app.token()
            self._stand_in = f"stand-in-{secrets.token_hex(8)}"
            self.stand_ins[self._stand_in] = real
            self._note(Entry(self.t, op))
            return {"token": self._stand_in}
        if op == "now":
            return {"now": (self.start + timedelta(seconds=self.t)).isoformat()}
        if op == "sleep":
            s = max(0.0, min(float(ask.get("seconds") or 0), 300.0))
            if self.app.real_time:
                time.sleep(min(s, 65))
            self._note(Entry(self.t, "sleep", seconds=s))
            self._tick(s)
            return {"ok": True}
        if op == "log":
            line = {"t": round(self.t, 2), "message": str(ask.get("message", ""))[:400], "details": {str(k)[:40]: str(v)[:200] for k, v in (ask.get("details") or {}).items()}}
            self.logs.append(line)
            self._note(Entry(self.t, "log", note=line["message"]))
            return {"ok": True}
        return {"blocked": "That isn't something an integration can ask for."}

    def _note(self, e: Entry):
        self.entries.append(e)
        self.watch({"t": round(e.t, 2), "kind": e.kind, "path": e.path, "status": e.status, "rows": e.rows, "note": e.note, "seconds": e.seconds, "records": self.records})

    def _request(self, ask: dict) -> dict:
        method, url = str(ask.get("method", "GET")), str(ask.get("url", ""))
        params = {str(k): str(v) for k, v in (ask.get("params") or {}).items() if v is not None}
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query)) | params
        why = self.rules.refuse(method, url)
        if not why and len([e for e in self.entries if e.kind == "request"]) >= self.rules.max_requests:
            why = f"This run has already made {self.rules.max_requests} requests."
        if why:
            self.refused.append({"method": method, "url": f"{parts.scheme}://{parts.hostname}{parts.path}", "why": why})
            self._note(Entry(self.t, "request", parts.path, {}, 0, note="refused"))
            return {"blocked": why}
        headers = {str(k).lower(): str(v) for k, v in (ask.get("headers") or {}).items()}
        given = re.sub(r"^bearer\s+", "", headers.get("authorization", ""), flags=re.I).strip()
        full = f"https://{parts.hostname}{parts.path}" + (f"?{urlencode(query)}" if query else "")
        try:
            status, head, body = self.app.fetch(full, self.stand_ins.get(given, given or "none"), self.t, ask.get("timeout"))
        except Drop:
            self._tick(self.LATENCY)
            self._note(Entry(self.t, "request", parts.path, query, 0, note="dropped"))
            return {"dropped": True}
        body, removed = self.rules.strip(body)
        self.hidden += removed
        rows = len(body["collection"]) if isinstance(body, dict) and isinstance(body.get("collection"), list) else 0
        self.records += rows
        if status == 200 and (rows or parts.path not in self.shapes):
            self.shapes[parts.path] = shape(body)
        self._tick(self.LATENCY)
        self._note(Entry(self.t, "request", parts.path, query, status, rows))
        keep = {k: v for k, v in head.items() if k.lower().startswith("x-ratelimit") or k.lower() in ("content-type", "retry-after")}
        return {"status": status, "headers": keep, "body": body}

    # ---- summaries
    def record(self) -> list[dict]:
        """The run in plain words, from what the gateway saw. Long stretches of pages are folded together."""
        out, pages = [], {}
        total = {}
        for e in self.entries:
            if e.kind == "request" and e.rows:
                total[e.path] = total.get(e.path, 0) + 1
        for e in self.entries:
            if e.kind in ("borrow", "renew"):
                out.append((e.t, "Borrowed the token from the vault" if e.kind == "borrow" else "Got a fresh token from the vault", ""))
            elif e.kind == "sleep":
                out.append((e.t, f"Waited {round(e.seconds)} seconds", ""))
            elif e.kind == "log":
                out.append((e.t, e.note, "note"))
            elif e.note == "dropped":
                out.append((e.t, "The connection dropped", e.path))
            elif e.note == "refused":
                out.append((e.t, "CloudEagle refused a request", e.path))
            elif e.rows:
                n = pages[e.path] = pages.get(e.path, 0) + 1
                if n == 1 or n == total[e.path]:
                    out.append((e.t, f"Page {n} of {total[e.path]}, {e.rows} rows", e.path))
                elif n == 2:
                    out.append((e.t, f"{total[e.path] - 2} more page{'' if total[e.path] == 3 else 's'}", e.path))
            else:
                out.append((e.t, "Found the organization" if e.path.endswith("/me") else f"Answer {e.status}", e.path))
        return [{"t": round(t, 1), "message": m, "path": p} for t, m, p in out]

    def requests(self) -> list[Entry]:
        return [e for e in self.entries if e.kind == "request"]
