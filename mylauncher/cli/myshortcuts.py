"""myshortcuts.py - the data of the shortcuts window (`ml shortcuts`): sections, each with shortcuts and what they do.

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
The window itself (app/myshortcuts_app.py) only DRAWS. Everything it shows is decided here, in plain functions that need no screen, so they are easy to test.

THE FILE you edit is conf/shortcuts.json (the setting `shortcuts.file`). It is a list of sections:

    [
      {"section": "AeroSpace",
       "auto": "aerospace",                                   <- optional: ALSO list the key bindings found in your aerospace.toml
       "shortcuts": [ {"shortcut": "Alt + O", "description_action": "Go to Obsidian (workspace O)"} ]},
      {"section": "Functions", "auto": "functions", "shortcuts": []}
    ]

  section             the title of the block on the screen
  shortcuts           the rows: `shortcut` (what you press or type) and `description_action` (what it does). Both are text.
  auto (optional)     "aerospace": add every key binding of your aerospace.toml (mode main), so a binding you add there appears without editing this file.
                      "functions": add every shell function of your functions file (help.functions_file) with the first line of its comment.
                      A row you wrote yourself wins over an automatic row with the same shortcut.

THE PIECES
  load            read the JSON and check it, give back [Section]; a mistake becomes a ShortcutsError with a sentence that names the section number.
  pretty_key      "alt-shift-o" -> "Alt + Shift + O"  (AeroSpace's spelling -> the one you read).
  humanize        "workspace O" -> "Go to workspace O"  (a few well-known AeroSpace commands in words; anything else is shown as it is).
  aerospace_rows / functions_rows   the two automatic sources. They never raise: a problem comes back as a sentence shown under the section.
  columns_for     how many columns fit the window.   balance   which sections go in which column (always the shortest column next).
  as_text         the same data as plain text, for `ml shortcuts --print` (and for the tests).
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import myshortcuts as s; print(s.pretty_key('alt-shift-o'), '|', s.humanize('workspace O'))"
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

try:  # TOML reading is in the standard library from Python 3.11
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None

AUTO_SOURCES = ("aerospace", "functions")
KEY_WORDS = {"alt": "Alt", "cmd": "Cmd", "ctrl": "Ctrl", "shift": "Shift", "slash": "/", "comma": ",", "period": ".", "semicolon": ";", "quote": "'", "minus": "-", "equal": "=",
             "space": "Space", "enter": "Enter", "esc": "Esc", "tab": "Tab", "backtick": "`", "leftSquareBracket": "[", "rightSquareBracket": "]", "backslash": "\\"}


class ShortcutsError(Exception):
    """A mistake in shortcuts.json, with a sentence that says where."""


@dataclass(frozen=True)
class Row:
    """One line of the shortcuts window.

    Attributes:
        shortcut: the keys or the word to type, e.g. "Alt + T" or "myollama ;pmath".
        action: what it does, e.g. "Go to workspace T (Ghostty)".
    """
    shortcut: str
    action: str


@dataclass
class Section:
    """One block of the shortcuts window (a title and its rows).

    Attributes:
        title: the section heading.
        rows: the list of `Row`s, in the order shown.
        note: a problem of an automatic source (aerospace.toml missing...), shown under the title; it never stops the window.
    """
    title: str
    rows: list = field(default_factory=list)
    note: str = ""  # a problem of an automatic source, shown under the title (never an exception)


def pretty_key(binding: str) -> str:
    """AeroSpace spells a key `alt-shift-o`; you read `Alt + Shift + O`. Unknown words are only capitalised (single letters become upper case)."""
    parts = [p for p in binding.strip().split("-") if p]
    if not parts:
        return binding
    return " + ".join(KEY_WORDS.get(p, p.upper() if len(p) == 1 else p.capitalize()) for p in parts)


def humanize(action: str) -> str:
    """A few AeroSpace commands in words. Anything that is not recognised is shown exactly as written (never guessed)."""
    text = action.strip()
    if ";" in text:  # several commands in one binding: each one in words
        return "; ".join(humanize(part) for part in text.split(";") if part.strip())
    whole = {"workspace --wrap-around prev": "Previous workspace (wraps around)", "workspace --wrap-around next": "Next workspace (wraps around)",
             "layout tiles horizontal vertical": "Layout: tiles (press again: other direction)", "layout accordion horizontal vertical": "Layout: stacked accordion (press again: other direction)",
             "layout floating tiling": "Toggle the window between floating and tiling", "resize smart -50": "Make the window smaller", "resize smart +50": "Make the window bigger",
             "mode service": "Service mode (then Esc reloads, R resets, F floats, Backspace closes the others)", "mode main": "Back to the normal mode",
             "flatten-workspace-tree": "Reset the layout of the workspace", "close-all-windows-but-current": "Close every window of the workspace except this one",
             "reload-config": "Reload the AeroSpace configuration"}
    if text in whole:
        return whole[text]
    words = text.split()
    if not words:
        return text
    head, rest = words[0], " ".join(words[1:])
    table = {"workspace": "Go to workspace", "move-node-to-workspace": "Move the window to workspace", "focus": "Focus the window", "move": "Move the window",
             "layout": "Layout", "fullscreen": "Toggle full screen", "resize": "Resize", "join-with": "Join with the window", "mode": "Switch to mode",
             "workspace-back-and-forth": "Go back to the previous workspace", "reload-config": "Reload the AeroSpace configuration", "close": "Close the window"}
    if head == "exec-and-forget":
        return f"Run: {rest}"
    if head in table:
        return f"{table[head]} {rest}".strip()
    return text


def with_app(action: str, apps: dict) -> str:
    """"Go to workspace T" -> "Go to workspace T (Ghostty)" when the app of workspace T is known (the same for "Move the window to workspace T")."""
    words = action.rsplit(" ", 1)
    if len(words) == 2 and words[0].endswith("workspace") and words[1].upper() in apps:
        return f"{action} ({apps[words[1].upper()]})"
    return action


def aerospace_rows(path, apps=None) -> tuple:
    """([Row], problem). The bindings of the `main` mode of aerospace.toml; other modes get their name in front of the key.
    `apps` {"T": "Ghostty"}: the app of each workspace, added in brackets (Step 20.50; setting shortcuts.workspace_apps)."""
    apps = {str(k).upper(): v for k, v in (apps or {}).items()}
    path = Path(path).expanduser()
    if tomllib is None:
        return [], "needs Python 3.11 or newer (tomllib) to read aerospace.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [], f"file not found: {path} (setting aerospace.config)"
    except (OSError, tomllib.TOMLDecodeError) as error:
        return [], f"cannot read {path}: {error}"
    rows = []
    for mode, body in (data.get("mode") or {}).items():
        for key, action in ((body or {}).get("binding") or {}).items():
            action = " ; ".join(action) if isinstance(action, list) else str(action)
            rows.append(Row(pretty_key(key) if mode == "main" else f"[{mode}] {pretty_key(key)}", with_app(humanize(action), apps)))
    return rows, "" if rows else f"no key bindings found in {path}"


def functions_rows(path) -> tuple:
    """([Row], problem): every shell function of the file, with the first line of its comment (or of its code)."""
    import myhelp  # the same reader that `help functions` uses
    text = myhelp.read_text(Path(path))
    if text is None:
        return [], f"file not found: {path} (setting help.functions_file)"
    rows = []
    for name, comment, source in sorted(myhelp.function_blocks(text)):
        summary = myhelp.first_line(comment) or myhelp.first_line("\n".join(source.splitlines()[1:]))
        rows.append(Row(name, summary.lstrip("# ").strip()))
    return rows, "" if rows else f"no functions found in {path}"


def load(path, aerospace_config=None, functions_file=None, apps=None) -> list:
    """[Section] from shortcuts.json (+ the automatic sources). Raises ShortcutsError for a mistake in the file."""
    path = Path(path).expanduser()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ShortcutsError(f"file not found: {path} (setting shortcuts.file). Run  python merge_conf.py  to copy the shipped one.") from None
    except (OSError, json.JSONDecodeError) as error:
        raise ShortcutsError(f"cannot read {path}: {error}") from None
    if not isinstance(data, list):
        raise ShortcutsError(f"{path}: the file must be a list [ ... ] of sections")
    sections = []
    for number, entry in enumerate(data, 1):
        where = f"{path.name}: section {number}"
        if not isinstance(entry, dict):
            raise ShortcutsError(f"{where} must be an object {{ ... }}")
        title = entry.get("section")
        if not isinstance(title, str) or not title.strip():
            raise ShortcutsError(f'{where} needs "section": a title in quotes')
        auto = entry.get("auto", "")
        if auto not in ("", *AUTO_SOURCES):
            raise ShortcutsError(f'{where} ("{title}"): "auto" must be one of {", ".join(AUTO_SOURCES)}')
        listed = entry.get("shortcuts", [])
        if not isinstance(listed, list):
            raise ShortcutsError(f'{where} ("{title}"): "shortcuts" must be a list [ ... ]')
        section = Section(title.strip())
        for position, row in enumerate(listed, 1):
            if not isinstance(row, dict) or not isinstance(row.get("shortcut"), str) or not isinstance(row.get("description_action"), str) or not row["shortcut"].strip():
                raise ShortcutsError(f'{where} ("{title}"), row {position}: each row needs "shortcut" and "description_action" (both text)')
            section.rows.append(Row(row["shortcut"].strip(), with_app(row["description_action"].strip(), apps or {})))
        if auto:
            found, problem = (aerospace_rows(aerospace_config, apps) if auto == "aerospace" else functions_rows(functions_file)) if (aerospace_config if auto == "aerospace" else functions_file) else ([], f'no file is set for "{auto}"')
            mine = {r.shortcut.lower().replace(" ", "") for r in section.rows}
            section.rows += [r for r in found if r.shortcut.lower().replace(" ", "") not in mine]
            section.note = problem
        sections.append(section)
    return sections


def columns_for(width_px: int, wanted: int = 0, minimum_px: int = 560) -> int:
    """How many columns fit. `wanted` (shortcuts.columns) wins when it is not 0."""
    return wanted if wanted else max(1, width_px // minimum_px)


def balance(sections: list, columns: int) -> list:
    """Spread the sections over `columns` lists so that the columns are about equally tall. A section is never cut.

    Greedy rule: take the sections in the order of the file and put each in the column that is shortest so far (a title counts as 2 lines)."""
    result = [[] for _ in range(max(1, columns))]
    heights = [0] * len(result)
    for section in sections:
        target = heights.index(min(heights))
        result[target].append(section)
        heights[target] += 2 + max(1, len(section.rows)) + (1 if section.note else 0)
    return [c for c in result if c] or [[]]


def as_text(sections: list) -> str:
    """Plain text of everything (ml shortcuts --print)."""
    width = max([len(r.shortcut) for s in sections for r in s.rows] + [8])
    lines = []
    for section in sections:
        lines += [f"== {section.title} ==" + (f"   ({section.note})" if section.note else "")]
        lines += [f"  {row.shortcut.ljust(width)}  {row.action}" for row in section.rows]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
