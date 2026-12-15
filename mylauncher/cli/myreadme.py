"""README.md as the memory of the image tools (describe_image, find-image, copy-image-topic).

Why a README inside the scanned folder (and not a hidden cache elsewhere): you can read it, edit a description, copy
the folder to another Mac and keep what the model already saw. It only touches ITS OWN block of the file, between two
comment lines; anything else you wrote in the README stays as it is.

    <!-- mylauncher:images:start -->
    ## Image descriptions
    Updated: 2026-11-22 09:31:07
    Model: qwen3.8:27b

    - `images/jesusChrist.jpg`: a long description written by the model ...
    <!-- mylauncher:images:end -->

The `Updated` date is the efficiency trick: a picture is looked at again only when it is not listed or its file is NEWER
than that date (you edited it). The date moves forward only when a run finished, so an interrupted run never hides a
changed picture. A different model also means "look again".

GUIDED READING (top to bottom):
  START / END / STAMP / ENTRY   the two marker lines, the date format, and a REGULAR EXPRESSION for one list line.
  one_line()    collapse a description onto one line.
  read()        README -> (when it was updated, which model, {picture name: description}). Anything wrong -> (None, "", {}).
  block()       the opposite: build the text of OUR block from those three things.
  write()       put the block in the file: replace our old block, or append after what the user wrote; never touch the rest.
  is_fresh()    "is this picture already described and unchanged since?" -> then do not ask the model again (slow, minutes).
Why markers? A file you edit by hand and a program that edits it can coexist if the program only touches the part between
two comments that the user is told not to edit. Everything outside the markers is preserved byte for byte.

The regular expression, piece by piece:   ^- `(?P<name>[^`]+)`: (?P<text>.*)$
   ^ start of line | "- `" a dash, a space and a backtick | (?P<name>...) a NAMED group called name | [^`]+ one or more characters
   that are not a backtick | `": " closes it | (?P<text>.*) the rest of the line | $ end.   m["name"] reads the group.
"""
from __future__ import annotations

import re
import time
from pathlib import Path

START = "<!-- mylauncher:images:start -->"
END = "<!-- mylauncher:images:end -->"
STAMP = "%Y-%m-%d %H:%M:%S"
ENTRY = re.compile(r"^- `(?P<name>[^`]+)`: (?P<text>.*)$")


def one_line(text: str) -> str:
    """A description on ONE line (the list is easy to read and to parse): newlines and runs of spaces collapse."""
    return " ".join((text or "").split())


def read(folder, name: str = "README.md") -> tuple:
    """(updated seconds or None, model, {relative name: description}); nothing usable gives (None, "", {})."""
    try:
        text = (Path(folder).expanduser() / name).read_text(encoding="utf-8")
    except OSError:
        return None, "", {}
    # str.find returns -1 when absent; so "a < 0" = no start marker, "b < a" = the end is before the start (damaged).
    a, b = text.find(START), text.find(END)
    if a < 0 or b < a:
        return None, "", {}
    updated, model, entries = None, "", {}
    for line in text[a + len(START):b].splitlines():
        if line.startswith("Updated:"):
            try:
                # split(":", 1) cuts at the FIRST colon only (the time itself contains colons). strptime: text -> time
                # structure using the STAMP format; mktime: -> seconds since 1970 (what file dates use), so we can compare.
                updated = time.mktime(time.strptime(line.split(":", 1)[1].strip(), STAMP))
            except ValueError:
                updated = None
        elif line.startswith("Model:"):
            model = line.split(":", 1)[1].strip()
        else:
            m = ENTRY.match(line)
            if m:
                entries[m["name"]] = m["text"]
    return updated, model, entries


def block(entries: dict, model: str, stamp: float) -> str:
    """Build the managed block of the README.md that remembers image descriptions.

    Args:
        entries: {picture file name: description}; written sorted by name, each description squeezed to one line.
        model: the model that wrote them (shown as "Model: ...", used later to decide if an answer is still fresh).
        stamp: Unix time of the update (shown as "Updated: ...").

    Returns:
        The text from the START marker to the END marker, ready to be put in the README (the rest of the README is never touched).

    Side effects:
        None (pure).
    """
    lines = [START, "## Image descriptions", f"Updated: {time.strftime(STAMP, time.localtime(stamp))}", f"Model: {model}", ""]
    lines += [f"- `{name}`: {one_line(entries[name])}" for name in sorted(entries)]
    lines.append(END)
    return "\n".join(lines)


def write(folder, name: str, entries: dict, model: str, stamp: float) -> Path:
    """Put the block in the README (replacing the old block, or appended after what is already there)."""
    path = Path(folder).expanduser() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    new = block(entries, model, stamp)
    try:
        old = path.read_text(encoding="utf-8")
    except OSError:
        old = ""
    a, b = old.find(START), old.find(END)
    if a >= 0 and b > a:
        text = old[:a] + new + old[b + len(END):]
    else:
        text = (old.rstrip() + "\n\n" if old.strip() else "# Images\n\n") + new + "\n"
    # Same atomic pattern as myhistory: write a temporary file, then swap it in with one operation.
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)  # never a half-written README
    return path


def is_fresh(image: Path, relative: str, updated, entries: dict) -> bool:
    """Listed, and not modified since the date of the README."""
    return relative in entries and updated is not None and int(image.stat().st_mtime) <= updated  # the date has whole seconds
