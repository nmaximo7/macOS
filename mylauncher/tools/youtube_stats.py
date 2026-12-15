#!/usr/bin/env python3
"""
youtube_stats.py - a neat summary of YOUR YouTube Studio dashboard: views, subscribers and the latest comments (Step 20.22).

    .venv/bin/python tools/youtube_stats.py                 # the launcher favorite `youtube` runs exactly this
    .venv/bin/python tools/youtube_stats.py --comments 8 --keep-open
    .venv/bin/python tools/youtube_stats.py --json           # machine-readable

ONE-TIME SETUP (the only extra install of the whole project, and only for this tool):
    .venv/bin/pip install playwright          # NOT `playwright install`: we drive your own Google Chrome, nothing is downloaded
    (Google Chrome must be in /Applications.)

WHY GOOGLE CHROME ITSELF (and not Chromium, Firefox, Safari or Playwright's bundled browser):
  * Google refuses to let you sign in with anything it recognises as automated or "embedded": you get "This browser or app may not be secure".
    Playwright's own Chromium is recognised (different build, automation flags, no Google components), and so are Firefox/WebKit builds.
  * Your real Google Chrome (`channel="chrome"` below) is the browser Google expects. With a PERSISTENT PROFILE (a folder where Chrome keeps its cookies)
    you sign in BY HAND once, including the Google Authenticator step if you have one, and the next runs are already signed in.
  * `--disable-blink-features=AutomationControlled` removes the flag `navigator.webdriver=true` that tells a website "a program is driving me".
  * `headless=False`: a visible window. Google treats invisible (headless) browsers as bots even more than visible ones.
  Nobody types your password for you: YOU sign in, in Google's own page. This script never sees your password.

WHY NO API: you decided not to use the YouTube Data/Analytics API (it needs a Google Cloud project, an OAuth consent screen and tokens). So this
script READS WHAT YOU WOULD SEE: it asks the page for its visible text (`page.locator("body").inner_text()`) and finds the numbers with regular
expressions. Consequences, honestly:
  * It only works while Studio's interface is in ENGLISH (the labels "Views", "Current subscribers" are searched for), and it can break whenever Google
    changes the dashboard. When a number is not found it says "not found" instead of inventing one: then adjust the patterns in parse_stats().
  * Automated access is not covered by any Google API terms. This script reads only your own dashboard, once, with you present: do not turn it into a loop.

WHERE THE PROFILE LIVES: ~/.config/mylauncher/chrome-youtube-profile (override with --profile). It contains the cookies of your Google session, i.e. the
keys to your account. So it is deliberately NOT inside the mylauncher folder: that folder is zipped, copied and may be committed to git. Never share it.

GUIDED READING: parse_stats (text -> Stats) -> render (Stats -> pretty text) -> fetch_stats (page -> Stats) -> run (opens Chrome, closes it in `finally`)
-> main (arguments, exit code). Everything that touches the world (Playwright, `input`, printing) is a parameter with the real thing as the default,
so tests/test_step20.py runs all of it with fakes: no browser needed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

STUDIO_URL = "https://studio.youtube.com/"
DEFAULT_PROFILE = Path("~/.config/mylauncher/chrome-youtube-profile").expanduser()
NOT_FOUND = "not found"

# A number as Studio prints it: 602, 1,234, 1.234 (some languages), 1.2K, 3M.
NUMBER = r"(\d[\d.,]*\s?[KkMm]?)"
# "Views   602": the label, whitespace (spaces OR a newline, \s+ matches both), the number. Same pattern you gave me, plus the K/M suffix.
VIEWS_RE = re.compile(r"Views\s+" + NUMBER, re.IGNORECASE)
# "Current subscribers\n12"
SUBSCRIBERS_RE = re.compile(r"Current subscribers\s*\n\s*" + NUMBER, re.IGNORECASE)
# "@username\n•\n2 weeks ago\nComment text": @name, a bullet, how long ago, and the first line of the comment. finditer finds ALL of them.
COMMENT_RE = re.compile(r"(@\S+)\s*•\s*([^\n]+)\n([^\n]+)")


@dataclass
class Comment:
    """One comment of your YouTube channel: author, when (as shown by YouTube) and text."""
    author: str
    when: str
    text: str


@dataclass
class Stats:
    """What we found. `None` means "not found in the page" (never a guess)."""

    views_28_days: "str | None" = None
    subscribers: "str | None" = None
    comments: list = field(default_factory=list)


def parse_stats(text: str, max_comments: int = 5) -> Stats:
    """Find the numbers in the visible text of the Studio dashboard. Pure function: the text in, a Stats out (that is why it is easy to test)."""
    stats = Stats()
    if m := VIEWS_RE.search(text):  # `:=` assigns inside the condition (Python 3.8+); the match, or None
        stats.views_28_days = m.group(1).strip()
    if m := SUBSCRIBERS_RE.search(text):
        stats.subscribers = m.group(1).strip()
    seen = set()
    for m in COMMENT_RE.finditer(text):
        key = (m.group(1), m.group(2).strip(), m.group(3).strip())
        if key in seen:  # the dashboard may show the same comment twice (a card and a list)
            continue
        seen.add(key)
        stats.comments.append(Comment(author=key[0], when=key[1], text=key[2]))
        if len(stats.comments) >= max_comments:
            break
    return stats


def render(stats: Stats, *, color: bool = False, width: int = 76, now: "str | None" = None) -> str:
    """The pretty summary. `color=True` adds ANSI colours (the terminal reads \\033[1m as "bold"); False gives plain text (pipes, tests)."""

    def paint(code: str, text: str) -> str:
        """Colour a text with an ANSI code, only when the output is a terminal (`color` of the enclosing function)."""
        return f"\033[{code}m{text}\033[0m" if color else text

    stamp = now or time.strftime("%Y-%m-%d %H:%M")
    inner = width - 4
    # Pad the PLAIN text first and paint afterwards: colour codes are invisible but count as characters, so padding a painted string would misalign the box.
    top = paint("1;36", "╭" + "─" * (width - 2) + "╮")
    out = [top,
           paint("1;36", "│ ") + paint("1", "YouTube Studio".ljust(inner)) + paint("1;36", " │"),
           paint("1;36", "│ ") + paint("2", stamp.ljust(inner)) + paint("1;36", " │"),
           paint("1;36", "╰" + "─" * (width - 2) + "╯"), ""]
    out.append(f"  👁  {paint('1', 'Views, last 28 days')}      {paint('1;32', stats.views_28_days or NOT_FOUND)}")
    out.append(f"  👥  {paint('1', 'Current subscribers')}      {paint('1;32', stats.subscribers or NOT_FOUND)}")
    out.append("")
    out.append(f"  💬  {paint('1', 'Latest comments')}")
    if not stats.comments:
        out.append("      " + paint("2", "none visible on the dashboard"))
    for number, comment in enumerate(stats.comments, 1):
        out.append(f"      {number}. {paint('1;35', comment.author)}  {paint('2', '· ' + comment.when)}")
        for line in textwrap.wrap(comment.text, width=width - 10) or [""]:
            out.append("         " + line)
    if any(v is None for v in (stats.views_28_days, stats.subscribers)):
        out.append("")
        out.append("  " + paint("33", "! a value was not found: is Studio in English and fully loaded? (see the header of this file)"))
    return "\n".join(out)


def fetch_stats(page, max_comments: int = 5, timeout_ms: int = 30_000) -> "tuple[Stats, str]":
    """Wait for the dashboard to finish loading, read its visible text, return (Stats, text)."""
    page.wait_for_load_state("networkidle", timeout=timeout_ms)  # "no network traffic for 0.5 s": the cards have been filled in
    text = page.locator("body").inner_text(timeout=15_000)
    return parse_stats(text, max_comments), text


def looks_loaded(text: str) -> bool:
    """True when the page shows the dashboard (and not a sign-in page or a spinner)."""
    return "Current subscribers" in text or "Channel dashboard" in text


def run(profile_dir: Path, *, max_comments: int = 5, keep_open: bool = False, assume_yes: bool = False, ask=input, say=print, playwright_factory=None) -> Stats:
    """Open Chrome with the persistent profile, show Studio, wait until it is loaded (asking YOU to sign in when needed), read, close.

    ask: replaces `input` in tests. assume_yes: never ask (scheduled runs): then a missing sign-in is an error instead of a question.
    playwright_factory: replaces `sync_playwright` in tests."""
    if playwright_factory is None:
        try:
            from playwright.sync_api import sync_playwright as playwright_factory
        except ImportError:
            raise SystemExit("Playwright is not installed. Run once:  .venv/bin/pip install playwright   (no `playwright install` needed: your own Google Chrome is used)") from None
    profile_dir.mkdir(parents=True, exist_ok=True)
    with playwright_factory() as p:
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                channel="chrome",  # YOUR Google Chrome (must be installed): see the header for why nothing else works
                headless=False,
                args=["--disable-blink-features=AutomationControlled"],
            )
        except Exception as exc:  # Playwright raises its own Error class; we do not need to import it
            raise SystemExit(f"could not start Google Chrome: {str(exc).splitlines()[0]}\nIs Google Chrome installed in /Applications? Is another Chrome using the same profile folder?") from None
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(STUDIO_URL, wait_until="domcontentloaded")
            for attempt in range(3):
                stats, text = fetch_stats(page, max_comments)
                if looks_loaded(text):
                    break
                if assume_yes:
                    raise SystemExit("YouTube Studio is not signed in (or not loaded). Run once without --yes and sign in by hand.")
                ask("Sign in to YouTube Studio in the Chrome window if it asks (Google Authenticator too).\nWhen the dashboard has fully loaded, press Enter here... ")
            else:
                say("! the dashboard text was not recognised; showing what was found")
            if keep_open and not assume_yes:
                say(render(stats, color=sys.stdout.isatty()))
                ask("\nPress Enter to close Chrome... ")
            return stats
        finally:
            context.close()  # ALWAYS: otherwise a Chrome process stays alive and locks the profile folder


def main(argv=None) -> int:
    """Command line of the YouTube statistics tool.

    Args:
        argv: the arguments (None = sys.argv): --profile, --comments N (1-20), --keep-open, --yes, --json.

    Side effects:
        Opens Chrome with your profile and reads YouTube Studio; prints a summary or JSON.
    """
    parser = argparse.ArgumentParser(prog="youtube_stats.py", description="Views, subscribers and latest comments of your YouTube Studio (needs Google Chrome).")
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE, help=f"Chrome profile folder (default {DEFAULT_PROFILE}); it holds your Google cookies: never share it")
    parser.add_argument("--comments", type=int, default=5, help="how many comments to show (default 5)")
    parser.add_argument("--keep-open", action="store_true", help="leave Chrome open until you press Enter")
    parser.add_argument("--yes", action="store_true", help="never ask anything (a missing sign-in is then an error)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of the pretty summary")
    args = parser.parse_args(argv)
    if not 1 <= args.comments <= 20:
        parser.error("--comments must be between 1 and 20")
    stats = run(args.profile.expanduser(), max_comments=args.comments, keep_open=args.keep_open, assume_yes=args.yes)
    if args.json:
        print(json.dumps(asdict(stats), ensure_ascii=False, indent=2))
    elif not args.keep_open:
        print(render(stats, color=sys.stdout.isatty()))
    return 0 if (stats.views_28_days or stats.subscribers) else 1


if __name__ == "__main__":
    sys.exit(main())
