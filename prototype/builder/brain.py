"""The AI models, behind one small door. Three ways in:

  api      the official Claude API, with your own sign-in or key
  code     Claude Code on this computer, handy while developing
  replay   the saved answers from a real run, so the prototype works with no key at all
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, Iterator

WRITER = "claude-opus-5-6"                                    # understands the docs, writes and repairs the code
READER = "claude-haiku-5-5"                                   # skims the long list of pages
NAMES = {"claude-opus-5-6": "Claude Opus 5.6", "claude-sonnet-5-6": "Claude Sonnet 5.6", "claude-haiku-5-5": "Claude Haiku 5.5"}
PRICES = {"claude-opus-5-6": (4.0, 20.0, 0.20, 5.0), "claude-sonnet-5-6": (2.0, 10.0, 0.10, 2.5), "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125)}   # dollars per million tokens: in, out, cache read, cache write


class BrainError(Exception):
    """Something the person can act on."""


def cost(model: str, use: dict) -> float:
    i, o, r, w = PRICES.get(model, PRICES[WRITER])
    return (use.get("in", 0) * i + use.get("out", 0) * o + use.get("cache_read", 0) * r + use.get("cache_write", 0) * w) / 1e6


class Brain:
    way = "none"

    def __init__(self):
        self.calls: list[dict] = []
        self._lock = threading.Lock()

    # each way in provides this: yields text as it arrives and returns the token counts
    def _run(self, task: str, system: str, prompt: str, model: str, effort: str, schema: dict | None) -> Iterator[str]:
        raise NotImplementedError

    def stream(self, task: str, system: str, prompt: str, model: str = WRITER, effort: str = "medium", schema: dict | None = None, on_text: Callable[[str], None] | None = None) -> str:
        began, parts, use = time.monotonic(), [], {}
        gen = self._run(task, system, prompt, model, effort, schema)
        while True:
            try:
                bit = next(gen)
            except StopIteration as e:
                use = e.value or {}
                break
            parts.append(bit)
            if on_text:
                on_text(bit)
        text = "".join(parts)
        with self._lock:
            self.calls.append({"task": task, "model": use.get("model", model), "seconds": round(use.get("seconds", time.monotonic() - began), 1), "in": use.get("in", 0), "out": use.get("out", 0), "cache_read": use.get("cache_read", 0), "cache_write": use.get("cache_write", 0), "cost": round(cost(use.get("model", model), use), 4), "text": text})
        return text

    def ask(self, task: str, system: str, prompt: str, schema: dict, model: str = WRITER, effort: str = "medium") -> dict:
        for attempt in (1, 2):
            text = self.stream(task, system, prompt, model, effort, schema)
            try:
                return json.loads(text)
            except ValueError:
                if attempt == 2:
                    raise BrainError("The model's answer couldn't be read. Try again.") from None

    def bill(self) -> dict:
        return {"calls": len(self.calls), "cost": round(sum(c["cost"] for c in self.calls), 4), "seconds": round(sum(c["seconds"] for c in self.calls), 1), "models": sorted({c["model"] for c in self.calls})}


class ApiBrain(Brain):
    way = "api"

    def __init__(self):
        super().__init__()
        try:
            import anthropic
        except ImportError:
            raise BrainError("The Claude SDK isn't installed. Run: pip install -r prototype/requirements.txt") from None
        self.sdk = anthropic
        self.client = anthropic.Anthropic()

    def _run(self, task, system, prompt, model, effort, schema):
        a = self.sdk
        out = {"effort": effort}
        if schema:
            out["format"] = {"type": "json_schema", "schema": schema}
        ask = dict(model=model, max_tokens=32000, system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}], messages=[{"role": "user", "content": prompt}], output_config=out)
        try:
            if model == READER:                                   # Haiku has no server-side fallback
                box = self.client.messages.stream(**ask)
            else:
                box = self.client.beta.messages.stream(**ask, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
            with box as s:
                for bit in s.text_stream:
                    yield bit
                done = s.get_final_message()
        except a.AuthenticationError:
            raise BrainError("Claude didn't accept the sign-in. Check your key, or sign in again.") from None
        except a.PermissionDeniedError:
            raise BrainError("This Claude account can't use that model.") from None
        except a.RateLimitError:
            raise BrainError("Claude is rate limiting this account. Wait a minute and try again.") from None
        except a.APIStatusError as e:
            raise BrainError(f"Claude answered with an error ({e.status_code}). Try again.") from None
        except a.APIConnectionError:
            raise BrainError("Couldn't reach Claude. Check the internet connection.") from None
        if done.stop_reason != "end_turn":
            raise BrainError({"refusal": "The model declined this request.", "max_tokens": "The answer was too long and got cut off."}.get(done.stop_reason, f"The model stopped early ({done.stop_reason}). Try again."))
        u = done.usage
        return {"model": done.model if done.model in PRICES else model, "in": u.input_tokens, "out": u.output_tokens, "cache_read": u.cache_read_input_tokens or 0, "cache_write": u.cache_creation_input_tokens or 0}


class CodeBrain(Brain):
    """Claude Code, with its tools, settings and memory switched off, so it only sees the prompt."""
    way = "code"

    def _run(self, task, system, prompt, model, effort, schema):
        cmd = ["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--system-prompt", system, "--output-format", "stream-json", "--include-partial-messages", "--verbose"]
        if schema:
            cmd += ["--json-schema", json.dumps(schema)]
        import tempfile
        with tempfile.TemporaryDirectory() as quiet:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=quiet)
            threading.Thread(target=lambda: (p.stdin.write(prompt), p.stdin.close()), daemon=True).start()
            timer = threading.Timer(420, p.kill)
            timer.start()
            result, streamed = None, False
            try:
                for line in p.stdout:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    if e.get("type") == "stream_event" and not schema:
                        d = e["event"].get("delta", {})
                        if d.get("type") == "text_delta":
                            streamed = True
                            yield d["text"]
                    elif e.get("type") == "result":
                        result = e
            finally:
                timer.cancel()
                p.wait()
        if not result or result.get("is_error"):
            raise BrainError(f"Claude Code couldn't answer: {str((result or {}).get('result') or 'no answer')[:200]}")
        if schema:
            yield json.dumps(result.get("structured_output")) if result.get("structured_output") is not None else result.get("result", "")
        elif not streamed:
            yield result.get("result", "")
        u = result.get("usage", {})
        return {"model": model, "in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0)}


class ReplayBrain(Brain):
    """Plays back a real run. The code it returns still runs for real in the sandbox."""
    way = "replay"

    def __init__(self, path: Path, speed: float = 1.0):
        super().__init__()
        self.saved = json.loads(Path(path).read_text())
        self.speed = speed

    def has(self, task: str) -> bool:
        return task in self.saved["calls"]

    def _run(self, task, system, prompt, model, effort, schema):
        c = self.saved["calls"].get(task)
        if not c:
            raise BrainError("The saved run doesn't include this step. Add a Claude sign-in or key to try your own.")
        text, pace = c["text"], self.speed
        if schema:
            time.sleep(min(c["seconds"], 5.0) * pace)
            yield text
        else:
            wait = min(c["seconds"], 14.0) * pace
            step = max(12, len(text) // 260)
            for i in range(0, len(text), step):
                yield text[i:i + step]
                time.sleep(wait / max(1, len(text) / step))
        return {"model": c["model"], "seconds": c["seconds"], **{k: c[k] for k in ("in", "out", "cache_read", "cache_write")}}


def signed_in() -> bool:
    """Is there a Claude API sign-in on this computer? (An unset key alone doesn't mean there isn't.)"""
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_PROFILE"):
        return True
    ant = shutil.which("ant") or str(Path.home() / ".local/bin/ant")
    if not Path(ant).exists():
        return False
    try:
        said = subprocess.run([ant, "auth", "status"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return "(active) *" in said


def choose(recording: Path, way: str | None = None) -> Brain:
    way = way or os.environ.get("PIP_BRAIN") or ("api" if signed_in() else "replay")
    if way == "api":
        return ApiBrain()
    if way == "code":
        if not shutil.which("claude"):
            raise BrainError("Claude Code isn't installed on this computer.")
        return CodeBrain()
    if not recording.exists():
        raise BrainError("There's no saved run yet, and no Claude sign-in.")
    return ReplayBrain(recording, float(os.environ.get("PIP_SPEED", "1")))
