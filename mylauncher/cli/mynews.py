"""news: headlines from RSS/Atom feeds, with only the standard library (no feedparser to install).

Why this shape (it is your feeds.py, rebuilt for the launcher):
  * the feeds live in conf/feeds.json: {"categories": {"news": [urls], "games": [...], "finance": [...]}} (add your own);
  * all feeds of a category are fetched at the same time (ThreadPoolExecutor, like feeds.py) with a short timeout;
  * the answer is cached in a file for a few minutes: the launcher runs a new `ml search` at EVERY keystroke and must
    answer at once, so the launcher only READS the cache and a row "Refresh" fills it (the same code as `ml news --refresh`);
  * a feed that fails is skipped and reported, it never breaks the others.

Everything that touches the network or the clock is a parameter (fetcher, now), so the tests need neither.

GUIDED TOUR: five parts, from bottom-level to top-level.
  1. FEEDS FILE      load_feeds, source_name           conf/feeds.json -> {category: [urls]}; "nytimes.com" from a long address.
  2. PARSING         clean_text, parse_date, _local, _child_text, parse_feed     XML text -> a list of plain dicts. The hardest part.
  3. FETCHING        default_fetcher, fetch_category, dedupe        download all feeds of a category AT THE SAME TIME, merge, remove duplicates.
  4. CACHE           cache_file, save_cache, read_cache, is_fresh, refresh, get      remember the answer for a few minutes.
  5. CHOOSING        select, age, split_query                        what to show for what you typed.

WHAT IS RSS/ATOM? A web site publishes a small XML file listing its latest articles (title, link, date, summary). RSS 2.0 calls each one <item>, Atom calls it
<entry>, and they spell the link and the date differently. parse_feed accepts all of them. XML is a tree of tags; `ET.fromstring` builds the tree and
`root.iter()` visits every node in it.
THE KEY DESIGN POINT - the launcher must answer instantly: it runs a new `ml search` at EVERY keystroke, and downloading feeds takes seconds. So the launcher only
READS the cache, and a "Refresh" row (or `ml news --refresh`) FILLS it. Two speeds, one cache file in between.
"""
from __future__ import annotations

import email.utils
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

USER_AGENT = "Mozilla/5.0 (compatible; mylauncher-news/1.0)"
MAX_SUMMARY = 300


class NewsError(Exception):
    """A problem the person can fix (missing feeds file, unknown category); the message says how."""


def load_feeds(path: Path) -> dict:
    """{category: [urls]} from feeds.json."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise NewsError(f"feeds file not found: {path}  (create it: {{\"categories\": {{\"news\": [\"https://…/rss\"]}}}})") from None
    except (OSError, json.JSONDecodeError) as error:
        raise NewsError(f"cannot read {path}: {error}") from None
    categories = data.get("categories") if isinstance(data, dict) else None
    if not isinstance(categories, dict) or not categories:
        raise NewsError(f"{path}: expected {{\"categories\": {{\"news\": [urls]}}}}")
    result = {}
    for name, urls in categories.items():
        if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
            raise NewsError(f"{path}: category {name!r} must be a list of feed addresses")
        result[str(name).lower()] = [u.strip() for u in urls if u.strip().startswith(("http://", "https://"))]
    return result


# urlparse cuts a URL in parts: urlparse("https://rss.nytimes.com/a/b.xml") -> netloc "rss.nytimes.com", path "/a/b.xml".
# We keep the last two pieces of the host ("nytimes.com"). Feedburner is special: every feed lives on feedburner.com, and the useful name is in the path.
def source_name(url: str) -> str:
    """nytimes.com from https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml; feedburner: the first path part."""
    parsed = urlparse(url)
    host = parsed.netloc
    if "feedburner.com" in host:
        parts = parsed.path.strip("/").split("/")
        return parts[-1] if parts and parts[-1] else host
    host = host[4:] if host.startswith("www.") else host
    pieces = host.split(".")
    return ".".join(pieces[-2:]) if len(pieces) > 2 else host


def clean_text(text: str) -> str:
    """Feed summaries often contain HTML. Remove tags (anything between < and >), turn &nbsp; into a space, collapse runs of spaces/newlines into one."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"&nbsp;", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# TWO date formats exist in feeds: RSS uses RFC 822 ("Thu, 26 Nov 2026 10:00:00 +0100"), Atom uses ISO 8601 ("2026-11-26T09:00:00Z"). Python has a
# parser for each; we try one then the other, and return 0 for "I cannot tell" (undated entries are kept by select()). A "timestamp" is seconds since
# 1 January 1970 UTC: a plain number, easy to compare and sort. `"Z"` (zulu = UTC) is replaced by "+00:00" because older fromisoformat versions do not know "Z".
def parse_date(text: str) -> float:
    """Seconds since 1970 from an RSS date (RFC 822) or an Atom date (ISO 8601); 0 if it is not understood."""
    text = (text or "").strip()
    if not text:
        return 0.0
    try:
        return email.utils.parsedate_to_datetime(text).timestamp()
    except (TypeError, ValueError):
        pass
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.timestamp()
    except ValueError:
        return 0.0


# XML tags in feeds often carry a NAMESPACE: "{http://www.w3.org/2005/Atom}title". `rsplit("}", 1)[-1]` keeps what follows the last "}" -> "title".
# The leading underscore in _local and _child_text is a Python convention: "internal helper, not for other files".
def _local(tag: str) -> str:
    """Drop the XML namespace of a tag: "{http://www.w3.org/2005/Atom}title" -> "title"."""
    return tag.rsplit("}", 1)[-1]


def _child_text(node, *names) -> str:
    """Return the text of the first child whose (namespace-free) tag is one of `names` and not empty, else ""."""
    for child in node:
        if _local(child.tag) in names and (child.text or "").strip():
            return child.text.strip()
    return ""


def parse_feed(raw: bytes, source: str) -> list:
    """Entries ({title, url, source, date, summary}) of an RSS 2.0, RSS 1.0 or Atom document. Bad XML gives []."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    entries = []
    for node in root.iter():
        if _local(node.tag) not in ("item", "entry"):
            continue
        title = clean_text(_child_text(node, "title"))
        if not title:
            continue
        link = _child_text(node, "link")
        if not link:  # Atom: <link href="…"/>
            for child in node:
                if _local(child.tag) == "link" and child.get("href"):
                    if child.get("rel", "alternate") == "alternate" or not link:
                        link = child.get("href")
        stamp = parse_date(_child_text(node, "pubDate", "published", "updated", "date"))
        summary = clean_text(_child_text(node, "description", "summary", "content", "encoded"))
        if len(summary) > MAX_SUMMARY:
            summary = summary[: MAX_SUMMARY - 3] + "..."
        entries.append({"title": title, "url": link.strip(), "source": source, "date": stamp, "summary": summary})
    return entries


def default_fetcher(url: str, timeout: float) -> bytes:
    """Download a feed.

    Args:
        url: the feed address. timeout: seconds.

    Returns:
        The raw bytes. Raises urllib errors (the caller reports each failing feed and goes on).
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def fetch_category(urls: list, timeout: float = 8, fetcher=default_fetcher) -> tuple:
    """(entries, failed_urls): every feed at once; a feed that fails goes to `failed`, the rest still count."""
    # `one` is defined INSIDE fetch_category (a closure) so it can see `fetcher` and `timeout`. It never raises: it returns a triple (url, entries, error),
    # so ONE dead feed cannot stop the pool. ThreadPoolExecutor runs `one` for several urls AT THE SAME TIME (threads): 20 feeds take as long as the slowest,
    # not the sum. `pool.map(one, urls)` returns the results in the same order as the urls.
    def one(url):
        """Fetch and parse one feed (runs in a thread).

        Returns:
            (url, entries, error): `entries` is [] and `error` a text when anything went wrong; one bad feed never stops the others.
        """
        try:
            return url, parse_feed(fetcher(url, timeout), source_name(url)), None
        except Exception as error:  # network, HTTP, anything: skip this feed only
            return url, [], str(error)
    if not urls:
        return [], []
    with ThreadPoolExecutor(max_workers=min(20, len(urls))) as pool:
        results = list(pool.map(one, urls))
    entries = [e for _u, found, _err in results for e in found]
    failed = [u for u, found, err in results if err is not None or not found]
    return dedupe(entries), failed


def dedupe(entries: list) -> list:
    """The same article from two feeds shows once (same address, or same title)."""
    # Newest first, so when two entries are duplicates the NEWEST is the one we keep. `seen` remembers both the address and the lower-case title.
    seen, result = set(), []
    for e in sorted(entries, key=lambda e: e["date"], reverse=True):
        key = e["url"] or e["title"].lower()
        if key in seen or e["title"].lower() in seen:
            continue
        seen.add(key)
        seen.add(e["title"].lower())
        result.append(e)
    return result


# ---- cache ---------------------------------------------------------------------------------------------------------

# The cache is ONE small JSON file per category: news-games.json = {"fetched_at": 1790000000.0, "failed": [...], "entries": [...]}.
# re.sub(r"[^a-z0-9_-]", "_", ...) makes sure a strange category name cannot become a strange file name (no slashes).
def cache_file(folder: str, category: str) -> Path:
    """Name the cache file of a category: FOLDER/news-CATEGORY.json (category reduced to a-z, 0-9, "_" and "-")."""
    return Path(folder).expanduser() / f"news-{re.sub(r'[^a-z0-9_-]', '_', category.lower())}.json"


def save_cache(folder: str, category: str, entries: list, failed: list, now: float) -> None:
    """Save the headlines of a category.

    Args:
        folder: the cache folder. category: e.g. "technology". entries: the headlines. failed: feeds that failed. now: Unix time.

    Side effects:
        Writes the JSON file (folder created if needed).
    """
    path = cache_file(folder, category)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fetched_at": now, "failed": failed, "entries": entries}, ensure_ascii=False), encoding="utf-8")


def read_cache(folder: str, category: str) -> dict | None:
    """Read the cache of a category.

    Returns:
        The dict {"fetched_at", "failed", "entries"}, or None when missing, damaged or without entries.
    """
    try:
        data = json.loads(cache_file(folder, category).read_text(encoding="utf-8"))
        return data if isinstance(data.get("entries"), list) else None
    except (OSError, ValueError, AttributeError):
        return None


def is_fresh(cache: dict | None, minutes: int, now: float) -> bool:
    """Tell whether a cache is recent enough to be used.

    Args:
        cache: the dict from `read_cache` or None. minutes: how old it may be (setting news.cache_minutes). now: Unix time.

    Returns:
        True if there is a cache younger than `minutes`.
    """
    return bool(cache) and now - float(cache.get("fetched_at", 0)) < minutes * 60


def refresh(categories: dict, category: str, folder: str, timeout: float, fetcher=default_fetcher, now: float | None = None) -> dict:
    """Fetch a category now and store it. Returns the cache dict."""
    now = time.time() if now is None else now
    if category not in categories:
        raise NewsError(f"unknown category {category!r}; the feeds file has: {', '.join(sorted(categories))}")
    entries, failed = fetch_category(categories[category], timeout, fetcher)
    # IMPORTANT DETAIL: save only when something came back. Offline, every feed fails, and overwriting the cache with an empty list would throw away the
    # last good headlines: better to show old news than none.
    if entries:  # a total failure (offline) must not erase the last good cache
        save_cache(folder, category, entries, failed, now)
    return {"fetched_at": now, "failed": failed, "entries": entries}


def get(categories: dict, category: str, folder: str, minutes: int, timeout: float, force: bool = False, fetcher=default_fetcher, now: float | None = None) -> dict:
    """The cache if it is fresh, otherwise a new fetch (the command line may wait for the network; the launcher never calls this)."""
    now = time.time() if now is None else now
    # Decision: fresh cache -> return it. Otherwise refresh; if that brings nothing, fall back to the old cache (`cached or fresh`).
    cached = read_cache(folder, category)
    if not force and is_fresh(cached, minutes, now):
        return cached
    fresh = refresh(categories, category, folder, timeout, fetcher, now)
    return fresh if fresh["entries"] else (cached or fresh)


# ---- choosing ------------------------------------------------------------------------------------------------------

def select(entries: list, words: str = "", days: int = 7, now: float | None = None) -> list:
    """Newest first; only the last `days` days (undated entries stay); every typed word must appear in title, summary or source."""
    now = time.time() if now is None else now
    # 86400 = seconds in a day (24 * 3600). `all(w in haystack for w in wanted)`: EVERY typed word must appear somewhere (an AND search); with no words,
    # `all([])` is True, so nothing is filtered out - the natural behaviour of "show everything".
    cutoff = now - days * 86400
    wanted = [w for w in words.lower().split() if w]
    chosen = []
    for e in entries:
        if e["date"] and e["date"] < cutoff:
            continue
        haystack = f"{e['title']} {e['summary']} {e['source']}".lower()
        if all(w in haystack for w in wanted):
            chosen.append(e)
    return sorted(chosen, key=lambda e: e["date"], reverse=True)


def age(stamp: float, now: float | None = None) -> str:
    """'5 min ago', '3 h ago', '2 d ago'."""
    if not stamp:
        return "no date"
    seconds = max(0, (time.time() if now is None else now) - stamp)
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    return f"{int(seconds // 86400)} d ago"


def split_query(categories: dict, default: str, text: str) -> tuple:
    """'games zelda' -> ('games', 'zelda'); 'bitcoin' -> (default, 'bitcoin'). The first word is a category only if it is one."""
    parts = text.split(None, 1)
    if parts and parts[0].lower() in categories:
        return parts[0].lower(), parts[1] if len(parts) > 1 else ""
    return default, text.strip()
