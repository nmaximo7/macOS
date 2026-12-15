"""daily_gospel and daily_gospel_image.

daily_gospel        your daily_gospel.py with the standard library only (no feedparser to install): the first entry of the
                    Evangelizo feed -> {"title", "date", "reading", "link"} (printed as JSON with --json).
daily_gospel_image  (1) the gospel, (2) the local model (Ollama) writes ONE descriptive, cinematic, reverent prompt from the
                    core scene of the reading (prompt `gospel_image` in conf/prompts.json), (3) the image generator
                    (`create image`: mflux by default) makes `gospel.image_count` pictures from that prompt, each with its own seed.
                    Next to the pictures a DATE-gospel.md keeps the title, link and the prompt, so you can reuse it.

Network, model and image generator are parameters (fetcher, opener, runner): the tests need none of them.

GUIDED TOUR: two features in one file, and both reuse code from earlier chapters (that is the point of small files).
  PART 1  THE READING   _Text, html_to_text, fetch, parse, get_gospel, show
          download the feed -> take the FIRST <item>/<entry> -> {"title", "date", "reading", "link"}.
          parse reuses mynews._local and mynews._child_text (chapter 12) for namespaces: no second copy of that logic.
  PART 2  THE PICTURES  clean_prompt, safe_name, parse_image_reply, write_prompt, make_images
          reading -> (local model) a THEME NAME and an image PROMPT -> (image generator) several pictures -> a small .md note.
HTML TO TEXT: feeds carry the reading as HTML ("<p>In those days...</p><br>"). Python's HTMLParser calls methods while it walks the tags: handle_data for text,
handle_starttag for each opening tag. We keep the text and put a space where a paragraph or line break was, then `" ".join(text.split())` collapses every
run of spaces and newlines into ONE space. `convert_charrefs=True` turns &amp; and &#8217; into real characters.
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import mygospel as g; print(g.html_to_text('<p>Hello&amp;</p><p>world</p>'), g.safe_name('JesusGoodShepherd'))"
"""
from __future__ import annotations

import io
import json
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

import myassistant
import myimage
import mynews

# Some sites refuse requests that do not say who is asking. The User-Agent header is that "who".
USER_AGENT = "daily-gospel-skill/1.0"


class GospelError(Exception):
    """Something the person can fix; the message says what."""


class _Text(HTMLParser):
    """An HTML fragment as normalised plain text (your _TextExtractor)."""

    def __init__(self) -> None:
        """Start the text collector (parts = pieces of text found so far)."""
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data: str) -> None:
        """Called by the parser for each piece of text: keep it."""
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        """Called by the parser at each start tag: a line/paragraph break (br, p, div) becomes a space so words do not stick together."""
        if tag in ("br", "p", "div"):
            self.parts.append(" ")

    def text(self) -> str:
        """Return everything collected as one line of text, with single spaces."""
        return " ".join(" ".join(self.parts).split())


def html_to_text(html: str) -> str:
    """Turn HTML into plain text.

    Args:
        html: HTML (None or "" gives "").

    Returns:
        The text with tags removed, character entities decoded and whitespace squeezed.
    """
    parser = _Text()
    parser.feed(html or "")
    return parser.text()


# fetch is the DEFAULT fetcher; get_gospel(config, fetcher=fetch) receives it as a parameter, so a test passes a function that returns canned bytes instead.
def fetch(url: str, timeout: float) -> bytes:
    """Download an address.

    Args:
        url: what to fetch. timeout: seconds.

    Returns:
        The raw bytes. Raises urllib errors (get_gospel turns them into GospelError).
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse(raw: bytes) -> dict:
    """The first entry of an RSS/Atom document -> {"title", "date", "reading", "link"}."""
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise GospelError(f"the feed is not valid XML ({error})") from None
    # Walk every node; skip until the first <item> (RSS) or <entry> (Atom); then build the answer and RETURN at once: only the first entry is wanted.
    # The body is looked for under several names (content:encoded, description, summary) because feeds differ. In Atom the link is not text but an attribute
    # (<link href="...">), hence the second search for a child with .get("href").
    for node in root.iter():
        if mynews._local(node.tag) not in ("item", "entry"):
            continue
        body = mynews._child_text(node, "encoded", "content") or mynews._child_text(node, "description", "summary")
        link = mynews._child_text(node, "link")
        if not link:
            for child in node:
                if mynews._local(child.tag) == "link" and child.get("href"):
                    link = child.get("href")
        reading = html_to_text(body)
        if not reading:
            raise GospelError("the first entry of the feed has no text")
        return {"title": html_to_text(mynews._child_text(node, "title")), "date": mynews._child_text(node, "pubDate", "published", "updated", "date"),
                "reading": reading, "link": link.strip()}
    raise GospelError("no entries found in the feed")


def get_gospel(config, fetcher=fetch) -> dict:
    """Fetch the gospel of the day.

    Args:
        config: the Config (gospel_feed_url, gospel_timeout). fetcher: how to download (tests pass a fake).

    Returns:
        The dict from `parse` (title, date, reading, link).

    Raises:
        GospelError: the download failed (any network/HTTP error) or the feed could not be read.
    """
    try:
        raw = fetcher(config.gospel_feed_url, config.gospel_timeout)
    # Any failure (no network, DNS, HTTP 500, timeout) becomes ONE GospelError with a sentence. Too many different exceptions to list: so `Exception` here.
    except Exception as error:  # noqa: BLE001 - network, HTTP, DNS...
        raise GospelError(f"could not fetch the feed {config.gospel_feed_url}: {error}") from None
    return parse(raw)


def show(gospel: dict, out=None) -> None:
    """Print a gospel (title, date, reading, link).

    Args:
        gospel: the dict. out: where to print (default stdout).
    """
    out = out or sys.stdout
    print(f"📖 {gospel['title']}\n   {gospel['date']}\n\n{gospel['reading']}\n\n{gospel['link']}", file=out)


# ---- the image ------------------------------------------------------------------------------------------------------

def clean_prompt(text: str) -> str:
    """The model's answer as ONE prompt: no <think> block, no quotes, no 'Prompt:' label, one paragraph."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    text = " ".join(text.split()).strip().strip("\"'“”`")
    # `(image )?` makes the words "image " optional: it removes "Prompt:", "prompt :" and "Image prompt:" at the start.
    return re.sub(r"^(image )?prompt\s*:\s*", "", text, flags=re.IGNORECASE).strip()


def safe_name(text: str, fallback: str = "Gospel") -> str:
    """A file name from a theme: Jesus_Good_Shepherd. Letters, digits and underscores; at most 60 characters."""
    # The inner re.sub inserts a space at every place between a lowercase and a capital letter using "lookaround" ((?<=...) looks behind, (?=...) looks ahead;
    # they match a POSITION, not characters): "JesusGoodShepherd" -> "Jesus Good Shepherd". findall then collects the words; each one is capitalised.
    words = re.findall(r"[A-Za-z0-9]+", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text or ""))  # also splits JesusGoodShepherd
    name = "_".join(w[:1].upper() + w[1:] for w in words)[:60].strip("_")
    return name or fallback


def parse_image_reply(text: str, title: str = "") -> tuple:
    """(name, prompt) from  'NAME: Jesus_Good_Shepherd' / 'PROMPT: ...'. Without the labels the whole answer is the prompt and
    the name comes from the title of the reading."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()
    # The model is ASKED to answer with two labelled lines (NAME: ... / PROMPT: ...), but models drift (bold **NAME**, no labels), so the patterns allow
    # optional asterisks and, without labels, the whole answer is taken as the prompt. Always plan for an answer that is not in the format you asked.
    name = re.search(r"(?im)^\s*\**name\**\s*:\s*\**\s*(.+?)\**\s*$", text)
    prompt = re.search(r"(?is)^\s*\**prompt\**\s*:\s*\**\s*(.+)$", text, flags=re.MULTILINE)
    if prompt:
        body = text[prompt.start(1):]
    else:  # no label: everything except the NAME line
        body = re.sub(r"(?im)^\s*\**name\**\s*:.*$", "", text)
    return safe_name(name.group(1) if name else title), clean_prompt(body)


def write_prompt(config, gospel: dict, opener, spawn, sleep, err) -> tuple:
    """(theme name, image prompt), written by the local model from the reading."""
    prompts = myassistant.load_prompts(config.ollama_prompts)
    if "gospel_image" not in prompts:
        raise GospelError("the prompts file has no 'gospel_image' entry (run: python merge_conf.py)")
    template = prompts["gospel_image"]
    template = "\n".join(template) if isinstance(template, list) else template
    prompt = template.replace("{title}", gospel["title"]).replace("{reading}", gospel["reading"])
    reply = myassistant.generate(config, myassistant.payload(config, prompt), io.StringIO(), opener, spawn, sleep)
    name, result = parse_image_reply(reply, gospel["title"])
    if not result:
        raise GospelError("the model wrote an empty prompt")
    return name, result


def make_images(config, gospel: dict, runner, opener=urllib.request.urlopen, fetcher=fetch, model_opener=None, spawn=None, sleep=time.sleep,
                err=None, count: int = 0, folder: str = "", prompt_only: bool = False, now: float | None = None, backend: str = "", note: bool = True) -> tuple:
    """(prompt, [paths], theme name): gospel -> theme + prompt (Ollama) -> `count` pictures named <Theme>_1.jpg ... (create image)."""
    err = err or sys.stderr
    now = time.time() if now is None else now
    print(f"📖 {gospel['title']}: asking {config.ollama_model} for a theme and an image prompt ...", file=err, flush=True)
    theme, prompt = write_prompt(config, gospel, model_opener or opener, spawn, sleep, err)
    print(f"🎬 {theme}: {prompt}\n", file=err, flush=True)
    if prompt_only:
        return prompt, [], theme
    # seed=int(now) % 100000 + number : each picture gets its OWN seed (derived from the clock and the picture number), so the pictures differ but a test
    # that fixes `now` gets the same seeds every time. `count or config...` : 0 means "use the setting".
    count = count or config.gospel_image_count
    target = Path(folder or config.gospel_image_folder).expanduser()
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    paths = []
    for number in range(1, count + 1):
        print(f"🎨 picture {number}/{count} ...", file=err, flush=True)
        made, _backend = myimage.make(config, prompt, target, runner, opener, now, backend, name=f"{theme}_{number}", seed=int(now) % 100000 + number,
                                      fmt=config.gospel_image_format, quality=config.gospel_image_quality)
        paths += made
    if not note:  # `ml daily-gospel` writes its own DATE-gospel-prayer.md and .json
        return prompt, paths, theme
    note = target / f"{day}-{theme}.md"
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(f"# {theme.replace('_', ' ')}\n\n{gospel['title']}  ·  {gospel['date']}  ·  {gospel['link']}\n\n## Prompt\n\n{prompt}\n\n## Pictures\n\n" + "\n".join(f"- {p.name}" for p in paths) + "\n", encoding="utf-8")
    return prompt, paths, theme
