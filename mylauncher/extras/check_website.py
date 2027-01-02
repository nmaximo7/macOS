"""
check_website.py - check ALL the links and ALL the images of your Hugo site (served locally) and the live home page.

Why this exists
---------------
Before you upload the site you want to know, in one go, that every link and every image of every page
works on YOUR Hugo server (HUGO_SERVER in the .env of the myPython toolkit, for example 192.168.1.46:1313).
The server is on your own network, so nothing is slowed down on purpose: pages are checked one after the other
as fast as the server answers. (Links to OTHER websites are asked on the internet by your toolkit, exactly as
`check_links` does for one page.)

What it does (nothing is written to your site; it only reads files and asks servers)
------------------------------------------------------------------------------------
  1. reads HUGO_ROOT and HUGO_SERVER from the toolkit (`from myconfig import get_settings`, the same as your other scripts);
  2. asks the Hugo server for its home page ("is it running?"). If it is not, it stops here and says so;
  3. ONE check of the live site, by default https://justtothepoint.com: status 200, an HTML page, a real <title>;
  4. finds every Markdown page under HUGO_ROOT/content (.md and .markdown, hidden files ignored, section pages
     _index.md INCLUDED). Pages with `draft: true` are NOT served, so they are skipped and listed (--include-drafts to check them);
  5. for each page runs YOUR content_links.check_links(page) and content_images.check_images(page) (the theme's
     menu, logo, footer and icons included, as there), and keeps what they print;
  6. prints a summary and writes a Markdown report (default ~/macOS/docs/Temporal/check-website.md) with the verdict
     READY / NOT READY to upload, the problems GROUPED BY TARGET (a broken footer link is one line, not 500) and
     the pages that have them.

Step 20.63 adds the checks of the CONTENT (module site_content.py), all of them read-only:
  * the front matter of every article (keywords, language en/es, title, author, date, categories, featured_image, weight, description;
    firstarticle optional): present, not empty, well written;
  * duplicated pages (two files at the same address, same title, same description);
  * `hugo` builds the whole site in a temporary folder and exits with success (whole-site runs; --no-build skips it, --hugo PATH);
  * sitemap.xml and robots.txt of the live site;
  * --squirrel: the squirrelscan audit (SEO, security, performance) saved as a Markdown file next to the report.
  --no-frontmatter skips the front matter and duplicate checks.

Usage (from the folder of the toolkit, with its virtualenv; `ml check-website` does that for you)
--------------------------------------------------------------------------------------------------
    python check_website.py                       # the whole site
    python check_website.py --section calculus    # only the pages under content/calculus
    python check_website.py --limit 20            # only the first 20 pages (a quick trial)
    python check_website.py --show-ok             # also print the links and images that work
    python check_website.py --no-online           # skip the check of the live site
    python check_website.py --online-url https://example.org
    python check_website.py --report ~/Desktop/site.md
    python check_website.py --include-drafts
    python check_website.py --toolkit ~/macOS/myPython    # where content_links.py, content_images.py, myconfig.py are

Exit code: 0 = READY (nothing broken, live site up), 1 = NOT READY (or the check could not run properly),
2 = wrong use (the settings cannot be read, no content folder...), 130 = you pressed Ctrl+C (a partial report is written).

How to read the answer
----------------------
  ✓ works   ✗ broken (blocks the upload)   ! cannot be verified (another website refuses robots or is slow: open it by hand; it does NOT block)
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import io
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # site_content.py lives next to this file
import site_content as SC  # noqa: E402

DEFAULT_ONLINE_URL = "https://justtothepoint.com"
DEFAULT_REPORT = "~/macOS/docs/Temporal/check-website.md"  # Step 20.65 (mylauncher passes the setting check_website.report)
USER_AGENT = "Mozilla/5.0 (compatible; check-website/1.0; +local)"
MARKDOWN_SUFFIXES = (".md", ".markdown")

# One report line of content_links / content_images, as plain text:
#       12  ✓ 200  /calculus/other/  [next lesson]      (a Markdown link: the line number)
#     head  ✗ 404  /logo.png  [..]  HTTP 404 ...          (a theme link: its place on the page)
LINE_RE = re.compile(r"^\s*(?P<where>.{0,40}?)\s+(?P<sym>[✓✗!–])\s+(?P<status>\d{3}|ERR|-)\s+(?P<rest>.*?)\s*$")
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\]8;[^\x1b]*\x1b\\")
NOTE_WORDS = ("no alt text", "large file")  # an image that works but deserves a look
BAD_TITLES = ("index of /", "welcome to nginx", "404", "not found", "502", "503", "bad gateway", "service unavailable", "error", "it works")


# ---------------------------------------------------------------------------------------------------------------------
# Pure helpers (tested without any network)
# ---------------------------------------------------------------------------------------------------------------------
def strip_ansi(text: str) -> str:
    """Remove colour codes and terminal hyperlinks from a text."""
    return ANSI_RE.sub("", text)


def normalize_server(value: str) -> str:
    """'192.168.1.46:1313' -> 'http://192.168.1.46:1313' (a scheme is added when missing); '' stays ''."""
    value = (value or "").strip().rstrip("/")
    if value and not re.match(r"^[a-z][a-z0-9+.-]*://", value, re.IGNORECASE):
        value = "http://" + value
    return value


def is_draft(path: Path) -> bool:
    """True when the front matter (--- yaml, +++ toml or a json block) says draft: true / draft = true. Unreadable files count as not draft."""
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:6000]
    except OSError:
        return False
    head = head.lstrip("\ufeff")
    for delimiter in ("---", "+++"):
        if head.startswith(delimiter):
            end = head.find("\n" + delimiter, len(delimiter))
            block = head[: end if end > 0 else len(head)]
            return bool(re.search(r"^\s*draft\s*[:=]\s*(true|yes|on|1)\b", block, re.IGNORECASE | re.MULTILINE))
    if head.lstrip().startswith("{"):
        return bool(re.search(r'"draft"\s*:\s*true', head[:2000], re.IGNORECASE))
    return False


def find_pages(content: Path, section: str = "", include_drafts: bool = False):
    """Every Markdown page under `content`: (pages, drafts), both sorted lists of Paths.

    Ignored: hidden folders and files, editor leftovers ending in "~". Section pages (_index.md) are included.
    `section` limits the list to pages whose path (relative to content) starts with it ("calculus" or "calculus/vectors").
    """
    section = section.strip().strip("/")
    pages, drafts = [], []
    for folder, dirs, files in os.walk(content):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            if name.startswith(".") or name.endswith("~") or not name.lower().endswith(MARKDOWN_SUFFIXES):
                continue
            path = Path(folder) / name
            rel = path.relative_to(content).as_posix()
            if section and not (rel == section or rel.startswith(section.rstrip("/") + "/")):
                continue
            (drafts if (not include_drafts and is_draft(path)) else pages).append(path)
    return sorted(pages), sorted(drafts)


def parse_report(text: str) -> list:
    """Turn the plain-text report of one check into a list of dicts {where, sym, status, rest}.

    A line that has a ✗ or a lonely "!" but does not fit the usual shape (a wrapped line) is kept with status "?".
    """
    items = []
    for raw in strip_ansi(text).splitlines():
        match = LINE_RE.match(raw)
        if match:
            items.append(match.groupdict())
        elif "✗" in raw:
            items.append({"where": "?", "sym": "✗", "status": "?", "rest": raw.strip()})
        elif re.search(r"\s!\s+\S", raw):
            items.append({"where": "?", "sym": "!", "status": "?", "rest": raw.strip()})
    return items


def summarize_items(items: list) -> dict:
    """Count what a parsed report says: ok, broken, unsure, and the 'notes' (works, but: no alt text, large file)."""
    out = {"ok": 0, "broken": [], "unsure": [], "notes": [], "skipped": 0}
    for item in items:
        if item["sym"] == "✓":
            out["ok"] += 1
            if any(word in item["rest"].lower() for word in NOTE_WORDS):
                out["notes"].append(item)
        elif item["sym"] == "✗":
            out["broken"].append(item)
        elif item["sym"] == "!":
            out["unsure"].append(item)
        else:
            out["skipped"] += 1
    return out


MATH_CHARS = re.compile(r"[\\^{}$\u2212]")
PRIVATE_HOST = re.compile(r"^(localhost|127\.|0\.0\.0\.0$|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|169\.254\.)", re.IGNORECASE)
LOCAL_SUFFIXES = (".lan", ".local", ".internal", ".home", ".home.arpa", ".localdomain")


def link_target(rest: str) -> str:
    """The address of a link line of the toolkit report ('/algebra/x/  [label]  HTTP 404 ...' gives '/algebra/x/')."""
    return re.split(r"\s{2,}", rest.strip(), maxsplit=1)[0]


def false_alarm_reason(item: dict) -> str:
    """Why a broken link is really not a link, or '' when it deserves a look.

    'math formula'         a page of your site (404) whose target is not an address: `[a](b)` or `[x](y^2)` inside a LaTeX formula is read as a link.
    'tutorial placeholder' an address that only exists in the tutorial text: localhost, a private IP (192.168.x.x), .lan/.local hosts, a host without a dot
                           (Raspberry, IP), your-server-ip, $IPADDRESS, {id}-{slug}...
    """
    if item.get("sym") != "✗":
        return ""
    target = link_target(item["rest"])
    if re.match(r"https?://", target, re.IGNORECASE):
        host = re.match(r"https?://([^/?#]*)", target, re.IGNORECASE).group(1).split("@")[-1]
        name = re.split(r":(?=\d|$)", host)[0].lower()
        if ("{" in target or "}" in target or "$" in host or PRIVATE_HOST.match(name) or name.endswith(LOCAL_SUFFIXES) or "." not in name
                or name.startswith(("your-", "your_", "my-server", "mywebsite"))):
            return "tutorial placeholder"
        return ""
    if item.get("status") == "404" and not target.startswith(("/", "#", ".", "{{")):
        if MATH_CHARS.search(target) or "_{" in target or re.fullmatch(r"[A-Za-z]|\d+", target):
            return "math formula"
    return ""


def fetch(url: str, timeout: float = 15.0, limit: int = 300_000) -> dict:
    """GET `url` (redirects followed). Returns {status, final_url, content_type, body, seconds, error}; never raises."""
    started = time.monotonic()
    result = {"status": 0, "final_url": url, "content_type": "", "body": b"", "seconds": 0.0, "error": ""}
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 (http/https only: the urls come from your settings)
            result.update(status=response.status, final_url=response.geturl(), content_type=response.headers.get("Content-Type", ""), body=response.read(limit))
    except urllib.error.HTTPError as exc:
        result.update(status=exc.code, content_type=exc.headers.get("Content-Type", "") if exc.headers else "", error=f"HTTP {exc.code} {exc.reason}")
        with contextlib.suppress(Exception):
            result["body"] = exc.read(limit)
    except Exception as exc:  # URLError, timeout, SSL, refused, DNS...
        reason = getattr(exc, "reason", exc)
        result["error"] = f"{type(exc).__name__}: {reason}"
    result["seconds"] = time.monotonic() - started
    return result


def page_title(body: bytes) -> str:
    """The text of the first <title> of an HTML page ('' when there is none)."""
    match = re.search(rb"<title[^>]*>(.*?)</title>", body[:200_000], re.IGNORECASE | re.DOTALL)
    return re.sub(r"\s+", " ", match.group(1).decode("utf-8", "replace")).strip() if match else ""


def check_online(url: str, fetcher=fetch) -> dict:
    """ONE check of the live site: is `url` up and is it really your page?

    Returns {url, ok, status, seconds, title, size, final_url, problems:[...]}. It is OK when the status is 2xx, the content is HTML, the page
    is not tiny, and it has a <title> that does not look like a server error page (nginx welcome page, 502, Index of /...).
    """
    got = fetcher(url)
    problems = []
    title = page_title(got["body"])
    if got["error"] and not got["status"]:
        problems.append(got["error"])
    elif not 200 <= got["status"] < 300:
        problems.append(f"HTTP status {got['status']} (expected 200)")
    else:
        if "html" not in got["content_type"].lower():
            problems.append(f"not an HTML page (Content-Type: {got['content_type'] or 'missing'})")
        if len(got["body"]) < 500:
            problems.append(f"the page is tiny ({len(got['body'])} bytes)")
        if not title:
            problems.append("the page has no <title>")
        elif any(word in title.lower() for word in BAD_TITLES):
            problems.append(f"the <title> looks like a server message: {title!r}")
    return {"url": url, "ok": not problems, "status": got["status"], "seconds": got["seconds"], "title": title, "size": len(got["body"]),
            "final_url": got["final_url"], "problems": problems}


def group_problems(pages: list, kind: str, sym: str) -> list:
    """Group the problems of one kind ('links' or 'images') and one symbol ('✗' or '!') by target.

    `pages` is the list of page results. Returns a list of (key, [(page, where), ...]) sorted by how many pages have it (most first), where key
    is (status, text) - the same broken footer link on 300 pages is ONE entry.
    """
    groups = {}
    for page in pages:
        part = page.get(kind)
        if not part:
            continue
        for item in part["summary"]["broken" if sym == "✗" else "unsure"]:
            groups.setdefault((item["status"], item["rest"]), []).append((page["rel"], item["where"]))
    return sorted(groups.items(), key=lambda pair: (-len(pair[1]), pair[0][1]))


def cell(text: str) -> str:
    """Make a text safe inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def where_text(rel: str, where: str) -> str:
    """'calculus/x.md:12' for a Markdown line number, 'calculus/x.md (theme: nav)' for a place of the theme."""
    if where.isdigit():
        return f"{rel}:{where}"
    return f"{rel} (theme: {where})" if where and where != "?" else rel


def extras_summary_rows(run: dict) -> list:
    """The rows of the summary table for the content checks (Step 20.63)."""
    rows = []
    content = run.get("content")
    if content is None:
        rows.append("| Front matter and duplicates | – skipped (--no-frontmatter) |")
    else:
        errors = sum(1 for i in content["issues"] if i[1] == "error")
        dups = [d for d in content["duplicates"] if d[0] == "error"]
        rows.append(f"| Front matter ({content['count']} pages) | {errors} error(s) · {len(content['issues']) - errors} warning(s) |")
        rows.append(f"| Duplicated pages | {len(dups)} address/file error(s) · {len(content['duplicates']) - len(dups)} title/description warning(s) |")
    build = run.get("build")
    if build is None:
        rows.append("| Hugo build | – not run (partial run or --no-build) |")
    elif not build["ran"]:
        rows.append(f"| Hugo build | – NOT CHECKED: {cell(build['note'])} |")
    elif build["ok"]:
        rows.append(f"| Hugo build | ✓ exit 0: {build['pages']} pages, {build['files']} files, {build['seconds']:.0f} s, {len(build['warnings'])} warning(s) |")
    else:
        rows.append(f"| Hugo build | ✗ FAILED (exit {build['exit']}) |")
    if run.get("live_extra"):
        rows.append("| Live sitemap / robots | " + " · ".join(f"{'✓' if x['ok'] else '!'} {x['path']}" + ("" if x["ok"] else f" ({cell(x['note'])})") for x in run["live_extra"]) + " |")
    weight = run.get("image_weight")
    if weight is not None:
        rows.append(f"| Image weight (files above {weight['limit'] / 1_000_000:g} MB) | " + (f"! {len(weight['heavy'])} of {weight['total']}" if weight["heavy"] else f"✓ none of {weight['total']}") + " |")
    if run.get("squirrel"):
        sq = run["squirrel"]
        rows.append(f"| squirrelscan audit | {'✓' if sq['ok'] else '!'} {cell(sq['note'])}" + (f": `{sq['file']}`" if sq["ok"] else "") + (f" ({sq['hidden']} line(s) about rules you ignore left out on purpose; `--squirrel-show-all` keeps them)" if sq.get("hidden") else "") + " |")
    return rows


def extras_sections(run: dict) -> list:
    """The report sections for front matter, duplicates and the Hugo build (Step 20.63)."""
    lines = []
    content = run.get("content")
    if content is not None:
        groups = SC.group_issues(content["issues"])
        lines += [f"## Front matter problems ({len(groups)} different)", ""]
        if groups:
            lines += ["Required: " + ", ".join(SC.REQUIRED_FIELDS) + ". Optional: " + ", ".join(SC.OPTIONAL_FIELDS) + ". Errors block the upload, warnings do not.", "",
                      "| | Field | Problem | Pages |", "|---|---|---|---|"]
            for (severity, field, message), rels in groups:
                more = f"<br>… and {len(rels) - 4} more" if len(rels) > 4 else ""
                lines.append(f"| {'✗' if severity == 'error' else '!'} | {cell(field)} | {cell(message)} | {len(rels)}: {'<br>'.join(cell(r) for r in rels[:4])}{more} |")
        else:
            lines.append("None. ✓")
        lines += ["", f"## Duplicated pages ({len(content['duplicates'])})", ""]
        if content["duplicates"]:
            lines += ["| | Kind | Value | Files |", "|---|---|---|---|"]
            for severity, kind, value, rels in content["duplicates"]:
                lines.append(f"| {'✗' if severity == 'error' else '!'} | {kind} | {cell(value[:80])} | {'<br>'.join(cell(r) for r in rels[:5])}{'<br>…' if len(rels) > 5 else ''} |")
        else:
            lines.append("None. ✓")
        lines.append("")
    weight = run.get("image_weight")
    if weight is not None:
        lines += [f"## Heavy images ({len(weight['heavy'])} of {weight['total']} above {weight['limit'] / 1_000_000:g} MB)", ""]
        if weight["heavy"]:
            lines += ["A warning, not a blocker. `ml shrink-images` shows what it could save without visible loss (add `--apply` to do it).", "", "| Size | File |", "|---|---|"]
            lines += [f"| {SC.human_size(size)} | {cell(name)} |" for name, size in weight["heavy"]]
        else:
            lines.append("None. ✓")
        lines.append("")
    build = run.get("build")
    if build is not None:
        lines += ["## Hugo build", ""]
        if not build["ran"]:
            lines += [build["note"], ""]
        else:
            lines += [f"{'✓ success' if build['ok'] else '✗ FAILED'}: exit code {build['exit']}, {build['pages']} pages and {build['files']} files written, {build['seconds']:.0f} s"
                      + (f", `{build['version']}`" if build["version"] else "") + ". (Built in a temporary folder that was deleted.)", ""]
            lines += [f"* ✗ {cell(e)}" for e in build["errors"][:20]] + [f"* ✗ not built: {name}" for sev, name in build["missing"] if sev == "error"]
            lines += [f"* ! not built: {name}" for sev, name in build["missing"] if sev != "error"] + [f"* ! {cell(w)}" for w in build["warnings"][:20]]
            if len(build["warnings"]) > 20:
                lines.append(f"* … and {len(build['warnings']) - 20} more warnings")
            lines.append("")
    return lines


def render_report(run: dict) -> str:
    """The Markdown report from the `run` dictionary (see check_site)."""
    pages = run["pages"]
    bad_links = group_problems(pages, "links", "✗")
    bad_images = group_problems(pages, "images", "✗")
    unsure = group_problems(pages, "links", "!") + group_problems(pages, "images", "!")
    crashed = [p for p in pages if p.get("error")]
    notes = {}
    for page in pages:
        for item in (page.get("images") or {"summary": {"notes": []}})["summary"]["notes"]:
            notes.setdefault(item["rest"], []).append(page["rel"])
    ready = run["ready"]
    lines = [
        "# check-website report",
        "",
        f"**{'READY to upload' if ready and not run['scope'] else 'No problem found, but this is a PARTIAL check' if ready else 'NOT READY to upload'}**"
        + (" (interrupted: partial result)" if run["interrupted"] else ""),
        "",
        *([f"> Only {run['scope']} was checked: this is **not** the whole site. Run `ml check-website` without options before uploading.", ""] if run["scope"] else []),
        f"* Date: {run['started']}  ·  duration: {run['duration']:.0f} s",
        f"* Hugo server: `{run['server'] or 'not set'}`  ·  site folder: `{run['root']}`",
        f"* Pages checked: {len(pages)} of {run['total_pages']}" + (f"  ·  skipped drafts: {len(run['drafts'])}" if run["drafts"] else ""),
        "",
        "## Summary",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| Hugo server answers | {'✓ yes' if run['server_ok'] else '✗ NO: ' + cell(run['server_error'])} |",
    ]
    online = run["online"]
    if online is None:
        lines.append("| Live site | – skipped (--no-online) |")
    elif online["ok"]:
        lines.append(f"| Live site `{online['url']}` | ✓ up: HTTP {online['status']}, {online['seconds']:.1f} s, title “{cell(online['title'])}” |")
    else:
        lines.append(f"| Live site `{online['url']}` | ✗ {cell('; '.join(online['problems']))} |")
    totals = run["totals"]
    lines += [
        f"| Links | {totals['links_ok']} work · **{totals['links_broken']} broken** · {totals['links_unsure']} cannot be verified" + (f" · {totals['links_ignored']} false alarms left out" if totals.get("links_ignored") else "") + " |",
        f"| Images | {totals['images_ok']} work · **{totals['images_broken']} broken** · {totals['images_unsure']} cannot be verified · {totals['images_notes']} with a remark |",
        f"| Checks that could not run | {len(crashed)} |",
    ]
    lines += extras_summary_rows(run) + [""]
    if not run["server_ok"]:
        lines += ["## The Hugo server does not answer", "", "No page was checked. Start it (`hugo server --bind 0.0.0.0` on the machine that serves the site, or your `start_remote_webserver`), then run again.", ""]
    if online is not None and not online["ok"]:
        lines += ["## The live site has a problem", ""] + [f"* {p}" for p in online["problems"]] + [
            "", "If you have not uploaded yet this may be normal; if the site is supposed to be up, look at the server and the DNS.", ""]
    for title, groups, what in (("Broken links", bad_links, "link"), ("Broken images", bad_images, "image")):
        lines += [f"## {title} ({len(groups)} different)", ""]
        if not groups:
            lines += ["None. ✓", ""]
            continue
        lines += [f"| Status | The {what} | Where | Pages |", "|---|---|---|---|"]
        for (status, text), places in groups:
            shown = "<br>".join(cell(where_text(rel, where)) for rel, where in places[:4])
            more = f"<br>… and {len(places) - 4} more" if len(places) > 4 else ""
            lines.append(f"| {cell(status)} | {cell(text)} | {shown}{more} | {len(places)} |")
        lines.append("")
    lines += [f"## Cannot be verified, open by hand ({len(unsure)} different)", ""]
    if unsure:
        lines += ["Other websites that refuse robots or answered slowly. They do **not** block the upload.", "", "| Status | The link or image | Pages |", "|---|---|---|"]
        for (status, text), places in unsure:
            lines.append(f"| {cell(status)} | {cell(text)} | {len(places)}: {cell(', '.join(sorted({rel for rel, _ in places})[:3]))} |")
    else:
        lines.append("None.")
    lines.append("")
    ignored = {}
    for page in pages:
        for item in (page.get("links") or {"summary": {}})["summary"].get("ignored", []):
            ignored.setdefault((item["reason"], link_target(item["rest"])), []).append(page["rel"])
    if ignored:
        lines += [f"## False alarms left out ({sum(len(v) for v in ignored.values())} links, {len(ignored)} different)", "",
                  "These look broken to the checker but are not links for your readers: a LaTeX formula such as `[a](b)` read as a link, or an address that exists only in a tutorial (localhost, 192.168.x.x, `your-server-ip`). They do not count as broken. `--show-false-alarms` counts them again.", "",
                  "| Why | The address | Pages |", "|---|---|---|"]
        for (reason, target), rels in sorted(ignored.items(), key=lambda pair: (pair[0][0], -len(pair[1]), pair[0][1])):
            lines.append(f"| {reason} | {cell(target)} | {len(rels)}: {cell(', '.join(sorted(set(rels))[:3]))} |")
        lines.append("")
    if notes:
        lines += [f"## Images that work but deserve a look ({len(notes)})", "", "| Remark | Pages |", "|---|---|"]
        for text, rels in sorted(notes.items(), key=lambda pair: -len(pair[1])):
            lines.append(f"| {cell(text)} | {len(rels)}: {cell(', '.join(rels[:3]))} |")
        lines.append("")
    lines += extras_sections(run)
    if crashed:
        lines += ["## Checks that could not run", "", "| Page | What happened |", "|---|---|"] + [f"| {cell(p['rel'])} | {cell(p['error'])} |" for p in crashed] + [""]
    problem_pages = [p for p in pages if p.get("bad_links") or p.get("bad_images")]
    if problem_pages:
        lines += ["## Pages with broken things", "", "| Page | Broken links | Broken images |", "|---|---|---|"]
        lines += [f"| {cell(p['rel'])} | {p.get('bad_links', 0)} | {p.get('bad_images', 0)} |" for p in problem_pages]
        lines.append("")
    if run["drafts"]:
        lines += [f"## Drafts not checked ({len(run['drafts'])})", "", "Drafts are not served by Hugo (unless `-D`) and do not go online.", ""]
        lines += [f"* `{d}`" for d in run["drafts"][:50]] + ([f"* … and {len(run['drafts']) - 50} more"] if len(run["drafts"]) > 50 else []) + [""]
    lines += [
        "## What to do now",
        "",
        "1. Fix every ✗ (broken) above: a broken link in the theme (menu, footer) is one fix for all pages.",
        "2. Run again on the pages you touched: `ml check-website --section calculus` (or `ml check-links PAGE`).",
        "3. When this report says **READY to upload**, upload; then run the live-site check again.",
        "",
        "*Made by `check_website.py` (mylauncher, Step 20.63). The links and images are judged by your toolkit's `content_links.py` and `content_images.py`.*",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------------------------------------------------
def load_toolkit(toolkit: Path):
    """Make the toolkit importable and current (its .env is found from there). Returns (get_settings, check_links, check_images)."""
    toolkit = Path(toolkit).expanduser().resolve()
    if str(toolkit) not in sys.path:
        sys.path.insert(0, str(toolkit))
    os.chdir(toolkit)
    os.environ["COLUMNS"] = "400"  # Rich wraps long lines at 80 columns when it does not write to a terminal: that would cut the report lines
    from myconfig import get_settings  # noqa: PLC0415 (imported late on purpose: the toolkit folder must be on sys.path first)
    from content_images import check_images  # noqa: PLC0415
    from content_links import check_links  # noqa: PLC0415

    return get_settings, check_links, check_images


def capture(function, page: Path) -> tuple:
    """Run one check on a page with everything it prints kept. Returns (count, text, error); count is -1 when the check could not run."""
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            count = function(page, show_ok=True)
        return int(count if count is not None else 0), buffer.getvalue(), ""
    except SystemExit as exc:
        return -1, buffer.getvalue(), f"the check exited: {exc}"
    except Exception as exc:  # one broken page must not stop the others
        return -1, buffer.getvalue(), f"{type(exc).__name__}: {exc}"


def check_one(page: Path, rel: str, check_links, check_images, hide_false_alarms: bool = True) -> dict:
    """Both checks on ONE page. Returns the result dict used by the report.

    With `hide_false_alarms` (the default) the broken links that are really math formulas or tutorial placeholders are moved to summary['ignored'].
    """
    result = {"rel": rel, "error": "", "bad_links": 0, "bad_images": 0}
    for kind, function in (("links", check_links), ("images", check_images)):
        count, text, error = capture(function, page)
        summary = summarize_items(parse_report(text))
        summary["ignored"] = []
        if hide_false_alarms and kind == "links":
            keep = []
            for item in summary["broken"]:
                reason = false_alarm_reason(item)
                if reason:
                    summary["ignored"].append(dict(item, reason=reason))
                else:
                    keep.append(item)
            summary["broken"] = keep
            if count > 0:
                count = max(count - len(summary["ignored"]), 0)
        if error:
            result["error"] = (result["error"] + "; " if result["error"] else "") + f"{kind}: {error}"
        elif count < 0:
            result["error"] = (result["error"] + "; " if result["error"] else "") + f"{kind}: could not run (is the Hugo server reachable?)"
        result[kind] = {"count": count, "summary": summary, "text": text}
        broken = max(count, len(summary["broken"])) if count >= 0 else 0
        result["bad_" + kind] = broken
        if count > len(summary["broken"]):  # the toolkit counted more than we could read: say so instead of hiding it
            summary["broken"] += [{"where": "?", "sym": "✗", "status": "?", "rest": f"{count - len(summary['broken'])} more broken {kind} not readable in the output: run  ml check-links {rel}"}]
    return result


def totals_of(pages: list) -> dict:
    """The grand totals over all page results."""
    totals = {k: 0 for k in ("links_ok", "links_broken", "links_unsure", "links_ignored", "images_ok", "images_broken", "images_unsure", "images_notes")}
    for page in pages:
        for kind in ("links", "images"):
            part = page.get(kind)
            if not part:
                continue
            totals[kind + "_ok"] += part["summary"]["ok"]
            totals[kind + "_broken"] += len(part["summary"]["broken"])
            totals[kind + "_unsure"] += len(part["summary"]["unsure"])
            if kind == "links":
                totals["links_ignored"] += len(part["summary"].get("ignored", []))
        if page.get("images"):
            totals["images_notes"] += len(page["images"]["summary"]["notes"])
    return totals


class Screen:
    """Prints to the terminal, with colours only when it is a real terminal."""

    def __init__(self, stream=None):
        """`stream` defaults to the real stdout (tests pass a StringIO)."""
        self.stream = stream or sys.__stdout__
        self.color = bool(getattr(self.stream, "isatty", lambda: False)()) and not os.environ.get("NO_COLOR")

    def paint(self, text: str, code: str) -> str:
        """Wrap `text` in an ANSI colour (31 red, 32 green, 33 yellow, 1 bold, 2 dim) when colours are on."""
        return f"\x1b[{code}m{text}\x1b[0m" if self.color else text

    def say(self, text: str = "", code: str = "") -> None:
        """Print one line (flushed at once so you see progress)."""
        print(self.paint(text, code) if code else text, file=self.stream, flush=True)


def show_page(screen: Screen, number: int, total: int, result: dict, show_ok: bool) -> None:
    """One progress line per page, then its problems (and, with --show-ok, everything that works)."""
    links, images = result.get("links"), result.get("images")
    broken = result["bad_links"] + result["bad_images"]
    unsure = sum(len(p["summary"]["unsure"]) for p in (links, images) if p)
    if result["error"]:
        mark, code = "✗", "31"
    elif broken:
        mark, code = "✗", "31"
    elif unsure:
        mark, code = "!", "33"
    else:
        mark, code = "✓", "32"
    counts = " · ".join(f"{name} {len(p['summary']['broken']) + len(p['summary']['unsure']) + p['summary']['ok']}"
                        + (f" ({len(p['summary']['broken'])} broken)" if p["summary"]["broken"] else "") for name, p in (("links", links), ("images", images)) if p)
    screen.say(f"[{number:>{len(str(total))}}/{total}] {screen.paint(mark, code)} {result['rel']}  {counts}")
    if result["error"]:
        screen.say(f"        could not run: {result['error']}", "31")
    for kind in ("links", "images"):
        part = result.get(kind)
        if not part:
            continue
        for item in parse_report(part["text"]):
            if item["sym"] == "✗" or item["sym"] == "!" or (show_ok and item["sym"] == "✓"):
                color = {"✗": "31", "!": "33", "✓": "32"}[item["sym"]]
                screen.say(f"        {item['where']:>6}  {item['sym']} {item['status']}  {item['rest']}", color)


def check_site(settings_root: Path, server: str, pages: list, drafts: list, total_pages: int, check_links, check_images, *, online_url: str, show_ok: bool,
               screen: Screen, fetcher=fetch, scope: str = "", options: dict | None = None) -> dict:
    """The whole run. Returns the `run` dict (see render_report). Ctrl+C stops the loop and keeps what was done."""
    started_at = time.monotonic()
    run = {"started": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "duration": 0.0, "server": server, "root": str(settings_root), "pages": [], "drafts": [rel(d, settings_root) for d in drafts],
           "total_pages": total_pages, "server_ok": False, "server_error": "", "online": None, "interrupted": False, "totals": {}, "ready": False, "scope": scope, "content": None, "build": None, "live_extra": None, "squirrel": None}
    options = options or {}
    screen.say(f"Hugo server {server} ...", "1")
    got = fetcher(server + "/")
    if got["error"] and not got["status"]:
        run["server_error"] = got["error"]
        screen.say(f"  ✗ the Hugo server does not answer: {got['error']}", "31")
    elif got["status"] >= 500:
        run["server_error"] = f"HTTP {got['status']}"
        screen.say(f"  ✗ the Hugo server answers with an error: HTTP {got['status']}", "31")
    else:
        run["server_ok"] = True
        screen.say(f"  ✓ it answers (HTTP {got['status']}, {got['seconds']:.2f} s)", "32")
    if online_url:
        screen.say(f"Live site {online_url} ...", "1")
        run["online"] = check_online(online_url, fetcher)
        if run["online"]["ok"]:
            screen.say(f"  ✓ up: HTTP {run['online']['status']}, {run['online']['seconds']:.1f} s, title “{run['online']['title']}”", "32")
        else:
            screen.say(f"  ✗ {'; '.join(run['online']['problems'])}", "31")
    run_extras(run, screen, pages, options, online_url, fetcher, settings_root)
    if run["server_ok"]:
        screen.say(f"\n{len(pages)} page(s) to check" + (f"  ({len(drafts)} draft(s) skipped)" if drafts else ""), "1")
        try:
            for number, page in enumerate(pages, 1):
                result = check_one(page, rel(page, settings_root), check_links, check_images, not options.get("show_false_alarms"))
                run["pages"].append(result)
                show_page(screen, number, len(pages), result, show_ok)
        except KeyboardInterrupt:
            run["interrupted"] = True
            screen.say("\nInterrupted (Ctrl+C): the report will show what was checked so far.", "33")
    run["totals"] = totals_of(run["pages"])
    t = run["totals"]
    run["ready"] = bool(run["server_ok"] and run["pages"] and not run["interrupted"] and t["links_broken"] == 0 and t["images_broken"] == 0
                        and not any(p["error"] for p in run["pages"]) and (run["online"] is None or run["online"]["ok"]) and len(run["pages"]) == len(pages)
                        and not extras_blocking(run))
    run["duration"] = time.monotonic() - started_at
    return run


def run_extras(run: dict, screen: Screen, pages: list, options: dict, online_url: str, fetcher, root: Path) -> None:
    """The content checks of Step 20.63: front matter + duplicates, the Hugo build, sitemap/robots of the live site, squirrelscan. Fills run[...] and prints."""
    content = Path(root) / "content"
    if options.get("frontmatter", True):
        screen.say("\nFront matter and duplicated pages ...", "1")
        checked = {rel(p, root) for p in pages}
        scan = SC.scan_content(options.get("all_pages") or pages, content)
        scan["issues"] = [i for i in scan["issues"] if i[0] in checked]
        if run["scope"]:
            scan["duplicates"] = [d for d in scan["duplicates"] if checked.intersection(d[3])]
        scan["count"] = len(checked)
        run["content"] = scan
        errors = sum(1 for i in scan["issues"] if i[1] == "error")
        warnings = len(scan["issues"]) - errors
        dups = [d for d in scan["duplicates"] if d[0] == "error"]
        screen.say(f"  {'✗' if errors or dups else '✓'} {scan['count']} page(s): {errors} front matter error(s), {warnings} warning(s); {len(dups)} duplicated address(es)/file(s), "
                   f"{len(scan['duplicates']) - len(dups)} duplicated title(s)/description(s)", "31" if errors or dups else "32")
        for (severity, field, message), rels in SC.group_issues(scan["issues"])[:15]:
            screen.say(f"      {'✗' if severity == 'error' else '!'} {field}: {message}  ({len(rels)} page(s), e.g. {rels[0]})", "31" if severity == "error" else "33")
        for severity, kind, value, rels in scan["duplicates"][:10]:
            screen.say(f"      {'✗' if severity == 'error' else '!'} duplicated {kind}: {value[:60]}  ({', '.join(rels[:3])})", "31" if severity == "error" else "33")
        if len(SC.group_issues(scan["issues"])) > 15:
            screen.say("      ... the rest is in the report")
    if options.get("build", True):
        if run["scope"]:
            screen.say("\nHugo build: skipped in a partial run (--section / --limit). Run the whole site to build.", "33")
        else:
            screen.say("\nHugo build (in a temporary folder; it can take a while) ...", "1")
            run["build"] = SC.run_hugo_build(root, options.get("hugo") or "hugo", runner=options.get("runner") or subprocess.run, which=options.get("which") or shutil.which)
            build = run["build"]
            if not build["ran"]:
                screen.say(f"  – {build['note']}", "33")
            elif build["ok"]:
                screen.say(f"  ✓ built {build['pages']} page(s), {build['files']} file(s) in {build['seconds']:.0f} s ({len(build['warnings'])} warning(s))", "32")
            else:
                screen.say(f"  ✗ the build FAILED (exit {build['exit']}): {(build['errors'] or ['see the report'])[0]}", "31")
    if online_url and options.get("frontmatter", True):
        run["live_extra"] = SC.check_live_extras(online_url, fetcher)
        screen.say("Live site extras: " + "  ".join(f"{'✓' if x['ok'] else '!'} {x['path']}" + ("" if x["ok"] else f" ({x['note']})") for x in run["live_extra"]),
                   "32" if all(x["ok"] for x in run["live_extra"]) else "33")
    if options.get("image_limit_mb", 1.0) > 0 and not run["scope"]:
        run["image_weight"] = SC.find_heavy_images(root, int(options.get("image_limit_mb", 1.0) * 1_000_000))
        heavy = run["image_weight"]["heavy"]
        screen.say(f"\nImage weight: {'!' if heavy else '✓'} {len(heavy)} of {run['image_weight']['total']} image file(s) above {options.get('image_limit_mb', 1.0):g} MB" + ("   (`ml shrink-images` can lighten them)" if heavy else ""),
                   "33" if heavy else "32")
        for name, size in heavy[:10]:
            screen.say(f"      ! {SC.human_size(size)}  {name}", "33")
        if len(heavy) > 10:
            screen.say(f"      ... {len(heavy) - 10} more in the report")
    if options.get("squirrel"):
        screen.say("\nsquirrelscan audit of the Hugo server (it can take several minutes) ...", "1")
        target = Path(options.get("report") or DEFAULT_REPORT).expanduser()
        run["squirrel"] = SC.run_squirrel(run["server"], target.with_name(target.stem + "-squirrel.md"), int(options.get("squirrel_pages") or 100),
                                          ignore=() if options.get("squirrel_all") else SC.IGNORED_SQUIRREL_RULES, runner=options.get("runner") or subprocess.run, which=options.get("which") or shutil.which)
        sq = run["squirrel"]
        screen.say(f"  {'✓' if sq['ok'] else '!'} {sq['note']}" + (f" → {sq['file']}" if sq["ok"] else "") + (f"  ({sq['hidden']} line(s) about rules you ignore left out)" if sq.get("hidden") else ""), "32" if sq["ok"] else "33")


def extras_blocking(run: dict) -> bool:
    """True when a content check found something that blocks the upload: a front matter error, a duplicated address/file, a failed Hugo build."""
    content, build = run.get("content"), run.get("build")
    if content and (any(i[1] == "error" for i in content["issues"]) or any(d[0] == "error" for d in content["duplicates"])):
        return True
    return bool(build and build["ran"] and not build["ok"])


def rel(path: Path, root: Path) -> str:
    """A page path relative to the site's content folder, for display ('calculus/x.md')."""
    content = Path(root) / "content"
    try:
        return Path(path).resolve().relative_to(content.resolve()).as_posix()
    except ValueError:
        return Path(path).name


def print_summary(screen: Screen, run: dict, report: Path) -> None:
    """The final lines on the terminal."""
    t = run["totals"]
    screen.say("\n" + "=" * 60)
    screen.say(f"pages checked : {len(run['pages'])} of {run['total_pages']}" + (f"   (drafts skipped: {len(run['drafts'])})" if run["drafts"] else ""))
    screen.say(f"links         : {t['links_ok']} work · {t['links_broken']} broken · {t['links_unsure']} cannot be verified" + (f" · {t['links_ignored']} false alarms left out" if t.get("links_ignored") else ""))
    screen.say(f"images        : {t['images_ok']} work · {t['images_broken']} broken · {t['images_unsure']} cannot be verified · {t['images_notes']} remarks")
    if run["online"] is not None:
        screen.say(f"live site     : {'up' if run['online']['ok'] else 'PROBLEM: ' + '; '.join(run['online']['problems'])}")
    if run.get("content"):
        errors = sum(1 for i in run["content"]["issues"] if i[1] == "error")
        screen.say(f"front matter  : {errors} error(s), {len(run['content']['issues']) - errors} warning(s) · duplicates: {len(run['content']['duplicates'])}")
    if run.get("build"):
        b = run["build"]
        screen.say("hugo build    : " + ("not checked (hugo not found)" if not b["ran"] else f"OK, {b['pages']} pages" if b["ok"] else "FAILED"))
    crashed = sum(1 for p in run["pages"] if p["error"])
    if crashed:
        screen.say(f"could not run : {crashed} page(s)", "31")
    if run["ready"] and run["scope"]:
        screen.say(f"No problem found in {run['scope']}, but this is NOT the whole site: run without --section/--limit before uploading.", "1;33")
    elif run["ready"]:
        screen.say("READY to upload.", "1;32")
    else:
        screen.say("NOT READY to upload" + (" (interrupted)" if run["interrupted"] else "") + ": see the problems above.", "1;31")
    screen.say(f"report        : {report}")


def build_parser() -> argparse.ArgumentParser:
    """The command line of the script."""
    parser = argparse.ArgumentParser(prog="check_website.py", description="check all links and images of the Hugo site, and the live home page")
    parser.add_argument("--toolkit", default=".", help="folder of the myPython toolkit (content_links.py, content_images.py, myconfig.py). Default: here")
    parser.add_argument("--section", default="", help="only the pages under content/SECTION")
    parser.add_argument("--limit", type=int, default=0, metavar="N", help="only the first N pages (a quick trial)")
    parser.add_argument("--show-ok", action="store_true", help="also print the links and images that work")
    parser.add_argument("--include-drafts", action="store_true", help="also check pages with draft: true")
    parser.add_argument("--no-online", action="store_true", help="do not check the live site")
    parser.add_argument("--online-url", default=DEFAULT_ONLINE_URL, help=f"the live site to check (default {DEFAULT_ONLINE_URL})")
    parser.add_argument("--report", default=DEFAULT_REPORT, help=f"where to write the Markdown report (default {DEFAULT_REPORT})")
    parser.add_argument("--no-frontmatter", action="store_true", help="skip the front matter and duplicated-page checks")
    parser.add_argument("--no-build", action="store_true", help="do not run the Hugo build")
    parser.add_argument("--image-limit-mb", type=float, default=1.0, metavar="MB", help="warn about image files bigger than this (default 1.0; 0 = do not check)")
    parser.add_argument("--hugo", default="", help="the hugo program (default: hugo found in the PATH)")
    parser.add_argument("--squirrel", action="store_true", help="also run the squirrelscan audit of the Hugo server (saved next to the report)")
    parser.add_argument("--squirrel-pages", type=int, default=100, metavar="N", help="pages squirrel may crawl (default 100)")
    parser.add_argument("--squirrel-show-all", action="store_true", help="keep every squirrel finding (by default the rules in site_content.IGNORED_SQUIRREL_RULES are left out)")
    parser.add_argument("--show-false-alarms", action="store_true", help="count the broken links that are really math formulas or tutorial placeholders (by default they are listed apart and not counted)")
    parser.add_argument("--server", default="", help="override HUGO_SERVER")
    parser.add_argument("--root", default="", help="override HUGO_ROOT")
    return parser


def main(argv=None, screen=None, fetcher=fetch, runner=None, which=None) -> int:
    """Run the whole check. Returns the exit code (0 READY, 1 NOT READY, 2 cannot start, 130 interrupted)."""
    args = build_parser().parse_args(argv)
    screen = screen or Screen()
    try:
        get_settings, check_links, check_images = load_toolkit(Path(args.toolkit))
    except Exception as exc:
        screen.say(f"check_website: cannot load your toolkit from {args.toolkit}: {type(exc).__name__}: {exc}", "31")
        screen.say("  It needs content_links.py, content_images.py and myconfig.py (run it with the toolkit's virtualenv, or use --toolkit FOLDER).")
        return 2
    try:
        settings = get_settings()
        root = Path(args.root or settings.hugo_root or "").expanduser()
        server = normalize_server(args.server or getattr(settings, "hugo_server", "") or "")
    except Exception as exc:
        screen.say(f"check_website: cannot read the settings (.env of the toolkit): {type(exc).__name__}: {exc}", "31")
        return 2
    content = root / "content"
    if not str(root) or not content.is_dir():
        screen.say(f"check_website: the content folder {content} does not exist. Set HUGO_ROOT in the .env of the toolkit (or use --root).", "31")
        return 2
    if not server:
        screen.say("check_website: HUGO_SERVER is not set in the .env of the toolkit (or use --server HOST:PORT).", "31")
        return 2
    pages, drafts = find_pages(content, args.section, args.include_drafts)
    total = len(pages)
    scope = f"the section {args.section!r}" if args.section else ""
    if args.limit > 0 and args.limit < len(pages):
        pages = pages[: args.limit]
        scope = (scope + " and " if scope else "") + f"the first {args.limit} pages"
    if not pages:
        screen.say(f"check_website: no page found under {content}" + (f" for the section {args.section!r}" if args.section else "") + ".", "31")
        return 2
    report = Path(args.report).expanduser()
    options = {"frontmatter": not args.no_frontmatter, "build": not args.no_build, "hugo": args.hugo, "squirrel": args.squirrel, "squirrel_pages": args.squirrel_pages, "squirrel_all": args.squirrel_show_all, "show_false_alarms": args.show_false_alarms, "image_limit_mb": args.image_limit_mb,
               "report": str(report), "runner": runner, "which": which, "all_pages": find_pages(content, "", False)[0]}
    run = check_site(root, server, pages, drafts, total, check_links, check_images, online_url="" if args.no_online else args.online_url, show_ok=args.show_ok, screen=screen, fetcher=fetcher,
                     scope=scope, options=options)
    try:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(render_report(run), encoding="utf-8")
    except OSError as exc:
        screen.say(f"check_website: cannot write the report {report}: {exc}", "31")
    print_summary(screen, run, report)
    if run["interrupted"]:
        return 130
    return 0 if run["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
