"""The guided prayer of `daily_gospel`: opening prayer, reading, reflection, closing prayer (made like your daily-gospel skill).

Only the PRAYERS and the REFLECTION are written by the local model; the reading is ALWAYS the text of the feed, word for word.
If the model is not available the reading is still shown (with a note): nothing is ever invented in its place.

  conf/opening_prayers.md   a list of opening prayers separated by a line with ---   (examples the model learns from)
  conf/closing_prayers.md   the same for closing prayers
  conf/prompts.json         gospel_opening, gospel_closing, gospel_reflection (placeholders {prayers} {title} {reading} {date})

Everything that talks to the model goes through `ask_model`, so the tests replace it with a fake.

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
Think of the file as a small publishing house with four rooms:
  1. PRAYER FILES      split_prayers, load_prayers         read the example prayers from a text file (separated by a line ---).
  2. THE MODEL         strip_answer, fill, ask_model, prompt_for, normalise_questions, compose
                       three questions to the model (opening, reflection, closing); each can fail on its own and is then only NOTED.
  3. LAYOUT            liturgical_name, date_line, blocks, render (Markdown), render_html (a web page)
                       blocks() decides WHAT and in WHICH ORDER; render and render_html only decide HOW it looks. One list, two drawings.
  4. ONE PER DAY       day_files, load_day, prayer_done, images_done, save_day, open_page     do not make the same day twice.
THE RULE THAT MATTERS: the reading (the Gospel text) is NEVER written by the model. It comes from the feed, word for word. The model only writes the
prayers around it, and if it fails the reading is still shown, with a note. Nothing is invented to fill a gap.
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import myprayer as p; print(p.split_prayers('A\\n---\\nB'), p.strip_answer('<think>x</think> \\"Hi\\"'))"
"""
from __future__ import annotations

import html
import io
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import myassistant


class PrayerError(Exception):
    """A problem the person can fix (missing prayers file, missing prompt); the message says how."""


def split_prayers(text: str) -> list:
    """The prayers of a file: separated by a line that holds only ---. Empty ones are dropped."""
    # (?m) = "multi-line": ^ and $ match at the start/end of EVERY line, not only of the whole text. So the pattern means: a line that holds only dashes.
    # re.split cuts the text there. The list comprehension strips each piece and drops empty ones (`if p.strip()` is false for "").
    parts = re.split(r"(?m)^\s*---+\s*$", text or "")
    return [p.strip() for p in parts if p.strip()]


def load_prayers(path) -> list:
    """Read the file of prayers (the opening or closing prayers) and split it.

    Args:
        path: a text file with prayers separated by a line containing only `---`.

    Returns:
        The list of prayers (strings).

    Raises:
        PrayerError: the file is missing/unreadable or contains no prayer (the message says how the file must look).
    """
    try:
        prayers = split_prayers(Path(path).read_text(encoding="utf-8"))
    except OSError:  # file missing, unreadable... `from None` hides the technical OSError: the person gets only our sentence
        raise PrayerError(f"prayers file not found: {path}  (a text file with prayers separated by a line --- )") from None
    if not prayers:
        raise PrayerError(f"{path} has no prayer (separate prayers with a line that only has ---)")
    return prayers


def strip_answer(text: str) -> str:
    """No <think> block, no code fences, no outer quotes."""
    # Some models "think aloud" between <think> tags. `.*?` is LAZY (as little as possible, so two blocks are not swallowed together) and re.DOTALL lets
    # the dot also match line breaks. The second line removes a ``` fence at the start and at the end; the last line removes outer quotes of both kinds.
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()
    text = re.sub(r"^```\w*\n|\n```$", "", text).strip()
    return text.strip("\"“”").strip()


def fill(template: str, **values) -> str:
    """Fill the holes of a template: fill("Hello {name}", name="Ana") -> "Hello Ana". **values collects any keyword arguments into a dict.

    We use .replace instead of str.format on purpose: a reading may contain { or } and format would try to interpret them and crash.
    """
    for key, value in values.items():
        template = template.replace("{" + key + "}", value)
    return template


def ask_model(config, prompt: str, opener, spawn, sleep) -> str:
    """One question to Ollama (the text model); the answer without the model's thinking."""
    return strip_answer(myassistant.generate(config, myassistant.payload(config, prompt), io.StringIO(), opener, spawn, sleep))


def prompt_for(prompts: dict, name: str):
    """Get one named prompt from the prompts file.

    Args:
        prompts: the dict loaded from prompts.json.
        name: the entry wanted, e.g. "gospel_reflection".

    Returns:
        The prompt (str or list of lines, as stored).

    Raises:
        PrayerError: there is no such entry (advises `python merge_conf.py`).
    """
    if name not in prompts:
        raise PrayerError(f"the prompts file has no '{name}' entry (copy it from defaults/prompts.json: python merge_conf.py)")
    return prompts[name]


def normalise_questions(text: str) -> list:
    """['…?', '…?', '…?'] from a numbered or bulleted answer; anything else is kept line by line."""
    # Removes a leading "1." or "2)" or "-" or "*" or "•" (then spaces) from every line. (?:...) is a group that is only for grouping, not for capturing.
    lines = [re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", l).strip() for l in text.splitlines()]
    return [l for l in lines if l]


def compose(config, gospel: dict, opener, spawn, sleep, err=None) -> dict:
    """gospel + {"opening", "reflection" (list), "closing", "notes" (list of problems)}: three questions to the model."""
    err = err or sys.stderr
    prompts = myassistant.load_prompts(config.ollama_prompts)
    result = {**gospel, "opening": "", "reflection": [], "closing": "", "notes": []}
    values = {"title": gospel["title"], "reading": gospel["reading"], "date": gospel["date"]}
    # The three questions as DATA: (key in the result, prompt name, prayers file or None). One loop below does all three, so adding a fourth is one line here.
    # Each pass is wrapped in try/except: a failure of one question is appended to result["notes"] and the loop CONTINUES with the next.
    steps = (("opening", "gospel_opening", config.gospel_opening_prayers), ("reflection", "gospel_reflection", None), ("closing", "gospel_closing", config.gospel_closing_prayers))
    for key, prompt_name, prayers_file in steps:
        print(f"  … {key}", file=err, flush=True)
        try:
            prayers = "\n---\n".join(load_prayers(prayers_file)) if prayers_file else ""
            answer = ask_model(config, fill(_text(prompt_for(prompts, prompt_name)), prayers=prayers, **values), opener, spawn, sleep)
            if not answer:
                raise PrayerError("the model answered nothing")
            result[key] = normalise_questions(answer)[:3] if key == "reflection" else answer
        except (PrayerError, myassistant.AssistantError) as error:
            result["notes"].append(f"{key}: {error}")
    return result


def _text(prompt) -> str:
    """Turn a prompt into one text.

    Args:
        prompt: a string, or a list of lines (prompts.json allows both).

    Returns:
        The text; a list is joined with newlines.
    """
    return "\n".join(prompt) if isinstance(prompt, list) else str(prompt)


# The Lord's Prayer is fixed text, not model output: a tuple of three paragraphs (a tuple cannot be changed by accident).
LORDS_PRAYER = (
    "Our Father, who art in heaven, hallowed be thy name. Thy kingdom come; Thy will be done, on earth as it is in heaven. "
    "Give us this day our daily bread, and forgive us our trespasses, as we forgive those who trespass against us. "
    "And lead us not into temptation, but deliver us from evil.",
    "For Thine is the kingdom, and the power, and the glory, forever and ever.",
    "Amen.",
)
DEFAULT_SOURCES = (("JustToThePoint, Abide In Me", "https://justtothepoint.com/abide/myindex/"), ("Be Still Prayer", "https://www.youtube.com/@bestillprayer"),
                   ("Pray As You Go", "https://prayasyougo.org/"),
                   ("Vatican News, Word of the Day", "https://www.vaticannews.va/en/word-of-the-day.html"))


def liturgical_name(day, loader=None) -> str:
    """'Saint Clement I, Pope and Martyr' for a date, from the litcal-roman library (pip install litcal-roman); '' if it is not there."""
    # `loader` lets a test inject a fake calendar. The broad `except Exception` is deliberate here (and marked noqa): an OPTIONAL decoration must never
    # break the prayer, whatever goes wrong inside a third-party library.
    try:
        if loader is not None:
            return loader(day) or ""
        from litcal_roman import CalendarConfig, get_liturgical_day
        return (get_liturgical_day(day, CalendarConfig.us()).celebration.name or "").strip()
    except Exception:  # noqa: BLE001 - not installed, or the library changed: the date line still works
        return ""


def date_line(day, celebration: str = "") -> str:
    """'📅 Monday, November 23, 2026. Saint Clement I, Pope and Martyr.' (the day number without a leading zero)."""
    # f"{day:%A, %B}" formats a date inside an f-string: "Monday, November". The day number is printed separately so it has no leading zero (23, not 023).
    text = f"{day:%A, %B} {day.day}, {day.year}."
    if celebration:
        text += f" {celebration.rstrip('.')}."
    return "📅 " + text


def blocks(g: dict) -> list:
    """The prayer as a list of (kind, value) in the order you asked for; render() and render_html() both draw from it.

    date, opening, reading, picture 1, reflection, picture 2, Lord's Prayer, closing, picture 3, sources.
    """
    # `g.get("images") or []` : get returns None if the key is missing, and `or []` turns None into an empty list. Path(i).name keeps only the file name.
    # Each block is a (kind, value) pair; the two renderers below walk this list and draw each kind their own way. `pictures[0:1]` is a slice: a list with
    # the first picture or an EMPTY list (never an error), so `if pictures[0:1]:` means "if there is a first picture".
    pictures = [Path(i).name for i in g.get("images") or []]
    out = []
    if g.get("date_line"):
        out.append(("date", g["date_line"]))
    if g.get("opening"):
        out.append(("text", g["opening"]))
    out.append(("title", f"📖 {g['title']}"))
    out.append(("quote", g["reading"]))
    if pictures[0:1]:
        out.append(("image", pictures[0]))
    if g.get("reflection"):
        out.append(("reflection", list(g["reflection"])))
    if pictures[1:2]:
        out.append(("image", pictures[1]))
    out.append(("lords", LORDS_PRAYER))
    if g.get("closing"):
        out.append(("text", g["closing"]))
    for extra in pictures[2:]:  # the third picture (and any more) after the closing prayer
        out.append(("image", extra))
    sources = [(t, u) for t, u in (g.get("sources") or DEFAULT_SOURCES)]
    out.append(("sources", {"link": g.get("link", ""), "links": sources}))
    if g.get("notes"):
        out.append(("note", "; ".join(g["notes"])))
    return out


def render(g: dict, image_prefix: str = "") -> str:
    """The guided prayer as Markdown (the reading exactly as the feed gave it).

    image_prefix: "" = the pictures sit next to the file; "/prayer/images" = their address on your website (the Hugo post)."""
    # "" -> pictures next to the file; "/prayer/images" -> "/prayer/images/" (exactly one slash, whatever the setting had).
    base = (image_prefix.rstrip("/") + "/") if image_prefix else ""
    parts = []
    for kind, value in blocks(g):
        if kind in ("date", "text", "title"):
            parts.append(value)
        elif kind == "quote":
            parts.append("\n".join("> " + line for line in value.splitlines()) or "> " + value)
        elif kind == "image":
            parts.append(f"![{value}]({base}{value})")
        elif kind == "reflection":
            parts.append("🕯️ For reflection:\n\n" + "\n".join(f"{n}. {q}" for n, q in enumerate(value, 1)))
        elif kind == "lords":
            parts.append("**The Lord's Prayer**\n\n" + "  \n".join(value))
        elif kind == "sources":
            links = " · ".join(f"[{t}]({u})" for t, u in value["links"])
            parts.append("🔗 Sources: " + " · ".join(x for x in ((f"[the reading]({value['link']})" if value["link"] else ""), links) if x))
        elif kind == "note":
            parts.append(f"({value})")
    return "\n\n".join(parts) + "\n"


def render_html(g: dict, title: str = "Daily Gospel") -> str:
    """The same prayer as ONE web page that you read in the browser: the pictures come from the same folder (relative addresses)."""
    # html.escape turns < > & " into &lt; &gt; &amp; &quot;. ALWAYS escape text you put inside HTML: otherwise a "<" in the text would be read as a tag.
    # (This is also how web sites protect themselves from "injection".) urllib.parse.quote does the same job for file names inside an address.
    esc = html.escape
    body = []
    for kind, value in blocks(g):
        if kind == "date":
            body.append(f'<p class="date">{esc(value)}</p>')
        elif kind == "text":
            body.append("<p>" + esc(value).replace("\n", "<br>") + "</p>")
        elif kind == "title":
            body.append(f"<h2>{esc(value)}</h2>")
        elif kind == "quote":
            body.append("<blockquote>" + "".join(f"<p>{esc(l)}</p>" for l in (value.splitlines() or [value])) + "</blockquote>")
        elif kind == "image":
            body.append(f'<figure><img src="{esc(urllib.parse.quote(value))}" alt="{esc(value)}"></figure>')
        elif kind == "reflection":
            body.append("<h3>🕯️ For reflection</h3><ol>" + "".join(f"<li>{esc(q)}</li>" for q in value) + "</ol>")
        elif kind == "lords":
            body.append("<h3>The Lord's Prayer</h3><p>" + "<br>".join(esc(l) for l in value) + "</p>")
        elif kind == "sources":
            links = ([("the reading", value["link"])] if value["link"] else []) + list(value["links"])
            body.append('<p class="src">🔗 Sources: ' + " · ".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in links) + "</p>")
        elif kind == "note":
            body.append(f'<p class="note">({esc(value)})</p>')
    # The style sheet, as one string. `@media(prefers-color-scheme:dark)` switches to dark colours when your system is in dark mode.
    css = ("body{font:19px/1.6 Georgia,serif;max-width:50rem;margin:2rem auto;padding:0 1rem;background:#fbf8f2;color:#2b2622}"
           "figure{margin:1.5rem 0}img{max-width:100%;border-radius:10px;box-shadow:0 4px 18px #0004}"
           "blockquote{border-left:4px solid #b08d57;margin:1rem 0;padding:.1rem 1rem;background:#f3ecdf}.date{font-weight:bold;font-size:1.1em}"
           "a{color:#7a4f1d}.note{color:#888;font-size:.8em}@media(prefers-color-scheme:dark){body{background:#1c1a17;color:#e8e1d6}"
           "blockquote{background:#2a2620}a{color:#e0b36a}}")
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>{css}</style></head><body>' + "\n".join(body) + "</body></html>\n"


# ---- one prayer per day: do not make it again ------------------------------------------------------------------------

# Three files per day, named by the date: 2026-11-26-gospel-prayer.md (Markdown), -gospel.json (the data), -gospel-prayer.html (the page).
# The .json is the "memory": if it exists and is complete, `ml daily-gospel` does not ask the model again.
def day_files(folder, day: str) -> dict:
    """Name the three files of one day's prayer.

    Args:
        folder: the gospel folder (setting gospel.image_folder); "~" is expanded.
        day: the date as "YYYY-MM-DD".

    Returns:
        {"md": DAY-gospel-prayer.md, "json": DAY-gospel.json, "html": DAY-gospel-prayer.html}, as Paths. Nothing is created.
    """
    folder = Path(folder).expanduser()
    return {"md": folder / f"{day}-gospel-prayer.md", "json": folder / f"{day}-gospel.json", "html": folder / f"{day}-gospel-prayer.html"}


def load_day(folder, day: str):
    """The saved data of that day (a dict) or None."""
    try:
        data = json.loads(day_files(folder, day)["json"].read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and data.get("reading") else None
    except (OSError, ValueError):
        return None


# prayer_done: complete = opening AND closing AND at least one reflection question AND no notes (a note means something failed, so it is worth retrying).
# `bool(data) and ...` : `and` stops at the first false part, so data.get is never called on None.
def prayer_done(data) -> bool:
    """Tell whether a saved day already has a complete prayer.

    Args:
        data: the saved day (dict) or None.

    Returns:
        True if opening, closing and at least one reflection paragraph exist and there are no "notes" (problems) recorded; False otherwise,
        so an incomplete prayer is made again.
    """
    return bool(data) and bool(data.get("opening")) and bool(data.get("closing")) and len(data.get("reflection") or []) >= 1 and not data.get("notes")


def images_done(data, folder, count: int) -> bool:
    """Tell whether the pictures of a saved day are all there.

    Args:
        data: the saved day (dict) or None.
        folder: unused (kept so callers pass the same arguments as for the other checks).
        count: how many pictures are wanted.

    Returns:
        True if at least `count` picture paths are recorded and every one of those files exists.
    """
    images = [Path(i) for i in (data or {}).get("images") or []]
    return len(images) >= count and all(i.exists() for i in images)


def save_day(folder, day: str, g: dict) -> dict:
    """Write the .md, .json and .html of the day; returns the paths."""
    files = day_files(folder, day)
    files["md"].parent.mkdir(parents=True, exist_ok=True)
    data = {**g, "images": [str(i) for i in g.get("images") or []], "sources": [list(s) for s in g.get("sources") or DEFAULT_SOURCES], "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    files["md"].write_text(render(g), encoding="utf-8")
    files["json"].write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    files["html"].write_text(render_html(g, g.get("title", "Daily Gospel")), encoding="utf-8")
    return files


def open_page(path, browser_command, runner) -> bool:
    """Open the page in your browser (browser.command with {url} = a new tab in Zen; otherwise macOS `open`)."""
    # as_uri() gives file:///Users/you/... which a browser understands. The command is a list; {url} in each word is replaced. If the browser command fails
    # we fall back to macOS `open`; FileNotFoundError (program missing) is answered with False, not a crash.
    url = Path(path).resolve().as_uri()
    command = [p.replace("{url}", url) for p in browser_command] if browser_command else ["open", str(path)]
    try:
        if runner(command).returncode == 0:
            return True
        return runner(["open", str(path)]).returncode == 0 if browser_command else False
    except FileNotFoundError:
        return False
