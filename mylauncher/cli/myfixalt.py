"""
myfixalt.py - `ml fix-alt`: give the pictures of your pages a real alt text (Step 20.69).

WHAT IS AN "ALT TEXT"?  The short description of a picture that is read aloud to blind visitors, shown when the picture does not load, and used by
search engines to understand the page. `![](pic.jpg)` has none; `![pic.jpg](pic.jpg)` has a useless one (the file name). A good one is a sentence:
`![A grey fox sitting in the snow](pic.jpg)`.

WHAT THIS FILE DOES, step by step.
  1. scan()      reads every Markdown page under content/ and finds the pictures whose alt text is missing, empty, the file name or a generic word
                 ("image", "photo 2"...). Code blocks and `inline code` are skipped (tutorial examples are not your pictures).
                 It understands three ways of writing a picture: Markdown `![alt](src)`, HTML `<img src=... alt=...>` and the Hugo shortcode `figure`.
  2. resolve_image() finds the picture file on disk (static/, assets/, or next to the page). Pictures on other sites are skipped.
  3. describe()  asks your Ollama VISION model for one short sentence per picture (the same picture used in ten pages is described once:
                 the answers are kept in a small cache file, so the second run - the one with --apply - does not ask the model again).
  4. report      shows BEFORE / AFTER for every picture and writes the same list as a Markdown note you can read in Obsidian.
  5. apply_file() only with --apply: copies the page to the backup folder, then writes the new page next to the old one and renames it over
                 (a half-written page can never appear in the folder you synchronise with your Arch server).

NOTHING is written without --apply. Standard library only (no Pillow, no requests); the model is reached through myassistant.py.
Used by: cli/mylauncher.py (cmd_fix_alt). Tested by tests/test_fixalt.py with fake pages and a fake Ollama.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

import myassistant

# `![alt](src "title")`. Group 1 = alt, group 2 = src (maybe in <>), group 3 = the optional title.
MARKDOWN_IMAGE = re.compile(r'!\[([^\]\n]*)\]\(\s*(<[^>\n]*>|[^)\s]+)(\s+"[^"\n]*")?\s*\)')
HTML_IMAGE = re.compile(r"<img\b[^>]*>", re.IGNORECASE | re.DOTALL)
FIGURE = re.compile(r"\{\{[<%]\s*figure\b.*?[>%]\}\}", re.IGNORECASE | re.DOTALL)
ALT_ATTRIBUTE = re.compile(r"""\balt\s*=\s*("([^"]*)"|'([^']*)')""", re.IGNORECASE)
SRC_ATTRIBUTE = re.compile(r"""\bsrc\s*=\s*("([^"]*)"|'([^']*)')""", re.IGNORECASE)
FILE_NAME_ALT = re.compile(r"\.(png|jpe?g|gif|webp|svg|avif|bmp)$", re.IGNORECASE)
GENERIC_ALT = re.compile(r"(image|img|picture|pic|photo|screenshot|captura|imagen|foto)[\s_-]*\d*", re.IGNORECASE)
REMOTE = re.compile(r"^([a-z][a-z0-9+.-]*:|//)", re.IGNORECASE)
DEFAULT_CACHE = "~/Library/Caches/mylauncher/alt-texts.json"
ONLY = {"missing": {"missing"}, "name": {"same as the file name", "looks like a file name"}, "generic": {"generic word"}}
DANGLING = {"a", "an", "the", "of", "with", "and", "or", "in", "on", "at", "to", "for", "by", "from", "depicting", "showing", "while", "that", "as",
            "de", "del", "el", "la", "los", "las", "un", "una", "con", "y", "en", "para", "por", "que", "mostrando"}
PROMPT_VERSION = 2  # raise it when build_prompt changes: the kept answers of the old question are then not reused
DEFAULT_MAX_CHARS = 125  # screen readers cut long alt texts; 125 characters is the usual advice


def mask_code(text: str) -> str:
    """The same text with fenced code blocks, `inline code` and the front matter replaced by spaces (newlines and length kept).

    Why: the tutorials on your site show `![x](y)` and `<img>` as EXAMPLES inside code; those are not pictures of the page. Because the length is
    kept, a position found in the masked text is the same position in the real text.
    """
    lines = text.split("\n")
    out, fence, number = [], "", 0
    if lines and lines[0].strip() in ("---", "+++"):  # front matter: from the first line to the next `---` / `+++`
        marker = lines[0].strip()
        for number in range(1, len(lines)):
            if lines[number].strip() == marker:
                break
        else:
            number = 0
        out = [" " * len(line) for line in lines[: number + 1]]
        start = number + 1
    else:
        start = 0
    for line in lines[start:]:
        stripped = line.lstrip()
        if fence:
            out.append(" " * len(line))
            if stripped.startswith(fence):
                fence = ""
        elif stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            out.append(" " * len(line))
        else:
            out.append(re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group()), line))
    return "\n".join(out)


def front_value(text: str, *names: str) -> str:
    """The value of the first of `names` found in the front matter (title:, lang:...), without quotes. '' when absent."""
    lines = text.split("\n")
    if not lines or lines[0].strip() not in ("---", "+++"):
        return ""
    for line in lines[1:]:
        if line.strip() in ("---", "+++"):
            break
        for name in names:
            match = re.match(rf"\s*{re.escape(name)}\s*[:=]\s*(.*)$", line, re.IGNORECASE)
            if match:
                return match.group(1).strip().strip("\"'")
    return ""


def weak_reason(alt: str, src: str) -> str:
    """Why an alt text is not good enough ('' when it is fine).

    Only what is clearly NOT a description is flagged: empty; exactly the file name (with or without extension, any capitals); something that ends with
    an image extension; a word with underscores and no spaces (`The_Hymn_1`); a generic word (`Image`, `photo 2`). A name written in normal words
    ("Cauchy Integral Formula" for CauchyIntegralFormula.jpg) is accepted: it is a human text, not a file name.
    """
    alt = alt.strip()
    if not alt:
        return "missing"
    filename = Path(urllib.parse.unquote(src.split("#")[0].split("?")[0])).name
    if REMOTE.match(src.strip()):
        filename = ""  # an address like https://treblo.com/ has no file name to compare with
    if filename and alt.lower() in (filename.lower(), Path(filename).stem.lower()):
        return "same as the file name"
    if FILE_NAME_ALT.search(alt) or (" " not in alt and "_" in alt):
        return "looks like a file name"
    if GENERIC_ALT.fullmatch(alt):
        return "generic word"
    return ""


def _attribute(tag: str, pattern) -> tuple:
    """(value, span) of an attribute (alt or src) in an HTML tag; ('', None) when absent."""
    match = pattern.search(tag)
    if not match:
        return "", None
    return (match.group(2) if match.group(2) is not None else match.group(3)), match.span()


def scan_text(text: str, short_words: int = 0) -> list:
    """The pictures of one page that need an alt text: [{'start','end','kind','src','alt','reason','line'}...] in page order.

    `start`/`end` delimit the whole picture (`![..](..)` or `<img ..>` or the figure shortcode) in the REAL text.
    With `short_words` = N, an alt text of N words or fewer is ALSO a problem ('short alt text'), however good it looks.
    """
    masked = mask_code(text)
    found = []

    def add(match, kind, src, alt):
        """Remember one picture when its alt text is weak."""
        reason = weak_reason(alt, src)
        if not reason and short_words and len(alt.split()) <= short_words:
            reason = "short alt text"
        if reason and src.strip():
            found.append({"start": match.start(), "end": match.end(), "kind": kind, "src": src, "alt": alt, "reason": reason,
                          "line": text.count("\n", 0, match.start()) + 1})

    for match in MARKDOWN_IMAGE.finditer(masked):
        real = MARKDOWN_IMAGE.match(text, match.start())  # the same match in the real text (masked text only has spaces inside code)
        if real is None:
            continue
        add(real, "markdown", real.group(2).strip("<>"), real.group(1))
    for kind, pattern in (("html", HTML_IMAGE), ("figure", FIGURE)):
        for match in pattern.finditer(masked):
            tag = text[match.start():match.end()]
            src, _ = _attribute(tag, SRC_ATTRIBUTE)
            alt, _ = _attribute(tag, ALT_ATTRIBUTE)
            add(match, kind, src, alt)
    return sorted(found, key=lambda item: item["start"])


def resolve_image(root: Path, page: Path, src: str):
    """Find the picture file of `src`. Returns (path or None, note): the note says why there is none.

    Looks in this order for '/x/y.jpg': static/x/y.jpg, assets/x/y.jpg, content/x/y.jpg; for 'y.jpg': next to the page, then static/, assets/.
    """
    src = src.strip().strip("<>")
    if REMOTE.match(src):
        return None, "picture on another site (not described)"
    clean = urllib.parse.unquote(src.split("#")[0].split("?")[0])
    if not clean:
        return None, "empty picture address"
    if clean.startswith("/"):
        candidates = [root / folder / clean.lstrip("/") for folder in ("static", "assets", "content")]
    else:
        candidates = [page.parent / clean, root / "static" / clean, root / "assets" / clean]
    for candidate in candidates:
        if candidate.is_file():
            if candidate.suffix.lower() not in myassistant.IMAGE_SUFFIXES:
                return None, f"{candidate.suffix} is not a picture type Ollama reads"
            return candidate, ""
    return None, "picture file not found"


def scan(root: Path, filters=(), only=(), short_words: int = 3) -> list:
    """All the pages with weak alt texts: [{'page': Path, 'rel': 'content/x.md', 'text': str, 'items': [...]}], sorted by name.

    Each item has the keys of `scan_text` plus 'image' (Path or None) and 'note'. `filters` keeps the pages whose path contains one of the words;
    `only` keeps the kinds of problem named (missing / name / generic). Pictures on other sites are not listed: nothing can be done about them.
    """
    everything = "short" in only  # `short`: every alt text of `short_words` words or fewer (this includes all the other problems)
    reasons = set() if everything else (set().union(*(ONLY[name] for name in only if name in ONLY)) if only else set())
    pages = []
    content = root / "content"
    twins = spanish_folders(root)
    for dirpath, dirnames, filenames in os.walk(content):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if not name.lower().endswith((".md", ".markdown")):
                continue
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if filters and not any(word in rel for word in filters):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            items = [i for i in scan_text(text, short_words if everything else 0) if not reasons or i["reason"] in reasons]
            for item in items:
                item["image"], item["note"] = resolve_image(root, path, item["src"])
            items = [i for i in items if not REMOTE.match(i["src"].strip())]
            if items:
                pages.append({"page": path, "rel": rel, "text": text, "items": items, "spanish": rel.split("/")[1] in twins if rel.count("/") > 1 else False})
    return pages


def spanish_folders(root: Path) -> set:
    """The top folders of content/ that are the Spanish twin of an English one: `selfhelpes` next to `selfhelp`, `humores` next to `humor`."""
    content = root / "content"
    try:
        names = {d.name for d in content.iterdir() if d.is_dir()}
    except OSError:
        return set()
    return {name for name in names if name.endswith("es") and name[:-2] in names}


def language_of(rel: str, text: str, choice: str = "auto", spanish_folder: bool = False) -> str:
    """'English' or 'Spanish': the --language choice, else the page's lang:/language: front matter, else a file name like page.es.md, else English."""
    if choice in ("en", "es"):
        return "Spanish" if choice == "es" else "English"
    declared = front_value(text, "lang", "language", "locale").lower()
    if declared.startswith("es") or rel.lower().endswith(".es.md") or rel.lower().startswith("content/es/") or spanish_folder:
        return "Spanish"
    return "English"


def build_prompt(title: str, language: str, max_chars: int) -> str:
    """The question for the vision model (one short sentence, at most 15 words, in the page's language, nothing else in the answer)."""
    context = f' The picture is on a web page titled "{title}".' if title else ""
    return (f"Write the alt text for this image.{context} One short sentence of at most 15 words (and under {max_chars} characters) that tells a person "
            f"who cannot see it what the picture shows: the subject and the setting. For a screenshot of a website or an app, say what it is; do not copy "
            f"its text. Do not start with 'Image of', 'Picture of' or 'Photo of'. No quotes, no markdown, no line breaks. "
            f"Write it in {language}. Reply with the alt text only.")


def clean_answer(answer: str, max_chars: int = DEFAULT_MAX_CHARS) -> str:
    """Turn the model's answer into a safe alt text: first line, no <think> block, no quotes/brackets, cut at a word end to max_chars. '' if nothing is left."""
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL | re.IGNORECASE).strip()
    lines = [line.strip() for line in answer.splitlines() if line.strip()]
    if not lines:
        return ""
    text = re.sub(r"^(alt( text)?|texto alternativo)\s*:\s*", "", lines[0], flags=re.IGNORECASE)
    text = text.strip(" \"'").replace('"', "'").replace("&", "and")
    text = re.sub(r"[\[\]<>{}`*_#\\]", "", text)
    text = re.sub(r"^(an? )?(image|picture|photo|photograph) of ", "", text, flags=re.IGNORECASE)
    text = " ".join(text.split()).strip(" '")
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    words = text.split()
    while len(words) > 3 and words[-1].lower().strip(",;:.-") in DANGLING:  # never end on "... with a" / "... depicting"
        words.pop()
    text = " ".join(words).rstrip(" ,;:-")
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return text[:1].upper() + text[1:] if text else ""


def load_cache(path: Path) -> dict:
    """The kept answers {key: alt text}. A missing or damaged file is an empty cache (it is only a convenience)."""
    try:
        data = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_cache(path: Path, cache: dict) -> None:
    """Write the cache (best effort: a failure only means the next run asks the model again)."""
    path = Path(path).expanduser()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def cache_key(image: Path, model: str, language: str, max_chars: int) -> str:
    """image path | size | modification second | model | language | length: a changed picture or setting is a new question."""
    stat = image.stat()
    return f"{image}|{stat.st_size}|{int(stat.st_mtime)}|{model}|{language}|{max_chars}|p{PROMPT_VERSION}"


def describe_all(pages: list, ask, cache: dict, model: str, language_choice: str, max_chars: int, limit: int, out=print, save=None) -> dict:
    """Give every item that has a picture file an `new` alt text (or an `error`). Returns the counters.

    Args:
        ask: ask(image_path, prompt) -> raw answer; raises myassistant.AssistantError on trouble.
        limit: describe at most this many DIFFERENT pictures (0 = all); the others are left for a later run.
        save: called every 10 new descriptions, so a long run that is stopped loses almost nothing.
    Three failures in a row stop the run (Ollama is probably not usable: no point in trying 200 times).
    """
    todo = []
    for page in pages:
        for item in page["items"]:
            if item["image"] is not None:
                language = language_of(page["rel"], page["text"], language_choice, page.get("spanish", False))
                todo.append((page, item, cache_key(item["image"], model, language, max_chars), language))
    distinct = []
    for _, item, key, _ in todo:
        if key not in cache and key not in distinct:
            distinct.append(key)
    allowed = set(distinct[:limit] if limit else distinct)
    counters = {"asked": 0, "cached": 0, "later": 0, "failed": 0, "stopped": False}
    failures, done = 0, 0
    for page, item, key, language in todo:
        item["new"], item["error"] = "", ""
        if key in cache:
            item["new"] = cache[key]
            counters["cached"] += 1
            continue
        if key not in allowed or counters["stopped"]:
            counters["later"] += 1
            continue
        done += 1
        out(f"  [{done}/{len(allowed)}] describing {item['image'].name} ...")
        started = time.monotonic()
        try:
            text = clean_answer(ask(item["image"], build_prompt(front_value(page["text"], "title"), language, max_chars)), max_chars)
            if not text:
                raise myassistant.AssistantError("the model returned no text")
        except myassistant.AssistantError as exc:
            item["error"] = str(exc)
            counters["failed"] += 1
            failures += 1
            if failures >= 3:
                counters["stopped"] = True
                out("  three failures in a row: stopping (is Ollama running, and is the model a vision model?)")
            continue
        failures = 0
        out(f"      done in {time.monotonic() - started:.0f} s")
        cache[key] = item["new"] = text
        counters["asked"] += 1
        if save and counters["asked"] % 10 == 0:
            save()
    # the same picture twice in one run is asked once: the second occurrence finds the first answer in the cache
    for page, item, key, _ in todo:
        if not item.get("new") and not item.get("error") and key in cache:
            item["new"] = cache[key]
    return counters


def apply_alt(snippet: str, kind: str, alt: str) -> str:
    """The picture text with its alt replaced (or added). `snippet` is exactly the matched text of the picture."""
    if kind == "markdown":
        match = MARKDOWN_IMAGE.match(snippet)
        return snippet[: match.start(1)] + alt + snippet[match.end(1):]
    _, span = _attribute(snippet, ALT_ATTRIBUTE)
    if span:
        return snippet[: span[0]] + f'alt="{alt}"' + snippet[span[1]:]
    name = re.match(r"<img|\{\{[<%]\s*figure", snippet, re.IGNORECASE)
    return snippet[: name.end()] + f' alt="{alt}"' + snippet[name.end():]


def new_text(text: str, items: list) -> str:
    """The page text with every item that has a `new` alt rewritten (from the end, so the positions of the others stay right)."""
    for item in sorted(items, key=lambda i: i["start"], reverse=True):
        if item.get("new"):
            text = text[: item["start"]] + apply_alt(text[item["start"]:item["end"]], item["kind"], item["new"]) + text[item["end"]:]
    return text


def backup_target(backup: Path, root: Path, path: Path) -> Path:
    """Where the original of `path` is kept: backup/<path relative to the site>; if it exists, a number is added (page.2.md)."""
    try:
        target = backup / path.relative_to(root)
    except ValueError:
        target = backup / path.name
    number = 2
    base = target
    while target.exists():
        target = base.with_name(f"{base.stem}.{number}{base.suffix}")
        number += 1
    return target


def safe_write(path: Path, expected: str, updated: str, root: Path, backup: Path) -> str:
    """Replace the text of `path` by `updated`, safely. Returns '' when done, else the sentence saying why NOT (the page then stays as it was).

    Steps: the page must still be exactly `expected` (nobody edited it since it was read); the original is copied to the backup folder and the copy
    is checked; the new text goes to a temporary file in the same folder, which then replaces the page in one move. Also used by myfixfm.py.
    """
    try:
        if path.read_text(encoding="utf-8") != expected:
            return "the page changed since it was scanned (is Hugo or you editing it?): run again"
        target = backup_target(backup, root, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        if target.stat().st_size != path.stat().st_size:
            return "the backup copy has a different size: the page was NOT changed"
        handle, temporary = tempfile.mkstemp(prefix=".fixalt-", suffix=path.suffix, dir=path.parent)
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(updated)
        shutil.copymode(path, temporary)
        os.replace(temporary, path)
    except (OSError, UnicodeDecodeError) as exc:
        return f"could not write: {exc}"
    return ""


def apply_page(page: dict, root: Path, backup: Path) -> str:
    """Write one page with its new alt texts. Returns '' when done, else the sentence explaining why it was NOT written."""
    updated = new_text(page["text"], page["items"])
    if updated == page["text"]:
        return "nothing to change"
    return safe_write(page["page"], page["text"], updated, root, backup)


def shown(value: str) -> str:
    """An alt text for display: '(none)' when empty."""
    return value if value else "(none)"


def report_text(pages: list, model: str, mode: str, counters: dict, now: datetime.datetime) -> str:
    """The Markdown note: one section per page, each picture with its before and after."""
    lines = ["# fix-alt: alt texts before / after", "", f"- Date: {now.strftime('%Y-%m-%d %H:%M')}", f"- Model: `{model}`", f"- Mode: {mode}", ""]
    for page in pages:
        lines += [f"## {page['rel']}", ""]
        for item in page["items"]:
            lines.append(f"- line {item['line']}, `{item['src']}` ({item['reason']})")
            lines.append(f"  - before: {shown(item['alt'])}")
            if item.get("new"):
                lines.append(f"  - after: {item['new']}")
            elif item.get("error"):
                lines.append(f"  - not described: {item['error']}")
            elif item["image"] is None:
                lines.append(f"  - not described: {item['note']}")
            else:
                lines.append("  - not described yet (run again without --limit)")
        lines.append("")
    lines.append(f"Described now: {counters.get('asked', 0)}, from the cache: {counters.get('cached', 0)}, failed: {counters.get('failed', 0)}, left for later: {counters.get('later', 0)}.")
    return "\n".join(lines) + "\n"


def find_root(toolkit: Path, python: Path, run=subprocess.run) -> tuple:
    """Ask your toolkit where the site is (HUGO_ROOT). Returns (Path or None, problem). `run` is injected by the tests."""
    code = "from myconfig import get_settings; print(get_settings().hugo_root)"
    try:
        done = run([str(python), "-c", code], cwd=str(toolkit), capture_output=True, text=True, check=False)
    except OSError as exc:
        return None, f"could not start {python}: {exc}"
    lines = (done.stdout or "").strip().splitlines()
    if done.returncode != 0 or not lines:
        tail = (done.stderr or "").strip().splitlines()[-1:] or ["no answer"]
        return None, f"cannot read HUGO_ROOT from your toolkit ({tail[0]}). Use --root FOLDER."
    return Path(lines[-1]).expanduser(), ""


def run(config, root: Path, options: dict, ask, out=print, now=None) -> int:
    """The whole command. `options`: paths(list), apply, list_only, limit, max_chars, language, model, report, backup, cache.

    Exit codes: 0 done / nothing to do, 1 some pictures or pages could not be handled, 2 cannot start.
    """
    now = now or datetime.datetime.now()
    if not (root / "content").is_dir():
        out(f"ml fix-alt: {root}/content does not exist (is the synchronised disk mounted?).")
        return 2
    pages = scan(root, options.get("paths") or (), options.get("only") or (), options.get("short_words", 3))
    total = sum(len(page["items"]) for page in pages)
    out(f"{total} picture(s) without a good alt text in {len(pages)} page(s) of {root}.")
    if not total:
        out("Nothing to do.")
        return 0
    if options.get("list_only"):
        for page in pages:
            for item in page["items"]:
                where = "" if item["image"] is not None else f"   [{item['note']}]"
                out(f"  {page['rel']}:{item['line']}  {item['src']}  ({item['reason']}; now: {shown(item['alt'])}){where}")
        out("\nThis was only a list. `ml fix-alt` (no option) asks your model for a description of each picture and shows before/after.")
        return 0
    model = options["model"]
    cache_path = Path(options.get("cache") or DEFAULT_CACHE).expanduser()
    cache = load_cache(cache_path)
    mode = "APPLY: pages are rewritten (originals saved first)" if options.get("apply") else "PREVIEW: nothing is written (add --apply to do it)"
    out(f"Model: {model}.  {mode}\n")
    try:
        counters = describe_all(pages, lambda image, prompt: ask(image, prompt), cache, model, options.get("language", "auto"), options["max_chars"],
                                options.get("limit", 0), out, save=lambda: save_cache(cache_path, cache))
    except KeyboardInterrupt:
        save_cache(cache_path, cache)
        out(f"\nStopped by you. {len(cache)} description(s) are kept: run the same command again and it continues from there.")
        return 1
    save_cache(cache_path, cache)
    changed, hidden = 0, 0
    for page in pages:
        shown_items = [item for item in page["items"] if item.get("new") or item.get("error") or item["image"] is None]
        hidden += len(page["items"]) - len(shown_items)
        if not shown_items:
            continue
        out(f"\n{page['rel']}")
        for item in shown_items:
            out(f"  line {item['line']}  {item['src']}  ({item['reason']})")
            out(f"     before: {shown(item['alt'])}")
            if item.get("new"):
                out(f"     after:  {item['new']}")
                changed += 1
            elif item.get("error"):
                out(f"     not described: {item['error']}")
            else:
                out(f"     not described: {item['note']}")
    if hidden:
        out(f"\n({hidden} more picture(s) are waiting for a later run: they are not shown here; the whole list is in the report.)")
    written, problems = 0, 0
    if options.get("apply"):
        out("")
        for page in pages:
            if not any(item.get("new") for item in page["items"]):
                continue
            problem = apply_page(page, root, Path(options["backup"]).expanduser())
            if problem:
                problems += 1
                out(f"  ✗ {page['rel']}: {problem}")
            else:
                written += 1
                out(f"  ✓ {page['rel']}")
    report = Path(options["report"]).expanduser() if options.get("report") else None
    if report:
        try:
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(report_text(pages, model, mode, counters, now), encoding="utf-8")
            out(f"\nThe list is also in {report}")
        except OSError as exc:
            out(f"\n(could not write the report {report}: {exc})")
    out(f"\n{changed} alt text(s) ready, {counters['failed']} failed, {counters['later']} left for a later run, {counters['cached']} taken from the cache.")
    if options.get("apply"):
        out(f"{written} page(s) rewritten, {problems} not written. Originals are in {Path(options['backup']).expanduser()}.")
    elif changed:
        out("Looks right? Run again with --apply (it reuses these descriptions, the model is not asked again).")
    return 1 if (problems or counters["failed"]) else 0


if __name__ == "__main__":
    print(__doc__)
    sys.exit(0)
