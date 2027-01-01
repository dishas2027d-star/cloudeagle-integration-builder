"""Turns docs into a plan people can check, and refuses any claim the docs don't back up."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from . import docs, prompts
from .brain import READER, WRITER, Brain, BrainError
from .checks import CALENDLY
from .gateway import Rules

ALWAYS_HIDDEN = CALENDLY.hidden_fields                          # guest and note fields we strip whatever the plan says
ALWAYS_BLOCKED = CALENDLY.blocked_paths


def choose_pages(brain: Brain, index: dict) -> list[dict]:
    got = brain.ask("pick", prompts.PICK_SYSTEM, prompts.pick(index), prompts.PICK_SCHEMA, READER, "low")
    seen, out = set(), []
    for p in got["pages"]:
        n = p["number"]
        if 0 <= n < len(index["pages"]) and n not in seen:
            seen.add(n)
            out.append(index["pages"][n] | {"why": p["why"]})
    if not out:
        raise BrainError("Pip couldn't tell which pages matter. Try a link to the API reference.")
    return out[:10]


def open_pages(picked: list[dict], tell) -> list[docs.Page]:
    def one(p):
        try:
            page = docs.read(p)
        except docs.CantRead:
            return None
        tell({"type": "page", "title": short(p["title"]), "chars": len(page.text)})
        return page
    with ThreadPoolExecutor(4) as pool:
        pages = [p for p in pool.map(one, picked) if p]
    if not pages:
        raise docs.CantRead("down", "Pip found the docs but couldn't open the pages. Try again in a few minutes.")
    return pages


def short(title: str) -> str:
    t = title.split(" : ")[0].split(": ")[0].strip()
    return t if len(t) <= 48 else t[:48].rsplit(" ", 1)[0] + "…"


def _quotes(plan: dict):
    for f in plan["findings"]:
        yield f
    for e in plan["endpoints"]:
        yield e
    for k in ("paging", "expired_login", "slow_down"):
        yield plan[k]


def problems(plan: dict, pages: list[docs.Page], site: str) -> list[str]:
    """Everything about a plan that a program can check without trusting the model."""
    bad = []
    for q in _quotes(plan):
        n = q["page"]
        if not (0 <= n < len(pages)):
            bad.append(f"There is no page number {n}.")
        elif not docs.really_says(pages[n].text, q["quote"]):
            where = next((i for i, p in enumerate(pages) if docs.really_says(p.text, q["quote"])), None)
            if where is None:
                bad.append(f'This quote isn\'t in the docs word for word: "{q["quote"][:160]}"')
            else:
                q["page"] = where                               # right words, wrong page number: easy to put right
    kinds = sorted(f["kind"] for f in plan["findings"])
    if kinds != ["gap", "limit", "people", "usage"]:
        bad.append("findings must have exactly one each of people, usage, limit and gap.")
    if ".".join(plan["api_host"].split(".")[-2:]) != ".".join(site.split(".")[-2:]):
        bad.append(f"api_host is {plan['api_host']}, which doesn't belong to the same company as {site}.")
    if len(plan["questions"]) != 2 or any(len(q["options"]) != 2 or not 0 <= q["suggested"] < 2 or q["options"][0]["turns_on"] == q["options"][1]["turns_on"] for q in plan["questions"]):
        bad.append("There must be exactly two questions with two options each, one that turns the decision on and one that turns it off.")
    if any(":write" in p["scope"] or "write" in p["scope"].split(":")[-1] for p in plan["permissions"]):
        bad.append("The integration is read-only, so it must not ask for a permission that can change things.")
    if any(not e["path"].startswith("/") for e in plan["endpoints"]):
        bad.append("Every endpoint path starts with /.")
    return bad


def make(brain: Brain, pages: list[docs.Page], site: str) -> tuple[dict, dict]:
    """The plan, plus how many quotes were checked. One retry, then we stop rather than show something unproven."""
    prompt = prompts.plan(pages)
    plan = brain.ask("plan", prompts.PLAN_SYSTEM, prompt, prompts.PLAN_SCHEMA, WRITER, "medium")
    bad = problems(plan, pages, site)
    first = len(bad)
    if bad:
        plan = brain.ask("plan-again", prompts.PLAN_SYSTEM, prompt + "\n\nYour last plan had these problems. Fix them and give the whole plan again:\n" + "\n".join(f"- {b}" for b in bad), prompts.PLAN_SCHEMA, WRITER, "medium")
        bad = problems(plan, pages, site)
    if bad:
        raise BrainError("Pip couldn't back up its plan with the docs, so it stopped. " + bad[0])
    order = {"people": 0, "usage": 1, "limit": 2, "gap": 3}
    plan["findings"].sort(key=lambda f: order[f["kind"]])
    for q in _quotes(plan):
        q["from"] = short(pages[q["page"]].title)
    return plan, {"quotes": len(list(_quotes(plan))), "corrected": first}


def rules_for(plan: dict) -> Rules:
    """The gateway's rules for this app. The plan can add to what's blocked. It can never take anything away."""
    import re
    paths, fields = list(ALWAYS_BLOCKED), list(ALWAYS_HIDDEN)
    keep = {"uri", "id", "name", "email", "role", "user", "collection", "pagination", "resource", "status", "start_time", "current_organization", "organization", "event_memberships", "next_page", "next_page_token", "data", "items", "results", "records", "number", "settings", "type", "count"}
    for p in plan["private"]:
        for x in p["paths"]:
            rx = "^" + re.sub(r"\\\{[^}]*\\\}", "[^/]+", re.escape(urlsplit(x).path or x)) + "$"
            if not any(re.search(rx, e["path"]) for e in plan["endpoints"]):
                paths.append(rx)
        fields += [f.split(".")[-1].strip("[]") for f in p["fields"] if f.split(".")[-1].strip("[]") not in keep]
    return Rules(hosts=(plan["api_host"],), blocked_paths=tuple(dict.fromkeys(paths)), hidden_fields=tuple(dict.fromkeys(fields)))
