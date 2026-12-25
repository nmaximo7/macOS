"""
myobsidian.py - `obsidian NAME`: open one of your documents in Obsidian, on its own AeroSpace workspace (Step 20.65).

WHAT IT DOES, in three sentences.
  1. conf/obsidian.json gives each document a short NAME (todo, agenda, daily, temporal, document...) and a PATH.
  2. `ml obsidian todo` (or the launcher row `obsidian todo`) goes to the AeroSpace workspace of Obsidian (Alt + O)
     and asks Obsidian to open that file.
  3. `ml obsidian addLink URL [TITLE]` and `ml obsidian addText ...` ADD one line at the end of two fixed documents
     (Temporal/Links temporal.md and Temporal/temporalDocument.md), creating them when they do not exist yet.

HOW OBSIDIAN IS ASKED TO OPEN A FILE.  macOS has no "open this file in Obsidian at this line" command, but Obsidian
understands its own web-like address:   obsidian://open?path=/full/path/to/file.md
The command `open "obsidian://open?path=..."` hands that address to Obsidian (starting it if needed). Two consequences:
  * the file must live INSIDE a vault that Obsidian already knows (a vault = a folder you opened once in Obsidian);
    otherwise Obsidian shows its own message "vault not found". Your /Users/nmaximo7/macOS/docs folder is the natural vault.
  * Obsidian opens .md files (and images, pdf). It does NOT open .txt files: that is why the shared document is document.md.

THE FILE conf/obsidian.json  (JSON, not name=path lines, because the rest of mylauncher is JSON and the app checks it for you):
    {"workspace": "O", "app": "Obsidian",
     "add_link_to": "links", "add_text_to": "temporal",
     "documents": [{"name": "todo", "path": "{paths.macos}/docs/Agenda/Todo.md"}, ...]}
  {paths.macos} and {paths.temporal} are the placeholders of mypaths.py (the "paths" section of myconfiguration.json).

Everything here is plain Python without side effects except `run_obsidian`, which takes the program runner as an argument,
so the tests never start Obsidian nor AeroSpace and never touch your real documents.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import mypaths
import myaerospace
from mytypes import ConfigError

FILE_NAME = "obsidian.json"
RESERVED = ("addlink", "addtext")  # words that are actions, so no document may use them as a name
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
DEFAULT_FILE = Path(__file__).resolve().parent.parent / "defaults" / FILE_NAME


def key(name: str) -> str:
    """The form used to compare names: lower case, without dashes, underscores or spaces ('Add-Link' == 'addlink').

    Examples: key("Add_Link") -> "addlink";  key("ToDo") -> "todo".
    """
    return re.sub(r"[\s_-]+", "", name or "").lower()


@dataclass(frozen=True)
class Settings:
    """What conf/obsidian.json says, already checked and with the placeholders replaced."""

    workspace: str = "O"  # the AeroSpace workspace of Obsidian ("" = do not switch)
    app: str = "Obsidian"  # the application name, only used in messages
    documents: tuple = ()  # ((name, Path), ...) in the order of the file
    add_link_to: str = "links"  # the NAME of the document that `addLink` appends to
    add_text_to: str = "temporal"  # the NAME of the document that `addText` appends to
    source: str = ""  # which file these settings came from (for messages)

    def find(self, name: str):
        """The (name, path) whose name matches (dash/case-insensitive), or None."""
        wanted = key(name)
        return next(((n, p) for n, p in self.documents if key(n) == wanted), None)

    def names(self) -> list:
        """The document names in the order of the file."""
        return [n for n, _ in self.documents]


def parse(data, paths: dict, source: str = "obsidian.json") -> Settings:
    """Check the content of obsidian.json and build the Settings. Raises ConfigError with a sentence that says what to fix."""
    if not isinstance(data, dict):
        raise ConfigError(f"{source}: the file must contain one JSON object {{...}}")
    data = mypaths.expand_tree(data, paths, where=source)
    unknown = sorted(set(data) - {"workspace", "app", "documents", "add_link_to", "add_text_to", "comment"})
    if unknown:
        raise ConfigError(f"{source}: unknown setting(s) {', '.join(unknown)}. Known: workspace, app, documents, add_link_to, add_text_to")
    workspace = data.get("workspace", "O")
    app = data.get("app", "Obsidian")
    if not isinstance(workspace, str) or not isinstance(app, str) or not app.strip():
        raise ConfigError(f"{source}: workspace and app must be text (workspace may be \"\" to never switch)")
    listed = data.get("documents")
    if not isinstance(listed, list) or not listed:
        raise ConfigError(f"{source}: documents must be a non-empty list like [{{\"name\": \"todo\", \"path\": \"~/Todo.md\"}}]")
    documents, seen = [], set()
    for number, entry in enumerate(listed, 1):
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not isinstance(entry.get("path"), str):
            raise ConfigError(f"{source}: document #{number} must look like {{\"name\": \"todo\", \"path\": \"/full/path/Todo.md\"}}")
        name, path = entry["name"].strip(), entry["path"].strip()
        if not NAME_RE.match(name):
            raise ConfigError(f"{source}: the name \"{name}\" (document #{number}) must be one word: letters, digits, - or _")
        if key(name) in RESERVED:
            raise ConfigError(f"{source}: \"{name}\" is an action (addLink / addText), choose another name")
        if key(name) in seen:
            raise ConfigError(f"{source}: the name \"{name}\" appears twice (capitals and dashes do not make a difference)")
        if not path:
            raise ConfigError(f"{source}: the path of \"{name}\" is empty")
        seen.add(key(name))
        documents.append((name, Path(path).expanduser()))
    settings = Settings(workspace.strip(), app.strip(), tuple(documents), str(data.get("add_link_to", "links")), str(data.get("add_text_to", "temporal")), source)
    for setting in ("add_link_to", "add_text_to"):
        target = getattr(settings, setting)
        if settings.find(target) is None:
            raise ConfigError(f"{source}: {setting} is \"{target}\", but no document has that name. Names: {', '.join(settings.names())}")
    return settings


def load(config) -> Settings:
    """Read conf/obsidian.json (next to myconfiguration.json); when it is missing, the shipped defaults/obsidian.json."""
    here = Path(config.path).parent / FILE_NAME
    file = here if here.is_file() else DEFAULT_FILE
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except OSError as error:
        raise ConfigError(f"{file}: cannot read it ({error})") from error
    except json.JSONDecodeError as error:
        raise ConfigError(f"{file}: not valid JSON (line {error.lineno}, column {error.colno}: {error.msg})") from error
    return parse(data, config.paths, str(file))


def uri(path) -> str:
    """The obsidian:// address that opens a file. Spaces and accents are percent-encoded.

    Example: uri("/Users/me/My Notes/Todo.md") -> "obsidian://open?path=%2FUsers%2Fme%2FMy%20Notes%2FTodo.md"
    """
    return "obsidian://open?path=" + urllib.parse.quote(str(path), safe="")


def open_command(path) -> list:
    """The macOS command that hands the file to Obsidian."""
    return ["open", uri(path)]


def _stamp(now) -> datetime:
    """`now` may be a datetime (tests) or None (the real clock)."""
    return now or datetime.now()


def _append(path: Path, line: str, title: str) -> None:
    """Add `line` at the end of the file, creating the file (and its folders) with a heading when it does not exist.

    The new line always starts on a fresh line, even if the file did not end with a newline.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.stat().st_size == 0:
        path.write_text(f"# {title}\n\n{line}\n", encoding="utf-8")
        return
    text = path.read_text(encoding="utf-8")
    with path.open("a", encoding="utf-8") as handle:
        handle.write(("" if text.endswith("\n") else "\n") + line + "\n")


def link_line(url: str, title: str, now=None) -> str:
    """One Markdown bullet for a link: `- [Title](url) - 2026-12-24` or `- <url> - 2026-12-24` without a title."""
    day = _stamp(now).strftime("%Y-%m-%d")
    return f"- [{title}]({url}) — {day}" if title else f"- <{url}> — {day}"


def text_line(text: str, now=None) -> str:
    """One Markdown bullet for a note: `- 2026-12-24 14:30 — the text` (several lines become one)."""
    return f"- {_stamp(now).strftime('%Y-%m-%d %H:%M')} — {' '.join(text.split())}"


def valid_url(url: str) -> bool:
    """A link must say what kind it is (https://..., http://..., file://..., mailto:...) and contain no spaces."""
    return bool(url) and not re.search(r"\s", url) and bool(re.match(r"^([A-Za-z][A-Za-z0-9+.-]*://\S+|mailto:\S+)$", url))


def add_link(path: Path, words: list, now=None):
    """Append a link. `words` = [URL, title words...]. Returns (ok, message). A URL already in the file is not added twice."""
    if not words or not valid_url(words[0]):
        return False, "addLink needs a URL that starts with https:// (or http://, mailto:). Example: ml obsidian addLink https://justtothepoint.com My site"
    url, title = words[0], " ".join(words[1:]).strip().replace("[", "(").replace("]", ")")
    if path.exists() and url in path.read_text(encoding="utf-8"):
        return True, f"that link is already in {path.name}, nothing added"
    line = link_line(url, title, now)
    _append(path, line, path.stem)
    return True, f"added to {path}: {line}"


def add_text(path: Path, words: list, now=None):
    """Append a note. Returns (ok, message)."""
    text = " ".join(words).strip()
    if not text:
        return False, "addText needs some text. Example: ml obsidian addText call the dentist on Monday"
    line = text_line(text, now)
    _append(path, line, path.stem)
    return True, f"added to {path}: {line}"


def switch(settings: Settings, config, runner) -> None:
    """Go to Obsidian's AeroSpace workspace. Best effort: a missing AeroSpace or a failure never stops the opening."""
    if not settings.workspace or not getattr(config, "aerospace_enabled", False):
        return
    program = myaerospace.find_command(config.aerospace_command)
    if not program:
        return
    try:
        runner(myaerospace.switch_command(program, settings.workspace))
    except OSError:
        pass


def listing(settings: Settings) -> str:
    """The text of `ml obsidian` without a name: every document, whether the file exists, and the two actions."""
    width = max(len(n) for n in settings.names())
    rows = [f"  {n.ljust(width)}  {'  ' if p.exists() else '✗ '}{p}" for n, p in settings.documents]
    return ("Documents you can open (✗ = the file does not exist yet):\n" + "\n".join(rows)
            + f"\n\nAdd a line:  addLink URL [TITLE] -> {settings.add_link_to},   addText TEXT -> {settings.add_text_to}\nSettings: {settings.source}")
