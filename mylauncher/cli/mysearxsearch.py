"""
mysearxsearch.py - ask YOUR OWN SearXNG (the Docker container) one question, politely (Step 20.21).

    ml searx properties of groups           (the launcher:  docker search_searx properties of groups)

WHAT IT DOES: ONE search (one request), printed as a numbered list: title, address, a short text. Nothing else leaves your Mac.

WHY "POLITELY": SearXNG does not own a search index. It asks Google, Brave, DuckDuckGo... for you, from YOUR IP address, and those
engines answer "too many requests" or show a CAPTCHA when a program asks too often. Worse, SearXNG then SUSPENDS that engine (an hour for
"too many requests", a day for a CAPTCHA) and every later search returns nothing: "No results ... Suspended: too many requests". So this
module is gentle and says clearly what happens:

  * only the FEW searches you ask for; no query variants, no second page, no downloading of pages;
  * links to sites that are no use as reference material (youtube, facebook, ...) are dropped from the list (`searx.exclude`);
  * when the engines DENY the search (no result and a word like "too many requests" / "CAPTCHA" / "Suspended" / "access denied"):
      wait `wait_seconds` (30), then 60, 120, 240 (a power of two each time) and try again; after `max_denials` (4) denials it STOPS and says what to do;
  * when a denial is a CAPTCHA it CALLS YOUR ATTENTION (a notification, the bell, and your browser (Zen) opens that engine so you can solve it) and,
    if you are at a terminal, waits for Enter. HONEST LIMIT: the CAPTCHA is shown to SearXNG's request, not to you; solving it in the browser from
    the same Mac sometimes lifts the block of your address, sometimes not. And an engine that SearXNG already suspended stays suspended until
    the container restarts:  docker searx restart.

Everything that touches the world (the HTTP request, waiting, the notification, the browser, the question) is a parameter with the real one as the
default, so the tests use fakes and never wait, never open a browser and never need Docker.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse
from urllib.request import Request, urlopen

BLOCKED = re.compile(r"too many requests|captcha|suspended|access denied|rate limit", re.IGNORECASE)
MAX_QUERY_CHARS = 400
MAX_RESPONSE_BYTES = 5_000_000
EXCLUDE_DEFAULT = ("youtube.com", "youtu.be", "facebook.com", "instagram.com", "tiktok.com", "twitter.com", "x.com", "pinterest.com", "udemy.com")

# Where to solve a CAPTCHA, by engine name (the first word of the note, e.g. "duckduckgo: CAPTCHA"). Anything else: DuckDuckGo.
CAPTCHA_PAGES = {
    "duckduckgo": "https://duckduckgo.com/?q={q}",
    "brave": "https://search.brave.com/search?q={q}",
    "google": "https://www.google.com/search?q={q}",
    "startpage": "https://www.startpage.com/do/search?q={q}",
    "bing": "https://www.bing.com/search?q={q}",
}


@dataclass(frozen=True)
class SearxSettings:
    """conf/myconfiguration.json -> section "searx"."""

    url: str = "http://localhost:8080"
    results: int = 8  # how many results to show
    timeout: float = 30.0
    exclude: tuple = EXCLUDE_DEFAULT
    wait_seconds: float = 30.0  # first wait after a denial; then x2, x4, x8
    max_denials: int = 4
    browser: str = "Zen"  # opened to solve a CAPTCHA ("" = your default browser)


class SearxProblem(Exception):
    """An expected problem: the message says what to do."""


@dataclass
class Answer:
    """What a SearXNG search found.

    Attributes:
        results: [(title, url, snippet)], after dropping excluded sites and duplicates.
        notes: engine problems such as "brave: too many requests".
        dropped: how many results were hidden because their site is in `searx.exclude`.
    """
    results: list  # [(title, url, snippet)] after dropping the excluded sites
    notes: list  # "brave: too many requests"...
    dropped: int = 0  # results hidden because of `exclude`


def is_denied(notes) -> bool:
    """True when any note says an engine denied us (too many requests, blocked...)."""
    return any(BLOCKED.search(note) for note in notes)


def has_captcha(notes) -> bool:
    """True when any note mentions a CAPTCHA."""
    return any("captcha" in note.lower() for note in notes)


def excluded(url: str, exclude) -> bool:
    """Tell whether a URL belongs to an excluded site.

    Args:
        url: an address. exclude: domains such as ["justtothepoint.com"].

    Returns:
        True if the host equals a listed domain or is a subdomain of it.
    """
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in exclude)


def fetch(query: str, settings: SearxSettings) -> dict:
    """ONE request to SearXNG, the parsed JSON. SearxProblem for every expected failure."""
    params = {"q": query, "format": "json", "categories": "general"}
    request = Request(f"{settings.url.rstrip('/')}/search?{urlencode(params)}", headers={"Accept": "application/json", "User-Agent": "mylauncher-searx/1.0"})
    try:
        with urlopen(request, timeout=settings.timeout) as reply:
            raw = reply.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        hint = {403: " The json format is off: settings.yml needs  search: formats: [html, json]  (searx.sh reconfigure writes it).", 429: " SearXNG's limiter is on: set  server: limiter: false."}.get(exc.code, "")
        raise SearxProblem(f"SearXNG answered HTTP {exc.code}.{hint}") from None
    except (URLError, OSError) as exc:
        raise SearxProblem(f"nothing answers at {settings.url} ({getattr(exc, 'reason', exc)}). Start it first:  docker searx start") from None
    if len(raw) > MAX_RESPONSE_BYTES:
        raise SearxProblem("SearXNG answered with more data than expected")
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        raise SearxProblem(f"{settings.url} did not answer with JSON: is it really your SearXNG?") from None
    if not isinstance(data, dict):
        raise SearxProblem("unexpected answer from SearXNG")
    return data


def clean(text, limit: int = 300) -> str:
    """Make a text safe and short for display.

    Args:
        text: anything (None gives ""); HTML tags are replaced by spaces, whitespace squeezed.
        limit: maximum length; longer text is cut and ends with "…".
    """
    text = " ".join(re.sub(r"<[^>]+>", " ", str(text or "")).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def parse(data: dict, settings: SearxSettings) -> Answer:
    """Turn SearXNG's JSON into an `Answer`.

    Args:
        data: the decoded JSON. settings: SearxSettings (exclude, result limit...).

    Returns:
        An Answer with clean (title, url, snippet) triples: only http(s) URLs with a title, no excluded site, no duplicate URL.
    """
    results, seen, dropped = [], set(), 0
    for item in data.get("results") if isinstance(data.get("results"), list) else []:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        title = clean(item.get("title"), 160)
        if not title or urlparse(url).scheme not in ("http", "https"):
            continue
        if excluded(url, settings.exclude):
            dropped += 1
            continue
        if url in seen:
            continue
        seen.add(url)
        results.append((title, url, clean(item.get("content"))))
    notes = [": ".join(str(x) for x in pair) for pair in (data.get("unresponsive_engines") if isinstance(data.get("unresponsive_engines"), list) else []) if isinstance(pair, (list, tuple))]
    return Answer(results[: settings.results], notes, dropped)


def notify(text: str, run=subprocess.run) -> None:
    """macOS notification plus the terminal bell (best effort)."""
    sys.stdout.write("\a")
    sys.stdout.flush()
    try:
        run(["osascript", "-e", "on run argv", "-e", 'display notification (item 1 of argv) with title "SearXNG needs you"', "-e", "end run", text], capture_output=True, text=True)
    except OSError:
        pass


def open_url(url: str, browser: str, run=subprocess.run) -> None:
    """Open a page in the browser (so you can solve a CAPTCHA).

    Args:
        url: the page. browser: an application name (`open -a`), or "" for the default browser.
        run: how to run commands (tests pass a fake).

    Side effects:
        Runs `open`; a failure to start it is ignored.
    """
    command = ["open", "-a", browser, url] if browser else ["open", url]
    try:
        run(command, capture_output=True, text=True)
    except OSError:
        pass


def captcha_page(notes, query: str) -> str:
    """Choose the page where the CAPTCHA of the blocking engine can be solved.

    Args:
        notes: engine notes. query: the search, URL-quoted into the page address.

    Returns:
        The CAPTCHA page of the engine named in the first CAPTCHA note, or the DuckDuckGo one by default.
    """
    for note in notes:
        if "captcha" in note.lower():
            engine = note.split(":")[0].strip().lower()
            for name, page in CAPTCHA_PAGES.items():
                if engine.startswith(name):
                    return page.format(q=quote(query))
    return CAPTCHA_PAGES["duckduckgo"].format(q=quote(query))


def search(query: str, settings: SearxSettings, *, fetch=fetch, sleep=time.sleep, say=lambda text: print(text, file=sys.stderr), notify=notify,
           open_page=open_url, ask=None) -> Answer:
    """One question, answered; or SearxProblem after `max_denials` denials. `ask(prompt) -> str` is used only after a CAPTCHA (None = do not ask)."""
    query = " ".join((query or "").split())[:MAX_QUERY_CHARS]
    if not query:
        raise SearxProblem("say what to search for, for example:  ml searx properties of groups")
    wait = settings.wait_seconds
    for denial in range(1, settings.max_denials + 1):
        answer = parse(fetch(query, settings), settings)
        if answer.results:
            return answer
        if not is_denied(answer.notes):
            if answer.dropped:
                raise SearxProblem(f"every result came from a site you excluded (searx.exclude): {answer.dropped} hidden")
            return answer  # nothing found, nobody complained: an honest "no results"
        say(f"denied ({denial}/{settings.max_denials}): " + "; ".join(answer.notes))
        if denial == settings.max_denials:
            break
        if has_captcha(answer.notes):
            notify("An engine asks for a CAPTCHA. Solve it in the browser that just opened, then press Enter in the terminal.")
            open_page(captcha_page(answer.notes, query), settings.browser)
            if ask is not None:
                try:
                    reply = ask("Solved it? Enter = try again, q = stop: ")
                except EOFError:
                    reply = ""
                if reply.strip().lower().startswith("q"):
                    raise SearxProblem("stopped by you")
        say(f"waiting {wait:.0f} s before trying again (it doubles after every denial)...")
        sleep(wait)
        wait *= 2
    raise SearxProblem(
        f"the engines denied the search {settings.max_denials} times. Stopping, so the block does not get worse.\n"
        "  * An engine that says 'Suspended' stays suspended inside the container until it restarts:  docker searx restart\n"
        "  * Otherwise wait some minutes (or an hour), and search less often.")


def format_answer(answer: Answer, query: str) -> str:
    """Format an `Answer` as text for people.

    Args:
        answer: the Answer. query: what was searched.

    Returns:
        A numbered list (title, URL, snippet), plus notes about hidden results and engines that did not answer; or "No results for ..." with the reasons.
    """
    if not answer.results:
        return f"No results for {query!r}." + ("\n(engines not responding: " + "; ".join(answer.notes) + ")" if answer.notes else "")
    lines = [f"SearXNG: {query!r}"]
    for number, (title, url, snippet) in enumerate(answer.results, 1):
        lines.append(f"{number}. {title}\n   {url}" + (f"\n   {snippet}" if snippet else ""))
    if answer.dropped:
        lines.append(f"({answer.dropped} result(s) from excluded sites were hidden: searx.exclude)")
    if answer.notes:
        lines.append("(engines not responding: " + "; ".join(answer.notes) + ")")
    return "\n".join(lines)
