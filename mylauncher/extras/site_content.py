"""
site_content.py - the "is the CONTENT of the site valid?" checks used by check_website.py (Step 20.63).

check_website.py already answers "do all links and images work?". This module answers four other questions, all without
changing anything on your site:

  1. check_frontmatter()   is the front matter of every article complete and well written?
  2. find_duplicates()     are two files served at the SAME address (or do two articles share a title)?
  3. run_hugo_build()      does `hugo` build the whole site and exit with success? (built in a temporary folder, then deleted)
  4. check_live_extras()   do sitemap.xml and robots.txt answer on the live site?
  5. run_squirrel()        (optional) the squirrelscan audit of the site (SEO, security, performance), saved as a Markdown file.
  6. find_heavy_images()   (Step 20.66) image FILES above a size limit (default 1 MB) in static/, assets/ and content/.

Everything here is plain Python (standard library only) and every function is small and testable on its own.
Severity words used everywhere:  "error" = blocks the upload,  "warning" = look at it, does NOT block.

Front matter rules (your list): keywords, language (en or es), title, author, date (YYYY-MM-DD), categories (a list),
featured_image, weight (a whole number), description are REQUIRED; firstarticle is optional.
"""

from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

REQUIRED_FIELDS = ("keywords", "language", "title", "author", "date", "categories", "featured_image", "weight", "description")
OPTIONAL_FIELDS = ("firstarticle",)
LANGUAGES = ("en", "es")
TITLE_MAX = 80  # your content_frontmatter.py asks the model for at most 80 characters
DESCRIPTION_MIN, DESCRIPTION_MAX = 50, 320  # it asks for 150-300; outside 50-320 is certainly wrong
KEYWORDS_MIN, KEYWORDS_MAX = 3, 30

KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:(.*)$")
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?$")
HUGO_LINE_RE = re.compile(r"^\s*(WARN|ERROR|ERR)\b[ :]*(.*)$")


# ---------------------------------------------------------------------------------------------------------------------
# 1. Front matter
# ---------------------------------------------------------------------------------------------------------------------
def split_front(text: str):
    """Split a page into (front_text, body, problem). `front_text` is the text between the two '---' lines.

    problem is '' when all is well, 'no front matter' when the page does not start with '---', and
    'front matter never closed' when the first '---' has no closing '---'. (TOML '+++' and JSON front matter are reported as not YAML.)
    """
    lines = text.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        if lines and lines[0].strip() == "+++":
            return "", text, "the front matter is TOML (+++), not YAML (---): your toolkit and these checks expect ---"
        return "", text, "no front matter (the page must start with a --- line)"
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            return "\n".join(lines[1:index]), "\n".join(lines[index + 1:]), ""
    return "", text, "the front matter is never closed (no second --- line)"


def unquote(value: str) -> str:
    """'"abc"' -> 'abc' (also single quotes); a trailing ' # comment' of an unquoted value is dropped."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return re.split(r"\s+#", value)[0].strip()


def quotes_balanced(value: str) -> bool:
    """False when a value starts with a quote that is never closed (a very common YAML mistake that makes Hugo fail)."""
    value = value.strip()
    return not (value != "" and value[0] in "\"'" and (len(value) < 2 or value[-1] != value[0]))


def parse_front(front: str):
    """Read the front matter like a very small YAML reader. Returns (fields, problems).

    fields   {key: value} where value is a str, or a list of str for '[a, b]' and '- a' lists; keys with an empty value are ''.
    problems [(field, message)] for: tab indentation, repeated keys, an unclosed quote, a line that is not 'key: value', a list item or a continuation.
    """
    fields, problems, current = {}, [], None
    for number, line in enumerate(front.split("\n"), 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in line[: len(line) - len(line.lstrip())]:
            problems.append(("yaml", f"line {number}: a TAB in the indentation (YAML only accepts spaces)"))
        match = KEY_RE.match(line)
        if match:
            key, raw = match.group(1), match.group(2).strip()
            if key in fields:
                problems.append((key, f"line {number}: the field '{key}' appears twice"))
            if not quotes_balanced(raw):
                problems.append((key, f"line {number}: the quote that opens the value of '{key}' is never closed"))
            current = key
            if raw.startswith("[") and raw.endswith("]"):
                fields[key] = [unquote(part) for part in raw[1:-1].split(",") if part.strip()]
            elif raw in ("|", ">", "|-", ">-"):
                fields[key] = ""  # a multi-line text: its lines follow, handled below
            else:
                fields[key] = unquote(raw)
        elif re.match(r"^\s*-\s*", line) and current is not None:
            item = unquote(re.sub(r"^\s*-\s*", "", line))
            if isinstance(fields[current], list):
                fields[current].append(item)
            elif fields[current] == "":
                fields[current] = [item]
            else:
                problems.append((current, f"line {number}: a list item after the single value of '{current}'"))
        elif line[:1] in " \t" and current is not None:  # continuation of a multi-line value
            if isinstance(fields[current], str):
                fields[current] = (fields[current] + " " + line.strip()).strip()
        else:
            problems.append(("yaml", f"line {number}: not 'key: value' ({line.strip()[:40]!r})"))
    return fields, problems


def check_frontmatter(text: str, today: datetime.date | None = None) -> list:
    """The problems of ONE page's front matter: [(severity, field, message)], empty when all is right.

    Pure function: it receives the text of the page, so it is easy to test.
    """
    today = today or datetime.date.today()
    front, _body, problem = split_front(text)
    if problem:
        return [("error", "front matter", problem)]
    fields, parse_problems = parse_front(front)
    issues = [("error", field, message) for field, message in parse_problems]
    for field in REQUIRED_FIELDS:
        if field not in fields:
            issues.append(("error", field, f"the field '{field}' is missing"))
        elif fields[field] in ("", []):
            issues.append(("error", field, f"the field '{field}' is empty"))
    present = lambda name: name in fields and fields[name] not in ("", [])  # noqa: E731
    if present("language") and str(fields["language"]).lower() not in LANGUAGES:
        issues.append(("error", "language", f"language is '{fields['language']}', it must be one of: {', '.join(LANGUAGES)}"))
    if present("title"):
        title = fields["title"] if isinstance(fields["title"], str) else ""
        if not title:
            issues.append(("error", "title", "the title must be a single line of text"))
        elif len(title) > TITLE_MAX:
            issues.append(("warning", "title", f"the title has {len(title)} characters (more than {TITLE_MAX}: search engines cut it)"))
    if present("keywords"):
        keywords = fields["keywords"]
        items = keywords if isinstance(keywords, list) else [k.strip() for k in keywords.split(",") if k.strip()]
        if len(items) < KEYWORDS_MIN:
            issues.append(("warning", "keywords", f"only {len(items)} keyword(s) (at least {KEYWORDS_MIN} are expected)"))
        elif len(items) > KEYWORDS_MAX:
            issues.append(("warning", "keywords", f"{len(items)} keywords (more than {KEYWORDS_MAX})"))
        if len({k.lower() for k in items}) < len(items):
            issues.append(("warning", "keywords", "the same keyword appears twice"))
    if present("date"):
        issues += _date_issues(str(fields["date"]), today)
    if present("categories") and not isinstance(fields["categories"], list):
        issues.append(("warning", "categories", "categories should be a list (- \"name\" lines), not one text"))
    if present("weight"):
        weight = fields["weight"]
        if isinstance(weight, list) or not re.fullmatch(r"-?\d+", str(weight).strip()):
            issues.append(("error", "weight", f"weight must be a whole number, it is '{weight}'"))
    if present("description"):
        description = fields["description"] if isinstance(fields["description"], str) else ""
        if len(description) < DESCRIPTION_MIN:
            issues.append(("warning", "description", f"the description has {len(description)} characters (at least {DESCRIPTION_MIN} are expected)"))
        elif len(description) > DESCRIPTION_MAX:
            issues.append(("warning", "description", f"the description has {len(description)} characters (more than {DESCRIPTION_MAX})"))
    if present("featured_image") and isinstance(fields["featured_image"], list):
        issues.append(("error", "featured_image", "featured_image must be ONE path, not a list"))
    return issues


def _date_issues(value: str, today: datetime.date) -> list:
    """Problems of a `date:` value: not a date, an impossible date, or a date in the future (Hugo does not build it)."""
    match = DATE_RE.match(value.strip())
    if not match:
        return [("error", "date", f"the date '{value}' is not YYYY-MM-DD")]
    try:
        day = datetime.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return [("error", "date", f"the date '{value}' does not exist")]
    if day > today:
        return [("warning", "date", f"the date {day} is in the future: Hugo does NOT build this page (unless buildFuture is on)")]
    return []


# ---------------------------------------------------------------------------------------------------------------------
# 2. Duplicates
# ---------------------------------------------------------------------------------------------------------------------
def url_path(rel: str, fields: dict) -> str:
    """Where Hugo serves the page `rel` ('calculus/x.md' -> '/calculus/x/'), like your content_urls.py: `url:` wins, `slug:` replaces the last segment."""
    if fields.get("url") and isinstance(fields["url"], str):
        url = fields["url"].strip()
        return (url if url.startswith("/") else "/" + url).lower()
    parts = list(Path(rel).with_suffix("").parts)
    if parts and parts[-1] in ("_index", "index"):
        parts.pop()
    elif parts and isinstance(fields.get("slug"), str) and fields["slug"]:
        parts[-1] = fields["slug"]
    parts = [re.sub(r"\s+", "-", part.strip().lower()) for part in parts]
    return "/" + "/".join(parts) + ("/" if parts else "")


def find_duplicates(pages: list) -> list:
    """Duplicated pages. `pages` is a list of dicts {rel, url, title, description}. Returns [(severity, kind, value, [rel, ...])].

    error    'address'  two or more files are served at the SAME address (Hugo keeps one and the other disappears)
    error    'file'     two files whose names differ only in upper/lower case (they clash on macOS)
    warning  'title'    two pages with the same title
    warning  'description' two pages with the same description (search engines dislike it)
    """
    found = []
    for kind, key, severity, fold in (("address", "url", "error", False), ("title", "title", "warning", True), ("description", "description", "warning", True)):
        groups = {}
        for page in pages:
            value = page.get(key) or ""
            if value:
                groups.setdefault(" ".join(value.split()).lower() if fold else value, []).append(page["rel"])
        found += [(severity, kind, value, sorted(rels)) for value, rels in groups.items() if len(rels) > 1]
    names = {}
    for page in pages:
        names.setdefault(page["rel"].lower(), []).append(page["rel"])
    found += [("error", "file", rels[0].lower(), sorted(rels)) for rels in names.values() if len(rels) > 1]
    return sorted(found, key=lambda item: (item[0] != "error", item[1], item[2]))


def scan_content(pages: list, content: Path, today: datetime.date | None = None) -> dict:
    """Read the front matter of the given pages and of the whole site.

    `pages` are the Paths to validate (what the run checks); the duplicate search uses every page of `pages` given here.
    Returns {"issues": [(rel, severity, field, message)], "duplicates": [...], "count": n}.
    """
    issues, infos = [], []
    for path in pages:
        rel = Path(path).relative_to(content).as_posix()
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            issues.append((rel, "error", "file", f"cannot read the page: {exc}"))
            continue
        issues += [(rel, severity, field, message) for severity, field, message in check_frontmatter(text, today)]
        fields = parse_front(split_front(text)[0])[0]
        infos.append({"rel": rel, "url": url_path(rel, fields), "title": fields.get("title") if isinstance(fields.get("title"), str) else "",
                      "description": fields.get("description") if isinstance(fields.get("description"), str) else ""})
    return {"issues": issues, "duplicates": find_duplicates(infos), "count": len(infos)}


def group_issues(issues: list) -> list:
    """Group front matter issues: [((severity, field, message), [rel, ...])], errors first, most frequent first.

    The same mistake on 200 pages is ONE entry (line numbers are removed from the message so equal mistakes group together).
    """
    groups = {}
    for rel, severity, field, message in issues:
        groups.setdefault((severity, field, re.sub(r"^line \d+: ", "", message)), []).append(rel)
    return sorted(groups.items(), key=lambda pair: (pair[0][0] != "error", -len(pair[1]), pair[0][1]))


# ---------------------------------------------------------------------------------------------------------------------
# 3. The Hugo build
# ---------------------------------------------------------------------------------------------------------------------
def run_hugo_build(root: Path, hugo: str = "hugo", timeout: int = 1200, runner=subprocess.run, which=shutil.which) -> dict:
    """Build the site with `hugo` into a TEMPORARY folder (deleted afterwards): the site folder only gets read.

    Returns {ran, ok, exit, seconds, version, warnings, errors, pages, files, missing, note}.
      ran=False  hugo is not installed on this computer (note says how to install it): nothing is claimed about the build
      ok         exit code 0 AND no line starting with ERROR in the output
      pages      how many pages Hugo wrote (index.html files)
      missing    expected files that were not built (index.html is an error, sitemap.xml and 404.html only warnings)
    Hugo's cache and generated resources also go to the temporary folder, so your site folder (and Syncthing) stay quiet.
    """
    result = {"ran": False, "ok": False, "exit": None, "seconds": 0.0, "version": "", "warnings": [], "errors": [], "pages": 0, "files": 0, "missing": [], "note": ""}
    program = which(hugo) if not os.path.sep in hugo else (hugo if os.access(hugo, os.X_OK) else None)
    if not program:
        result["note"] = f"'{hugo}' was not found on this computer (install it with `brew install hugo`, or use --hugo /path/to/hugo). The build was NOT checked."
        return result
    if not (Path(root) / "content").is_dir():
        result["note"] = f"{root} has no content folder: the build was not run."
        return result
    tmp = Path(tempfile.mkdtemp(prefix="check-website-"))
    started = time.monotonic()
    try:
        env = dict(os.environ, HUGO_RESOURCEDIR=str(tmp / "resources"))
        command = [program, "--source", str(root), "--destination", str(tmp / "public"), "--cacheDir", str(tmp / "cache")]
        try:
            version = runner([program, "version"], capture_output=True, text=True, timeout=30, check=False)
            result["version"] = (getattr(version, "stdout", "") or "").strip().splitlines()[0][:120] if getattr(version, "stdout", "") else ""
        except Exception:  # noqa: BLE001 (the version is only a nicety)
            pass
        try:
            done = runner(command, capture_output=True, text=True, timeout=timeout, check=False, env=env, cwd=str(root))
        except subprocess.TimeoutExpired:
            result.update(ran=True, exit=-1, errors=[f"the build did not finish in {timeout // 60} minutes (stopped)"])
            return result
        except OSError as exc:
            result.update(ran=True, exit=-1, errors=[f"hugo could not be started: {exc}"])
            return result
        output = (getattr(done, "stdout", "") or "") + "\n" + (getattr(done, "stderr", "") or "")
        for line in output.splitlines():
            match = HUGO_LINE_RE.match(line)
            if match:
                (result["warnings"] if match.group(1) == "WARN" else result["errors"]).append(re.sub(r"\s+", " ", match.group(2)).strip()[:300] or line.strip()[:300])
        public = tmp / "public"
        built = [p for p in public.rglob("*") if p.is_file()] if public.is_dir() else []
        result["files"] = len(built)
        result["pages"] = sum(1 for p in built if p.name == "index.html")
        for name, severity in (("index.html", "error"), ("sitemap.xml", "warning"), ("404.html", "warning")):
            if not (public / name).is_file():
                result["missing"].append((severity, name))
        result.update(ran=True, exit=done.returncode)
        if done.returncode != 0 and not result["errors"]:
            result["errors"].append(f"hugo exited with code {done.returncode}: " + (output.strip().splitlines() or ["(no message)"])[-1][:300])
        result["ok"] = done.returncode == 0 and not result["errors"] and not any(sev == "error" for sev, _ in result["missing"])
        return result
    finally:
        result["seconds"] = time.monotonic() - started
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------------------------------------------------
# 4. sitemap.xml and robots.txt of the live site
# ---------------------------------------------------------------------------------------------------------------------
def check_live_extras(base_url: str, fetcher) -> list:
    """Does `base_url`/sitemap.xml look like a sitemap and `base_url`/robots.txt like a robots file? Returns [{path, ok, note}] (warnings only)."""
    out = []
    for path, needles in (("/sitemap.xml", ("<urlset", "<sitemapindex")), ("/robots.txt", ("user-agent", "sitemap", "disallow", "allow"))):
        got = fetcher(base_url.rstrip("/") + path)
        body = got["body"].decode("utf-8", "replace").lower() if got["body"] else ""
        if got["error"] and not got["status"]:
            out.append({"path": path, "ok": False, "note": got["error"]})
        elif not 200 <= got["status"] < 300:
            out.append({"path": path, "ok": False, "note": f"HTTP {got['status']}"})
        elif not any(needle in body for needle in needles):
            out.append({"path": path, "ok": False, "note": "it answers 200 but does not look like a " + ("sitemap" if "sitemap" in path else "robots file")})
        else:
            out.append({"path": path, "ok": True, "note": f"HTTP {got['status']}"})
    return out


# ---------------------------------------------------------------------------------------------------------------------
# 6. image weight (Step 20.66)
# ---------------------------------------------------------------------------------------------------------------------
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".bmp", ".tif", ".tiff")
IMAGE_FOLDERS = ("static", "assets", "content")  # where Hugo keeps the files that are published as they are


def find_heavy_images(root, limit_bytes: int, folders=IMAGE_FOLDERS) -> dict:
    """Image files bigger than `limit_bytes` below root/static, root/assets and root/content. Reads sizes only.

    Returns {"limit": bytes, "total": how many images were looked at, "heavy": [(relative path, size in bytes), ...] biggest first}.
    """
    root = Path(root)
    total, heavy = 0, []
    for folder in folders:
        base = root / folder
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for name in filenames:
                if name.lower().endswith(IMAGE_EXTS) and not name.startswith("."):
                    path = Path(dirpath) / name
                    try:
                        size = path.stat().st_size
                    except OSError:
                        continue
                    total += 1
                    if size > limit_bytes:
                        heavy.append((str(path.relative_to(root)), size))
    heavy.sort(key=lambda item: (-item[1], item[0]))
    return {"limit": limit_bytes, "total": total, "heavy": heavy}


def human_size(size: int) -> str:
    """12345 -> '12.1 KB', 2500000 -> '2.4 MB'."""
    return f"{size / 1_000_000:.1f} MB" if size >= 1_000_000 else f"{size / 1000:.0f} KB"


# ---------------------------------------------------------------------------------------------------------------------
# 5. squirrelscan (optional)
# ---------------------------------------------------------------------------------------------------------------------
SQUIRREL_EXIT = {0: "audit finished", 1: "squirrel reported an error", 2: "a --fail-on threshold was tripped", 3: "the page was blocked by a firewall / bot protection",
                 4: "the start address redirected to another site", 5: "the start address could not be reached"}


# Findings you decided not to act on. Each is left out of the squirrel report (`ml check-website --squirrel-show-all` keeps everything).
# Why each one: they were read in your real report (600 pages) and are either about the tutorials' own sample code, about the local Hugo
# server (not your real site), or advice you do not follow on purpose. The score at the top of the report is squirrel's own and does not change.
IGNORED_SQUIRREL_RULES = (
    "image-file-size-warn",       # Step 20.66: "N image(s) exceed 200 KB" (the 1 MB rule, image-file-size, is kept)
    "placeholder-content",        # tutorial code shows "your-server-ip", "lorem" ...
    "unrendered-markup",          # tutorials show Markdown / {{ templates }} as examples
    "keyword-stuffing",           # a tutorial repeats its own subject on purpose
    "terminology-consistency",    # "e-mail / email" style advice
    "url-length",                 # long slugs of the prayer pages (dates) and tutorials
    "slug-convention",            # the same
    "image-optimization-needed",  # CDN / WebP advice
    "markdown-response",          # asks for a Markdown version of every page for AI agents
    "answer-blocks",              # AI-answer formatting advice
    "figure-sources",             # the same
    "word-count",                 # "thin content" on index and short pages
    "dom-total-nodes",            # long tutorials with maths have many nodes
    "internal-links-too-many",    # the theme menu
    "token-weight-ratio",         # AI-agent cost advice
    "token-weight-budget",        # the same
    "enterkeyhint",               # mobile keyboard hint on search boxes
    "csp-missing",                # security headers of the local Hugo server, not of the real site
    "x-frame-options-missing",    # the same
)


def hide_squirrel_rules(text: str, rules=IGNORED_SQUIRREL_RULES) -> tuple:
    """Remove the findings of the given squirrel rules from its Markdown report. Returns (new text, how many lines were removed).

    Squirrel's report (seen in a real report, v0.0.199) shows a finding in three places, and all three are removed:
      * a table row   `| image-file-size-warn | ! warn | 229 image(s) exceed 200.0 KB |`
      * a block       `<details><summary><strong>image-file-size-warn:</strong> 85 page(s) affected</summary>` ... `</details>`
        (the whole block, including the list of pages / images inside it and the blank line after it)
      * a heading section (`### ... rule`), for other layouts: everything up to the next heading of the same or a higher level.
    Other lines are never touched, so the neighbouring rule (image-file-size, the 1 MB one) stays complete.
    """
    out, removed, skip_level, in_block = [], 0, 0, False
    drop_blank = False
    for line in text.splitlines():
        if in_block:
            removed += 1
            if line.strip() == "</details>":
                in_block, drop_blank = False, True
            continue
        if drop_blank and not line.strip():
            drop_blank = False
            removed += 1
            continue
        drop_blank = False
        if line.startswith("<details>") and any(f"<strong>{rule}:</strong>" in line for rule in rules):
            in_block = True
            removed += 1
            continue
        heading = re.match(r"^(#{1,6})\s", line)
        if skip_level and heading and len(heading.group(1)) <= skip_level:
            skip_level = 0
        if skip_level:
            removed += 1
            continue
        if heading and any(rule in line for rule in rules):
            removed += 1
            skip_level = len(heading.group(1))
            continue
        if any(re.match(rf"^\|\s*{re.escape(rule)}\s*\|", line) for rule in rules):  # a table row of that rule, and only that rule
            removed += 1
            continue
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else ""), removed


def run_squirrel(url: str, output: Path, pages: int = 100, runner=subprocess.run, which=shutil.which, timeout: int = 1800, ignore=IGNORED_SQUIRREL_RULES) -> dict:
    """Run `squirrel audit URL --format markdown -o FILE --max-pages N` and return {ran, ok, exit, seconds, file, note}.

    squirrel is the squirrelscan command line (https://squirrelscan.com). It crawls `url`, checks SEO, performance, security, accessibility...
    and gives a score. Its Markdown report is saved in `output`; this function only starts it and tells whether it worked.
    Not installed = ran False and a note; nothing is claimed.
    """
    result = {"ran": False, "ok": False, "exit": None, "seconds": 0.0, "file": str(output), "note": ""}
    program = which("squirrel")
    if not program:
        result["note"] = "squirrel is not installed on this computer (https://squirrelscan.com): the audit was NOT run."
        return result
    started = time.monotonic()
    command = [program, "audit", url, "--format", "markdown", "--output", str(output), "--max-pages", str(max(1, pages)), "--refresh"]
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        done = runner(command, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        result.update(ran=True, exit=-1, note=f"squirrel did not finish in {timeout // 60} minutes (stopped)")
        return result
    except OSError as exc:
        result.update(ran=True, exit=-1, note=f"squirrel could not be started: {exc}")
        return result
    result.update(ran=True, exit=done.returncode, seconds=time.monotonic() - started)
    result["ok"] = done.returncode == 0 and Path(output).is_file()
    result["hidden"] = 0
    if Path(output).is_file() and ignore:  # Step 20.66: leave out the findings you decided not to act on
        try:
            cleaned, result["hidden"] = hide_squirrel_rules(Path(output).read_text(encoding="utf-8"), ignore)
            if result["hidden"]:
                Path(output).write_text(cleaned, encoding="utf-8")
        except OSError:
            pass
    result["note"] = SQUIRREL_EXIT.get(done.returncode, f"exit code {done.returncode}") + ("" if Path(output).is_file() else "; no report file was written")
    return result
