"""Finds and reads an app's API docs. The address comes from a user, so every fetch is checked first."""
from __future__ import annotations

import html
import ipaddress
import re
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

LIMIT = 2_500_000
AGENT = "integration-builder-prototype"


class CantRead(Exception):
    """Why the docs can't be read, in words a customer can act on."""

    def __init__(self, kind: str, say: str):
        super().__init__(say)
        self.kind, self.say = kind, say


@dataclass
class Page:
    title: str
    url: str
    text: str


def check(url: str) -> str:
    """Only public https addresses. Anything on a private network is refused, so this can't be used to look around inside one."""
    if not re.match(r"^[a-z][a-z0-9+.-]*://", url, re.I):
        url = "https://" + url
    parts = urlsplit(url.strip())
    if parts.scheme == "http":
        parts = parts._replace(scheme="https", netloc=parts.hostname or "")
    if parts.scheme != "https" or not parts.hostname or "." not in parts.hostname or parts.username or parts.port not in (None, 443):
        raise CantRead("link", "That doesn't look like a link to a public web page.")
    try:
        found = {i[4][0] for i in socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)}
    except OSError:
        raise CantRead("link", f"There's no site at {parts.hostname}. Check the link for typos.") from None
    if not found or any(not ipaddress.ip_address(a).is_global for a in found):
        raise CantRead("link", "That address is on a private network, so Pip won't open it.")
    return parts.geturl()


class _Stop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url: str, hops: int = 4) -> tuple[str, str, str]:
    """Returns the final address, the content type and the text."""
    opener = urllib.request.build_opener(_Stop)
    for _ in range(hops + 1):
        url = check(url)
        req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/markdown, text/html, text/plain, application/yaml, */*"})
        try:
            with opener.open(req, timeout=20) as r:
                raw = r.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise CantRead("size", "That page is too large to read.")
                return url, r.headers.get("Content-Type", ""), raw.decode(r.headers.get_content_charset() or "utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urljoin(url, e.headers["Location"])
                continue
            if e.code in (401, 403):
                raise CantRead("locked", "That page needs a sign-in, so the docs behind it are hidden.") from None
            raise CantRead("missing" if e.code == 404 else "down", "There's no page at that link." if e.code == 404 else f"The site answered with an error ({e.code}). Try again in a few minutes.") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
            raise CantRead("down", "The site didn't answer. Try again in a few minutes.") from None
    raise CantRead("link", "That link keeps sending Pip somewhere else.")


def plain(text: str) -> str:
    """HTML to readable text, for sites that don't offer markdown."""
    text = re.sub(r"<(script|style|noscript|svg|nav|footer)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"</(p|li|h\d|tr|div|pre|section)>|<br\s*/?>", "\n", text, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", text)).strip()


def _looks_locked(final: str, body: str) -> bool:
    return bool(re.search(r"/(login|signin|sign-in|sso|auth)\b", urlsplit(final).path, re.I)) or (len(plain(body)) < 1500 and bool(re.search(r'type=["\']password', body, re.I)))


def index(url: str) -> dict:
    """The list of pages in these docs: from llms.txt when the site has one, otherwise from the links on the page."""
    final, kind, body = fetch(url)
    if _looks_locked(final, body):
        raise CantRead("locked", "That link leads to a sign-in page, so the docs behind it are hidden.")
    root = f"https://{urlsplit(final).hostname}"
    pages, spec = [], None
    try:
        _, _, listing = fetch(root + "/llms.txt")
        for title, link in re.findall(r"\[([^\]]+)\]\((https://[^)\s]+)\)([^\n]*)", listing) and [(m[0] + (" " + m[2].strip() if m[2].strip(": ") else ""), m[1]) for m in re.findall(r"\[([^\]]+)\]\((https://[^)\s]+)\)([^\n]*)", listing)]:
            if urlsplit(link).hostname == urlsplit(root).hostname:
                pages.append({"title": title.strip()[:200], "url": link})
    except CantRead:
        pass
    if not pages:
        seen = set()
        for link, label in re.findall(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
            link, label = urljoin(final, html.unescape(link)), plain(label).replace("\n", " ")
            if urlsplit(link).hostname == urlsplit(final).hostname and link not in seen and 2 < len(label) < 120:
                seen.add(link)
                pages.append({"title": label, "url": link})
        pages = pages[:400]
    if not pages and len(plain(body)) > 1500:
        pages = [{"title": "The page you gave", "url": final}]
    if not pages:
        raise CantRead("empty", "Pip opened the link but found no API docs there.")
    m = re.search(r"https://[^\s)>\"']+/openapi[^\s)>\"']*\.(?:ya?ml|json)", body) or None
    if not m:
        try:
            _, _, first = fetch(pages[0]["url"])
            m = re.search(r"https://[^\s)>\"']+/openapi[^\s)>\"']*\.(?:ya?ml|json)", first)
        except CantRead:
            m = None
    endpoints = 0
    if m:
        try:
            _, _, text = fetch(m[0])
            endpoints = len(re.findall(r"^    (?:get|post|put|patch|delete):", text, re.M)) or len(re.findall(r'"(?:get|post|put|patch|delete)"\s*:', text))
            spec = m[0]
        except CantRead:
            pass
    return {"asked": url, "opened": final, "site": urlsplit(final).hostname, "pages": pages, "spec": spec, "endpoints": endpoints}


def read(page: dict) -> Page:
    _, kind, text = fetch(page["url"])
    if "html" in kind.lower() or text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
        text = plain(text)
    text = re.sub(r"\A(?:>[^\n]*\n)+", "", text).strip()          # the note some sites put on top for AI readers
    return Page(page["title"], page["url"], text)


def squash(s: str) -> str:
    """Quotes are compared without markdown marks, odd spacing or curly quotes, so formatting can't hide a match."""
    s = html.unescape(s).replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", re.sub(r"[*_`\\|>#]+", " ", s)).strip().lower()


def really_says(page_text: str, quote: str) -> bool:
    q = squash(quote).rstrip(".")
    return len(q) >= 12 and q in squash(page_text)
