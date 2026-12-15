"""
myhelp.py - "help": a memory aid for your own Mac, inside the launcher.

You forget which aliases you created, what a function of ~/.zsh_functions does, which AeroSpace key
moves a window, what a script in ~/macOS/scripts is for. Instead of grepping, you type:

    help                     the topics
    help aliases             every alias (and its command)
    help functions deploy    the functions whose name or comment contains "deploy"
    help aerospace           the key bindings of ~/.config/aerospace/aerospace.toml
    ... espanso, skills, keys (help.sh), scripts, system, launcher

The same information is available in the terminal:  ml help aliases  /  ml help functions --json.

Where each topic reads from (everything is READ-ONLY: nothing is written, nothing of yours is run,
except `zsh -ic alias` and a few `--version` commands):
    aliases    `zsh -ic alias` (the aliases that really are active), plus the comments written above each
               alias in help.aliases_file
    functions  the file help.functions_file (parsed here, no shell needed): name, comment above, source
    aerospace  help.aerospace_config (TOML): [mode.*.binding] and [[on-window-detected]]
    espanso    the same snippet files the launcher already reads (expander.folder)
    skills     SKILL.md files under help.skills_folder (name and description from the front matter)
    keys       the `sec_<name>() { ... }` functions of help.script (your own cheat sheets)
    scripts    the files of help.scripts_folder: name, first comment line, first lines
    system     macOS, chip, memory, disk, zsh, AeroSpace, Python
    launcher   the words and keys of mylauncher itself, from conf/myconfiguration.json

Every answer is a list of ROWS: title, a one-line subtitle and a longer `detail` (the window shows it
when you press Enter on a row; Enter again copies it). Asking a shell (aliases) is slow, so those
answers are remembered for help.cache_seconds in a small file outside the repository.

GUIDED TOUR (for someone who is just starting to program) ------------------------------------------
The whole file is ONE idea repeated eleven times: every topic is a LOADER, a function

        def something_rows(config, runner) -> (rows, problem)

that reads some source (a shell, a file, a folder) and returns
        rows     a list of `Row`s (title, subtitle, detail, target) - what to show
        problem  "" when all is well, otherwise ONE sentence saying what is missing and how to fix it
Never an exception: a missing file is a normal situation for a help system, so it is reported as a problem row ("Nothing to show
for aliases: file not found ... (help.aliases_file)").

The file in five parts:
  1. TOPICS, SYNONYMS, CACHED, Row      the vocabulary (what topics exist, other names for them, which are slow)
  2. small helpers                      resolve_topic, comment_above, read_text, first_line
  3. one loader per topic               alias_rows, function_rows, aerospace_rows, espanso_rows, skill_rows, keys_rows,
                                        script_rows, system_rows, launcher_rows, screenshot_rows, about_rows
  4. LOADERS + the cache                the "phone book" topic -> loader (same idea as ACTIONS) and load_rows(), which
                                        remembers slow answers in a small JSON file
  5. rows -> Items -> search            row_item, topic_items, problem_item, parse_help_query, help_search, help_end

What `help aliases ll` does, step by step:
  parse_help_query("help aliases ll")  -> topic "aliases", filter "ll"
  load_rows(config, "aliases", runner) -> cache fresh? use it : alias_rows() runs `zsh -ic alias`, parses it, stores in cache
  row_item(...) for each row           -> an Item(kind="help", action="copy_snippet") (Enter copies its text)
  rank(items, "ll", fuzzy=False)       -> the best matches (mysearch.py, chapter 6)
Note `fuzzy=False`: letters-in-order matching against long texts would match almost anything.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from mysearch import rank
from mytypes import Item, Match

try:
    import tomllib
except ModuleNotFoundError:  # Python older than 3.11: the aerospace topic says so
    tomllib = None

# name: (emoji, what it shows, label at the end of the row)
# A dict of tuples. Adding a topic = one line here + one loader function + one line in LOADERS (below).
TOPICS = {
    "aliases": ("🔗", "Shell aliases (zsh -ic alias)", "Alias"),
    "functions": ("🧩", "Functions of your ~/.zsh_functions", "Function"),
    "aerospace": ("🪟", "AeroSpace key bindings and rules", "AeroSpace"),
    "espanso": ("✂️", "Espanso snippets and where they live", "Espanso"),
    "skills": ("🧠", "Claude skills (SKILL.md)", "Skill"),
    "keys": ("⌨️", "Your cheat sheets: sections of help.sh", "Cheat sheet"),
    "scripts": ("📜", "The scripts folder: what each script is for", "Script"),
    "system": ("🖥️", "This Mac: macOS, chip, memory, disk, versions", "System"),
    "launcher": ("🚀", "What mylauncher itself understands", "Launcher"),
    "about": ("ℹ️", "Which mylauncher is this: version, files, Python, settings (for debugging)", "About"),
    "screenshot": ("📸", "Screenshots: the macOS shortcuts and the launcher commands", "Screenshot"),
}
# Other names that mean the same topic (you wrote "help zsh_alias" and "help zsh_functions").
SYNONYMS = {
    "alias": "aliases", "zsh_alias": "aliases", "zsh_aliases": "aliases", "aliase": "aliases",
    "function": "functions", "func": "functions", "zsh_function": "functions", "zsh_functions": "functions",
    "aero": "aerospace", "wm": "aerospace",
    "snippets": "espanso", "snippet": "espanso", "text": "espanso",
    "skill": "skills", "screenshots": "screenshot", "screen": "screenshot", "capture": "screenshot", "shots": "screenshot",
    "key": "keys", "keyboard": "keys", "shortcuts": "keys", "cheatsheets": "keys", "sections": "keys",
    "script": "scripts",
    "sys": "system", "info": "system", "mac": "system",
    "commands": "launcher", "command": "launcher", "cli": "launcher", "all": "launcher",
    "app": "launcher", "mylauncher": "launcher",
}
CACHED = ("aliases", "system")  # the slow ones (they start programs)


# A Row is deliberately SIMPLER than an Item: just text. Loaders only describe content; row_item() (part 5) later wraps
# each Row in an Item. (Not frozen here: it is plain data that asdict() turns into JSON for the cache.)
@dataclass
class Row:
    """One line of a help topic, as plain text (what the loaders produce, before it becomes an Item).

    Create it with positional arguments: Row("ll", "ll", "ls -l", "alias ll='ls -l'", "ll").

    Attributes:
        uid: id that is unique inside its topic (titles can repeat, so the id is kept apart).
        title: the main text of the row in the window.
        subtitle: the grey second line ("" = none).
        detail: the long text shown in the detail pane ("" = none).
        target: what Enter copies to the clipboard; "" means "copy the detail instead".

    Used by: every *_rows loader below, row_item(), and the JSON cache (asdict() / Row(**dict)).
    """

    uid: str  # unique inside its topic (a title can repeat: the same key in two AeroSpace modes)
    title: str
    subtitle: str = ""
    detail: str = ""
    target: str = ""  # what Enter copies to the clipboard (default: the detail)


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def resolve_topic(word: str) -> str:
    """"zsh_alias" -> "aliases"; "" if the word is not a topic."""
    w = word.lower().replace("-", "_")
    return w if w in TOPICS else SYNONYMS.get(w, "")


def comment_above(lines: list, index: int) -> str:
    """The block of `# comment` lines right above lines[index], as plain text (no # signs).

    Walks UPWARDS from the line before `index` while the lines are comments (`while` loop, `i -= 1`), collecting them, then
    reverses the list so they read in file order. `#!` (a shebang line) is not a comment for our purpose.
    Example: lines ["# list files", "# long format", "alias ll='ls -l'"], index 2  ->  "list files\nlong format".
    """
    found = []
    i = index - 1
    while i >= 0 and lines[i].lstrip().startswith("#") and not lines[i].startswith("#!"):
        found.append(lines[i].lstrip().lstrip("#").strip())
        i -= 1
    return "\n".join(reversed(found)).strip()


def read_text(path: Path) -> str | None:
    """The text of a file, or None when it cannot be read (the loaders turn None into a friendly problem sentence).

    errors="replace": a byte that is not valid UTF-8 becomes "?" instead of raising: a help list must not die on one odd file.
    """
    try:
        return Path(path).expanduser().read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def first_line(text: str) -> str:
    """Return the first line of `text` that is not blank, stripped; "" when there is none.

    Example:
        first_line("\n  hello  \nworld") -> "hello"
    """
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")


# --------------------------------------------------------------------------- #
# aliases
# --------------------------------------------------------------------------- #
# ---- topic 1: aliases -----------------------------------------------------------------------
# We ASK the shell (`zsh -ic alias`) because only the shell knows which aliases are really active (some come from
# plugins, not from your file). The comments you wrote above each alias are read separately from help.aliases_file.
def parse_alias_output(text: str) -> dict:
    """The output of `alias`:   ll='ls -la'   or   gs=git\\ status   ->  {"ll": "ls -la", ...}."""
    aliases = {}
    for line in text.splitlines():
        name, sep, value = line.partition("=")
        if not sep or not name.strip() or " " in name.strip():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        aliases[name.strip()] = value.replace("'\\''", "'")  # zsh writes a ' inside quotes as '\''
    return aliases


# Matches a definition line such as:  alias ll='ls -la'   or   alias -g G='| grep'   (group 1 = the name).
ALIAS_DEFINITION = re.compile(r"^\s*alias\s+(?:-\w+\s+)?([^=\s]+)=")


def alias_rows(config, runner) -> tuple:
    """Loader of the "aliases" topic: one Row per shell alias that is really active.

    Args:
        config: the loaded Config; help_aliases_file is the file whose comments above each alias are shown.
        runner: function that runs a command list and returns an object with returncode/stdout/stderr
            (the real one wraps subprocess; tests pass a fake).

    Returns:
        (rows, problem): rows is a list of Row sorted by alias name; problem is "" when all is well,
        otherwise a sentence saying why the list is empty (zsh missing, command failed, no aliases).

    Side effects:
        runs `zsh -ic alias` (starts an interactive shell, about 1 second) and reads help_aliases_file.
    """
    try:
        done = runner(["zsh", "-ic", "alias"])
    except FileNotFoundError:
        return [], "zsh was not found"
    if done.returncode != 0 and not (done.stdout or "").strip():
        return [], f"`zsh -ic alias` failed: {(done.stderr or '').strip() or done.returncode}"
    comments = {}
    text = read_text(config.help_aliases_file)
    if text:
        lines = text.splitlines()
        for i, line in enumerate(lines):
            m = ALIAS_DEFINITION.match(line)
            if m:
                comments[m.group(1)] = comment_above(lines, i)
    rows = []
    for name, value in sorted(parse_alias_output(done.stdout or "").items()):
        note = comments.get(name, "")
        detail = f"alias {name}='{value}'" + (f"\n\n{note}" if note else "") + f"\n\nSee its definition in a terminal:  type {name}"
        rows.append(Row(name, name, value + (f"   # {first_line(note)}" if note else ""), detail, name))
    return rows, "no aliases found (is ~/.zshrc printing something that breaks `zsh -ic alias`?)" if not rows else ""


# --------------------------------------------------------------------------- #
# functions
# --------------------------------------------------------------------------- #
# Matches the first line of a shell function:  name() {   or   function name {   (group 1 = name; names starting with _ are skipped later)
FUNCTION_START = re.compile(r"^(?:function\s+)?([A-Za-z0-9][\w.:+-]*)\s*(?:\(\s*\))?\s*\{\s*(?:#.*)?$")


def function_blocks(text: str) -> list:
    """[(name, comment, source)] for the functions defined at the left margin of a shell file.

    A function starts at `name() {` (or `function name {`) and ends where its braces balance. Counting
    braces is not a real parser (a brace inside a string fools it) but it is right for ordinary scripts.
    """
    lines = text.splitlines()
    found, i = [], 0
    while i < len(lines):
        m = FUNCTION_START.match(lines[i])
        if not m or m.group(1).startswith("_"):  # _private helpers are left out
            i += 1
            continue
        depth, j = 0, i
        while j < len(lines):
            depth += lines[j].count("{") - lines[j].count("}")
            if depth <= 0:
                break
            j += 1
        found.append((m.group(1), comment_above(lines, i), "\n".join(lines[i : j + 1])))
        i = j + 1
    return found


# function_rows: read the file as TEXT (no shell needed), cut it into function blocks, summarise each by its comment (or its
# first code line). `sorted(rows, key=lambda r: r.title)` alphabetical.
def function_rows(config, runner) -> tuple:
    """Loader of the "functions" topic: one Row per shell function found in help_functions_file.

    Args:
        config: the loaded Config (help_functions_file is the shell file to read).
        runner: unused here (the file is read as text, no shell is started); kept so all loaders look alike.

    Returns:
        (rows, problem): rows sorted by function name; problem is "" or a sentence (file missing / no functions).

    Side effects:
        reads one file.
    """
    text = read_text(config.help_functions_file)
    if text is None:
        return [], f"file not found: {config.help_functions_file} (help.functions_file)"
    rows = []
    for name, comment, source in function_blocks(text):
        summary = first_line(comment) or first_line("\n".join(source.splitlines()[1:]))
        detail = (comment + "\n\n" if comment else "") + source
        rows.append(Row(name, name, summary, detail, name))
    return sorted(rows, key=lambda r: r.title), "no functions found in the file" if not rows else ""


# --------------------------------------------------------------------------- #
# aerospace
# --------------------------------------------------------------------------- #
# aerospace_rows: AeroSpace's config is TOML, a settings format Python 3.11+ reads with `tomllib` (standard library).
# It becomes nested dicts: data["mode"]["main"]["binding"] = {"alt-h": "focus left", ...}. We list every binding and
# every [[on-window-detected]] rule. `x or {}` guards against a section that exists but is empty (None).
def aerospace_rows(config, runner) -> tuple:
    """Loader of the "aerospace" topic: one Row per key binding and per window rule of the AeroSpace TOML file.

    Args:
        config: the loaded Config (help_aerospace_config is the aerospace.toml path).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, problem): rows keep the file order (mode by mode, then the rules); problem is "" or a sentence
        (Python older than 3.11, file missing, unreadable TOML, no bindings).

    Side effects:
        reads one file.
    """
    path = Path(config.help_aerospace_config).expanduser()
    if tomllib is None:
        return [], "needs Python 3.11 or newer (tomllib)"
    if not path.exists():
        return [], f"file not found: {path} (help.aerospace_config)"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return [], f"cannot read {path}: {exc}"
    rows = []
    for mode, body in data.get("mode", {}).items():
        for key, action in (body.get("binding", {}) or {}).items():
            action = " ; ".join(action) if isinstance(action, list) else str(action)
            rows.append(Row(f"{mode}:{key}", key, action, f"mode: {mode}\nkey: {key}\naction: {action}", f"{key}  ->  {action}"))
    for n, rule in enumerate(data.get("on-window-detected", []) or []):
        when = ", ".join(f"{k}={v}" for k, v in rule.items() if k.startswith("if"))
        run = rule.get("run", "")
        run = " ; ".join(run) if isinstance(run, list) else str(run)
        rows.append(Row(f"rule{n}", f"rule: {when or '(any window)'}", run, f"when a window is detected\n{when}\nrun: {run}", run))
    return rows, "no key bindings found in the file" if not rows else ""


# --------------------------------------------------------------------------- #
# espanso
# --------------------------------------------------------------------------- #
def espanso_rows(config, runner) -> tuple:
    """Loader of the "espanso" topic: one Row per text-expander snippet (trigger -> text).

    Args:
        config: the loaded Config (expander_enabled, expander_folder, expander_strip_cursor).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, problem): rows sorted by trigger; problem is "" or a sentence (expander not configured,
        PyYAML missing, no snippets).

    Side effects:
        reads the YAML files in the expander folder (through myexpander.load_snippets).
    """
    from myexpander import load_snippets

    if not config.expander_enabled:
        return [], "expander.folder is not set in the configuration"
    scan = load_snippets(config.expander_folder, config.expander_strip_cursor)
    if scan.missing_yaml:
        return [], "PyYAML is not installed: .venv/bin/pip install pyyaml"
    rows = [
        Row(s.trigger, s.trigger, first_line(s.text), f"trigger: {s.trigger}\nfile: {s.source}\n\n{s.text}", s.text)
        for s in sorted(scan.snippets, key=lambda s: s.trigger)
    ]
    return rows, f"no snippets found in {config.expander_folder}" if not rows else ""


# --------------------------------------------------------------------------- #
# skills
# --------------------------------------------------------------------------- #
# A "front matter" is the block between two --- lines at the TOP of a Markdown file (name:, description:). re.S lets `.`
# match newlines so the pattern can span several lines; `\A` = the very start of the text.
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---(?:\s|\Z)", re.S)


def skill_info(text: str, fallback: str) -> tuple:
    """(name, description) from the front matter of a SKILL.md. Uses PyYAML if it is there, else a simple reading."""
    m = FRONT_MATTER.match(text)
    if not m:
        return fallback, ""
    from myexpander import yaml_loader

    loader = yaml_loader()
    if loader:
        try:
            meta = loader(m.group(1)) or {}
            return str(meta.get("name", fallback)), " ".join(str(meta.get("description", "")).split())
        except Exception:  # noqa: BLE001  (a broken front matter must not hide the other skills)
            pass
    name = re.search(r"^name:\s*(.+)$", m.group(1), re.M)
    description = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
    return (name.group(1).strip() if name else fallback), (description.group(1).strip() if description else "")


def skill_rows(config, runner) -> tuple:
    """Loader of the "skills" topic: one Row per SKILL.md found under help_skills_folder (name + description).

    Args:
        config: the loaded Config (help_skills_folder).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, problem): rows sorted by file path; problem is "" or a sentence (folder missing / no SKILL.md).

    Side effects:
        reads every SKILL.md below the folder (recursive).
    """
    root = Path(config.help_skills_folder).expanduser()
    if not root.is_dir():
        return [], f"folder not found: {root} (help.skills_folder)"
    rows = []
    for path in sorted(root.rglob("SKILL.md")):
        name, description = skill_info(path.read_text(encoding="utf-8", errors="replace"), path.parent.name)
        rows.append(Row(str(path), name, description, f"{name}\n\n{description}\n\n{path.parent}", name))
    return rows, f"no SKILL.md files under {root}" if not rows else ""


# --------------------------------------------------------------------------- #
# keys: the sec_<name>() cheat sheets of help.sh
# --------------------------------------------------------------------------- #
# The "keys" topic reads YOUR cheat sheets: shell functions named sec_<name>() { echo "..." ... } in help.sh.
# SECTION grabs name and body (re.S: . matches newlines; re.M: ^ and $ match at every line). ECHO_LINE unwraps  echo "text";
# ANSI removes terminal colour codes (\033[1;31m ...) so the text is readable in the launcher.
SECTION = re.compile(r"^sec_(?P<name>\w+)\s*\(\)\s*\{(?P<body>.*?)^\}", re.S | re.M)
ECHO_LINE = re.compile(r"""^\s*(?:echo|printf)(?:\s+-\w+)*\s+(['"])(?P<text>.*)\1\s*$""")
ANSI = re.compile(r"(\\033|\\e|\\x1b)\[[0-9;]*m|\x1b\[[0-9;]*m")


def clean_shell_text(body: str) -> str:
    """The text of a cheat sheet written with echo/printf: remove the commands, quotes and colour codes."""
    lines = []
    for line in body.strip("\n").splitlines():
        m = ECHO_LINE.match(line)
        lines.append(ANSI.sub("", m.group("text") if m else line.strip()))
    return "\n".join(lines).strip()


def keys_rows(config, runner) -> tuple:
    """Loader of the "keys" topic: one Row per sec_<name>() cheat sheet found in the help script.

    Args:
        config: the loaded Config (help_script is the help.sh path).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, problem): rows in file order, the body cleaned by clean_shell_text(); problem is "" or a sentence
        (file missing / no sec_ functions).

    Side effects:
        reads one file.
    """
    text = read_text(config.help_script)
    if text is None:
        return [], f"file not found: {config.help_script} (help.help_script)"
    rows = []
    for m in SECTION.finditer(text):
        body = clean_shell_text(m.group("body"))
        rows.append(Row(m.group("name"), m.group("name"), first_line(body), body, body))
    return rows, "no sec_<name>() functions found in the file" if not rows else ""


# --------------------------------------------------------------------------- #
# scripts
# --------------------------------------------------------------------------- #
def script_summary(text: str) -> str:
    """The first comment (or docstring) line after the shebang: what the author wrote to remember it."""
    for line in text.splitlines()[:30]:
        stripped = line.strip().lstrip("#").strip().strip('"').strip("'").strip()
        if not stripped or line.startswith("#!") or stripped.startswith(("-*-", "coding", "shellcheck", "set ", "from __future__")):
            continue
        if line.strip().startswith(("#", '"""', "'''", '"', "'")):
            return stripped
        break
    return ""


def script_rows(config, runner) -> tuple:
    """Loader of the "scripts" topic: one Row per file in help_scripts_folder (not recursive).

    Args:
        config: the loaded Config (help_scripts_folder).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, problem): rows sorted by file name; hidden files, sub-folders, unreadable and binary files are
        skipped. The detail is the path plus the first 40 lines; Enter copies the path. problem is "" or a
        sentence (folder missing / no files).

    Side effects:
        reads every file of the folder.
    """
    root = Path(config.help_scripts_folder).expanduser()
    if not root.is_dir():
        return [], f"folder not found: {root} (help.scripts_folder)"
    rows = []
    for path in sorted(root.iterdir()):
        if path.name.startswith(".") or not path.is_file():
            continue
        text = read_text(path)
        if text is None or "\0" in text[:200]:  # unreadable or a binary file
            continue
        head = "\n".join(text.splitlines()[:40])
        rows.append(Row(path.name, path.name, script_summary(text), f"{path}\n\n{head}", str(path)))
    return rows, f"no files in {root}" if not rows else ""


# --------------------------------------------------------------------------- #
# system
# --------------------------------------------------------------------------- #
# `_out` runs ONE command through the injected runner and returns its text, or "not installed" / "unknown". It is what
# makes system_rows testable: the test's fake runner answers `sw_vers`, `uname`, ... with canned text.
def _out(runner, command) -> str:
    """Run `command` through `runner` and return its trimmed output.

    Returns:
        the stdout text; "not installed" when the program does not exist; "unknown" when it failed
        (non-zero exit) or printed nothing.

    Side effects:
        runs the command.
    """
    try:
        done = runner(command)
    except FileNotFoundError:
        return "not installed"
    return ((done.stdout or "").strip() if done.returncode == 0 else "") or "unknown"


def system_rows(config, runner) -> tuple:
    """Loader of the "system" topic: a few facts about this Mac (macOS, CPU, memory, free disk, zsh, AeroSpace, Python).

    Args:
        config: the loaded Config (not used).
        runner: runs the small commands (sysctl, sw_vers, uname, zsh --version, aerospace --version).

    Returns:
        (rows, ""): always no problem; a missing program shows "not installed" as its value.

    Side effects:
        runs those commands and reads the free space of "/".
    """
    memory = _out(runner, ["sysctl", "-n", "hw.memsize"])
    ram = f"{int(memory) / 1024**3:.1f} GB" if memory.isdigit() else memory
    free = shutil.disk_usage("/").free / 1024**3
    facts = [
        ("macOS", _out(runner, ["sw_vers", "-productVersion"])),
        ("Architecture", _out(runner, ["uname", "-m"])),
        ("Memory", ram),
        ("Disk free", f"{free:.1f} GB"),
        ("zsh", _out(runner, ["zsh", "--version"])),
        ("AeroSpace", _out(runner, ["aerospace", "--version"])),
        ("Python (launcher)", f"{sys.version.split()[0]}  {sys.executable}"),
    ]
    return [Row(n, n, v, f"{n}: {v}", v) for n, v in facts], ""


# --------------------------------------------------------------------------- #
# launcher: what mylauncher itself understands (built from the configuration)
# --------------------------------------------------------------------------- #
def launcher_rows(config, runner) -> tuple:
    """Every command, with its launcher word and its terminal twin (the list is cli/mycatalog.py)."""
    import mycatalog

    rows = [Row("hotkey", "hotkey", "+".join(config.hotkey_modifiers) + "+" + config.hotkey_key, "Shows or hides the window.", "")]
    for e in mycatalog.entries(config):
        title = e.word or "terminal"
        twin = f"   ⌨ {e.cli.removeprefix('CLI: ').split('  ·  ')[0].strip()}" if e.cli else "   (launcher only)"
        lines = [e.summary, ""]
        lines += ["In the launcher window (GUI):", f"  {e.launcher.removeprefix('GUI: ')}" if e.launcher else "  (not available in the launcher: use the terminal)"]
        lines += ["In a terminal (CLI, `ml ...`):", f"  {e.cli.removeprefix('CLI: ')}" if e.cli else "  (not available in the terminal: use the launcher)"]
        if mycatalog.example_of(e.word):
            lines += ["", "Example:", f"  {mycatalog.example_of(e.word)}"]
        if e.text:
            lines += ["", e.text]
        if e.section:
            lines += ["", f"Settings: the `{e.section}` section of conf/myconfiguration.json"]
        rows.append(Row(f"cmd:{title}", title, e.summary + twin, "\n".join(lines), e.cli.removeprefix("CLI: ").split("  ·  ")[0].strip() if e.cli else ""))
    for link in config.quicklinks:
        rows.append(Row(f"link:{link.keyword}", link.keyword, f"web search: {link.title}", f"{link.keyword} <text>   opens {link.url}", ""))
    for key, what in (("↓ ↑", "move"), ("Tab", "complete"), ("Enter", "do / open details"), ("Esc", "back / close")):
        rows.append(Row(f"key:{key}", key, what, what, ""))
    return rows, ""


# --------------------------------------------------------------------------- #
# screenshot (the shortcuts of macOS: a fixed list, because they are the SYSTEM's, not yours)
# --------------------------------------------------------------------------- #
SHORTCUTS = (
    ("⇧⌘3", "Whole screen, saved as a file", "Shift + Command + 3.\nHold Control as well (⌃⇧⌘3) to copy it to the clipboard instead of saving a file."),
    ("⇧⌘4", "A region (drag a rectangle)", "Shift + Command + 4, then drag the crosshair over the area.\nEsc cancels. While dragging: Space moves the area, Shift locks one side, Option resizes from the centre.\nControl as well (⌃⇧⌘4) copies to the clipboard."),
    ("⇧⌘4 then Space", "One window", "Shift + Command + 4, press Space (the cross becomes a camera), click the window.\nHold Option while clicking to leave out the window's shadow."),
    ("⇧⌘5", "The screenshot toolbar", "Shift + Command + 5 opens the toolbar: whole screen, window, region, screen recording, a timer, and Options (where to save, show the pointer...)."),
    ("Esc", "Cancel", "Escape cancels a capture you started."),
)


def screenshot_rows(config, runner) -> tuple:
    """Loader of the "screenshot" topic: the two launcher commands, the macOS shortcuts and the permission hint.

    Args:
        config: the loaded Config (screenshot_dir, screenshot_clipboard, screenshot_delay); they tell where the
            picture will go ("auto" = where macOS saves, normally the Desktop).
        runner: unused (kept so all loaders look alike).

    Returns:
        (rows, ""): always no problem.

    Side effects:
        none.
    """
    where = "the place macOS uses (Desktop unless you changed it)" if config.screenshot_dir == "auto" else config.screenshot_dir
    target = "the clipboard" if config.screenshot_clipboard else where
    rows = [
        Row("full", "screenshot full_screen", f"launcher: the whole screen after {config.screenshot_delay} s", f"Type  screenshot full_screen  and press Enter.\nThe window hides, {config.screenshot_delay} s later the whole screen is captured -> {target}.\nSame as ⇧⌘3.", ""),
        Row("region", "screenshot region", "launcher: drag to choose an area", f"Type  screenshot region  and press Enter.\nThe cross appears: drag over the area (Esc cancels) -> {target}.\nSame as ⇧⌘4.", ""),
    ]
    rows += [Row(f"key:{key}", key, what, f"{key}   {what}\n\n{text}", "") for key, what, text in SHORTCUTS]
    rows.append(Row("perm", "first time: permission", "System Settings > Privacy & Security > Screen Recording",
                    "The launcher takes the picture with the macOS program `screencapture`. The first time, macOS may ask to allow Screen Recording for python:\nSystem Settings > Privacy & Security > Screen & System Audio Recording > add the python path that setup.sh printed.\nThe keyboard shortcuts above need no permission.", ""))
    return rows, ""


def about_rows(config, runner) -> tuple:
    """What is running right now: the first thing to send when something does not work."""
    import myversion
    from myconfig import find_config_path
    from mynotify import resolve

    count, fp = myversion.fingerprint()
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    try:
        config_path = str(find_config_path(None))
    except Exception as exc:  # noqa: BLE001 - about must always answer
        config_path = f"(not found: {exc})"
    git = _out(runner, ["git", "-C", str(myversion.ROOT), "rev-parse", "--short", "HEAD"])
    git = "" if git in ("unknown", "not installed") else git
    dirty = _out(runner, ["git", "-C", str(myversion.ROOT), "status", "--porcelain"]) if git else ""
    dirty = "" if dirty in ("unknown", "not installed") else dirty
    facts = [
        ("Version", f"{myversion.VERSION} ({myversion.STEP}, built {myversion.BUILT})"),
        ("Files", f"{count} Python files, fingerprint {fp}  (the same fingerprint = the same files)"),
        ("Project folder", str(myversion.ROOT)),
        ("Python", f"{sys.version.split()[0]} at {sys.executable}" + ("  (virtual environment)" if in_venv else "  (NOT a virtual environment)")),
        ("Configuration", config_path),
        ("Hotkey", "+".join((*config.hotkey_modifiers, config.hotkey_key)) if hasattr(config, "hotkey_modifiers") else "?"),
        ("Notifications", f"{resolve(config.notify_method)[0]} (setting: {config.notify_method})"),
        ("Ollama", f"{config.ollama_model} at {config.ollama_host}; prompts: {config.ollama_prompts}" + ("" if Path(config.ollama_prompts).exists() else "  (FILE MISSING)")),
        ("Weather", f"{config.weather_location or 'here'}, format {config.weather_format}"),
        ("Timer", f"{config.timer_sound} x{config.timer_repeat}"),
        ("AeroSpace", "on" if config.aerospace_enabled else "off"),
        ("Secret file", str(config.secret_file)),
        ("Log folder", str(config.execute_log_dir.parent)),
    ]
    if git:
        facts.insert(1, ("Git", f"{git}" + (f", {len(dirty.splitlines())} changed file(s)" if dirty else ", clean")))
    everything = "\n".join(f"{name:<15}{value}" for name, value in facts)
    rows = [Row("all", "all (copy it for a bug report)", f"{myversion.VERSION}, fingerprint {fp}, Python {sys.version.split()[0]}", everything, everything)]
    rows += [Row(name, name, value, f"{name}: {value}", value) for name, value in facts]
    return rows, ""


# THE PHONE BOOK of topics (same idea as ACTIONS in myactions.py): topic name -> loader function.
LOADERS = {
    "aliases": alias_rows, "functions": function_rows, "aerospace": aerospace_rows, "espanso": espanso_rows,
    "skills": skill_rows, "keys": keys_rows, "scripts": script_rows, "system": system_rows, "launcher": launcher_rows, "screenshot": screenshot_rows, "about": about_rows,
}


# --------------------------------------------------------------------------- #
# the cache for the slow topics
# --------------------------------------------------------------------------- #
# The cache: `zsh -ic alias` takes ~1 s (it starts a whole interactive shell). So the rows of the slow topics (CACHED) are
# stored in a JSON file with the time they were made, and reused for help.cache_seconds. `ml help --refresh` ignores it.
# `asdict(row)` (dataclasses) turns a Row into a dict; `Row(**r)` rebuilds it (** unpacks the dict into keyword arguments).
def _cache_load(config) -> dict:
    """Read the whole help cache file (help_cache_file) as a dict {topic: {"time": .., "rows": [..]}}.

    Returns:
        the dict, or {} when the file is missing, is not valid JSON or does not hold a JSON object.
    """
    try:
        data = json.loads(Path(config.help_cache_file).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _cache_store(config, topic: str, rows: list) -> None:
    """Save the rows of one topic, with the current time, into the help cache file.

    Args:
        config: the loaded Config (help_cache_file is the path).
        topic: the topic name, e.g. "aliases".
        rows: list of Row to remember.

    Side effects:
        rewrites help_cache_file (written to a .tmp file first, then renamed, so it is never half written).
        A write error is ignored on purpose: the cache only makes things faster.
    """
    data = _cache_load(config)
    data[topic] = {"time": time.time(), "rows": [asdict(r) for r in rows]}
    path = Path(config.help_cache_file)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, path)  # atomic: a crash never leaves half a file
    except OSError:
        pass  # a cache that cannot be written only makes the next answer slower


def load_rows(config, topic: str, runner, refresh: bool = False) -> tuple:
    """(rows, problem) of a topic. `problem` is empty when all is well.

    The decision: topic is slow AND caching is on AND not --refresh AND a young enough entry exists -> return it.
    Otherwise run the loader, and store the rows if there are any. `except TypeError: pass` = "the cache has an old
    format (a field was added): ignore it and rebuild" - a cache must never be a source of errors.
    """
    use_cache = topic in CACHED and config.help_cache_seconds > 0
    if use_cache and not refresh:
        entry = _cache_load(config).get(topic)
        if entry and time.time() - entry.get("time", 0) < config.help_cache_seconds:
            try:
                return [Row(**r) for r in entry["rows"]], ""
            except TypeError:
                pass
    rows, problem = LOADERS[topic](config, runner)
    if use_cache and rows:
        _cache_store(config, topic, rows)
    return rows, problem


# --------------------------------------------------------------------------- #
# rows -> launcher items, and the search
# --------------------------------------------------------------------------- #
# Part 5: from Rows to what the window shows. A help row's action is `copy_snippet`: Enter copies its text (the window first
# shows the `detail` pane). The `keywords` are the subtitle and the first 400 characters of the detail, so you can find a
# row by words that are INSIDE its text, not only in its title.
def row_item(config, topic: str, row: Row) -> Item:
    """Turn a help Row into the Item the launcher window shows.

    Args:
        config: the loaded Config (help_word is used for the Tab completion text).
        topic: topic name; it picks the icon and the badge from TOPICS.
        row: the Row to wrap.

    Returns:
        an Item of kind "help" whose action is copy_snippet (Enter copies row.target, or the detail when the
        target is empty). The search keywords are the subtitle and the start of the detail.
    """
    icon, _, label = TOPICS[topic]
    return Item(
        id=f"help:{topic}:{row.uid}", title=row.title, kind="help", action="copy_snippet", target=row.target or row.detail,
        complete=f"{config.help_word} {topic} {row.title}",  # Tab keeps "help <topic>" and adds the row's name
        keywords=tuple(k for k in (row.subtitle[:120], " ".join(row.detail.split())[:400]) if k), subtitle=row.subtitle, icon=icon, badge=label, detail=row.detail,
    )


def topic_items(config) -> list:
    """Return one Item per help topic (what `help` alone shows); Enter or Tab fills in `help <topic> `."""
    return [
        Item(id=f"helptopic:{name}", title=name, kind="prefix", action="prefix_hint", complete=f"{config.help_word} {name} ",
             subtitle=what, icon=icon, badge="Topic")
        for name, (icon, what, _label) in TOPICS.items()
    ]


def problem_item(config, topic: str, problem: str) -> Item:
    """Return the single "Nothing to show" Item used when a topic has no rows.

    Args:
        config: the loaded Config (help_word is used for the Tab completion text).
        topic: the topic that came back empty.
        problem: the sentence the loader gave to explain why; it becomes the subtitle so the user knows what to fix.
    """
    return Item(id=f"info:help:{topic}", title=f"Nothing to show for “{topic}”", kind="prefix", action="prefix_hint",
                complete=f"{config.help_word} ", subtitle=problem, icon="⚠️", badge="Fix")


# parse_help_query splits what was typed with a REGULAR EXPRESSION made of three optional parts: the first word (`help`),
# a second word (the topic or a command), then the rest. (\s* = spaces, \S+ = a run of non-space characters.) It returns
# (topic, filter text, how many characters to colour). `help timer` is special: a command word shows ITS row of `help launcher`.
def parse_help_query(config, query: str) -> tuple:
    """"help zsh_alias ll" -> ("aliases", "ll", end) ; "help al" -> ("", "al", end_of_word).

    `end` = how many characters at the start of the query are the recognised command (to colour them).
    """
    m = re.match(r"^(\s*\S+)(?:(\s+)(\S+))?(?:\s+(.*))?$", query)
    if not m:
        return "", "", 0
    word_end = len(m.group(1))
    second, rest = m.group(3) or "", (m.group(4) or "").strip()
    topic = resolve_topic(second) if second else ""
    if not topic and second:
        import mycatalog

        if second.lower() in mycatalog.words(config):  # "help timer": the row of that command
            word = second.lower().replace("-", "_")
            word = {"daily": "briefing", "daily_briefing": "briefing"}.get(word, word)
            return "launcher", word, word_end + len(m.group(2)) + len(second)
    if topic:
        return topic, rest, word_end + len(m.group(2)) + len(second)
    return "", " ".join(part for part in (second, rest) if part), word_end


def help_search(config, query: str, runner, refresh: bool = False, **options) -> list:
    """The rows to show for what was typed after `help`: the topics, or the rows of one topic filtered by the rest.

    `**options` collects extra keyword arguments (ignore_accents, fuzzy...) and passes them on to rank().
    `choose` is a function defined INSIDE help_search so it can see `rest` and `limit` without taking them as parameters.
    """
    topic, rest, _ = parse_help_query(config, query)
    limit = config.max_browse_results

    def choose(items):
        """Return Match objects for `items`: in their own order when nothing was typed, else ranked by the text."""
        if not rest.strip():  # nothing to filter by: keep OUR order (topics as listed, bindings as in the file)
            return [Match(item, 100) for item in items[:limit]]
        # No "letters in order" matches: against a long text they would match almost anything.
        return rank(items, rest, limit, **{**options, "fuzzy": False})

    if not topic:  # "help" or "help al": the topics, filtered by what is typed
        return choose(topic_items(config))
    rows, problem = load_rows(config, topic, runner, refresh)
    if not rows:
        return [Match(problem_item(config, topic, problem), 100)]
    return choose([row_item(config, topic, r) for r in rows])


def help_end(config, query: str) -> int:
    """How many characters of the query to colour (see parse_help_query)."""
    return parse_help_query(config, query)[2]
