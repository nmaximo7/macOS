"""
myengine.py - how the window talks to the engine in cli/.

The window never searches or runs anything by itself. For each thing it needs, it starts the
command line program as a separate process, exactly as you would type it in Terminal:

    python3 cli/mylauncher.py search obs --json          -> suggestions
    python3 cli/mylauncher.py run --id app:Obsidian --yes --json   -> do it

and reads the JSON that comes back. This is the "clear separation" rule of the project: you can
always reproduce what the window does by typing the same line in Terminal.

The `runner` argument (default: subprocess.run) can be replaced in tests by a fake one.

GUIDED TOUR: this is the SMALLEST and MOST IMPORTANT file of app/. It is the whole "connection" between the skin (the window) and the engine (cli/).
  Engine._call   builds the command line as a LIST of words, runs it as a separate process, and decodes the JSON from its standard output.
  Engine.search  `search --json -- TEXT`  -> {"query", "completion", "results": [...], "mode", "highlight"}
  Engine.run     `run --json --id ID --yes [--text=T] [--force]` -> RunResult(ok, message, needs_force)
  RunResult      a frozen dataclass (an immutable record, like Item in chapter 1). EngineError: our own error for "could not talk to the engine".
WHY A SEPARATE PROCESS FOR EVERY KEYSTROKE? Because it keeps the two halves honest: the window cannot "cheat" by calling engine code directly, so everything the
window can do you can also type in Terminal (and test there). The price is about a tenth of a second of Python start-up, which is why the engine's start-up
is kept light. The 15-second TIMEOUT protects the window: a stuck engine becomes an error row, not a frozen launcher.
Try it:   python3 cli/mylauncher.py search --json -- obs | head -c 400     (exactly what the window reads)
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

CLI_SCRIPT = Path(__file__).resolve().parent.parent / "cli" / "mylauncher.py"
TIMEOUT = 15  # seconds; a launcher that hangs is worse than one that says "error"


@dataclass(frozen=True)
class RunResult:
    """What came back from `run`: did it work, a sentence, and "needs_force" (an app did not quit: ask the user)."""

    ok: bool
    message: str
    needs_force: bool = False


class EngineError(Exception):
    """The engine could not be started or answered something we cannot understand."""


class Engine:
    """The window's connection to the engine: each question is a run of `mylauncher.py <subcommand> --json`.

    How to use: `Engine(config_path)`; the methods (search, run...) return dictionaries decoded from the JSON the command prints. Running
    the engine as a separate process keeps the window simple and lets the same code serve the terminal.
    """
    def __init__(self, config_path=None, runner=subprocess.run, python=None, script=CLI_SCRIPT):
        """Create the engine client.

        Args:
            config_path: another myconfiguration.json (None = the default). runner: how to run commands (tests pass a fake; default subprocess.run).
            python: the interpreter (default: the one running the window, so the same venv). script: the engine script (default cli/mylauncher.py).
        """
        self.config_path = config_path
        self.runner = runner
        self.python = python or sys.executable
        self.script = str(script)

    def _call(self, subcommand: str, *rest) -> dict:
        """Run `mylauncher.py <subcommand> --json [--config F] <rest>` and return the JSON as a dictionary."""
        # `self.python` is sys.executable: the SAME Python that runs the window also runs the engine (so the same venv and the same installed libraries).
        # The command is a list, never one string glued together: no shell is involved, so a typed text can never be interpreted as shell commands.
        command = [self.python, self.script, subcommand, "--json"]
        if self.config_path:
            command += ["--config", str(self.config_path)]
        command += rest
        try:
            # capture_output=True keeps stdout/stderr for us instead of printing them; text=True gives str instead of bytes; timeout kills a stuck process.
            done = self.runner(command, capture_output=True, text=True, timeout=TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise EngineError(f"cannot run the engine: {exc}") from None
        # Note: the engine uses exit code 1 for "no match" and still prints valid JSON, so we
        # read stdout whatever the exit code is, and only complain when it is not JSON.
        try:
            return json.loads(done.stdout)
        except json.JSONDecodeError:
            # `[-1:]` is a slice of the LAST line (or an empty list for no output): error messages put the useful part at the end.
            detail = (done.stderr or done.stdout or "no output").strip().splitlines()[-1:]
            raise EngineError(f"the engine answered something unexpected: {detail[0] if detail else ''}") from None

    def search(self, text: str) -> dict:
        """{"query": ..., "completion": ..., "results": [item dictionaries with a score]}"""
        # "--" = "everything after this is text, not an option": so typing "-x" cannot confuse the engine.
        data = self._call("search", *(["--", text] if text.strip() else []))
        if "error" in data:
            raise EngineError(data["error"])
        return data

    def run(self, item_id: str, text: str = "", force: bool = False) -> RunResult:
        """Do an item. The window has already asked for confirmation, hence --yes.

        `text` is what was typed in the search box: quicklinks and kill need it, because "the YouTube search
        for lofi" and "the running Ghostty" only exist for that text. `force` = force quit (see kill).
        """
        rest = ["--id", item_id, "--yes"]
        if text:
            rest.append(f"--text={text}")  # "--text=value" in ONE piece: text starting with "-" is safe
        if force:
            rest.append("--force")
        data = self._call("run", *rest)
        if "error" in data:
            return RunResult(False, data["error"])
        result = data["result"]
        return RunResult(result["ok"], result["message"], result.get("needs_force", False))
