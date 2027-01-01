"""
myfixdesc.py - `ml fix-description`: the `description` of every page that has none or a repeated one, with your Ollama model (Step 20.77).

WHAT IS A "DESCRIPTION"?  The line `description: "..."` in the front matter. Hugo puts it in the page's <meta name="description"> tag, and Google shows
it as the grey text under the blue link in search results. A good one is unique, says what the reader will find, and has 120-160 characters.

WHICH PAGES (choose with --only, default `missing,duplicate`):
  missing    the page has no description, or an empty one
  duplicate  several pages have the SAME description (ignoring capitals and spaces): the first page (in path order) keeps it, the others get a new one
  short      a description under 70 characters (usually just a title again)
  long       a description over 160 characters (search engines cut it)
Pages that already have a good, unique description are never touched.

WHAT THE MODEL WRITES: one or two sentences of 120-155 characters, in the language of the page (`language:` field, else guessed), saying what the page
teaches. For a page that only lists other pages (an `_index.md`) the model also sees the titles of its section. For a duplicate it is told which
description is already used and must write a different one. A description over 160 characters is cut at the end of a sentence or word.
Two pages never get the same new description: the second one is reported as failed.

NOTHING is written without --apply. With --apply each page is copied to the backup folder first, then rewritten through a temporary file.
Only the `description` line changes; the rest of the page is byte for byte the same. Answers are cached, so --apply does not ask the model again.

Standard library only. Reuses the page reading and writing of myfixfm.py / myfixalt.py; the model is reached through myassistant.py.
Used by: cli/mylauncher.py (cmd_fix_description). Tested by tests/test_fixdesc.py with fake pages and a fake Ollama.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import myassistant
import myfixalt
import myfixfm

PROMPT_VERSION = 1  # raise it when the question changes: answers to the old question are then not reused
KINDS = ("missing", "duplicate", "short", "long")
DEFAULT_KINDS = ("missing", "duplicate")
MIN_GOOD, MAX_GOOD, MIN_ANSWER = 70, 160, 50  # a description shorter than MIN_GOOD is "short", longer than MAX_GOOD is "long"; an answer under MIN_ANSWER is refused
DEFAULT_CACHE = "~/Library/Caches/mylauncher/descriptions.json"
DANGLING = {"a", "an", "the", "of", "with", "and", "or", "in", "on", "at", "to", "for", "by", "from", "that", "as", "is", "are",
            "de", "del", "el", "la", "los", "las", "un", "una", "con", "y", "o", "en", "para", "por", "que", "al"}
LANGUAGES = {"en": "English", "es": "Spanish"}


def norm(text: str) -> str:
    """A description for comparing: lowercase, one space between words."""
    return " ".join(text.lower().split())


def current(page: dict) -> str:
    """The description now in the page ('' when absent or empty)."""
    return myfixfm.block_value(page["blocks"], "description")


def page_language(page: dict) -> str:
    """'en' or 'es': the page's `language` field when it is one of the two, else a guess from the text."""
    value = myfixfm.block_value(page["blocks"], "language").strip().lower()
    return value if value in LANGUAGES else myfixfm.guess_language(page["material"])


def find_reasons(pages: list, kinds: tuple) -> None:
    """Give every page `reason` (why its description is to be written: '' = leave it) and `old` (the description now).

    For duplicates the first page in path order keeps the description; `shared` is the text that the others must not repeat.
    """
    groups = {}
    for page in pages:
        page["old"] = current(page)
        if page["old"]:
            groups.setdefault(norm(page["old"]), []).append(page)
    for page in pages:
        old, reason = page["old"], ""
        if not old:
            reason = "missing" if "missing" in kinds else ""
        elif "duplicate" in kinds and len(groups[norm(old)]) > 1 and groups[norm(old)][0] is not page:
            reason = "duplicate"
        elif "short" in kinds and len(old) < MIN_GOOD:
            reason = "short"
        elif "long" in kinds and len(old) > MAX_GOOD:
            reason = "long"
        page["reason"] = reason
        page["question"] = page["material"] if reason != "duplicate" else (
            page["material"] + f"\n\nSECTION FOLDER: {Path(page['rel']).parent.as_posix()}\n"
            f"ALREADY USED BY ANOTHER PAGE (write something clearly different, for THIS page): {old}")


def build_prompt(question: str, language: str) -> str:
    """The question: ONE JSON object with the description, nothing else."""
    return (
        "You write the search-engine description (meta description) of one page of a website of tutorials (programming, mathematics, technology, self-help, "
        "prayer and children's stories). You receive the page. Reply with ONE JSON object and nothing else (no code fences, no comments) with exactly one key:\n"
        f'  "description": a string in {LANGUAGES[language]}, one or two sentences of 120 to 155 characters (NEVER more than 160), that tells a reader what they will learn '
        "or find on THIS page: name the topic and one concrete thing (a method, a result, a tool, a story). Plain text only: no quotes, no markdown, no emoji, "
        "no line breaks, no clickbait. Do not begin with 'This page', 'This article', 'Learn about' or the title itself.\n\n" + question)


def clean_description(text: str) -> str:
    """The model's text as one tidy line of at most 160 characters ('' when nothing usable is left)."""
    text = re.sub(r"<think>.*?</think>", "", str(text), flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"^\s*(description|descripci[oó]n)\s*:\s*", "", text, flags=re.IGNORECASE)
    text = " ".join(text.replace("`", "").replace("*", "").replace("#", "").replace("\u201c", '"').replace("\u201d", '"').split()).strip(" \"'")
    if len(text) <= MAX_GOOD:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?=\s|$)", text[:MAX_GOOD + 1])]
    if ends and ends[-1] >= 100:
        return text[:ends[-1]].strip()
    words = text[:MAX_GOOD - 2].rsplit(" ", 1)[0].split()
    while len(words) > 4 and words[-1].lower().strip(",;:.-") in DANGLING:  # never end on "... of the"
        words.pop()
    return " ".join(words).rstrip(" ,;:-") + "."


def parse_answer(answer: str) -> str:
    """The description from the model's answer (JSON, or plain text when it forgot the JSON). Raises ValueError when it is empty or too short."""
    answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL | re.IGNORECASE)
    match = re.search(r"\{.*\}", answer, re.DOTALL)
    value = answer
    if match:
        try:
            value = json.loads(match.group(0)).get("description", "")
        except (ValueError, AttributeError):
            raise ValueError("the answer is not valid JSON")
    text = clean_description(value)
    if not text:
        raise ValueError("the answer has no description")
    if len(text) < MIN_ANSWER:
        raise ValueError(f"the description is too short ({len(text)} characters)")
    return text


def cache_key(question: str, language: str, model: str) -> str:
    """A fingerprint of the question: the page text the model sees, the language, the model and the prompt version."""
    return hashlib.sha1(f"{question}|{language}|{model}|p{PROMPT_VERSION}".encode("utf-8")).hexdigest()


def process(pages: list, ask, cache: dict, model: str, limit: int, out=print, save=None, now=time.monotonic) -> dict:
    """Give every page that needs one a `new` description (or an `error`). Same rules as myfixfm.process: cache, limit, 3 failures in a row stop the run.

    A new description equal to a description that another page has (or got) is refused, so duplicates are never replaced by new duplicates.
    """
    counters = {"asked": 0, "cached": 0, "later": 0, "failed": 0, "stopped": False}
    todo = [p for p in pages if p["reason"]]
    failures = 0
    taken = {norm(p["old"]): p["rel"] for p in pages if p["old"] and not p["reason"]}
    for p in pages:
        p["new"], p["error"] = "", ""
    for number, page in enumerate(todo, 1):
        language = page_language(page)
        key = cache_key(page["question"], language, model)
        if key in cache:
            answer = cache[key]
            counters["cached"] += 1
        elif counters["stopped"] or (limit and counters["asked"] >= limit):
            counters["later"] += 1
            continue
        else:
            started = now()
            out(f"  [{number}/{len(todo)}] {page['rel']} ({page['reason']}) ...")
            try:
                answer = parse_answer(ask(build_prompt(page["question"], language)))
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
            out(f"      {len(answer)} characters, {now() - started:.0f} s")
            if save and counters["asked"] % 10 == 0:
                save()
        if norm(answer) in taken:
            page["error"] = f"the new description is the same as the one of {taken[norm(answer)]}"
            counters["failed"] += 1
            continue
        taken[norm(answer)] = page["rel"]
        if norm(answer) != norm(page["old"]):
            page["new"] = answer
    return counters


def new_text(page: dict) -> str:
    """The page text with the new description in its front matter (the rest of the page is byte for byte the same)."""
    blocks = [[name, list(lines)] for name, lines in page["blocks"]]
    myfixfm.set_field(blocks, "description", f"description: {myfixfm.quote(page['new'])}")
    return myfixfm.render(blocks, page["rest"])


def report_text(pages: list, model: str, mode: str, counters: dict, now: datetime.datetime) -> str:
    """The Markdown note: one section per page that changes (or failed), with before and after."""
    lines = ["# fix-description: before / after", "", f"- Date: {now.strftime('%Y-%m-%d %H:%M')}", f"- Model: `{model}`", f"- Mode: {mode}", ""]
    for page in pages:
        if not page["new"] and not page["error"]:
            continue
        lines += [f"## {page['rel']}", "", f"- reason: {page['reason']}", f"  - before: {page['old'] or '(missing)'}"]
        if page["new"]:
            lines.append(f"  - after: {page['new']} ({len(page['new'])} characters)")
        if page["error"]:
            lines.append(f"- not written: {page['error']}")
        lines.append("")
    lines.append(f"Asked now: {counters['asked']}, from the cache: {counters['cached']}, failed: {counters['failed']}, left for later: {counters['later']}.")
    return "\n".join(lines) + "\n"


def run(config, root: Path, options: dict, ask, out=print, now=None) -> int:
    """The whole command. `options`: paths, apply, list_only, limit, only(tuple), model, report, backup, cache.

    Exit codes: 0 done / nothing to do, 1 some pages failed or were not written, 2 cannot start.
    """
    now = now or datetime.datetime.now()
    if not (root / "content").is_dir():
        out(f"ml fix-description: {root}/content does not exist (is the synchronised disk mounted?).")
        return 2
    kinds = tuple(options.get("only") or DEFAULT_KINDS)
    pages, skipped = myfixfm.scan(root, options.get("paths") or ())
    find_reasons(pages, kinds)
    todo = [p for p in pages if p["reason"]]
    out(f"{len(pages)} page(s) with YAML front matter in {root}" + (f"; {len(skipped)} skipped (no YAML front matter)." if skipped else ".")
        + f" {len(todo)} need a description ({', '.join(kinds)}).")
    if options.get("list_only"):
        for page in todo:
            out(f"  {page['rel']}: {page['reason']}" + (f" ({len(page['old'])} characters)" if page["old"] else ""))
        out("\nThis was only a list. `ml fix-description` asks your model to write a description for each of these pages.")
        return 0
    if not todo:
        out("Nothing to do.")
        return 0
    model = options["model"]
    cache_path = Path(options.get("cache") or DEFAULT_CACHE).expanduser()
    cache = myfixalt.load_cache(cache_path)
    mode = "APPLY: pages are rewritten (originals saved first)" if options.get("apply") else "PREVIEW: nothing is written (add --apply to do it)"
    out(f"Model: {model}.  {mode}\n")
    save = lambda: myfixalt.save_cache(cache_path, cache)  # noqa: E731
    try:
        counters = process(pages, ask, cache, model, options.get("limit", 0), out, save)
    except KeyboardInterrupt:
        save()
        out(f"\nStopped by you. {len(cache)} answer(s) are kept: run the same command again and it continues from there.")
        return 1
    save()
    changing = [p for p in pages if p["new"]]
    shown_pages = changing if len(changing) <= 5 else changing[:3]
    for page in shown_pages:
        out(f"\n{page['rel']}  ({page['reason']})\n   before: {page['old'] or '(missing)'}\n   after:  {page['new']}  [{len(page['new'])} characters]")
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
            report.write_text(report_text(pages, model, mode, counters, now), encoding="utf-8")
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
