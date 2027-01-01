"""A practice Calendly: the same addresses, answers and limits as the real one, filled with made-up people.

Shapes, limits and error texts follow Calendly's public API docs (December 2026)."""
from __future__ import annotations

import base64
import hashlib
import json
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit

HOST = "https://api.calendly.com"
FIRST = "Aisha Alejandro Amina Andre Anika Arjun Astrid Beatriz Bilal Camille Chidi Chloe Dalia Deepa Diego Elena Emeka Esther Farah Felix Gita Hana Hassan Ines Ivan Jaya Joon Kavya Kofi Lars Leila Lucia Malik Marta Mei Milan Nia Noor Olga Omar Paolo Petra Quinn Rafael Rania Rohan Sofia Stefan Talia Tariq Uma Viktor Wanjiru Xin Yara Zane".split()
LAST = "Abara Almeida Andersen Bakshi Bauer Castillo Chen Costa Dahl Desai Diallo Dubois Eriksen Farouk Fischer Garcia Gupta Haddad Hoang Ito Jansen Kapoor Kim Kowalski Larsen Lopez Mbeki Mehta Moreau Nakamura Nguyen Novak Okeke Olsen Park Patel Petrov Quispe Rahimi Rossi Sato Schmidt Silva Singh Soto Tan Torres Varga Weber Yilmaz Zhou".split()
CAST = [("Maya Torres", "admin"), ("Ravi Menon", "owner"), ("Amara Osei", "admin"), ("Ben Whitaker", "user"), ("Carla Mendes", "user"), ("Yuki Tanaka", "user"),
        ("Elin Berg", "user"), ("Tom Reyes", "user"), ("Nadia Rahman", "user"), ("Sam Okoro", "user"), ("Priya Nair", "user"), ("Daniel Okafor", "user")]


class Drop(Exception):
    """The connection was cut before an answer came back."""


def _id(*parts) -> str:
    return hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()[:16].upper()


def stamp(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


@dataclass
class Person:
    uri: str
    name: str
    email: str
    role: str


@dataclass
class Meeting:
    uri: str
    start: datetime
    status: str
    hosts: list[str]
    guests: list[str]


@dataclass
class World:
    """One made-up organization."""
    now: datetime
    people: list[Person]
    meetings: list[Meeting]
    org: str = f"{HOST}/organizations/PRACTICEORG00001"

    @property
    def me(self) -> Person:
        return self.people[0]

    def truth(self, days: int, decided: dict | None = None) -> dict[str, dict]:
        """What a correct integration must report, worked out straight from the data and from what the customer decided."""
        decided = decided or {}
        since = self.now - timedelta(days=days)
        out = {p.uri: {"id": p.uri, "name": p.name, "email": p.email, "role": p.role, "usage": 0, "last_used": None} for p in self.people}
        for m in self.meetings:
            if (m.status == "active" or decided.get("count_cancelled")) and since <= m.start <= self.now:
                for h in (m.hosts[:1] if decided.get("first_host_only") else m.hosts):
                    if h in out:
                        out[h]["usage"] += 1
                        out[h]["last_used"] = max(out[h]["last_used"] or m.start, m.start)
        return out

    def first(self, n: int) -> "World":
        """The same organization cut down to its first n people and the meetings they hosted."""
        keep = self.people[:n]
        ids = {p.uri for p in keep}
        return World(self.now, keep, [m for m in self.meetings if ids & set(m.hosts)], self.org)


def _people(n: int, rng: random.Random, seed: str) -> list[Person]:
    names = list(CAST)
    seen = {x[0] for x in names}
    while len(names) < n:
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if name in seen:
            name = f"{name.split()[0]} {rng.choice('ABCDEFGHJKLMNPRSTVW')}. {name.split()[1]}"
        if name in seen:
            continue
        seen.add(name)
        names.append((name, "admin" if rng.random() < 0.02 else "user"))
    return [Person(f"{HOST}/users/{_id(seed, 'u', i)}", nm, f"{nm.lower().replace('. ', '.').replace(' ', '.')}@fernhill.example", role) for i, (nm, role) in enumerate(names[:n])]


def _meet(seed: str, i: int, start: datetime, hosts: list[str], rng: random.Random, status="active") -> Meeting:
    return Meeting(f"{HOST}/scheduled_events/{_id(seed, 'm', i)}", start, status, hosts, [f"guest{rng.randrange(10**6)}@client.example" for _ in range(rng.choice([0, 0, 1, 2]))])


def lab(now: datetime) -> World:
    """1,000 made-up people and 4,300 meetings that count, plus the awkward ones that must not: cancelled, too old, still to come, and hosted by someone who has left."""
    rng, seed = random.Random(41), "lab"
    people = _people(1000, rng, seed)
    hosts = [p.uri for p in people[:820]]                     # 180 people never host anything
    gone = f"{HOST}/users/{_id(seed, 'left the company')}"
    meetings, i = [], 0

    def add(count, lo, hi, status="active", extra=None):
        nonlocal i
        for _ in range(count):
            who = [rng.choice(hosts)]
            if rng.random() < 0.08:
                who.append(rng.choice([h for h in hosts[:200] if h not in who]))
            meetings.append(_meet(seed, i, now - timedelta(days=rng.uniform(lo, hi)), extra or who, rng, status))
            i += 1

    add(4288, 0.02, 29.9)
    add(12, 0.02, 29.9, extra=[gone])
    add(260, 0.02, 29.9, status="canceled")
    add(340, 30.2, 200)
    add(300, -20, -0.05)
    meetings.sort(key=lambda m: m.start)
    return World(now, people, meetings)


def office(now: datetime) -> World:
    """The practice customer: 248 people, 61 of whom haven't hosted a meeting in the last 30 days."""
    rng, seed = random.Random(248), "office"
    people = _people(248, rng, seed)
    for at, (name, box) in {14: ("Demo Team", "demo"), 57: ("Sales Desk", "sales"), 130: ("Support", "support")}.items():      # accounts several people share
        people[at] = Person(people[at].uri, name, f"{box}@fernhill.example", "user")
    by = {p.name: p for p in people}
    # name -> (days since the last meeting, meetings in the last 30 days)
    fixed = {"Maya Torres": (0.8, 18), "Ravi Menon": (0.4, 27), "Amara Osei": (1.1, 23), "Ben Whitaker": (3.2, 9), "Carla Mendes": (47, 0), "Yuki Tanaka": (38, 0), "Elin Berg": (None, 0),
             "Tom Reyes": (124, 0), "Nadia Rahman": (83, 0), "Sam Okoro": (2.3, 14), "Priya Nair": (5.6, 12), "Daniel Okafor": (9.4, 6), "Demo Team": (4.1, 4), "Sales Desk": (0.9, 12), "Support": (2.8, 7)}
    rest = [p for p in people if p.name not in fixed]
    rng.shuffle(rest)
    recent = [d for d, n in fixed.values() if n and d <= 7]
    mid = [d for d, n in fixed.values() if n and d > 7]
    plan = {by[k].uri: v for k, v in fixed.items()}
    want = [(118 - len(recent), lambda: rng.uniform(0.1, 6.9)), (69 - len(mid), lambda: rng.uniform(7.2, 29)), (34 - 3, lambda: rng.uniform(31, 88))]
    k = 0
    for count, day in want:
        for _ in range(count):
            plan[rest[k].uri] = (day(), -1)
            k += 1
    for p in rest[k:]:
        plan[p.uri] = (rng.choice([None, rng.uniform(95, 360)]), 0)
    # share out exactly 3,912 meetings in the last 30 days
    open_ = [u for u, (d, n) in plan.items() if n == -1 and d <= 30]
    left = 3912 - sum(n for d, n in fixed.values()) - len(open_)
    weight = {u: rng.lognormvariate(0, 0.7) for u in open_}
    total = sum(weight.values())
    extra = {u: int(left * w / total) for u, w in weight.items()}
    for u in open_[: left - sum(extra.values())]:
        extra[u] += 1
    meetings, i = [], 0
    for u, (last, n) in plan.items():
        if last is None:
            continue
        inside = (1 + extra.get(u, 0)) if n == -1 and last <= 30 else max(n, 0)
        days = [last] + [rng.uniform(last, 29.6) for _ in range(max(inside - 1, 0))]
        if last <= 90:
            days += [rng.uniform(max(last, 30.4), 89) for _ in range(rng.randrange(2, 34) if inside else rng.randrange(0, 5))]
        for d in days:
            meetings.append(_meet(seed, i, now - timedelta(days=d), [u], rng))
            i += 1
    for _ in range(180):
        meetings.append(_meet(seed, i, now - timedelta(days=rng.uniform(-14, 60)), [rng.choice(people).uri], rng, "canceled"))
        i += 1
    meetings.sort(key=lambda m: m.start)
    return World(now, people, meetings)


@dataclass
class Practice:
    """Answers requests the way Calendly's docs say it does. Time is counted by the caller, so waiting is instant but still measured."""
    world: World
    per_minute: int = 500
    faults: dict[int, str] = field(default_factory=dict)      # request number -> expire | drop | busy
    host_field: str = "event_memberships"                      # renamed when we rehearse an API change
    token: str = "practice-token-1"
    scopes: tuple[str, ...] = ("users:read", "organizations:read", "scheduled_events:read")
    seen: int = 0
    _window: float = 0.0
    _used: int = 0
    guests_sent: int = 0

    def renew(self) -> str:
        self.token = f"practice-token-{int(self.token.rsplit('-', 1)[1]) + 1}"
        return self.token

    # ---- one request
    def get(self, url: str, token: str, t: float) -> tuple[int, dict, dict]:
        self.seen += 1
        if self._used == 0 or t - self._window >= 60:
            self._window, self._used = t, 0
        self._used += 1
        reset = max(1, math.ceil(60 - (t - self._window)))
        head = {"Content-Type": "application/json", "X-RateLimit-Limit": str(self.per_minute), "X-RateLimit-Remaining": str(max(0, self.per_minute - self._used)), "X-RateLimit-Reset": str(reset)}
        if self._used > self.per_minute:
            return 429, head, {"title": "Too Many Requests", "message": "You have exceeded your rate limit."}
        fault = self.faults.pop(self.seen, None)
        if fault == "drop":
            raise Drop
        if fault == "busy":
            return 503, head, {"title": "Service Unavailable", "message": "Please try again."}
        if fault == "expire":
            self.token = self.token + "-expired"
        if token != self.token:
            expired = self.token.startswith(token) or self.token.endswith("-expired")
            return 401, head, {"title": "Unauthenticated", "message": "The access token expired" if expired else "The access token is invalid"}
        parts = urlsplit(url)
        q = dict(parse_qsl(parts.query))
        need = next((s for start, s in (("/users", "users:read"), ("/organization_memberships", "organizations:read"), ("/scheduled_events", "scheduled_events:read")) if parts.path.startswith(start)), None)
        if need and need not in self.scopes:
            return 403, head, {"title": "Insufficient scope", "message": "This operation requires the scopes listed in the 'required_scopes' array.", "required_scopes": [need]}
        status, body = self._route(parts.path.rstrip("/"), q)
        return status, head, body

    def _route(self, path: str, q: dict) -> tuple[int, dict]:
        w = self.world
        bad = lambda why: (400, {"title": "Invalid Argument", "message": "The supplied parameters are invalid.", "details": [{"message": why}]})
        if path == "/users/me":
            return 200, {"resource": self._user(w.me) | {"current_organization": w.org}}
        if path.startswith("/users/"):
            hit = next((p for p in w.people if p.uri.endswith(path)), None)
            return (200, {"resource": self._user(hit) | {"current_organization": w.org}}) if hit else (404, {"title": "Resource Not Found", "message": "The server could not find the requested resource."})
        if path == "/activity_log_entries":
            return 403, {"title": "Permission Denied", "message": "This endpoint requires an Enterprise subscription."}
        if path not in ("/organization_memberships", "/scheduled_events"):
            return 404, {"title": "Resource Not Found", "message": "The server could not find the requested resource."}
        if q.get("organization") not in (None, w.org):
            return 403, {"title": "Permission Denied", "message": "You do not have permission to access this resource."}
        try:
            count = int(q.get("count", 20))
        except ValueError:
            return bad("count must be a number")
        if not 1 <= count <= 100:
            return bad("count must be between 1 and 100")
        if path == "/organization_memberships":
            rows = w.people if "organization" in q else [p for p in w.people if p.uri == q.get("user", w.me.uri)]
            if q.get("role"):
                rows = [p for p in rows if p.role == q["role"]]
            if q.get("email"):
                rows = [p for p in rows if p.email == q["email"]]
            show = lambda p: {"uri": f"{HOST}/organization_memberships/{_id('seat', p.uri)}", "role": p.role, "user": self._user(p), "organization": w.org, "created_at": "2025-03-04T09:00:00.000000Z", "updated_at": "2026-10-02T09:00:00.000000Z"}
        else:
            if not (q.get("organization") or q.get("user")):
                return bad("one of organization, user or group is required")
            if q.get("status") not in (None, "active", "canceled"):
                return bad("status must be active or canceled")
            rows = [m for m in w.meetings if q.get("status") in (None, m.status) and ("user" not in q or q["user"] in m.hosts)]
            for key, keep in (("min_start_time", lambda m, x: m.start >= x), ("max_start_time", lambda m, x: m.start <= x)):
                if q.get(key):
                    try:
                        edge = datetime.fromisoformat(q[key].replace("Z", "+00:00"))
                        edge = edge if edge.tzinfo else edge.replace(tzinfo=timezone.utc)
                    except ValueError:
                        return bad(f"{key} is not a valid time")
                    rows = [m for m in rows if keep(m, edge)]
            if q.get("sort") == "start_time:desc":
                rows = rows[::-1]
            elif q.get("sort") not in (None, "start_time:asc"):
                return bad("sort is not supported")
            show = self._event
        try:
            start = json.loads(base64.urlsafe_b64decode(q["page_token"]))["at"] if q.get("page_token") else 0
        except Exception:
            return bad("page_token is not valid")
        page = rows[start:start + count]
        more = start + count < len(rows)
        token = base64.urlsafe_b64encode(json.dumps({"at": start + count}).encode()).decode() if more else None
        nxt = f"{HOST}{path}?{urlencode({**{k: v for k, v in q.items() if k != 'page_token'}, 'page_token': token})}" if more else None
        return 200, {"collection": [show(r) for r in page], "pagination": {"count": len(page), "next_page": nxt, "previous_page": None, "next_page_token": token, "previous_page_token": None}}

    @staticmethod
    def _user(p: Person) -> dict:
        slug = p.name.lower().replace(" ", "-").replace(".", "")
        return {"uri": p.uri, "name": p.name, "slug": slug, "email": p.email, "scheduling_url": f"https://calendly.com/{slug}", "timezone": "America/New_York", "avatar_url": None, "locale": "en",
                "created_at": "2025-03-04T09:00:00.000000Z", "updated_at": "2026-10-02T09:00:00.000000Z"}

    def _event(self, m: Meeting) -> dict:
        self.guests_sent += len(m.guests)
        names = {p.uri: p for p in self.world.people}
        return {"uri": m.uri, "name": "30 Minute Meeting", "meeting_notes_plain": "Internal notes", "status": m.status, "start_time": stamp(m.start), "end_time": stamp(m.start + timedelta(minutes=30)),
                "event_type": f"{HOST}/event_types/{_id('type', 30)}", "location": {"type": "zoom", "status": "pushed", "join_url": "https://zoom.example/j/1"}, "invitees_counter": {"total": max(1, len(m.guests)), "active": max(1, len(m.guests)), "limit": 5},
                "created_at": stamp(m.start - timedelta(days=3)), "updated_at": stamp(m.start - timedelta(days=2)),
                self.host_field: [{"user": h, "user_email": names[h].email if h in names else "left@fernhill.example", "user_name": names[h].name if h in names else "Former colleague"} for h in m.hosts],
                "event_guests": [{"email": g, "created_at": stamp(m.start), "updated_at": stamp(m.start)} for g in m.guests], "calendar_event": {"kind": "google", "external_id": _id(m.uri)}}
