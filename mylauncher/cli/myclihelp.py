"""
myclihelp.py - the FULL manual that `ml COMMAND -h` prints (Step 20.64), and the friendly error when a command is incomplete.

Why this exists
---------------
argparse (the standard library) prints a usage line and one short sentence per option. That is not enough for a command
with a dozen options. This module gives every `ml` command a real manual page:

    ml prayer -h          what the command does, EVERY option explained in detail, the same thing in the launcher window,
                          examples (each one is parsed by a test, so they cannot be wrong), exit codes, what it touches,
                          what it needs, and which document to read next.
    ml prayer             (incomplete) prints the error AND that same manual, exit code 2, so you never have to run it twice.
    ml -h                 the commands grouped by topic.

Where the words live
--------------------
The TEXTS are data, in the modules mymanual_*.py (one dict per command, see MANUAL below). This file is the machinery:

  Manual texts   MANUAL = {"prayer": {"what": ..., "args": {"--refresh": "..."}, "gui": {...}, "examples": [...], ...}}
  ManualFormatter  an argparse formatter that keeps the line breaks you wrote and wraps long lines to the terminal width.
  FriendlyParser   an ArgumentParser whose error() prints the manual of the command, not only one line.
  apply_manuals(parser)  after the parser is built: put the texts into every sub-command (description, option help, epilog).
  GROUPS         the commands grouped by topic for `ml -h`.

HOW TO ADD A COMMAND (or an option): add the argparse line in mylauncher.make_parser, then its text in the right mymanual_*.py.
tests/test_clihelp.py FAILS until every command and every option has a text and every example parses: nothing can be forgotten.

Keys used in a manual dict (all optional except what and args):
  what      the long explanation (several paragraphs, use blank lines). Say WHAT it does, WHY you would use it, what it changes.
  args      {"--option" or "positional": "full explanation"}   one entry for EVERY option and positional word of the command.
  gui       {"--option" or "positional": "what to type in the launcher window instead"}; "" or missing = terminal only.
  gui_note  how the whole command is used in the launcher window (the words to type).
  examples  [("ml command ...", "what you will see / why")]   every one starts with `ml ` and is parsed by the tests.
  exits     the exit codes (0 fine, 1 problem, 2 wrong use ... as this command really uses them).
  touches   what it reads, writes or starts (files, Keychain, network, Docker, browser...).
  needs     what must be installed or running first.
  see       the documents to read next (docs/...).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
import textwrap

MANUAL: dict = {}  # filled by register(); see the mymanual_*.py modules

# The commands grouped for `ml -h` (a test checks that every command is in exactly one group).
GROUPS = [
    ("Find and run (the engine behind the launcher window)", ["search", "complete", "run", "list", "history"]),
    ("Secrets and passwords (macOS Keychain)", ["secret", "secret-set", "secret-notes", "copy-secrets", "unlock"]),
    ("Emoji", ["emoji", "emoji-add", "emoji-remove"]),
    ("Local and hosted AI (Ollama / OpenRouter)", ["explain", "deep-study", "describe-image", "explain-openrouter", "deep-study-openrouter", "describe-image-openrouter", "myollama", "quotes"]),
    ("Pictures", ["create-image", "find-image", "copy-image-topic"]),
    ("The daily prayer", ["prayer", "daily-gospel", "daily-gospel-image", "daily-gospel-post", "daily-gospel-facebook"]),
    ("Your website (Hugo)", ["check-website", "shrink-images", "fix-alt", "fix-front-matter", "fix-description", "check-links"]),
    ("Notes (Obsidian)", ["obsidian"]),
    ("Information and small tools", ["timer", "news", "daily-briefing", "shortcuts", "searx"]),
    ("Docker, Tor and containers", ["tor", "container"]),
    ("Move the project, keep it healthy", ["export", "import", "adopt-scripts", "config", "about", "doctor", "report", "crash", "notify-test", "espanso-config", "help"]),
]

COMMON_ARGS = {
    "--config": "Use another configuration file instead of the usual one (conf/myconfiguration.json, found by the program from where it runs). "
                "Useful to try a setting without touching your real file, e.g. a copy edited in /tmp.",
    "--json": "Write the answer as JSON (a list or an object) instead of readable text, so another program or script can read it. "
              "Commands that print lists or results honour it; commands that open windows, start models, post or copy things have nothing to print as JSON and ignore it.",
}
COMMON_GUI = {"--config": "the window always uses the usual configuration file (it is the same file).", "--json": "the window itself uses this internally; nothing to type."}


def tidy(text: str) -> str:
    """Remove the indentation the source file gave a triple-quoted text, and the blank lines around it."""
    return textwrap.dedent(text).strip("\n").rstrip()


def register(name: str, **manual) -> None:
    """Add the manual of one command (called by the mymanual_*.py modules at import time). Every text is tidied (dedented)."""
    for key in ("summary", "what", "gui_note", "exits", "touches", "needs", "see"):
        if key in manual:
            manual[key] = tidy(manual[key])
    manual["args"] = {k: tidy(v) for k, v in manual.get("args", {}).items()}
    manual["gui"] = {k: tidy(v) for k, v in manual.get("gui", {}).items()}
    MANUAL[name] = manual


def _is_list(lines: list) -> bool:
    """True when a block is a list or an indented layout (wrap each line on its own) and not a plain paragraph."""
    for line in lines:
        stripped = line.lstrip()
        if line[:1] in (" ", "\t") or stripped[:2] in ("* ", "- ") or re.match(r"\d+[.)] ", stripped):
            return True
    return False


def flow(text: str, width: int = 96, indent: str = "") -> str:
    """Wrap a manual text for the terminal.

    Blocks separated by a blank line are paragraphs: their lines are joined and wrapped again. A block that has indented lines,
    or lines starting with `* `, `- ` or `1. ` is a list: every line is wrapped on its own with a hanging indent.
    """
    blocks = []
    for block in text.split("\n\n"):
        lines = block.split("\n")
        if not _is_list(lines):
            blocks.append(textwrap.fill(" ".join(line.strip() for line in lines), width, initial_indent=indent, subsequent_indent=indent, break_on_hyphens=False))
            continue
        items = []  # (indent, text): an indented line that does not start a bullet continues the previous item
        for line in lines:
            lead = len(line) - len(line.lstrip())
            starts = line.lstrip()[:2] in ("* ", "- ") or re.match(r"\d+[.)] ", line.lstrip())
            if items and line.strip() and not starts and lead > items[-1][0]:
                items[-1] = (items[-1][0], items[-1][1] + " " + line.strip())
            else:
                items.append((lead, line.strip()))
        wrapped = []
        for lead, text in items:
            marker = 2 if text[:2] in ("* ", "- ") else (len(text.split(" ", 1)[0]) + 1 if re.match(r"\d+[.)] ", text) else 0)
            wrapped.append(textwrap.fill(text, width, initial_indent=indent + " " * lead, subsequent_indent=indent + " " * (lead + marker), break_on_hyphens=False) if text else "")
        blocks.append("\n".join(wrapped))
    return "\n\n".join(blocks)


def load_manuals() -> None:
    """Import every mymanual_* module once (they call register)."""
    if MANUAL:
        return
    import mymanual_engine  # noqa: F401 (find and run, secrets, emoji)
    import mymanual_ai  # noqa: F401
    import mymanual_images  # noqa: F401
    import mymanual_prayer  # noqa: F401
    import mymanual_website  # noqa: F401
    import mymanual_system  # noqa: F401


# ---------------------------------------------------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------------------------------------------------
def terminal_width() -> int:
    """How wide to print: the terminal width (COLUMNS or the real size), never below 80 and never above 110."""
    try:
        columns = int(os.environ.get("COLUMNS", "") or shutil.get_terminal_size((100, 24)).columns)
    except ValueError:
        columns = 100
    return max(80, min(columns, 110))


class ManualFormatter(argparse.RawDescriptionHelpFormatter):
    """Keeps the line breaks of descriptions/epilogs as written, and wraps option help line by line (so paragraphs stay paragraphs)."""

    def __init__(self, prog, indent_increment=2, max_help_position=26, width=None):
        """Same as the base class but with the terminal width and a roomy first column."""
        super().__init__(prog, indent_increment, max_help_position, width or terminal_width())

    def _split_lines(self, text, width):
        """Wrap every line of `text` separately; a blank line stays a blank line."""
        lines = []
        for paragraph in text.split("\n"):
            lines += textwrap.wrap(paragraph, width, break_on_hyphens=False) or [""]
        return lines

    def _get_help_string(self, action):
        """No automatic '(default: ...)': the manual says the default in words."""
        return action.help


class FriendlyParser(argparse.ArgumentParser):
    """An ArgumentParser that, when the command line is wrong or incomplete, prints the error AND the whole manual, then exits with code 2."""

    def __init__(self, *args, **kwargs):
        """Use the ManualFormatter unless told otherwise."""
        kwargs.setdefault("formatter_class", ManualFormatter)
        super().__init__(*args, **kwargs)

    def parse_args(self, args=None, namespace=None):
        """Like argparse, but an unknown option after a command (`ml check-website --nope`) reports the error with THAT command's manual, not the root's."""
        known, extra = self.parse_known_args(args, namespace)
        if extra:
            sub = next((a for a in self._actions if isinstance(a, argparse._SubParsersAction)), None)
            target = sub.choices.get(getattr(known, "command", None)) if sub else None
            (target or self).error("unrecognized arguments: " + " ".join(extra))
        return known

    def error(self, message):
        """Print `prog: error: message`, then the manual of this command (stderr) and exit 2. Nothing was done."""
        sys.stderr.write(f"{self.prog}: error: {message}\n\n")
        sys.stderr.write(("Nothing was done. Here are all the commands:" if self.prog == "ml" else "Nothing was done. Here is the manual of this command, so you do not have to run it again with -h:") + "\n\n")
        sys.stderr.write(self.format_help())
        self.exit(2)


# ---------------------------------------------------------------------------------------------------------------------
# Putting the texts into the parser
# ---------------------------------------------------------------------------------------------------------------------
def action_key(action) -> str:
    """The key used in a manual's args/gui: the long option ('--limit') or the positional's name ('query')."""
    if action.option_strings:
        longs = [o for o in action.option_strings if o.startswith("--")]
        return (longs or action.option_strings)[0]
    return action.dest


def real_actions(parser) -> list:
    """The actions of a parser that must be documented: everything but -h and hidden (argparse.SUPPRESS) ones."""
    return [a for a in parser._actions if not isinstance(a, argparse._HelpAction) and a.help != argparse.SUPPRESS]


def bullets(items) -> str:
    """A list of strings as '  * item' lines."""
    return "\n".join("  * " + item for item in items)


def epilog_of(name: str, manual: dict) -> str:
    """The sections after the options: launcher use, examples, exit codes, what it touches, what it needs, documents."""
    width = terminal_width() - 4
    parts = []
    if manual.get("gui_note"):
        parts.append("IN THE LAUNCHER WINDOW\n" + flow(manual["gui_note"], width, "  "))
    if manual.get("examples"):
        parts.append("EXAMPLES\n" + "\n\n".join(f"  {command}\n" + flow(why, width - 4, "      ") for command, why in manual["examples"]))
    for key, title in (("exits", "EXIT CODES"), ("touches", "WHAT IT READS, WRITES OR STARTS"), ("needs", "WHAT IT NEEDS"), ("see", "READ NEXT")):
        if manual.get(key):
            parts.append(f"{title}\n" + flow(manual[key], width, "  "))
    parts.append(flow("This manual is `ml " + name + " -h`. All commands: `ml -h`. The same topic inside the launcher window: type `help " + name.replace("-", "_") + "`.", width))
    return "\n\n".join(parts)


def apply_manuals(parser) -> None:
    """Fill every sub-command of `parser` with its manual: long description, detailed option help (with the launcher equivalent) and the epilog."""
    load_manuals()
    sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    done = set()
    for choice, sp in sub.choices.items():
        if id(sp) in done:
            continue
        done.add(id(sp))
        names = [n for n, p in sub.choices.items() if p is sp]
        name = names[0]
        manual = MANUAL.get(name)
        if manual is None:
            continue
        sp.formatter_class = ManualFormatter
        sp.description = flow(manual["what"], terminal_width() - 2)
        sp.epilog = epilog_of(name, manual)
        if len(names) > 1:
            sp.description += "\n\nOther spellings that work: " + ", ".join(n for n in names[1:])
        for action in real_actions(sp):
            key = action_key(action)
            text = manual["args"].get(key) or COMMON_ARGS.get(key)
            if not text:
                continue
            gui = manual.get("gui", {}).get(key)
            if gui is None:
                gui = COMMON_GUI.get(key, "")
            action.help = text + "\nLauncher window: " + (gui if gui else "not available (terminal only).")
    parser.description = "mylauncher: a Raycast/Alfred-like launcher. `ml` is its command line: the same engine as the window, usable in a terminal and in scripts."
    parser.epilog = overview_epilog()
    sub._choices_actions = []  # the flat list of argparse is replaced by the grouped one in the epilog
    parser.formatter_class = ManualFormatter


def overview_epilog() -> str:
    """The grouped list of commands shown by `ml -h`."""
    load_manuals()
    lines = ["COMMANDS BY TOPIC   (every one has a full manual:  ml COMMAND -h)"]
    for title, names in GROUPS:
        lines.append("")
        lines.append(title)
        for name in names:
            summary = MANUAL.get(name, {}).get("summary", "")
            lines.append(f"  {name:<26}{summary}")
    lines += ["", "In every command:  -h / --help  this manual;  --config FILE  another settings file;  --json  answer for programs.",
              "Incomplete or wrong command lines print the manual of that command (exit code 2) instead of a one-line error.",
              "Documents: docs/cli-help.md (how to read these manuals), docs/use_cli.md (all commands by topic), docs/README.md (the index)."]
    return "\n".join(lines)
