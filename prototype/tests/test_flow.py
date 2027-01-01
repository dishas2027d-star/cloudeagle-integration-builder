"""The journey with a scripted model, so every branch can be checked without calling a real one."""
import json
import time
import unittest
from pathlib import Path

from builder import docs, guard, plan, prompts, write
from builder.brain import Brain, BrainError
from builder.flow import Flow, Oops

SAVED = json.loads((Path(__file__).resolve().parent.parent / "recordings" / "calendly.json").read_text())["calls"]
GOOD = SAVED["write"]["text"]


class Script(Brain):
    way = "test"

    def __init__(self, **answers):
        super().__init__()
        self.answers, self.prompts = answers, []

    def _run(self, task, system, prompt, model, effort, schema):
        self.prompts.append((task, system + prompt))
        text = self.answers.get(task.split(":")[0].replace("-", "_"))
        if text is None:
            raise BrainError(f"nothing scripted for {task}")
        yield text
        return {}


def ready(brain) -> Flow:
    f = Flow(brain)
    f.s["plan"] = json.loads(SAVED["plan"]["text"])
    for x in f.s["plan"]["findings"]:
        x["from"] = "docs"
    f.rules = plan.rules_for(f.s["plan"])
    f.pages = [docs.Page("Docs", "https://x", "text")]
    f.decide({}, [])
    go(f, f.connect, "practice")
    return f


def go(f, step, *args):
    f.begin("step", step, *args)
    end = time.time() + 40
    while f.busy and time.time() < end:
        time.sleep(0.02)
    return f.s["stage"]


class Journey(unittest.TestCase):
    def live(self, brain=None):
        f = ready(brain or Script(write=GOOD))
        self.assertEqual(go(f, f.build), "review")
        self.assertEqual(go(f, f.test), "passed")
        f.send(); go(f, f.approve)
        self.assertEqual(go(f, f.sync), "live")
        return f

    def test_link_to_live(self):
        f = self.live()
        self.assertEqual((f.s["live"]["people"], f.s["live"]["idle"], f.s["live"]["buckets"]), (248, 61, [118, 69, 34, 27]))
        self.assertTrue(all(r["ok"] for r in f.s["first"]["rows"]))

    def test_wrong_token_is_turned_away(self):
        f = ready(Script())
        self.assertEqual(go(f, f.connect, "missing"), "refused")
        self.assertEqual([x["ok"] for x in f.s["account"]["found"]], [True, True, False, False])

    def test_answers_change_the_answer_key(self):
        f = ready(Script(write=GOOD))
        q = next(i for i, q in enumerate(f.s["plan"]["questions"]) if q["decides"] == "count_cancelled")
        on = next(i for i, o in enumerate(f.s["plan"]["questions"][q]["options"]) if o["turns_on"])
        f.decide({str(q): on}, [])
        self.assertTrue(f.decided["count_cancelled"])
        r, _ = f._exam(write.Splitter().end() or _files(GOOD))
        self.assertIn("counts", [c["id"] for c in r["checks"] if not c["ok"]])          # code that skips cancelled meetings is now wrong

    def test_planted_mistake_is_caught_and_repaired(self):
        f = ready(Script(write=GOOD, planted_1="WHY: It counted cancelled meetings.\n" + "=== users_and_usage.py\n" + _files(GOOD)["users_and_usage.py"]))
        go(f, f.build)
        self.assertEqual(go(f, f.plant), "passed")
        self.assertEqual(len(f.s["tries"]), 1)

    def test_three_tries_then_a_person(self):
        broken = GOOD.replace('status="active",', "")
        self.assertNotEqual(broken, GOOD)
        same = "WHY: Trying again.\n" + broken
        f = ready(Script(write=broken, fix_1=same, fix_2=same, fix_3=same))
        go(f, f.build)
        self.assertEqual(go(f, f.test), "stuck")
        self.assertEqual(len(f.s["tries"]), 3)
        with self.assertRaises(Oops):
            f.approve()                                          # nothing that failed can be approved

    def test_forbidden_code_never_runs(self):
        f = ready(Script(write=GOOD.replace("=== client.py\n", "=== client.py\nimport os\n"), fix_1="WHY: Removed it.\n" + GOOD))
        go(f, f.build)
        self.assertEqual(go(f, f.test), "passed")
        self.assertIn("safety rules", f.s["tries"][0]["problem"].lower())

    def test_change_of_shape_pauses_and_keeps_the_old_numbers(self):
        f = self.live()
        before = f.s["live"]
        self.assertEqual(go(f, f.rehearse), "paused")
        self.assertIs(f.s["live"], before)
        self.assertFalse(f.s["history"][0]["ok"])

    def test_the_model_never_sees_people_or_tokens(self):
        b = Script(write=GOOD, mend=SAVED["mend-v1"]["text"], wish=SAVED[next(k for k in SAVED if k.startswith("wish:"))]["text"])
        f = self.live(b)
        go(f, f.rehearse); self.assertEqual(go(f, f.mend), "mended")
        go(f, f.wish, "Leave out shared accounts")
        said = "\n".join(p for _, p in b.prompts)
        for p in f.practice.world.people:
            self.assertNotIn(p.email, said)
        self.assertNotIn("practice-token", said); self.assertNotIn("stand-in-", said)

    def test_go_back(self):
        f = self.live()
        f.s["versions"].append(f.s["versions"][0] | {"n": 2, "live": False})
        self.assertEqual(go(f, f.go_back, 2), "live")
        self.assertEqual(f.s["live"]["version"], 2)


class Proof(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(SAVED["plan"]["text"])
        quotes = [q["quote"] for q in plan._quotes(self.plan)]
        self.pages = [docs.Page("Docs", "https://x", "\n".join(quotes))] * (1 + max(q["page"] for q in plan._quotes(self.plan)))

    def test_a_backed_up_plan_passes(self):
        self.assertEqual(plan.problems(self.plan, self.pages, "developer.calendly.com"), [])

    def test_an_invented_quote_is_refused(self):
        self.plan["findings"][0]["quote"] = "Calendly lets everyone read everything for free"
        self.assertTrue(any("word for word" in p for p in plan.problems(self.plan, self.pages, "developer.calendly.com")))
        with self.assertRaises(BrainError):
            plan.make(Script(plan=json.dumps(self.plan), plan_again=json.dumps(self.plan)), self.pages, "developer.calendly.com")

    def test_someone_elses_address_is_refused(self):
        self.plan["api_host"] = "api.calendly.com.evil.example"
        self.assertTrue(any("same company" in p for p in plan.problems(self.plan, self.pages, "developer.calendly.com")))

    def test_permission_to_change_things_is_refused(self):
        self.plan["permissions"][0]["scope"] = "users:write"
        self.assertTrue(any("read-only" in p for p in plan.problems(self.plan, self.pages, "developer.calendly.com")))

    def test_the_plan_cannot_unblock_anything(self):
        self.plan["private"] = []
        self.assertIn("event_guests", plan.rules_for(self.plan).hidden_fields)

    def test_private_addresses_are_never_opened(self):
        for bad in ("http://localhost/x", "https://127.0.0.1/", "https://10.0.0.5/", "https://[::1]/", "https://169.254.169.254/"):
            with self.assertRaises(docs.CantRead):
                docs.check(bad)


def _files(text):
    s = write.Splitter(); s.feed(text)
    return s.end()


if __name__ == "__main__":
    unittest.main()
