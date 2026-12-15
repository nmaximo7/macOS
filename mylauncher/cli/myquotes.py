"""myquotes.py - `ml quotes create [PAGE]` (propose quotes for an article) and `ml quotes add "QUOTE"` (keep a quote in your fortunes file).

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
Your quotes live in ONE text file in the "fortunes" format (the same one the Unix `fortune` command reads):

    %
    The computer was born to solve problems that did not exist before.
        -- Anonymous
    %
    Next quote...
        -- Somebody

A line with only `%` separates two quotes; the last line of a quote is the author, indented, after `--`.

This is a port of your content_quotes.py with the parts that are not mylauncher's business left out (no Rich, no .env, no online sources, no
quotes-library): ONLY your fortunes file is used, so it is self-contained. The choosing rules are the same as in your script:
  1. only quotes WITH an author; 2. not too long (<= 6 lines / 420 characters) nor too short; 3. on-topic first (file name or key words);
  4. then the ones that share words with THIS page (title, headings, keywords, categories, text); 5. never a quote that already appears in your site
  (quotes.site_folder), so every article gets fresh quotes; 6. at most one quote per author, and a little randomness among equals.

THE PIECES
  parse_fortunes   text of a fortunes file -> [Quote]
  load_quotes      the file (or the files of a folder) -> [Quote]; a folder: the files whose NAME matches the topic are used (tech, maths, humor...)
  resolve_topic    "maths" / "auto" (guessed from the page) / "" -> Topic
  page_profile     the page -> {word: weight} (title, keywords, categories count 3; headings 2; text 1) and the front matter text
  rank, choose     score and pick (the rules above)
  propose          everything above in one call -> (chosen quotes, notes)
  split_author     'text -- Name' -> ('text', 'Name')
  add_quote        append one quote to the file in the fortunes format; refuses a quote that is already there
Nothing here writes anything except add_quote, and add_quote only ever APPENDS (after a check that the quote is not there yet).
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import myquotes as q; print(q.split_author('Be kind -- Plato'))"
"""
from __future__ import annotations

import random
import re
import textwrap
from dataclasses import dataclass, replace
from pathlib import Path

MAX_LINES, MAX_CHARS, MIN_CHARS = 6, 420, 25
SKIP_EXTENSIONS = {".dat", ".u8", ".idx", ".md", ".py", ".sh", ".json", ".bak", ".orig", ".swp"}
DEFAULT_AUTHOR = "Anonymous"
ADDED_FILE = "mine"  # when quotes.fortunes is a FOLDER, `quotes add` appends to this file inside it
_AUTHOR_LINE = re.compile(r"^\s*(?:--+|—|―|–)\s*(\S.*?)\s*$")
_TRAILING_AUTHOR = re.compile(r"^(.*?\S)\s+(?:--+|—|―|–)\s+(\S[^\n]*?)\s*$", re.S)
_SEPARATOR = re.compile(r"(?m)^%\s*$")
_WORD = re.compile(r"[^\W\d_]{4,}", re.UNICODE)
_STOPWORDS = frozenset("""about above after again against being below between both could does doing down during each from further have having here itself just more
most other over same should some such than that their them then there these they this those through under until very were what when where which while will with would
your yours into also only once been because before cannot like make many much must never often shall since still""".split())
_NOISY_FRONT_MATTER = frozenset({"date", "weight", "featured_image", "author", "language", "url", "slug", "draft", "firstarticle", "layout", "type", "image", "lastmod"})

TOPICS = {
    "technology": dict(aliases=("tech", "computing", "computers", "computer", "programming", "coding", "software"),
                       files=("computers", "tech", "technology", "perl", "linuxcookie", "debian", "programming"),
                       words=("computer", "software", "program", "code", "bug", "hardware", "algorithm", "data", "network", "internet", "technology", "machine", "digital", "unix", "linux", "debug")),
    "maths": dict(aliases=("math", "mathematics", "mathematical"), files=("maths", "math", "mathematics", "goedel", "paradoxum", "science", "definitions"),
                  words=("math", "number", "theorem", "proof", "prove", "equation", "geometry", "algebra", "calculus", "infinity", "infinite", "logic", "zero", "prime", "integral", "function", "triangle")),
    "science": dict(aliases=("physics", "scientific"), files=("science", "physics", "goedel", "paradoxum"),
                    words=("science", "scientist", "physics", "experiment", "nature", "universe", "theory", "atom")),
    "humor": dict(aliases=("humour", "funny", "jokes", "joke", "humorists"), files=("humor", "humour", "humorists", "funny", "jokes", "fortunes"),
                  words=("laugh", "joke", "funny", "humor", "humour", "absurd", "silly", "comedy")),
    "wisdom": dict(aliases=("philosophy", "life", "inspiration", "motivation"), files=("wisdom", "tao", "platitudes", "literature", "philosophy"),
                   words=("wisdom", "wise", "truth", "mind", "life", "happiness", "courage", "learn")),
    "education": dict(aliases=("learning", "teaching", "school"), files=("education", "learning"),
                      words=("learn", "teach", "student", "school", "education", "knowledge", "study", "ignorance")),
}


class QuotesError(Exception):
    """A problem with a sentence that says what to do."""


@dataclass(frozen=True)
class Quote:
    """One quote.

    Attributes:
        text: the quote, line breaks kept.
        author: "" when unknown (such quotes are not proposed).
        source: where it came from, e.g. "file:fortunes".
        on_topic: True when it matches the topic (file name or key words).
        hits: words it shares with the article (shown as "matches: ...").
        score: ranking value set by `rank` (higher is better).
    """
    text: str
    author: str = ""
    source: str = ""
    on_topic: bool = True
    hits: tuple = ()
    score: float = 0.0

    def as_fortune(self) -> str:
        """The quote in YOUR format: text, then '    -- Author' (no separator)."""
        return self.text + (f"\n    -- {self.author}" if self.author else "")


@dataclass(frozen=True)
class Topic:
    """A resolved topic ("maths", "technology"...), or no topic.

    Attributes:
        name: "" means no topic (everything is on-topic).
        files: fortune file names that belong to the topic.
        words: key words; a quote containing one is on-topic.
    """
    name: str = ""
    files: frozenset = frozenset()
    words: frozenset = frozenset()

    @property
    def active(self) -> bool:
        """True when a topic is set (name not empty)."""
        return bool(self.name)

    def matches_file(self, stem: str) -> bool:
        """Tell whether a fortune file name belongs to the topic.

        Args:
            stem: the file name without extension.

        Returns:
            True if the name equals a topic file name, or contains one of at least 4 letters ("technology" matches "tech-quotes"). Always False without topic.
        """
        stem = stem.lower()
        return self.active and (stem in self.files or any(len(f) >= 4 and f in stem for f in self.files))

    def matches_text(self, text: str) -> bool:
        """Tell whether a text contains one of the topic's key words (case-insensitive; False without topic)."""
        low = text.lower()
        return self.active and any(w in low for w in self.words)


def resolve_topic(raw: str, page_text: str = "") -> Topic:
    """'Technology' / 'tech' / 'chess' / 'auto' / '' -> Topic ('auto' = the first known topic named in the page's front matter)."""
    raw = (raw or "").strip().lower()
    if raw in ("", "any", "all", "none"):
        return Topic()
    if raw == "auto":
        low = page_text.lower()
        for name, info in TOPICS.items():
            if any(re.search(rf"\b{re.escape(w)}", low) for w in (name, *info["aliases"])):
                return resolve_topic(name)
        return Topic()
    for name, info in TOPICS.items():
        if raw == name or raw in info["aliases"]:
            return Topic(name, frozenset(info["files"]) | {name}, frozenset(info["words"]))
    return Topic(raw, frozenset({raw}), frozenset({raw}))


def parse_fortunes(raw: str, source: str = "") -> list:
    """Split the content of a fortunes file into Quote objects (the line breaks of each quote are kept)."""
    quotes = []
    for block in _SEPARATOR.split(raw.replace("\r\n", "\n").replace("\r", "\n")):
        lines = [ln.rstrip() for ln in block.split("\n")]
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            continue
        author = ""
        match = _AUTHOR_LINE.match(lines[-1]) if len(lines) > 1 else None
        if match:
            author = match.group(1)
            lines.pop()
            while lines and not lines[-1].strip():
                lines.pop()
        text = textwrap.dedent("\n".join(lines)).strip("\n")
        if text.strip():
            quotes.append(Quote(text=text, author=author, source=source))
    return quotes


def _read(path: Path):
    """Read a text file for quotes.

    Returns:
        The text, or None if it cannot be read or is binary (contains a NUL byte, e.g. a .dat index).
    """
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return None if "\0" in raw else raw


def fortune_files(path: Path) -> list:
    """The file itself, or the data files of a folder (not recursive; hidden files and indexes such as .dat are skipped)."""
    if path.is_file():
        return [path]
    try:
        entries = sorted(path.iterdir())
    except OSError:
        return []
    return [p for p in entries if p.is_file() and not p.name.startswith(".") and p.suffix.lower() not in SKIP_EXTENSIONS]


def load_quotes(path, topic: Topic) -> list:
    """Every quote of the file/folder, marked on-topic or not. If some FILE NAMES match the topic only those are read (all on-topic)."""
    path = Path(path).expanduser()
    if not path.exists():
        raise QuotesError(f"the fortunes file was not found: {path} (setting quotes.fortunes). `ml quotes add \"...\"` creates it")
    files = fortune_files(path)
    named = [f for f in files if topic.matches_file(f.stem)]
    quotes = []
    for file in named or files:
        raw = _read(file)
        if raw is None:
            continue
        for quote in parse_fortunes(raw, f"file:{file.stem}"):
            quotes.append(replace(quote, on_topic=(not topic.active) or bool(named) or topic.matches_text(quote.text)))
    return quotes


def acceptable(quote: Quote) -> bool:
    """Decide whether a quote may be proposed.

    Args:
        quote: the candidate.

    Returns:
        True if it has an author, is 25-420 characters, has at most 6 lines and contains no web address or HTML.
    """
    text = quote.text.strip()
    if not quote.author or len(text) < MIN_CHARS or len(text) > MAX_CHARS or text.count("\n") + 1 > MAX_LINES:
        return False
    return not any(tag in text.lower() for tag in ("<html", "http://", "https://"))


def _stem(word: str) -> str:
    """Reduce a word to a crude stem, so "integrals" matches "integral" and "proving" matches "prov".

    Args:
        word: any word.

    Returns:
        Lower case, with one of "ing", "ed", "es", "s" removed when at least 4 letters remain.
    """
    word = word.lower()
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _words(text: str) -> list:
    """Return the stems of the words of a text, ignoring words shorter than 4 letters, digits and stop words."""
    return [w for w in (_stem(m) for m in _WORD.findall(text)) if w not in _STOPWORDS]


def page_profile(page) -> tuple:
    """(weights {stem: weight}, front matter text) of a Markdown page with a front matter between two `---` (or `+++`) lines."""
    try:
        lines = Path(page).expanduser().read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as error:
        raise QuotesError(f"cannot read the page {page}: {error}") from None
    n = 0
    if lines and lines[0].strip() in ("---", "+++"):
        fence = lines[0].strip()
        n = next((i + 1 for i in range(1, len(lines)) if lines[i].strip() == fence), 0)
    weights: dict = {}

    def add(text: str, weight: int):
        """Add the words of `text` to the weights with at least `weight` (the biggest weight seen for a word wins).

        Args:
            text: a title, heading or paragraph.
            weight: 3 (front matter), 2 (heading) or 1 (text).

        Side effects:
            Changes the `weights` dict of the enclosing `page_profile`.
        """
        for w in _words(text):
            weights[w] = max(weights.get(w, 0), weight)

    front, key = [], ""
    for ln in lines[1:n - 1] if n else []:
        m = re.match(r"^([A-Za-z_][\w-]*)\s*[:=](.*)$", ln)
        if m:
            key = m.group(1).lower()
        if key not in _NOISY_FRONT_MATTER:
            front.append(m.group(2) if m else ln)
    front_text = " ".join(front)
    add(front_text, 3)
    in_fence, body_chars = False, 0
    for ln in lines[n:]:
        if ln.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence or not ln.strip():
            continue
        if ln.startswith("#"):
            add(ln.lstrip("# "), 2)
        elif body_chars < 6000:
            add(re.sub(r"[`$*_\[\]()<>{}\\|]", " ", ln), 1)
            body_chars += len(ln)
    return weights, front_text


def fingerprint(text: str) -> str:
    """Letters and digits only, lower case: survives re-wrapping, quote marks and markdown."""
    return re.sub(r"[\W_]+", "", text.lower())


def site_text(folder) -> str:
    """All the .md files below `folder` as one fingerprint string ('' if there is no folder)."""
    if not folder or not Path(folder).expanduser().is_dir():
        return ""
    parts = []
    for path in Path(folder).expanduser().rglob("*.md"):
        try:
            parts.append(fingerprint(path.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    return "\0".join(parts)


def already_used(quote: Quote, site: str) -> bool:
    """Tell whether a quote already appears in the site.

    Args:
        quote: the candidate.
        site: the fingerprint string of all articles (see `site_text`).

    Returns:
        True if the first 60 letters/digits of the quote (at least 20) are found in `site`.
    """
    key = fingerprint(quote.text)[:60]
    return len(key) >= 20 and key in site


def rank(quotes: list, weights: dict, rng) -> list:
    """score = 10 if on-topic + (page words it shares, weighted, max 6) + a little randomness; best first."""
    ranked = []
    for quote in quotes:
        shown = {}
        for word in _WORD.findall(quote.text + " " + quote.author):
            stem = _stem(word)
            if stem in weights and stem not in _STOPWORDS:
                shown.setdefault(stem, word.lower())
        relevance = min(6.0, sum(weights[s] for s in shown) / 2)
        ranked.append(replace(quote, hits=tuple(sorted(shown.values()))[:5], score=(10.0 if quote.on_topic else 0.0) + relevance + rng.random() * 0.9))
    return sorted(ranked, key=lambda q: -q.score)


def choose(ranked: list, count: int, site: str = "") -> list:
    """The best `count`: not used in the site, no repeated text, one per author when possible (the 2nd round relaxes that)."""
    picked, seen_text, seen_author = [], set(), set()
    for strict in (True, False):
        for quote in ranked:
            if len(picked) >= count:
                return picked
            key = fingerprint(quote.text)
            if key in seen_text or already_used(quote, site):
                continue
            author = quote.author.lower()
            if strict and author and author in seen_author:
                continue
            picked.append(quote)
            seen_text.add(key)
            seen_author.add(author)
    return picked


def propose(fortunes, page="", count: int = 3, topic: str = "auto", site_folder="", rng=None) -> tuple:
    """(chosen quotes, notes). With a `page`: topic and page words are used; without: any topic, random quotes. Writes nothing."""
    rng = rng or random.Random()
    notes = []
    weights, front = ({}, "") if not page else page_profile(page)
    topic_obj = resolve_topic(topic if page else "", front)
    quotes = [q for q in load_quotes(fortunes, topic_obj) if acceptable(q)]
    if not quotes:
        raise QuotesError(f"no usable quote in {fortunes}: a usable quote has an author (`    -- Name`) and {MIN_CHARS}-{MAX_CHARS} characters")
    site = site_text(site_folder)
    if site_folder and not site:
        notes.append(f"the site folder {site_folder} was not found or has no .md files (setting quotes.site_folder): quotes already used in your articles are not excluded")
    chosen = choose(rank(quotes, weights, rng), count, site)
    if topic_obj.active and chosen and not all(q.on_topic for q in chosen):
        notes.append(f"fewer than {count} quotes match the topic '{topic_obj.name}'; the rest are general")
    if len(chosen) < count:
        notes.append(f"only {len(chosen)} quote(s) found (the others were already used in your site or too few in the file)")
    return chosen, notes, topic_obj


def split_author(text: str, author: str = "") -> tuple:
    """('quote', 'Author'): the author comes from --author, else from a trailing ' -- Name', else 'Anonymous'."""
    text = (text or "").strip()
    if author.strip():
        return text, author.strip()
    match = _TRAILING_AUTHOR.match(text)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return text, DEFAULT_AUTHOR


def add_quote(path, text: str, author: str = "") -> str:
    """Append  `%` / text / `    -- Author`  to the fortunes file (a folder: its file named 'mine'). Returns a line that says what was done.

    Refuses an empty quote, a line made only of `%` (it would split the quote in two) and a quote that is already in the file. Only appends."""
    text, author = split_author(text, author)
    if not text:
        raise QuotesError('there is no quote to add: ml quotes add "The computer was born to solve problems that did not exist before."')
    if any(_SEPARATOR.match(line) for line in text.splitlines()):
        raise QuotesError("a line with only % cannot be inside a quote (it is the separator of the fortunes format)")
    path = Path(path).expanduser()
    if path.is_dir():
        path = path / ADDED_FILE
    try:
        old = path.read_text(encoding="utf-8") if path.exists() else ""
    except (OSError, UnicodeDecodeError) as error:
        raise QuotesError(f"cannot read {path}: {error}") from None
    folder_text = ""
    if path.parent.is_dir() and path.name == ADDED_FILE:
        folder_text = "\n".join(filter(None, (_read(f) for f in fortune_files(path.parent) if f != path)))
    for found in parse_fortunes(old + "\n%\n" + folder_text):
        if fingerprint(found.text) == fingerprint(text):
            raise QuotesError(f"this quote is already in {path} ({found.author or 'no author'}): nothing was added")
    lines = old.rstrip("\n").splitlines()
    block = ("" if lines and lines[-1].strip() == "%" else "%\n") + text.strip("\n") + f"\n    -- {author}\n"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            if old and not old.endswith("\n"):
                handle.write("\n")
            handle.write(block)
    except OSError as error:
        raise QuotesError(f"cannot write {path}: {error}") from None
    return f"✔ added to {path}:\n{block.rstrip()}"
