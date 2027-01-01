"""Writes, repairs and changes the six files. Nothing written here runs until guard.inspect has read it."""
from __future__ import annotations

import re

from . import prompts
from .brain import WRITER, Brain
from .guard import PARTS

HEAD = re.compile(r"^=== ([a-z_]+\.py)\s*$")


class Splitter:
    """Turns the model's stream into files while it is still being written."""

    def __init__(self, tell=None):
        self.tell = tell or (lambda e: None)
        self.buf, self.name, self.why = "", "", ""
        self.files: dict[str, list[str]] = {}

    def feed(self, text: str):
        self.buf += text
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            self._line(line)

    def _line(self, line: str):
        m = HEAD.match(line)
        if m:
            if self.name:
                self.tell({"type": "part-done", "file": self.name})
            self.name = m[1]
            self.files[self.name] = []
            self.tell({"type": "part", "file": self.name, "title": PARTS.get(self.name, self.name)})
        elif line.startswith("WHY:") and not self.name:
            self.why = line[4:].strip()
            self.tell({"type": "why", "say": self.why})
        elif self.name and not line.startswith("```"):
            self.files[self.name].append(line)
            self.tell({"type": "line", "file": self.name, "text": line})

    def end(self) -> dict[str, str]:
        if self.buf:
            self._line(self.buf)
            self.buf = ""
        if self.name:
            self.tell({"type": "part-done", "file": self.name})
        return {n: "\n".join(ls).strip("\n") + "\n" for n, ls in self.files.items()}


def first_draft(brain: Brain, plan: dict, pages, answers: list[str], fields: list[str], tell, model: str = WRITER, task: str = "write") -> dict[str, str]:
    s = Splitter(tell)
    brain.stream(task, prompts.WRITE_SYSTEM, prompts.write(plan, pages, answers, fields), model, "medium", on_text=s.feed)
    return s.end()


def repair(brain: Brain, files: dict, problems: list[dict], trail: list[str], tell, task: str, extra: str = "", model: str = WRITER) -> tuple[dict[str, str], str]:
    s = Splitter(tell)
    brain.stream(task, prompts.FIX_SYSTEM, prompts.fix(files, problems, trail, extra), model, "medium", on_text=s.feed)
    return {**files, **s.end()}, s.why


def change(brain: Brain, files: dict, wish: str, agreed: str, tell, task: str) -> tuple[dict[str, str], str]:
    s = Splitter(tell)
    brain.stream(task, prompts.MAKE_SYSTEM, prompts.make(files, wish, agreed), WRITER, "medium", on_text=s.feed)
    return {**files, **s.end()}, s.why


def blocks(code: str) -> list[dict]:
    """Splits a file into note + code pairs, for the plain-words column."""
    out = []
    for line in code.split("\n"):
        m = re.match(r"^\s*#:\s*(.+)$", line)
        if m:
            out.append({"note": m[1].strip(), "code": []})
        elif out:
            out[-1]["code"].append(line)
        elif line.strip():
            out.append({"note": "", "code": [line]})
    for b in out:
        while b["code"] and not b["code"][-1].strip():
            b["code"].pop()
        while b["code"] and not b["code"][0].strip():
            b["code"].pop(0)
        b["code"] = "\n".join(b["code"])
    return [b for b in out if b["code"]]
