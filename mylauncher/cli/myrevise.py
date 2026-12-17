"""The REVISED prayer of `ml prayer`: the text you may edit and the pictures you may replace, before they go to the website or to Facebook.

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
`ml daily-gospel` makes a prayer and two pictures (gospel.image_count) and NEVER asks you anything. Sometimes the text or a picture is not good enough. So `ml prayer`
adds ONE extra file per day, the "revised document":

    ~/Pictures/daily-gospel/2026-12-08-prayer-revised.md

  * `ml prayer create` writes it (a copy of the generated prayer) ONCE. After that it is YOURS: nothing in the program ever overwrites it.
  * You edit it in VS Code. The pictures are lines like   ![The_Hymn_On_Mount_Zion_1.jpg](The_Hymn_On_Mount_Zion_1.jpg)   - change the file name
    in that line to use another picture (for example a NewVersion one) or delete the line to leave the picture out.
  * `ml prayer website` and `ml prayer facebook` read THIS file: its text, and the pictures that are named in it. Nothing else decides.

This module only has small, pure functions (text in, text out; no network, no model), so each one is easy to test:
  revised_path     where the document of a day lives
  image_names      the picture file names that the document mentions, in order
  plain_text       the document without picture lines (what Facebook and the clipboard get)
  site_markdown    the document with the picture addresses of your website (what the Hugo post gets)
  one_prompt       the image prompt you typed (ONE per command)
  next_number      1, 2, 3... the number of the next NewVersion picture
  all_pictures     every picture of the day: the original ones and every NewVersion, with the ones in use marked
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import myrevise as r; print(r.image_names('![a](A_1.jpg)'), r.one_prompt(['a', 'lamb']))"
"""
from __future__ import annotations

import re
import urllib.parse
from pathlib import Path

# A Markdown picture:  ![alt text](address).  The address has no spaces (the program writes plain file names, and a space would end the address).
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
IMAGE_LINE = re.compile(r"(?m)^[ \t]*!\[[^\]]*\]\([^)\s]+\)[ \t]*\n?")


def revised_path(folder, day: str) -> Path:
    """2026-12-08-prayer-revised.md in the pictures folder (next to the 2026-12-08-gospel-prayer.md that the program generated)."""
    return Path(folder).expanduser() / f"{day}-prayer-revised.md"


def image_names(markdown: str) -> list:
    """The file names of the pictures that the document mentions, in order, each once. An address like /prayer/images/A_1.jpg gives A_1.jpg."""
    seen = []
    for _alt, target in IMAGE.findall(markdown or ""):
        name = Path(urllib.parse.unquote(target)).name
        if name and name not in seen:
            seen.append(name)
    return seen


def plain_text(markdown: str) -> str:
    """The document without the picture lines and without the empty lines they leave behind: the text for the clipboard and for Facebook."""
    text = IMAGE_LINE.sub("", markdown or "")
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def site_markdown(markdown: str, prefix: str) -> str:
    """The document with every LOCAL picture address (a plain file name) changed to the address on your website: A_1.jpg -> /prayer/images/A_1.jpg.

    An address that already starts with / or http is left as it is (you decided it)."""
    base = (prefix.rstrip("/") + "/") if prefix else ""

    def change(found) -> str:
        """Rewrite one Markdown picture link of the revised prayer to its site address (callback of re.sub).

        Args:
            found: the match of `![alt](target)`: group 1 = alt text, group 2 = target.

        Returns:
            The link with only the file name of the target appended to `base`; links that are already absolute (start with / or http) are returned unchanged.
        """
        alt, target = found.group(1), found.group(2)
        if target.startswith(("/", "http://", "https://")):
            return found.group(0)
        return f"![{alt}]({base}{Path(urllib.parse.unquote(target)).name})"

    return IMAGE.sub(change, markdown or "")


def one_prompt(words) -> str:
    """The ONE image prompt from what you typed after `prayer image`: with quotes ("a lamb at dawn") or without (a lamb at dawn), the words are joined by spaces.

    One prompt = one picture, so the text never gets long. Empty = a ValueError with a sentence that says what to type."""
    prompt = " ".join(w.strip() for w in (words or []) if w and w.strip())
    if not prompt:
        raise ValueError('give ONE prompt (one picture per command):  ml prayer image "a lamb on a green hill at dawn, oil painting"')
    return prompt


DOCUMENT_PROMPT_CHARS = 1500  # a picture model reads about 500 tokens: the beginning of a longer text is enough (and the end would be ignored anyway)


def prompt_from_document(text: str, limit: int = DOCUMENT_PROMPT_CHARS) -> str:
    """The picture prompt made of a whole document (`prayer image` with no prompt, Step 20.58): the text itself, cleaned and cut.

    Cleaned = the picture lines, the Markdown signs (`>` of a quote, `#`, `*`) and the sources line are removed and every run of spaces / new lines becomes one
    space. Cut = at most `limit` characters, at the end of a word. Empty text = a ValueError that says what to do.

    Example: prompt_from_document("🕯️ For reflection:\n\n1. Light?\n\n> At that time") -> "🕯️ For reflection: 1. Light? At that time"
    """
    text = IMAGE_LINE.sub("", text or "")
    text = re.sub(r"(?m)^\s*(?:🔗 Sources:.*|[>#]+ ?)", "", text)
    text = re.sub(r"[*_`]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ValueError("the document has no text to make a picture from: write or paste the text in it, or type a prompt:  ml prayer image \"a lamb at dawn\"")
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + " ..."
    return text


def next_number(data: dict) -> int:
    """The number of the next new picture: 1 for the first `prayer image` of the day, 2 for the second, 3, 4... (it counts the new pictures already made)."""
    return len(data.get("image_versions") or []) + 1


def all_pictures(folder, data: dict, markdown: str = "") -> list:
    """Every picture of the day as a list of (kind, path, in_use):  kind = "original" or "new version";  in_use = the document uses it.

    Originals come from the day's data; new versions from `image_versions` (kept by `prayer image`). Nothing is searched by pattern, so a picture that is
    not from this prayer is never listed. When there is no revised document yet, the originals are the ones in use."""
    folder = Path(folder).expanduser()
    used = set(image_names(markdown)) if markdown else {Path(i).name for i in data.get("images") or []}
    rows = []
    for kind, key in (("original", "images"), ("new version", "image_versions")):
        for item in data.get(key) or []:
            path = Path(item)
            rows.append((kind, path if path.is_absolute() else folder / path, path.name in used))
    return rows


def picture_report(folder, data: dict, markdown: str, doc: Path) -> str:
    """Where ALL the pictures are, their names, and which ones `prayer website` / `prayer facebook` will use. Plain text for the terminal."""
    folder = Path(folder).expanduser()
    rows = all_pictures(folder, data, markdown if markdown else "")
    lines = [f"📁 The pictures are in:  {folder}", ""]
    for kind, title in (("original", "ORIGINAL pictures (made by `prayer create`, never deleted):"), ("new version", "NEW VERSIONS (made by `prayer image`, never replace anything):")):
        chosen = [r for r in rows if r[0] == kind]
        lines.append(title)
        if not chosen:
            lines.append("   (none yet)" if kind == "new version" else "   (none)")
        for _kind, path, in_use in chosen:
            prompt = next((n["prompt"] for n in data.get("image_version_prompts") or [] if n.get("file") == path.name), "")
            lines.append(f"   {'✔ USED' if in_use else '  —   '}  {path.name}" + ("" if path.exists() else "   (file not found!)") + (f"   ← \"{prompt[:70]}\"" if prompt else ""))
        lines.append("")
    lines.append(f"`ml prayer website` and `ml prayer facebook` use ONLY the pictures named in your document:\n   {doc}")
    lines.append("(✔ USED = named there now.)  To use another picture, change the file name in its line of that document, for example:")
    originals = [Path(i).name for i in data.get("images") or []]
    news = [Path(i).name for i in data.get("image_versions") or []]
    old = originals[0] if originals else "The_Hymn_On_Mount_Zion_1.jpg"
    new = news[-1] if news else Path(old).stem + "NewVersion" + Path(old).suffix  # (the name the first new picture will get)
    lines.append(f"   ![{old}]({old})   →   ![{new}]({new})   (in the line of the picture you want to replace)")
    lines.append("Delete a picture line to leave that picture out. Save the document, then run the next command.")
    return "\n".join(lines)
