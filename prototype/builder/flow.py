"""One integration's life, from a pasted link to a live sync. The web app only shows what happens here."""
from __future__ import annotations

import threading
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import checks, docs, guard, plan as planner, write
from .brain import NAMES, READER, WRITER, Brain, BrainError
from .gateway import Gateway, PracticeApp, RealApp
from .practice import Practice, office
from .sandbox import Outcome, run, seal

TRIES = 3                                                       # repairs before a person is asked
FIRST_GROUP = 25
KEY = {"count_cancelled": ("Cancelled meetings count too.", "Cancelled meetings don't count."), "first_host_only": ("When there are two hosts, only the first gets the credit.", "When there are two hosts, both get the credit.")}


class Oops(Exception):
    """A step that can't happen now, with the reason."""


class Flow:
    def __init__(self, brain: Brain):
        self.brain = brain
        self.events: list[dict] = []
        self.bell = threading.Condition()
        self.busy = ""
        self.stop = False
        self.began = datetime.now(timezone.utc).replace(microsecond=0)
        self.practice = Practice(office(self.began))
        self.token = ""                                           # a real token, if one is given: kept here only, never logged, saved or sent to a model
        self.s = {"stage": "start", "asked": "", "index": None, "opened": [], "plan": None, "proof": None, "answers": {}, "off": [], "account": None, "parts": {}, "why": "", "exam": None, "tries": [], "sample": None,
                  "request": None, "versions": [], "live": None, "sync": None, "first": None, "history": [], "activity": [], "paused": None, "wish": None, "compare": None, "planted": "", "error": ""}
        self.pages: list[docs.Page] = []
        self.files: dict[str, str] = {}
        self.rules = checks.CALENDLY
        self.good_shapes: dict = {}

    # ---- telling the web app
    def tell(self, e: dict):
        with self.bell:
            self.events.append({"seq": len(self.events) + 1, "at": round(time.time(), 2), **e})
            self.bell.notify_all()

    def goto(self, stage: str, **more):
        self.s["stage"] = stage
        self.s.update(more)
        self.tell({"type": "stage", "stage": stage, "state": self.view()})

    def did(self, who: str, what: str, tone: str = ""):
        self.s["activity"].insert(0, {"at": datetime.now(timezone.utc).isoformat(), "who": who, "what": what, "tone": tone})

    def view(self) -> dict:
        bill = self.brain.bill()
        return {**self.s, "busy": self.busy, "seal": seal(), "brain": {"way": self.brain.way, "writer": NAMES[WRITER], "reader": NAMES[READER], **bill}, "words": (self.s["plan"] or {}).get("usage_words", {"one": "meeting hosted", "many": "meetings hosted", "last": "Last hosted"})}

    # ---- running a step in the background
    def begin(self, name: str, work, *args):
        if self.busy:
            raise Oops("Pip is still working on the last step.")
        self.busy, self.stop, self.s["error"] = name, False, ""

        def go():
            try:
                work(*args)
            except (BrainError, docs.CantRead) as e:
                self.s["error"] = getattr(e, "say", str(e))
                self.tell({"type": "problem", "step": name, "kind": getattr(e, "kind", "model"), "say": self.s["error"], "state": self.view()})
            except Exception:
                traceback.print_exc()
                self.s["error"] = "Something went wrong on our side. Try that step again."
                self.tell({"type": "problem", "step": name, "kind": "bug", "say": self.s["error"], "state": self.view()})
            finally:
                self.busy = ""
                self.tell({"type": "idle", "step": name, "state": self.view()})
        threading.Thread(target=go, daemon=True).start()

    # ---- 1. read the docs and plan
    def read(self, url: str):
        self.s.update(asked=url, opened=[], plan=None)
        self.goto("checking")
        index = docs.index(url)
        self.s["index"] = {k: index[k] for k in ("opened", "site", "endpoints")} | {"pages": len(index["pages"])}
        self.goto("reading")
        picked = planner.choose_pages(self.brain, index)
        self.tell({"type": "picked", "pages": [{"title": planner.short(p["title"]), "why": p["why"]} for p in picked], "of": len(index["pages"])})
        self.pages = planner.open_pages(picked, lambda e: (self.s["opened"].append(e["title"]), self.tell(e)))
        self.tell({"type": "thinking", "say": "Working out the plan"})
        plan, proof = planner.make(self.brain, self.pages, index["site"])
        self.rules = planner.rules_for(plan)
        self.s["answers"] = {str(i): q["suggested"] for i, q in enumerate(plan["questions"])}
        self.s["off"] = [f["name"] for f in plan["fields"] if not f["bring_in"]]
        self.did("Pip", f"Read {len(self.pages)} of {len(index['pages'])} pages and made a plan")
        self.goto("plan", plan=plan, proof=proof | {"hidden_fields": len(self.rules.hidden_fields), "blocked": len(self.rules.blocked_paths)})

    # ---- 2. what the customer decides
    def decide(self, answers: dict, off: list[str]):
        plan = self.s["plan"] or {}
        if not plan:
            raise Oops("There's no plan yet.")
        self.s["answers"] = {str(i): int(answers.get(str(i), q["suggested"])) % 2 for i, q in enumerate(plan["questions"])}
        self.s["off"] = [f["name"] for f in plan["fields"][5:] if f["name"] in off or not f["bring_in"]]
        self.did("Maya", "Agreed the plan")
        self.goto("access")

    @property
    def decided(self) -> dict:
        plan = self.s["plan"] or {"questions": []}
        return {q["decides"]: q["options"][self.s["answers"].get(str(i), q["suggested"])]["turns_on"] for i, q in enumerate(plan["questions"]) if q["decides"] != "other"}

    def _in_words(self) -> list[str]:
        out = []
        for i, q in enumerate(self.s["plan"]["questions"]):
            pick = q["options"][self.s["answers"].get(str(i), q["suggested"])]
            out.append(KEY[q["decides"]][0 if pick["turns_on"] else 1] if q["decides"] in KEY else f"{q['ask']} {pick['label']}")
        return out

    # ---- 3. access
    def connect(self, kind: str, token: str = ""):
        """Tries each permission once, with the smallest read there is."""
        self.token = token.strip() if kind == "real" else ""
        extra = []
        if kind == "real":
            app = RealApp(self.token)
        else:
            self.practice.scopes = {"missing": ("users:read", "organizations:read", "contacts:write")}.get(kind, ("users:read", "organizations:read", "scheduled_events:read"))
            extra = [s for s in self.practice.scopes if s not in {p["scope"] for p in self.s["plan"]["permissions"]}]
            app = PracticeApp(self.practice)
        gate, found, org = Gateway(app, self.rules), [], None
        first = {"users": "/users/me", "organizations": "/organization_memberships", "scheduled_events": "/scheduled_events"}
        for p in sorted(self.s["plan"]["permissions"], key=lambda p: list(first).index(p["scope"].split(":")[0]) if p["scope"].split(":")[0] in first else 9):
            path = first.get(p["scope"].split(":")[0]) or self.s["plan"]["endpoints"][0]["path"]
            a = gate.answer({"op": "request", "method": "GET", "url": f"https://{self.s['plan']['api_host']}{path}", "headers": {"Authorization": "Bearer " + gate.answer({"op": "borrow"})["token"]}, "params": {} if path.endswith("/me") else {"organization": org, "count": 1}})
            ok = a.get("status") == 200
            if ok and path.endswith("/me"):
                org = a["body"]["resource"].get("current_organization")
            say = "" if ok else ("Calendly didn't accept this token." if a.get("status") == 401 else "Couldn't reach Calendly." if a.get("dropped") else "Missing: without this, the integration can't work.")
            found.append({"scope": p["scope"], "title": p["title"], "ok": ok, "say": say})
            if a.get("status") == 401 or a.get("dropped"):
                break
        found += [{"scope": s, "title": "Changing your contacts" if "contacts" in s else s, "ok": False, "say": "Too much: this integration never needs it."} for s in extra]
        good = all(f["ok"] for f in found) and len(found) >= len(self.s["plan"]["permissions"])
        self.s["account"] = {"kind": "real" if kind == "real" else "practice", "good": good, "found": found}
        if good:
            self.did("Maya", "Gave read-only access" + (" to the practice account" if kind != "real" else ""))
            self.goto("ready")
        else:
            self.token = ""
            self.did("CloudEagle", "Turned away a token with the wrong permissions", "stop")
            self.goto("refused")

    def _app(self):
        return RealApp(self.token) if self.token else PracticeApp(self.practice)

    # ---- 4. write, inspect, test, repair
    def build(self):
        self.files, self.s["parts"], self.s["tries"] = {}, {}, []
        self.goto("building")
        names = ["id", "name", "email", "role", "usage", "last_used"]
        files = write.first_draft(self.brain, self.s["plan"], self.pages, self._in_words(), names, self.tell)
        self._keep(files)
        self.did("Pip", "Wrote all 6 parts")
        self.goto("review")

    def _keep(self, files: dict[str, str]):
        self.files = files
        self.s["parts"] = {n: {"title": guard.PARTS[n], "blocks": write.blocks(files[n])} for n in guard.PARTS if n in files}

    def _trail(self, gate_events: list[dict]) -> list[str]:
        return [f"{e['t']}s {e['kind']} {e['path']} {e['status'] or ''} {e['note']}".strip() for e in gate_events[-25:]]

    def _exam(self, files: dict[str, str]) -> tuple[dict, list[dict]]:
        ticks: list[dict] = []
        bad = guard.inspect(files)
        if bad:
            return {"passed": 0, "total": 8, "checks": [{"id": "inspect", "title": "Follows the safety rules for code", "ok": False, "say": bad[0], "detail": " ".join(bad[:6])}], "seconds": 0, "requests": 0, "records": 0, "hidden": 0, "people": 0, "error": bad[0], "where": "", "log": [], "wall": 0}, ticks
        r = checks.examine(files, self.rules, self.began, ticks.append, self.practice.host_field, self.decided)
        return r, ticks

    def plant(self):
        """Breaks the code the way a hurried person might, then runs the checks. Only for showing the safety net."""
        import re
        slips = [("users_and_usage.py", r'\n?[ \t]*status="active",', "", "It now counts cancelled meetings too"), ("pages.py", r"if not next_page\w*:", "if True:", "It now stops after the first page"), ("errors.py", r"== 429", "== 428", "It now ignores the speed limit")]
        for name, find, put, say in slips:
            broken = re.sub(find, put, self.files.get(name, ""), count=1)
            if broken != self.files.get(name):
                files = {**self.files, name: broken}
                self.did("Someone", f"Planted a mistake in {guard.PARTS[name]}. {say}", "stop")
                self.s["planted"] = say
                return self.test(files, tag="planted")
        raise Oops("Couldn't find a place to plant a mistake in this code.")

    def test(self, files: dict[str, str] | None = None, hint: str = "", tag: str = "fix"):
        """Runs the checks. If something fails, Pip gets three tries to repair it, then a person decides."""
        if tag != "planted":
            self.s["planted"] = ""
        files = dict(files or self.files)
        if not hint:
            self.s["tries"] = []
        self.goto("testing", exam=None)
        for n in range(TRIES + 1):
            r, ticks = self._exam(files)
            line = [{"t": e["t"], "records": e["records"], "kind": e["kind"], "status": e["status"], "note": e["note"], "seconds": e["seconds"]} for e in ticks if e["kind"] in ("request", "sleep", "renew")]
            self.tell({"type": "exam", "result": {k: r[k] for k in ("passed", "total", "checks", "seconds", "requests", "records", "hidden", "people", "error")}, "line": line, "try": n})
            self.s["exam"] = {k: r[k] for k in ("passed", "total", "checks", "seconds", "requests", "records", "hidden", "people")} | {"line": line}
            if r["passed"] == r["total"]:
                self._keep(files)
                self.did("Pip", f"Ran the sandbox. All {r['total']} checks passed")
                return self.sample()
            if n == TRIES or self.stop:
                break
            wrong = [c for c in r["checks"] if not c["ok"]]
            self.did("Pip", f"Found a problem in the sandbox: {wrong[0]['title'].lower()}", "stop")
            self.tell({"type": "repairing", "try": n + 1, "of": TRIES, "problem": wrong[0]["title"], "say": wrong[0]["say"]})
            files, why = write.repair(self.brain, files, wrong, self._trail(ticks), self.tell, f"{tag}-{n + 1}", f"A hint from the customer: {hint}" if hint else "")
            self.s["tries"].append({"problem": wrong[0]["title"], "why": why})
        self._keep(files)
        self.goto("stuck")

    # ---- 5. a small real sample
    def _sync(self, days: int, people: int | None, files=None) -> tuple[Outcome, Gateway]:
        app = self._app()
        if isinstance(app, PracticeApp) and people:
            small = Practice(self.practice.world.first(people), host_field=self.practice.host_field)
            app = PracticeApp(small)
        gate = Gateway(app, self.rules, self.began if isinstance(app, PracticeApp) else None)
        return run(files or self.files, gate, days, 60 if isinstance(app, PracticeApp) else 240), gate

    def sample(self):
        out, gate = self._sync(30, FIRST_GROUP)
        if not out.ok:
            self.s["exam"]["real_error"] = out.error
            return self.goto("stuck", tries=[{"problem": "Reading your real people", "why": out.error}])
        rows = sorted(out.people[:FIRST_GROUP], key=lambda p: ({"Amara Osei": 0, "Ben Whitaker": 1, "Carla Mendes": 2}.get(p["name"], 9), p["name"]))
        self.s["sample"] = {"people": rows, "count": len(rows), "hidden": gate.hidden, "requests": len(gate.requests())}
        self.did("Pip", f"Tried it on {len(rows)} people, read-only")
        self.goto("passed")

    # ---- 6. a second person decides
    def send(self, what: str = "new"):
        if what not in ("new", "fix", "change"):
            raise Oops("That can't be sent for approval.")
        self.did("Maya", "Sent it to Daniel for approval")
        self.goto("waiting", request={"what": what, "at": datetime.now(timezone.utc).isoformat()})

    def approve(self):
        if self.s["stage"] != "waiting":
            raise Oops("There's nothing to approve.")
        what = self.s["request"]["what"]
        wish = self.s["wish"] or {}
        why = {"new": "The first version", "fix": self.s["why"] or "Repaired after Calendly's API changed", "change": wish.get("why") or wish.get("text", "A change")}[what]
        v = {"n": len(self.s["versions"]) + 1, "why": why, "asked": "Pip" if what == "fix" else "Maya", "approved": "Daniel", "at": datetime.now(timezone.utc).isoformat(), "checks": self.s["exam"]["total"], "files": dict(self.files)}
        for x in self.s["versions"]:
            x["live"] = False
        self.s["versions"].append(v | {"live": True})
        self.did("Daniel", f"Approved version {v['n']}" + (f" for {FIRST_GROUP} people" if what == "new" else ""))
        self.s["wish"], self.s["paused"] = None, None
        if what == "new":
            return self.first()
        self.sync()

    def first(self):
        out, gate = self._sync(30, FIRST_GROUP)
        real = bool(self.token)
        theirs = None if real else self.practice.world.first(FIRST_GROUP).truth(30, self.decided)
        rows = [("People", None if real else len(theirs), len(out.people)), (self.view()["words"]["many"][:1].upper() + self.view()["words"]["many"][1:], None if real else sum(x["usage"] for x in theirs.values()), sum(p["usage"] for p in out.people)),
                ("Owners and admins", None if real else sum(x["role"] != "user" for x in theirs.values()), sum(p["role"] != "user" for p in out.people))]
        self.s["first"] = {"rows": [{"what": a, "app": b, "ours": c, "ok": b is None or b == c} for a, b, c in rows], "people": [p["name"] for p in out.people][:12], "count": len(out.people), "hidden": gate.hidden}
        self.goto("first")

    # ---- 7. live
    def sync(self):
        """A full read. The new numbers replace the old ones only if they make sense."""
        ver = next(v for v in self.s["versions"] if v.get("live"))
        self.goto("syncing")
        out, gate = self._sync(30, None, ver["files"])
        out2, gate2 = self._sync(90, None, ver["files"]) if out.ok else (out, gate)
        now, last = datetime.now(timezone.utc), self.s["live"]
        run_ = {"at": now.isoformat(), "version": ver["n"], "requests": len(gate.requests()) + (len(gate2.requests()) if out.ok else 0), "seconds": round(out.seconds + (out2.seconds if out.ok else 0), 1), "log": gate.record()[:40], "hidden": gate.hidden + gate2.hidden, "ok": True, "say": "Synced", "people": len(out.people), "uses": sum(p["usage"] for p in out.people)}
        wrong = ""
        if not out.ok or not out2.ok:
            wrong = "The answers from Calendly don't look the way they used to." if "KeyError" in (out.error + out2.error) else (out.error or out2.error)
        elif out.people and not run_["uses"]:
            wrong = f"Every one of your {len(out.people)} people came back with 0 {self.view()['words']['many']}."
        elif last and len(out.people) < 0.8 * last["people"]:
            wrong = f"The number of people dropped from {last['people']} to {len(out.people)}."
        if wrong:
            run_.update(ok=False, say="Stopped itself", people=None, uses=None)
            self.s["history"].insert(0, run_)
            self.did("CloudEagle", "Stopped a sync before saving, and paused it", "stop")
            self.bad_shapes = gate.shapes
            self.s["paused"] = {"why": wrong, "at": now.isoformat(), "error": out.error or out2.error, "where": out.where or out2.where, "steps": [], "fix": None}
            return self.goto("paused")
        self.good_shapes = gate.shapes
        self.s["history"].insert(0, run_)
        far = {p["id"]: p["last_used"] for p in out2.people}
        base = self.began if not self.token else now
        rows, buckets = [], [0, 0, 0, 0]
        for p in out.people:
            seen = far.get(p["id"]) or p["last_used"]
            ago = (base - datetime.fromisoformat(str(seen).replace("Z", "+00:00"))).total_seconds() / 86400 if seen else None
            buckets[3 if ago is None else 0 if ago <= 7 else 1 if ago <= 30 else 2] += 1
            rows.append({"name": p["name"], "email": p["email"], "role": p["role"], "usage": p["usage"], "ago": None if ago is None else round(ago, 1)})
        idle = sorted((r for r in rows if not r["usage"]), key=lambda r: -(r["ago"] or 9999))
        self.s["live"] = {"at": now.isoformat(), "version": ver["n"], "people": len(rows), "idle": len(idle), "buckets": buckets, "uses": run_["uses"], "idle_people": idle, "busy_people": sorted((r for r in rows if r["usage"]), key=lambda r: -r["usage"])[:60], "price": 16}
        self.did("CloudEagle", f"Synced {len(rows)} people")
        self.goto("live")

    # ---- 8. when the app changes
    def rehearse(self):
        """Makes the practice Calendly rename a field, the way real apps do, then runs the daily sync."""
        if self.token:
            raise Oops("This rehearsal only works with the practice account.")
        self.practice.host_field = "hosts" if self.practice.host_field == "event_memberships" else "event_memberships"
        self.sync()

    def mend(self):
        self.goto("mending")
        p = self.s["paused"]
        extra = "Calendly's answers changed shape. Names and types only, no real data:\n\nBefore:\n" + _pretty(self.good_shapes) + "\n\nNow:\n" + _pretty(self.bad_shapes)
        problem = [{"title": "The daily sync stopped", "say": p["why"], "detail": f"{p['error']} {p['where']}"}]
        old = next(v for v in self.s["versions"] if v.get("live"))["files"]
        files, why = write.repair(self.brain, dict(old), problem, [], self.tell, "mend", extra)
        self.s["why"] = why
        r, ticks = self._exam(files)
        n = 0
        while r["passed"] < r["total"] and n < TRIES:
            n += 1
            files, more = write.repair(self.brain, files, [c for c in r["checks"] if not c["ok"]], self._trail(ticks), self.tell, f"mend-{n}", extra)
            r, ticks = self._exam(files)
        self.s["exam"] = {k: r[k] for k in ("passed", "total", "checks", "seconds", "requests", "records", "hidden", "people")}
        self._keep(files)
        p["fix"] = {"why": why, "diff": _diff(old, files), "passed": r["passed"], "total": r["total"]}
        self.did("Pip", f"Found the change and repaired it. {r['passed']} of {r['total']} checks passed")
        self.goto("mended" if r["passed"] == r["total"] else "stuck")

    # ---- 9. a change in the customer's own words
    def wish(self, text: str):
        self.s["wish"] = {"text": text[:400], "reply": None}
        self.tell({"type": "wish", "state": self.view()})
        got = self.brain.ask("wish:" + _slug(text), write.prompts.CHANGE_SYSTEM, write.prompts.change(self.files, text[:400]), write.prompts.CHANGE_SCHEMA, WRITER, "low")
        self.s["wish"] = {"text": text[:400], **got}
        self.tell({"type": "wish", "state": self.view()})

    def grant(self):
        w = self.s["wish"]
        if not w or not w.get("possible"):
            raise Oops("There's no change to make.")
        before, _ = self._sync(30, None)
        old = dict(self.files)
        self.goto("changing")
        files, why = write.change(self.brain, old, w["text"], w["reply"], self.tell, "make:" + _slug(w["text"]))
        r, ticks = self._exam(files)
        n = 0
        # A change may move the numbers on purpose, so those two checks become something for a person to look at.
        strict = lambda r: [c for c in r["checks"] if not c["ok"] and c["id"] not in ("pages", "counts")] + ([c for c in r["checks"] if not c["ok"]] if r["error"] else [])
        while strict(r) and n < TRIES:
            n += 1
            files, _ = write.repair(self.brain, files, strict(r), self._trail(ticks), self.tell, f"make-{n}", f"Keep the change the customer asked for: {w['text']}")
            r, ticks = self._exam(files)
        if strict(r):
            self.s["error"] = "Pip couldn't make that change safely, so nothing was changed."
            return self.goto("review" if not self.s["versions"] else "live", wish=None)
        self._keep(files)
        after, _ = self._sync(30, None)
        a, b = {p["id"]: p for p in before.people}, {p["id"]: p for p in after.people}
        gone = [a[i]["name"] for i in a if i not in b]
        moved = [{"name": b[i]["name"], "was": a[i]["usage"], "now": b[i]["usage"]} for i in b if i in a and a[i]["usage"] != b[i]["usage"]]
        safe = [c for c in r["checks"] if c["id"] not in ("pages", "counts")]
        self.s["exam"] = {k: r[k] for k in ("passed", "total", "checks", "seconds", "requests", "records", "hidden", "people")}
        self.s["compare"] = {"gone": gone[:12], "gone_count": len(gone), "new": len([i for i in b if i not in a]), "moved": moved[:12], "moved_count": len(moved), "was": len(a), "now": len(b), "safe": sum(c["ok"] for c in safe), "of": len(safe), "diff": _diff(old, files)}
        self.s["wish"] = w | {"why": why}
        self.did("Pip", f"Made a change Maya asked for: {why}")
        self.goto("changed")

    def go_back(self, n: int):
        want = next((v for v in self.s["versions"] if v["n"] == n), None)
        if not want:
            raise Oops("That version doesn't exist.")
        for v in self.s["versions"]:
            v["live"] = v["n"] == n
        self.files = dict(want["files"])
        self._keep(self.files)
        self.did("Maya", f"Went back to version {n}")
        self.sync()

    def disconnect(self):
        self.token = ""
        self.did("Maya", "Disconnected Calendly. The token was deleted")
        self.goto("gone")


def _slug(text: str) -> str:
    return "-".join("".join(c if c.isalnum() else " " for c in text.lower()).split())[:60]


def _pretty(shapes: dict) -> str:
    import json
    return "\n".join(f"{k}: {json.dumps(v)}" for k, v in shapes.items())[:6000]


def _diff(old: dict, new: dict) -> list[dict]:
    """The lines that changed, file by file."""
    import difflib
    out = []
    for name in new:
        if old.get(name) == new[name]:
            continue
        lines = [l for l in difflib.unified_diff(old.get(name, "").splitlines(), new[name].splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
        out.append({"file": name, "title": guard.PARTS.get(name, name), "lines": [{"kind": "add" if l[0] == "+" else "del", "text": l[1:]} for l in lines if l[1:].strip()][:14]})
    return out
