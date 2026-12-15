"""
myemoji.py - the `emoji` command: find an emoji by name or by category, copy it, keep your favorites.

In the launcher                                         In a terminal
  emoji                  the categories                   ml emoji                 the categories
  emoji my_favorites     your favorites                   ml emoji my_favorites
  emoji smileys          a category                       ml emoji smileys
  emoji brain            search every emoji by name       ml emoji brain
  emoji smileys happy    a category AND words             ml emoji smileys happy
  emoji-add 🧠           add to my_favorites              ml emoji-add 🧠
  emoji-add brain        search, then Enter on the one    ml emoji-add brain    (asks which if several)
  emoji-remove brain     take it out of my_favorites      ml emoji-remove brain
Enter on an emoji copies it (and pastes it where you were typing, like the snippets).

WHERE THE DATA COMES FROM
  cli/emoji_data.json  is a list of  [emoji, name, category, extra words]  (1,600+ entries, including country flags).
  The names are the official Unicode names ("brain", "smiling face with smiling eyes"); the extra words are what people say
  ("lol", "pray", "thanks"). It was built once by tools/make_emoji_data.py. Not included: skin tones and families (they are
  several characters glued together); for those use the macOS picker (Control+Command+Space).
  Categories follow the Unicode groups; a few emoji may sit in a neighbouring one: search by name always finds them.

YOUR FAVORITES live in ~/.config/mylauncher/emoji-favorites.json  (setting emoji.favorites_file):
    {"favorites": ["🙏", "❤️", "🧠"]}
  If the file does not exist you see DEFAULT_FAVORITES; the first change writes the file. You can also edit it by hand.

GUIDED TOUR: five parts, top to bottom.
  1. Data and vocabulary   DATA_FILE, VS16, CATEGORIES, CATEGORY_WORDS, DEFAULT_FAVORITES, the Emoji dataclass
  2. Loading               load_all() (reads the JSON ONCE and keeps it: a "cache" in a module variable), bare(), lookup()
  3. Understanding a query match_category(), split_query()      "smileys happy" -> ("smileys", "happy")
  4. Searching             search()   every word must be found; the score says how good; best first
  5. Favorites             read/write/add/remove_favorite, favorite_entries     (a small JSON file, written atomically)
  and select() / category_counts(), the two functions the launcher and `ml emoji` call.

WHAT AN EMOJI REALLY IS (useful to know): a character (or a few glued together) from the Unicode standard. "🧠" is ONE code point, U+1F9E0.
"❤️" is TWO: U+2764 (a heavy black heart, which many fonts draw as a text symbol) followed by U+FE0F, the "variation selector 16" (VS16), an
invisible character meaning "draw me as a colour emoji". Some data has the heart with VS16 and some without, so bare() removes it before
comparing: otherwise your favorite ❤️ would not match the ❤ typed by someone else. Python strings are sequences of code points, so
len("🧠") is 1 but len("❤️") is 2. Try:  python3 -c "print(len('🧠'), len('❤️'), [hex(ord(c)) for c in '❤️'])"
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

# `Path(__file__).with_name("emoji_data.json")` = the file called emoji_data.json in the SAME folder as this source file.
DATA_FILE = Path(__file__).with_name("emoji_data.json")
VS16 = "️"  # "make it an emoji, not a text symbol"; added after some characters (❤ + VS16 = ❤️)

FAVORITES = "my_favorites"
# key -> (label shown in the list, the emoji that represents it)
CATEGORIES = {
    FAVORITES: ("My favorites", "⭐"),
    "smileys": ("Smileys & Emotion", "😀"),
    "people": ("People & Body", "🙏"),
    "animals": ("Animals & Nature", "🐶"),
    "food": ("Food & Drink", "🍎"),
    "travel": ("Travel & Places", "✈️"),
    "activities": ("Activities", "⚽"),
    "objects": ("Objects", "💡"),
    "symbols": ("Symbols", "❤️"),
    "flags": ("Flags", "🏳️"),
}
# other words that mean a category (so that "emoji smiley" or "emoji fav" work)
CATEGORY_WORDS = {
    "favorites": FAVORITES, "favorite": FAVORITES, "favourites": FAVORITES, "favourite": FAVORITES, "fav": FAVORITES, "favs": FAVORITES, "mine": FAVORITES,
    "smiley": "smileys", "smile": "smileys", "faces": "smileys", "emotion": "smileys", "emotions": "smileys",
    "person": "people", "body": "people", "hands": "people", "human": "people",
    "animal": "animals", "nature": "animals", "plants": "animals",
    "drink": "food", "drinks": "food", "eat": "food",
    "place": "travel", "places": "travel", "transport": "travel", "weather": "travel",
    "activity": "activities", "sport": "activities", "sports": "activities", "games": "activities",
    "object": "objects", "things": "objects",
    "symbol": "symbols", "signs": "symbols",
    "flag": "flags", "countries": "flags", "country": "flags",
}
DEFAULT_FAVORITES = ["🙏", "❤️", "😀", "👍", "🔥", "✨", "✅", "🕯️", "📖", "🧠"]


# `@property` makes a method look like a field: `entry.label` (no brackets) instead of `entry.label()`. It is computed on demand
# from CATEGORIES, so the label is never stored twice and cannot get out of date.
@dataclass(frozen=True)
class Emoji:
    """One emoji of the data file (read-only record).

    Create it with Emoji("🧠", "brain", "people", "mind"); load_all() does this for every row of emoji_data.json.

    Attributes:
        char: the emoji itself (one or a few Unicode characters).
        name: the official Unicode name, lower case ("brain").
        category: a key of CATEGORIES ("people"), or "custom" for an emoji that is not in the data file.
        words: extra search words people use ("mind"); "" when there are none.

    Used by: load_all(), lookup(), search(), select(), favorite_entries() and the `emoji` command.
    """

    char: str
    name: str
    category: str
    words: str = ""  # extra search words

    @property
    def label(self) -> str:
        """The readable category name ("People & Body"); the raw category key when it is unknown (e.g. "custom")."""
        return CATEGORIES.get(self.category, (self.category, ""))[0]


# A "module-level cache": None until the first call, then the list. The JSON has 1,600+ entries; reading it on every keystroke would
# be wasteful, but the engine is a NEW process per keystroke, so the saving is within one run (several calls in one command).
_cache: list | None = None


def load_all() -> list:
    """Every emoji of cli/emoji_data.json (read once)."""
    global _cache  # `global` = "assign to the module variable, do not create a local one"
    if _cache is None:
        try:
            rows = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rows = []  # a missing data file must not break the launcher: `emoji` then says so
        _cache = [Emoji(*row) for row in rows]  # `*row` unpacks a list into positional arguments: Emoji("🧠", "brain", "people", "mind")
    return _cache


def bare(char: str) -> str:
    """The emoji without the invisible VS16, to compare ❤ and ❤️."""
    return char.replace(VS16, "").strip()


def lookup(char: str) -> Emoji | None:
    """Find the data-file entry for an emoji character, ignoring the invisible VS16.

    Args:
        char: the emoji, with or without VS16 ("❤" and "❤️" both work).

    Returns:
        The Emoji, or None when the character is not in emoji_data.json.

    Side effects:
        The first call reads emoji_data.json (see load_all()).
    """
    wanted = bare(char)
    for entry in load_all():
        if bare(entry.char) == wanted:
            return entry
    return None


def match_category(word: str) -> str:
    """"smi" / "smiley" / "fav" -> the category key; "" when the word is not a category."""
    word = word.lower().strip().replace("-", "_")
    if not word:
        return ""
    if word in CATEGORIES:
        return word
    if word in CATEGORY_WORDS:
        return CATEGORY_WORDS[word]
    if len(word) >= 3:
        for key in CATEGORIES:
            if key.startswith(word):
                return key
    return ""


def split_query(text: str) -> tuple:
    """"smileys happy" -> ("smileys", "happy");  "brain" -> ("", "brain");  "fav" -> ("my_favorites", "")."""
    first, _, rest = text.strip().partition(" ")
    category = match_category(first)
    return (category, rest.strip()) if category else ("", text.strip())


def search(entries, text: str) -> list:
    """Every word of `text` must be somewhere in the name, the extra words or the category. Best matches first.

    Scoring per word: +4 it is a WHOLE word of the name or the extra words ("brain" in "brain"); +3 a name word STARTS with it;
    +2 an extra word starts with it; +1 it is merely inside. A word found nowhere gives -1 and the emoji is dropped (all words
    must match). The scores of the words add up. Sorting uses the tuple (-score, original position): highest score first and, on a
    tie, the original order, so favorites-first ordering done by the caller is preserved (a "stable" result).
    Example: "pray" -> 🙏 (extra word "pray": +4) comes before an emoji that merely contains "pray" inside another word (+1).
    """
    terms = text.lower().split()
    if not terms:
        return list(entries)
    scored = []
    for position, entry in enumerate(entries):
        name_words = entry.name.replace(":", " ").split()
        extra_words = entry.words.split()
        haystack = f"{entry.name} {entry.words} {entry.label.lower()}"
        score = 0
        for term in terms:
            if term not in haystack:
                score = -1
                break
            if term in name_words or term in extra_words:
                score += 4
            elif any(w.startswith(term) for w in name_words):
                score += 3
            elif any(w.startswith(term) for w in extra_words):
                score += 2
            else:
                score += 1
        if score >= 0:
            scored.append((-score, position, entry))
    scored.sort(key=lambda row: row[:2])
    return [entry for _, _, entry in scored]


# chars_in: when you type an emoji itself (emoji-add 🧠) we look it up by character. `piece.isascii()` is False for any emoji, which is
# how we tell "an emoji" from "a word". An emoji missing from our data (a newer one) gets a made-up entry named by Python's
# own Unicode table (unicodedata.name), so adding a favorite still works.
def chars_in(text: str) -> list:
    """The emoji found in `text` ("🧠" or "🧠 🙏"), as entries (unknown emoji are kept, with a made-up entry)."""
    found = []
    for piece in text.split():
        entry = lookup(piece)
        if entry:
            found.append(entry)
        elif piece and not piece.isascii():
            found.append(Emoji(piece, _unicode_name(piece), "custom"))
    return found


def _unicode_name(piece: str) -> str:
    """The lower-case Unicode name of the FIRST character of `piece` ("brain"); "(unknown)" when it has none or `piece` is empty."""
    import unicodedata
    try:
        return unicodedata.name(piece[0]).lower()
    except (ValueError, IndexError):
        return "(unknown)"


# --- favorites ---------------------------------------------------------------------------------------------------

def read_favorites(path) -> list:
    """The list of favorite emoji (characters). No file or a broken file: a copy of DEFAULT_FAVORITES.

    Use read_favorites_checked() when you also need to know WHY the defaults were returned (this one drops that message).
    """
    favorites, _problem = read_favorites_checked(path)
    return favorites


def read_favorites_checked(path) -> tuple:
    """Read the favorites file and report a problem in words instead of raising.

    Args:
        path: the favorites JSON file (str or Path; "~" is expanded). Accepts {"favorites": [...]} or a bare list.

    Returns:
        (favorites, problem). `favorites` is a list of strings; `problem` is "" when all is fine (also when the file simply does
        not exist yet) or a sentence for the user when the file is unreadable or has the wrong shape. In those cases the
        favorites are the defaults.

    Side effects:
        Reads the file; nothing is written.
    """
    path = Path(path).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return list(DEFAULT_FAVORITES), ""
    except (OSError, ValueError) as exc:
        return list(DEFAULT_FAVORITES), f"{path} could not be read ({exc}); showing the default favorites"
    items = data.get("favorites") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return list(DEFAULT_FAVORITES), f'{path}: expected {{"favorites": ["🙏", ...]}}'
    return [str(i) for i in items if isinstance(i, str) and i.strip()], ""


# `ensure_ascii=False` writes 🧠 itself in the JSON instead of the escape \ud83e\udde0: the file stays readable and hand-editable.
def write_favorites(path, favorites: list) -> None:
    """Save the favorites list as {"favorites": [...]} (pretty-printed, emoji written as themselves).

    Args:
        path: the favorites file (str or Path; "~" is expanded). Its folder is created when missing.
        favorites: list of emoji strings, in the order to keep.

    Raises:
        OSError: when the folder or file cannot be written.

    Side effects:
        Writes <path>.tmp, then renames it over the real file (atomic: a crash cannot leave half a file).
    """
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"favorites": favorites}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def add_favorite(path, char: str) -> bool:
    """Append an emoji to the favorites file. True when it was added, False when it was already there (VS16 ignored).

    Side effects:
        Writes the favorites file (creating it, starting from the defaults, on the first change).
    """
    favorites = read_favorites(path)
    if any(bare(f) == bare(char) for f in favorites):
        return False
    write_favorites(path, [*favorites, char])
    return True


def remove_favorite(path, char: str) -> bool:
    """Take an emoji out of the favorites file. True when it was removed, False when it was not a favorite (VS16 ignored).

    Side effects:
        Writes the favorites file only when something was removed.
    """
    favorites = read_favorites(path)
    kept = [f for f in favorites if bare(f) != bare(char)]
    if len(kept) == len(favorites):
        return False
    write_favorites(path, kept)
    return True


def favorite_entries(path) -> list:
    """The favorites as Emoji objects, in file order. A favorite missing from the data file becomes a "custom" Emoji."""
    return [lookup(f) or Emoji(f, _unicode_name(f), "custom") for f in read_favorites(path)]


# --- what the launcher and `ml emoji` show -------------------------------------------------------------------------

# select(): the one function behind `emoji ...` in BOTH the window and `ml emoji`. Decision tree: a category word first -> that category
# (or your favorites); else words -> search everything with your FAVORITES FIRST (sorting by `bare(char) not in favorites` puts False,
# i.e. favorites, before True, and sorted() is stable so the rest keeps its order); else nothing typed -> ("", []) meaning
# "show the list of categories".
def select(favorites_file, text: str, limit: int | None = None) -> tuple:
    """(category, entries) for what was typed after the word `emoji`. No category and no words: ("", [])  (= show the categories)."""
    category, words = split_query(text)
    if category == FAVORITES:
        entries = favorite_entries(favorites_file)
    elif category:
        entries = [e for e in load_all() if e.category == category]
    elif words:
        found = chars_in(words) if not words.isascii() else []
        if found:
            return "", found[:limit] if limit else found
        favorites = {bare(e.char) for e in favorite_entries(favorites_file)}
        entries = sorted(load_all(), key=lambda e: bare(e.char) not in favorites)  # favorites first, then the rest (stable)
    else:
        return "", []
    entries = search(entries, words)
    return category, entries[:limit] if limit else entries


def category_counts(favorites_file) -> dict:
    """How many emoji each category holds, for the category list.

    Returns:
        dict of category key -> count, e.g. {"my_favorites": 10, "smileys": 180, ...}. Only categories that occur in the data
        appear (plus my_favorites, always).
    """
    counts = {FAVORITES: len(read_favorites(favorites_file))}
    for entry in load_all():
        counts[entry.category] = counts.get(entry.category, 0) + 1
    return counts
