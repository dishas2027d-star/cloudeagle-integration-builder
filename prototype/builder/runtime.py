"""The only way an integration can reach the outside world. Every call goes to CloudEagle's gateway, which decides what gets through."""
import json as _json
import sys as _sys
from datetime import datetime as _dt

_out, _in = _sys.stdout, _sys.stdin


class Dropped(Exception):
    """The connection was cut before an answer came back. It is safe to try again."""


class Blocked(Exception):
    """CloudEagle refused this request because it breaks a safety rule. Trying again won't help."""


def _ask(op, **data):
    _out.write(_json.dumps({"op": op, **data}, default=str) + "\n")
    _out.flush()
    line = _in.readline()
    if not line:
        raise SystemExit(3)
    answer = _json.loads(line)
    if answer.get("dropped"):
        raise Dropped("the connection was cut")
    if answer.get("blocked"):
        raise Blocked(answer["blocked"])
    return answer


class Reply:
    """An answer from the app: status, headers and json()."""

    def __init__(self, status, headers, body):
        self.status, self.headers, self._body = status, headers, body

    def json(self):
        return self._body


class http:
    @staticmethod
    def request(method, url, headers=None, params=None, timeout=30):
        a = _ask("request", method=method, url=url, headers=headers or {}, params=params or {}, timeout=timeout)
        return Reply(a["status"], a["headers"], a["body"])

    @staticmethod
    def get(url, headers=None, params=None, timeout=30):
        return http.request("GET", url, headers, params, timeout)


class vault:
    @staticmethod
    def borrow(app):
        """The token for this app. Hand it to the app in a header; never print or log it."""
        return _ask("borrow", app=app)["token"]

    @staticmethod
    def renew(app):
        """A fresh token, for when the app says the current one has expired."""
        return _ask("renew", app=app)["token"]


class clock:
    @staticmethod
    def now():
        """The current time, in UTC."""
        return _dt.fromisoformat(_ask("now")["now"])

    @staticmethod
    def sleep(seconds):
        _ask("sleep", seconds=float(seconds))


def log(message, **details):
    """One line in the run history."""
    _ask("log", message=str(message), details=details)
