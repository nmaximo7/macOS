"""
myfixfm.py - `ml fix-front-matter`: keywords, language and weight of every page, with your Ollama model (Step 20.75).

WHAT IS "FRONT MATTER"?  The block between the two `---` lines at the top of a page: title, keywords, language, weight... Hugo and the search engines read it.
Your own checker (`ml check-website`) asks for: keywords, language (en or es), weight. This tool fills them.

WHAT IT DOES TO EACH PAGE (`content/**/*.md`):
  keywords   ALWAYS asked again: the model reads the page and writes 12-20 keywords in the language of the page (your old keywords are replaced).
  language   ALWAYS asked: the model says `en` or `es` (the language the TEXT is written in; code and formulas do not count).
  weight     only when it is missing or empty: a random whole number from 1 to 1000. The number is derived from the page's path, so the preview and
             the real run give the SAME number, and running twice never changes it.
  featured_image  ONLY with `--only featured_image`: a missing or empty one becomes the default picture (`--default-image`, default /maths/images/multiverseai.jpg).
Everything else in the front matter (title, author, date, categories, description, unknown fields, comments) is left exactly as it is.

NOTHING is written without --apply. With --apply each page is copied to the backup folder first, then rewritten through a temporary file.
The answers are kept in a cache file (keyed by the page's text), so the run with --apply does not ask the model again, a stopped run continues
where it stopped, and a page that did not change is never asked twice.

Only YAML front matter (`---`) is handled; a page with `+++` (TOML) or without front matter is listed as skipped. Standard library only;
the model is reached through myassistant.py, files are written by myfixalt.safe_write.
Used by: cli/mylauncher.py (cmd_fix_front_matter). Tested by tests/test_fixfm.py with fake pages and a fake Ollama.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

import myassistant
import myfixalt

PROMPT_VERSION = 1  # raise it when the question changes: answers to the old question are then not reused
CANONICAL = ["keywords", "language", "title", "author", "date", "categories", "featured_image", "weight", "description", "firstarticle"]
FIELDS = ("keywords", "language", "weight")
OPTIONAL = ("featured_image",)  # only when asked with --only featured_image: a missing one gets the default picture (Step 20.78)
DEFAULT_IMAGE = "/maths/images/multiverseai.jpg"
DEFAULT_CACHE = "~/Library/Caches/mylauncher/front-matter.json"
KEY_LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:(.*)$")
EXCERPT_HEAD, EXCERPT_TAIL, MAX_HEADINGS = 4500, 800, 40
SHORT_BODY, MAX_SECTION_TITLES = 300, 40  # a page with less text than this is a menu: it is described by the titles of its section
YAML_WORDS = {"true", "false", "yes", "no", "on", "off", "null", "~"}
PLAIN_BAD_START = set("&*!|>'\"%@`[]{}#,-?:")


def split_page(text: str):
    """(front_lines, rest_lines) of a page, or None when it has no YAML front matter (`---` ... `---`).

    `rest_lines` starts with the closing `---` line, so `["---"] + front + rest` is the whole page again.
    """
    lines = text.lstrip("\ufeff").split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, len(lines)):
        if lines[index].strip() in ("---", "..."):
            return lines[1:index], lines[index:]
    return None


def parse_blocks(front: list) -> list:
    """The front matter as [[key, [lines]], ...] in page order. Lines before the first key (comments) belong to the key None."""
    blocks = []
    for line in front:
        match = KEY_LINE.match(line)
        if match:
            blocks.append([match.group(1), [line]])
        elif blocks:
            blocks[-1][1].append(line)
        else:
            blocks.append([None, [line]])
    return blocks


def block_value(blocks: list, key: str):
    """The current value of a field as one clean string ('' when absent or empty). A list is joined with ', '."""
    for name, lines in blocks:
        if name == key:
            first = KEY_LINE.match(lines[0]).group(2).strip()
            if first.startswith("[") and first.endswith("]"):
                return ", ".join(part.strip().strip("\"'") for part in first[1:-1].split(",") if part.strip())
            if first:
                return " ".join(first.strip("\"'").split())
            items = [re.sub(r"^\s*-\s*", "", line).strip().strip("\"'") for line in lines[1:] if line.lstrip().startswith("-")]
            return ", ".join(items)
    return ""


def set_field(blocks: list, key: str, new_line: str) -> None:
    """Put `key: value` into the blocks: replace the field if it exists (blank lines after it stay), else insert it right after the closest field that usually comes before it."""
    for block in blocks:
        if block[0] == key:
            lines = block[1]
            blanks = 0
            while len(lines) > 1 and not lines[-1].strip():
                lines.pop()
                blanks += 1
            block[1] = [new_line] + [""] * blanks
            return
    position = CANONICAL.index(key) if key in CANONICAL else len(CANONICAL)
    earlier = [(CANONICAL.index(name), index) for index, (name, _) in enumerate(blocks) if name in CANONICAL and CANONICAL.index(name) < position]
    if earlier:  # right after the closest field that normally comes before it
        blocks.insert(max(earlier)[1] + 1, [key, [new_line]])
        return
    for index, (name, _) in enumerate(blocks):
        if name in CANONICAL and CANONICAL.index(name) > position:
            blocks.insert(index, [key, [new_line]])
            return
    blocks.append([key, [new_line]])


def render(blocks: list, rest: list) -> str:
    """The page text again: `---`, the blocks, then the rest (closing `---` and the article)."""
    return "\n".join(["---"] + [line for _, lines in blocks for line in lines] + rest)


def quote(text: str) -> str:
    """"Double quoted" YAML text (backslashes and quotes escaped)."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def scalar(text: str) -> str:
    """Plain YAML text when that is safe (your pages use `keywords: a, b, c`), "quoted" when it is not."""
    text = " ".join(text.split())
    unsafe = (not text or text[0] in PLAIN_BAD_START or text.endswith(":") or ": " in text or " #" in text or text.lower() in YAML_WORDS
              or re.fullmatch(r"[-+]?[\d.]+", text) is not None)
    return quote(text) if unsafe else text


def weight_for(rel: str, top: int = 1000) -> int:
    """A random-looking whole number from 1 to `top`, always the same for the same page path (so preview = apply, and a rerun never changes it)."""
    return random.Random(f"weight|{rel}").randint(1, top)


def clean_keywords(value, limit: int = 20) -> str:
    """'a, b, c' from the model's answer (a list or a comma/newline text): lowercase (macOS-style spellings kept), no duplicates, no ':' '#' '"', at most `limit`. '' if none."""
    if isinstance(value, str):
        value = re.split(r"[,\n]", value)
    if not isinstance(value, (list, tuple)):
        return ""
    seen, out = set(), []
    for raw in value:
        word = " ".join(str(raw).split()).strip("\"'`*“”‘’ ")
        word = re.sub(r"[:#\"]", "", word).lstrip("-?!&*|>%@[]{}, ").strip()
        if not word:
            continue
        if not re.match(r"^[a-z]+[A-Z]", word):
            word = word.lower()
        if word.lower() not in seen:
            seen.add(word.lower())
            out.append(word)
    return ", ".join(out[:limit])


def guess_language(text: str) -> str:
    """'en' or 'es' by counting very common words. Only used when the model's answer is not usable."""
    words = re.findall(r"[a-záéíóúñü]+", text.lower())
    spanish = sum(1 for w in words if w in ("el", "la", "los", "las", "de", "que", "y", "en", "un", "una", "es", "por", "con", "para", "del", "se"))
    english = sum(1 for w in words if w in ("the", "of", "and", "to", "in", "is", "that", "for", "with", "this", "are", "as", "on", "it"))
    return "es" if spanish > english else "en"


def shorten_code(body: str) -> str:
    """The article without the bulk of its code blocks (the first 6 lines of each stay): the model needs the ideas, not 400 lines of code."""
    out, in_code, kept = [], False, 0
    for line in body.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            in_code, kept = not in_code, 0
            out.append(line)
        elif in_code:
            kept += 1
            if kept <= 6:
                out.append(line)
        else:
            out.append(line)
    return "\n".join(out)


def digest(title: str, body: str) -> str:
    """What the model sees: the title, the headings, the start and the end of the article."""
    body = shorten_code(body)
    headings = [m.group(1).strip() for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*\s*$", body, re.MULTILINE)][:MAX_HEADINGS]
    text = body[:EXCERPT_HEAD] + ("\n[...]\n" + body[-EXCERPT_TAIL:] if len(body) > EXCERPT_HEAD + EXCERPT_TAIL else body[EXCERPT_HEAD:])
    parts = [f"TITLE: {title}"] if title else []
    if headings:
        parts.append("HEADINGS:\n" + "\n".join(f"- {h}" for h in headings))
    parts.append("ARTICLE (Markdown):\n" + text.strip())
    return "\n\n".join(parts)


def build_prompt(material: str, max_keywords: int) -> str:
    """The question: ONE answer with the language and the keywords, as JSON, nothing else."""
    return (
        "You work for a website of tutorials (programming, mathematics, technology, self-help, prayer and children's stories) written in English or in Spanish. "
        "You receive one article. Reply with ONE JSON object and nothing else (no code fences, no comments) with exactly these keys:\n"
        '  "language": "en" or "es": the language the article TEXT is written in (code, formulas and names do not count). Only these two values are allowed;\n'
        f'  "keywords": an array of 12 to {max_keywords} strings: the most important keywords and key phrases of the article, most important first, '
        "written in the SAME language as the article (a Spanish article gets Spanish keywords), lowercase (except established spellings such as macOS or iPhone), "
        "no duplicates, no hashtags, no colons, no generic words such as 'tutorial' or 'guide'.\n\n" + material
    )


def parse_answer(answer: str, material: str, max_keywords: int) -> dict:
    """{'language': 'en'|'es', 'keywords': 'a, b'} from the model's answer. Raises ValueError when there are no keywords. Language falls back to a word count."""
    match = re.search(r"\{.*\}", re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL | re.IGNORECASE), re.DOTALL)
    if not match:
        raise ValueError("the answer has no JSON object")
    try:
        data = json.loads(match.group(0))
    except ValueError as exc:
        raise ValueError(f"the answer is not valid JSON ({exc})")
    keywords = clean_keywords(data.get("keywords"), max_keywords)
    if not keywords:
        raise ValueError("the answer has no keywords")
    language = str(data.get("language", "")).strip().lower()[:2]
    if language not in ("en", "es"):
        language = guess_language(material)
    return {"language": language, "keywords": keywords}


def cache_key(material: str, model: str, max_keywords: int) -> str:
    """A fingerprint of the question: the page text the model sees, the model, the length limit and the prompt version."""
    return hashlib.sha1(f"{material}|{model}|{max_keywords}|p{PROMPT_VERSION}".encode("utf-8")).hexdigest()


def scan(root: Path, filters=(), only=FIELDS, top: int = 1000) -> tuple:
    """(pages, skipped): every Markdown page of content/ with its front matter parsed.

    pages   [{'page','rel','text','blocks','rest','title','body','material','before':{...}}] in path order
    skipped [(rel, why)] pages without YAML front matter
    `filters` keeps the pages whose path contains one of the words.
    """
    pages, skipped = [], []
    for dirpath, dirnames, filenames in os.walk(root / "content"):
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
                skipped.append((rel, "cannot be read as UTF-8 text"))
                continue
            parts = split_page(text)
            if parts is None:
                skipped.append((rel, "no YAML front matter (---)"))
                continue
            front, rest = parts
            blocks = parse_blocks(front)
            title = block_value(blocks, "title")
            body = "\n".join(rest[1:])
            before = {key: block_value(blocks, key) for key in FIELDS + OPTIONAL}
            pages.append({"page": path, "rel": rel, "text": text, "blocks": blocks, "rest": rest, "title": title, "body": body,
                          "material": digest(title, body), "before": before, "weight_new": weight_for(rel, top) if not before["weight"] else ""})
    add_section_titles(pages)
    return pages, skipped


def add_section_titles(pages: list) -> None:
    """A section page (an `_index.md`, or any page with almost no text) has nothing to describe: its material gets the titles of the pages inside its folder.

    Only the pages in the same folder and the `_index.md` / `index.md` of the folders just below it count (so the home page lists the sections, not the 1400 pages).
    """
    for page in pages:
        if len(page["body"].strip()) >= SHORT_BODY:
            continue
        folder = Path(page["rel"]).parent
        titles = []
        for other in pages:
            if other is page or not other["title"]:
                continue
            where = Path(other["rel"])
            inside = where.parent == folder or (where.parent.parent == folder and where.name in ("_index.md", "index.md"))
            if inside:
                titles.append(other["title"])
        if titles:
            page["material"] += "\n\nPAGES IN THIS SECTION (the page above is only a menu for them):\n" + "\n".join(f"- {t}" for t in titles[:MAX_SECTION_TITLES])


def process(pages: list, ask, cache: dict, model: str, only: tuple, max_keywords: int, limit: int, out=print, save=None, now=time.monotonic, default_image: str = "") -> dict:
    """Give every page its `new` values ({'keywords','language','weight'} where they change) and an `error` when the model failed.

    ask(prompt) -> raw answer. Only pages whose keywords/language are wanted (`only`) are asked; a cached answer is reused.
    limit: ask the model about at most this many pages this time (0 = all); the others stay for a later run.
    Three failures in a row stop the run. `save` is called every 10 answers (a stopped run loses almost nothing).
    """
    counters = {"asked": 0, "cached": 0, "later": 0, "failed": 0, "stopped": False}
    need_model = "keywords" in only or "language" in only
    failures, total = 0, sum(1 for p in pages if need_model)
    for number, page in enumerate(pages, 1):
        page["new"], page["error"], answer = {}, "", None
        if need_model:
            key = cache_key(page["material"], model, max_keywords)
            if key in cache:
                answer = cache[key]
                counters["cached"] += 1
            elif counters["stopped"] or (limit and counters["asked"] >= limit):
                counters["later"] += 1
            else:
                started = now()
                out(f"  [{number}/{total}] {page['rel']} ...")
                try:
                    answer = parse_answer(ask(build_prompt(page["material"], max_keywords)), page["material"], max_keywords)
                except (myassistant.AssistantError, ValueError) as exc:
                    page["error"] = str(exc)
                    counters["failed"] += 1
                    failures += 1
                    if failures >= 3:
                        counters["stopped"] = True
                        out("  three failures in a row: stopping (is Ollama running, and does the model answer in JSON?)")
                    continue
                failures = 0
                cache[key] = answer
                counters["asked"] += 1
                out(f"      {answer['language']}, {answer['keywords'].count(',') + 1} keywords, {now() - started:.0f} s")
                if save and counters["asked"] % 10 == 0:
                    save()
        before = page["before"]
        if answer:
            if "keywords" in only and answer["keywords"] != before["keywords"]:
                page["new"]["keywords"] = answer["keywords"]
            if "language" in only and answer["language"] != before["language"]:
                page["new"]["language"] = answer["language"]
        if "weight" in only and page["weight_new"]:
            page["new"]["weight"] = str(page["weight_new"])
        if "featured_image" in only and default_image and not page["before"]["featured_image"]:
            page["new"]["featured_image"] = default_image
    return counters


def new_text(page: dict) -> str:
    """The page text with the new values written into its front matter (the rest of the page is byte for byte the same)."""
    blocks = [[name, list(lines)] for name, lines in page["blocks"]]
    new = page["new"]
    if "keywords" in new:
        set_field(blocks, "keywords", f"keywords: {scalar(new['keywords'])}")
    if "language" in new:
        set_field(blocks, "language", f"language: {new['language']}")
    if "weight" in new:
        set_field(blocks, "weight", f"weight: {new['weight']}")
    if "featured_image" in new:
        set_field(blocks, "featured_image", f"featured_image: {scalar(new['featured_image'])}")
    return render(blocks, page["rest"])


def shown(value: str) -> str:
    """A value for display: '(missing)' when empty."""
    return value if value else "(missing)"


def report_text(pages: list, skipped: list, model: str, mode: str, counters: dict, now: datetime.datetime) -> str:
    """The Markdown note: one section per page that changes, with before and after of each field."""
    lines = ["# fix-front-matter: before / after", "", f"- Date: {now.strftime('%Y-%m-%d %H:%M')}", f"- Model: `{model}`", f"- Mode: {mode}", ""]
    for page in pages:
        if not page["new"] and not page["error"]:
            continue
        lines += [f"## {page['rel']}", ""]
        for key in FIELDS + OPTIONAL:
            if key in page["new"]:
                lines += [f"- **{key}**", f"  - before: {shown(page['before'][key])}", f"  - after: {page['new'][key]}"]
        if page["error"]:
            lines.append(f"- not described: {page['error']}")
        lines.append("")
    if skipped:
        lines += ["## Skipped pages", ""] + [f"- {rel}: {why}" for rel, why in skipped] + [""]
    lines.append(f"Asked now: {counters['asked']}, from the cache: {counters['cached']}, failed: {counters['failed']}, left for later: {counters['later']}.")
    return "\n".join(lines) + "\n"


def run(config, root: Path, options: dict, ask, out=print, now=None) -> int:
    """The whole command. `options`: paths, apply, list_only, limit, only(tuple), max_keywords, weight_top, model, report, backup, cache.

    Exit codes: 0 done / nothing to do, 1 some pages failed or were not written, 2 cannot start.
    """
    now = now or datetime.datetime.now()
    if not (root / "content").is_dir():
        out(f"ml fix-front-matter: {root}/content does not exist (is the synchronised disk mounted?).")
        return 2
    only = tuple(options.get("only") or FIELDS)
    default_image = options.get("default_image") or DEFAULT_IMAGE
    if "featured_image" in only and not options.get("list_only") and not any((root / folder / default_image.lstrip("/")).is_file() for folder in ("static", "assets")):
        out(f"ml fix-front-matter: the picture {default_image} is not in {root}/static (or assets). Give another one with --default-image /folder/picture.jpg.")
        return 2
    pages, skipped = scan(root, options.get("paths") or (), only, options.get("weight_top", 1000))
    out(f"{len(pages)} page(s) with YAML front matter in {root}" + (f"; {len(skipped)} skipped (no YAML front matter)." if skipped else "."))
    if options.get("list_only"):
        for page in pages:
            missing = [key for key in only if not page["before"].get(key)]
            if missing:
                out(f"  {page['rel']}: missing {', '.join(missing)}")
        out("\nThis was only a list of what is missing. `ml fix-front-matter` asks your model for the keywords and the language of EVERY page (not only the missing ones).")
        return 0
    model = options["model"]
    cache_path = Path(options.get("cache") or DEFAULT_CACHE).expanduser()
    cache = myfixalt.load_cache(cache_path)
    mode = "APPLY: pages are rewritten (originals saved first)" if options.get("apply") else "PREVIEW: nothing is written (add --apply to do it)"
    out(f"Model: {model}.  Fields: {', '.join(only)}.  {mode}\n")
    save = lambda: myfixalt.save_cache(cache_path, cache)  # noqa: E731
    try:
        counters = process(pages, ask, cache, model, only, options["max_keywords"], options.get("limit", 0), out, save, default_image=default_image)
    except KeyboardInterrupt:
        save()
        out(f"\nStopped by you. {len(cache)} answer(s) are kept: run the same command again and it continues from there.")
        return 1
    save()
    changing = [p for p in pages if p["new"]]
    shown_pages = changing if len(changing) <= 5 else changing[:3]
    for page in shown_pages:
        out(f"\n{page['rel']}")
        for key in FIELDS + OPTIONAL:
            if key in page["new"]:
                out(f"   {key}: {shown(page['before'][key])}\n      -> {page['new'][key]}")
    if len(changing) > len(shown_pages):
        out(f"\n... and {len(changing) - len(shown_pages)} more page(s): the whole list is in the report.")
    written, problems = 0, 0
    if options.get("apply"):
        out("")
        for page in changing:
            problem = myfixalt.safe_write(page["page"], page["text"], new_text(page), root, Path(options["backup"]).expanduser())
            if problem:
                problems += 1
                out(f"  ✗ {page['rel']}: {problem}")
            else:
                written += 1
        out(f"  {written} page(s) rewritten, {problems} not written. Originals are in {Path(options['backup']).expanduser()}.")
    for page in pages:
        if page["error"]:
            out(f"  ✗ {page['rel']}: {page['error']}")
    report = Path(options["report"]).expanduser() if options.get("report") else None
    if report:
        try:
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(report_text(pages, skipped, model, mode, counters, now), encoding="utf-8")
            out(f"\nThe list is in {report}")
        except OSError as exc:
            out(f"\n(could not write the report {report}: {exc})")
    out(f"\n{len(changing)} page(s) change, {counters['failed']} failed, {counters['later']} left for a later run, {counters['cached']} taken from the cache.")
    if not options.get("apply") and changing:
        out("Looks right? Run again with --apply (it reuses these answers: the model is not asked again).")
    return 1 if (problems or counters["failed"]) else 0


if __name__ == "__main__":
    print(__doc__)
    sys.exit(0)
