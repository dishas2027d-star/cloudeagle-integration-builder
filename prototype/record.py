#!/usr/bin/env python3
"""Makes a new saved run by doing the whole journey for real: python3 prototype/record.py [api|code]"""
import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from builder import brain  # noqa: E402
from builder.flow import Flow  # noqa: E402

DOCS = "https://developer.calendly.com/api-docs/4b402d5ab3edd-calendly-developer"
WISH = "Leave out shared accounts like sales@, support@ and demo@."


def wait(f: Flow, want: set[str], limit=400):
    t = time.time()
    while time.time() - t < limit:
        time.sleep(0.1)
        if not f.busy:
            break
    print(f"  {time.time() - t:5.1f}s  {f.s['stage']}  {f.s['error'] or ''}", flush=True)
    if f.s["stage"] not in want:
        raise SystemExit(f"expected {want}, got {f.s['stage']}: {f.s['error']}")


f = Flow(brain.choose(Path("none"), sys.argv[1] if len(sys.argv) > 1 else "code"))
f.begin("read", f.read, DOCS); wait(f, {"plan"})
f.decide(f.s["answers"], f.s["off"])
f.begin("connect", f.connect, "practice"); wait(f, {"ready"})
f.begin("build", f.build); wait(f, {"review"})
f.begin("test", f.test); wait(f, {"passed"})
clean = dict(f.files)
print("   checks", f.s["exam"]["passed"], "of", f.s["exam"]["total"], "| repairs", len(f.s["tries"]))
f.send(); f.begin("approve", f.approve); wait(f, {"first"})
f.begin("sync", f.sync); wait(f, {"live"})
print("   live:", {k: f.s["live"][k] for k in ("people", "idle", "buckets", "uses")})
f.begin("wish", f.wish, WISH); wait(f, {"live"}); print("   reply:", f.s["wish"]["reply"])
f.begin("change", f.grant); wait(f, {"changed"}); print("   change:", {k: f.s["compare"][k] for k in ("gone", "moved_count", "was", "now", "safe", "of")})
f.send("change"); f.begin("approve", f.approve); wait(f, {"live"}); print("   live:", f.s["live"]["people"], "people, version", f.s["live"]["version"])
f.begin("sync", f.rehearse); wait(f, {"paused"}); print("   paused:", f.s["paused"]["why"], "|", f.s["paused"]["error"])
f.begin("mend", f.mend); wait(f, {"mended"}); print("   mended:", f.s["why"], f.s["paused"]["fix"]["diff"])
f.send("fix"); f.begin("approve", f.approve); wait(f, {"live"}); print("   live again, version", f.s["live"]["version"])
# the same repair for someone who never asked for the change: rehearse on version 1
g = Flow(f.brain); g.s.update(plan=f.s["plan"], answers=f.s["answers"]); g.rules, g.pages = f.rules, f.pages
g.s["versions"] = [f.s["versions"][0] | {"live": True}]; g.files = dict(f.s["versions"][0]["files"])
g.begin("sync", g.sync); wait(g, {"live"}); g.begin("sync", g.rehearse); wait(g, {"paused"})
# the repair of a mistake planted on purpose
h = Flow(f.brain); h.s.update(plan=f.s["plan"], answers=f.s["answers"], account=f.s["account"]); h.rules, h.pages = f.rules, f.pages; h._keep(clean)
h.begin("test", h.plant); wait(h, {"passed"}); print("   planted:", h.s["planted"], "| repairs:", h.s["tries"])
keep = {c["task"]: c for c in f.brain.calls}
n = len(f.brain.calls); g.begin("mend", g.mend); wait(g, {"mended"})
first = {c["task"].replace("mend", "mend-v1", 1): c for c in f.brain.calls[n:]}
out = Path(__file__).resolve().parent / "recordings" / "calendly.json"
out.write_text(json.dumps({"made": date.today().isoformat(), "docs": DOCS, "wish": WISH, "calls": {**keep, **first}}, indent=1, ensure_ascii=False))
print("saved", out.name, round(out.stat().st_size / 1024), "KB |", f.brain.bill())
