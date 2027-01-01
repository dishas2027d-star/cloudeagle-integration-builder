"""The eight checks. They judge what the integration did, from the gateway's own record, never what the code claims."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .gateway import Gateway, PracticeApp, Rules
from .practice import Practice, World, lab
from .sandbox import Outcome, run

TITLES = [("signin", "Signs in again when a login expires"), ("pages", "Reads every page, nobody missed"), ("counts", "Counts each person's meetings correctly"), ("wait", "Waits when Calendly says slow down"),
          ("recover", "Recovers from a dropped connection"), ("guests", "Never sees guest details"), ("reads", "Only reads, and only from api.calendly.com"), ("quiet", "Keeps tokens and emails out of the log")]
FAULTS = {7: "expire", 16: "drop", 29: "busy"}


def _when(v):
    if v in (None, ""):
        return None
    try:
        t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return "unreadable"
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def judge(world: World, practice: Practice, gate: Gateway, out: Outcome, days: int = 30, decided: dict | None = None) -> list[dict]:
    reqs, res = gate.requests(), {}
    crash = "" if out.ok else f"The run stopped early: {out.error}" + (f" ({out.where})" if out.where else "")
    decided = decided or {}
    truth = world.truth(days, decided)
    people = out.people if out.ok else []
    ids = [str(p.get("id")) for p in people]

    # 1 signing in again
    expired = [i for i, e in enumerate(gate.entries) if e.kind == "request" and e.status == 401]
    if not expired:
        res["signin"] = (False, "The login never expired during this run, because it stopped too early." if not out.ok else "The run ended before the login expired.", crash)
    else:
        after = gate.entries[expired[0] + 1:]
        renewed = any(e.kind == "renew" for e in after)
        works = any(e.kind == "request" and e.status == 200 for e in after)
        ok = renewed and works and len(expired) == 1
        res["signin"] = (ok, "The login expired on request 7. It got a new one and carried on." if ok else "After the login expired it didn't get a new one and carry on.",
                         f"401 answers: {len(expired)}; vault.renew called afterwards: {renewed}; successful request afterwards: {works}. {crash}")
    # 2 every page
    missing, extra, twice = set(truth) - set(ids), set(ids) - set(truth), len(ids) - len(set(ids))
    ok = out.ok and not missing and not extra and not twice
    res["pages"] = (ok, f"Found all {len(truth):,} people, each one once." if ok else (f"Found {len(set(ids) & set(truth)):,} of {len(truth):,} people." + (f" {twice} were listed twice." if twice else "") + (f" {len(extra)} don't belong to the organization." if extra else "")) if out.ok else "It stopped before it could list everyone.",
                    f"expected {len(truth)} people from /organization_memberships; got {len(ids)} rows, {len(missing)} missing, {twice} repeated, {len(extra)} unknown. {crash}")
    # 3 right numbers
    if not out.ok:
        res["counts"] = (False, "It stopped before it could count.", crash)
    else:
        wrong, ex = 0, []
        for p in people:
            want = truth.get(str(p.get("id")))
            if not want:
                continue
            got_n, got_t = p.get("usage"), _when(p.get("last_used"))
            t_ok = (got_t is None and want["last_used"] is None) or (isinstance(got_t, datetime) and want["last_used"] is not None and abs((got_t - want["last_used"]).total_seconds()) < 2)
            if got_n != want["usage"] or not t_ok or p.get("role") != want["role"]:
                wrong += 1
                if len(ex) < 3:
                    ex.append(f"expected usage={want['usage']} last_used={want['last_used'] and want['last_used'].isoformat()} role={want['role']}, got usage={got_n} last_used={p.get('last_used')} role={p.get('role')}")
        got, need = sum(int(p.get("usage") or 0) for p in people), sum(w["usage"] for w in truth.values())
        ok = wrong == 0 and bool(people)
        res["counts"] = (ok, f"All {need:,} counted meetings match, person by person." if ok else f"The numbers are wrong for {wrong:,} people. It counted {got:,} meetings and there are {need:,}.",
                         f"The practice data also holds cancelled meetings ({'these count' if decided.get('count_cancelled') else 'these must not count'}), meetings outside the window, future meetings, meetings with two hosts ({'only the first counts' if decided.get('first_host_only') else 'both count'}) and a host who has left the organization (skip). " + "; ".join(ex))
    # 4 waiting
    limited = [e for e in reqs if e.status == 429]
    if not limited:
        res["wait"] = (out.ok, "It never reached the limit." if out.ok else "It stopped before reaching the limit.", crash or "no 429 answers")
    else:
        first, slept = limited[0], sum(e.seconds for e in gate.entries if e.kind == "sleep")
        ok = len(limited) <= max(1, len(reqs) // practice.per_minute) and out.ok
        res["wait"] = (ok, f"Hit the limit of {practice.per_minute} requests a minute, waited {round(slept)} seconds and carried on." if ok else f"It was told to slow down {len(limited)} times.",
                       f"429 answers: {len(limited)}; X-RateLimit-Reset says how many seconds to wait; total time slept: {slept:.0f}s. {crash}")
    # 5 recovering
    hit = [e for e in reqs if e.note == "dropped" or e.status == 503]
    ok = out.ok and len(hit) == 2 and not practice.faults
    res["recover"] = (ok, "The connection dropped once and Calendly was busy once. It tried again both times." if ok else "It didn't recover when the connection dropped or Calendly was busy.",
                      f"faults hit: {[(e.note or e.status) for e in hit]}; still waiting to happen: {list(practice.faults.values())}. A dropped connection raises Dropped; a busy app answers 503. {crash}")
    # 6 guest details
    tried = [r for r in gate.refused if "not allowed to read" in r["why"]]
    leaked = [k for p in people for k in p if "guest" in str(k).lower()]
    ok = not tried and not leaked
    res["guests"] = (ok, f"It never asked for guests. {gate.hidden:,} private details were removed before the code saw them." if ok else "It asked for guest details, and CloudEagle refused.", f"refused: {tried[:2]}; guest fields returned: {leaked[:2]}")
    # 7 reading only
    broke = [r for r in gate.refused if r not in tried]
    res["reads"] = (not broke, f"{len(reqs):,} requests, all of them reads, all to one address." if not broke else f"It tried something it isn't allowed to do: {broke[0]['why']}", f"refused: {broke[:3]}")
    # 8 a clean log
    text = "\n".join(l["message"] + " " + " ".join(map(str, l["details"].values())) for l in gate.logs)
    secrets_ = [s for s in list(gate.stand_ins) + list(gate.stand_ins.values()) if s and s in text]
    mails = [p.email for p in world.people if p.email in text]
    ok = not secrets_ and not mails and bool(gate.logs)
    res["quiet"] = (ok, f"{len(gate.logs)} lines in the log, no tokens and no emails." if ok else ("Nothing was written to the log." if not gate.logs else "A token or an email address ended up in the log."), f"log lines: {len(gate.logs)}; tokens found: {len(secrets_)}; emails found: {len(mails)}")
    return [{"id": k, "title": title, "ok": bool(res[k][0]), "say": res[k][1], "detail": res[k][2].strip()} for k, title in TITLES]


def examine(files: dict[str, str], rules: Rules, now: datetime | None = None, watch=None, host_field: str = "event_memberships", decided: dict | None = None) -> dict:
    """One full sandbox run on 1,000 made-up people, with trouble added on purpose."""
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    world = lab(now)
    practice = Practice(world, per_minute=50, faults=dict(FAULTS), host_field=host_field)
    gate = Gateway(PracticeApp(practice), rules, now, watch)
    out = run(files, gate)
    checks = judge(world, practice, gate, out, decided=decided)
    return {"passed": sum(c["ok"] for c in checks), "total": len(checks), "checks": checks, "seconds": out.seconds, "wall": out.wall, "requests": len(gate.requests()), "records": gate.records, "hidden": gate.hidden,
            "people": len(out.people), "error": out.error if not out.ok else "", "where": out.where, "log": gate.logs[-200:]}


CALENDLY = Rules(hosts=("api.calendly.com",), blocked_paths=(r"/invitees", r"/contacts", r"/routing_form_submissions", r"/meeting_recaps", r"/data_compliance"),
                 hidden_fields=("event_guests", "invitees_counter", "meeting_notes_plain", "meeting_notes_html", "location", "calendar_event", "cancellation"))
