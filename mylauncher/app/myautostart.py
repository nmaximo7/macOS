#!/usr/bin/env python3
"""
myautostart.py - start mylauncher automatically when you log in (a macOS "launch agent").

    app/mylauncher-autostart show        print the file and the commands, change nothing
    app/mylauncher-autostart install     write the agent and start it now (and at every login)
    app/mylauncher-autostart status      is it loaded? running? which process?
    app/mylauncher-autostart logs        the last lines of the log file
    app/mylauncher-autostart restart     stop and start it (after editing the configuration)
    app/mylauncher-autostart stop        stop it and keep it stopped until the next login (use before shutting down: see below)
    app/mylauncher-autostart uninstall   stop it and remove the agent
Option: --dry-run (install / uninstall / restart / stop: show, do nothing), --config FILE.

How it works. macOS has a program called launchd that starts and watches programs for you. You
describe a program in a small XML file (a "property list", .plist) saved in ~/Library/LaunchAgents/;
launchd reads that folder at login. We write that file (plistlib, from Python's standard library),
and talk to launchd with the command `launchctl`:

    launchctl bootstrap gui/<your user id> <file.plist>     load it (starts it, RunAtLoad)
    launchctl bootout   gui/<your user id>/<label>          unload it (stops it)
    launchctl print     gui/<your user id>/<label>          ask about it
    launchctl kickstart -k gui/<your user id>/<label>       restart it

"gui/<id>" = "the graphical session of this user": needed because we draw a window.

PERMISSIONS CHANGE when launchd starts us. Started from Ghostty, macOS credits the permissions
(Accessibility, Input Monitoring) to Ghostty. Started by launchd there is no terminal, so they
are checked against the Python program itself. `install` prints which file to add.

GUIDED TOUR: a program that EDITS THE SYSTEM, so it is written to be safe to look at first (`show`, `--dry-run`).
  plist_path / build_plist   WHAT to write: a launch-agent description as a Python dict. plistlib.dumps turns the dict into Apple's XML. One key per line, each
                             commented in the code; the three to remember: ProgramArguments (the command), RunAtLoad (start now and at login), KeepAlive.
  Autostart                  one class; every action returns a LIST OF LINES to print (so tests compare text and nothing is printed from inside).
                             domain / service / file / log_file are @property: computed names, never stored twice.
                             _launchctl is the ONLY method that runs a program; in --dry-run it returns "would run: ..." and runs nothing.
                             install, uninstall, restart, stop, status, logs: six of the seven commands of the header (`show` is handled in main).
  make_parser / main         argparse with `choices=[...]` (an unknown command is refused by argparse itself). `getattr(auto, args.command)()` calls the method
                             NAMED by the typed word: "install" -> auto.install(). Short, but it only works because the choices were validated first.
THE LESSON OF KeepAlive: {"SuccessfulExit": False} = "restart me if I exit with an ERROR or crash; leave me stopped if I exit cleanly (code 0)". That is why
mylauncher_app.py ignores quit requests and exits with 0 only on purpose (see chapter 14): a clean exit must mean "the user asked for it".
THE LESSON OF PERMISSIONS: macOS grants Accessibility / Input Monitoring to a PROGRAM. Started from your terminal, the permission is the terminal's; started by
launchd, it is the Python binary's, so install prints that file (`real_python` resolves the .venv link with os.path.realpath, because the permission is checked on
the REAL file).
Try it (safe, changes nothing):   app/mylauncher-autostart show        or        app/mylauncher-autostart install --dry-run
Not tested on a real Mac here: only with a fake `launchctl` runner.
"""

from __future__ import annotations

import argparse
import os
import plistlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cli"))

from myconfig import ConfigError, find_config_path, load_config  # noqa: E402

APP_SCRIPT = Path(__file__).resolve().parent / "mylauncher_app.py"
WORK_DIR = Path(__file__).resolve().parent.parent


def plist_path(config, home: Path | None = None) -> Path:
    """Return where the launch-agent file lives: ~/Library/LaunchAgents/<label>.plist.

    Args:
        config: the loaded Config; only config.autostart_label (e.g. "com.me.mylauncher") is used.
        home: folder to treat as the home directory. Default None = the real home (Path.home()); tests pass a temp folder.

    Returns:
        Path of the .plist file (it may not exist yet).

    Side effects:
        none (nothing is created).
    """
    return (home or Path.home()) / "Library" / "LaunchAgents" / f"{config.autostart_label}.plist"


def build_plist(config, python: str, config_path: Path) -> dict:
    """The content of the agent file, as a dictionary (plistlib turns it into XML)."""
    # `Path / "name"` joins path pieces with the right separator. The same log file receives stdout and stderr (StandardOutPath and StandardErrorPath below).
    log = str(config.autostart_log_dir / "mylauncher.log")
    agent = {
        "Label": config.autostart_label,
        # The command launchd runs: exactly what you would type in Terminal, with absolute paths.
        "ProgramArguments": [python, str(APP_SCRIPT), "--config", str(Path(config_path).resolve())],
        "WorkingDirectory": str(WORK_DIR),
        "RunAtLoad": True,  # start as soon as the agent is loaded (at login, or at `install`)
        "LimitLoadToSessionType": "Aqua",  # only in a graphical login: we need a screen
        "ProcessType": "Interactive",  # tell macOS this is a user-facing program (do not slow it down)
        "EnvironmentVariables": {"PYTHONUNBUFFERED": "1"},  # write log lines at once, not in big delayed blocks
        "StandardOutPath": log,
        "StandardErrorPath": log,
    }
    if config.autostart_keep_alive:
        # Restart it if it CRASHES (exit code not 0); a clean exit (Ctrl+C) leaves it stopped.
        agent["KeepAlive"] = {"SuccessfulExit": False}
    return agent


def real_python(python: str) -> str:
    """.venv/bin/python is a link; macOS permissions are checked against the real file."""
    return os.path.realpath(python)


def default_runner(command):
    """Run one command line for real and capture its output (the default "runner" of Autostart).

    Args:
        command: list of strings, program first, e.g. ["launchctl", "print", "gui/501/com.me.x"].

    Returns:
        subprocess.CompletedProcess with .returncode, .stdout and .stderr as text.

    Raises:
        FileNotFoundError: the program does not exist (on Linux: no launchctl). Autostart._launchctl turns it into RuntimeError.
        subprocess.TimeoutExpired: it ran longer than 30 seconds. Also turned into RuntimeError by _launchctl.

    Side effects:
        starts a process and waits for it (up to 30 s). Tests replace this function with a fake so nothing real runs.
    """
    return subprocess.run(command, capture_output=True, text=True, timeout=30)


class Autostart:
    """Everything that touches the system is here, with the runner, home and user id injectable."""

    def __init__(self, config, config_path, python=None, runner=default_runner, home=None, uid=None, dry_run=False):
        """Store the settings; nothing is read or run yet.

        Args:
            config: the loaded Config (autostart_label, autostart_log_dir, autostart_keep_alive are used).
            config_path: path of the configuration file; written into the agent so the launched app reads the same file.
            python: Python program the agent will run. Default None = the one running this script (sys.executable).
            runner: function that runs a command list and returns a CompletedProcess. Default = default_runner; tests inject a fake.
            home: home folder override for the agent file. Default None = the real home.
            uid: numeric macOS user id used in "gui/<uid>". Default None = os.getuid().
            dry_run: True = never write files or run launchctl, only describe ("would run: ..."). Default False.
        """
        self.config, self.config_path = config, Path(config_path)
        self.python = python or sys.executable
        self.runner, self.home, self.dry_run = runner, home, dry_run
        self.uid = os.getuid() if uid is None else uid

    # ---- names ----------------------------------------------------------- #
    @property
    def domain(self) -> str:
        """The launchd domain of this user's graphical session, e.g. "gui/501"."""
        return f"gui/{self.uid}"

    @property
    def service(self) -> str:
        """The full launchd name of our agent, e.g. "gui/501/com.me.mylauncher" (domain + label)."""
        return f"{self.domain}/{self.config.autostart_label}"

    @property
    def file(self) -> Path:
        """Path of the agent .plist file (see plist_path); it may not exist yet."""
        return plist_path(self.config, self.home)

    @property
    def log_file(self) -> Path:
        """Path of the log file that receives the app's stdout and stderr (same name build_plist uses)."""
        return self.config.autostart_log_dir / "mylauncher.log"

    def plist_bytes(self) -> bytes:
        """Return the agent file content as XML bytes (build_plist + plistlib.dumps). Pure: writes nothing."""
        return plistlib.dumps(build_plist(self.config, self.python, self.config_path))

    # ---- launchctl ------------------------------------------------------- #
    def _launchctl(self, *arguments):
        """Run `launchctl <arguments>` through the runner: the ONLY place where a program is started.

        Args:
            *arguments: the words after "launchctl", e.g. "print", "gui/501/com.me.x".

        Returns:
            A pair (done, text). done is the CompletedProcess (None in --dry-run); text is a sentence to show
            ("ran: launchctl ..." or "would run: launchctl ...").

        Raises:
            RuntimeError: launchctl is missing (not macOS) or took longer than the runner's timeout.

        Side effects:
            runs launchctl (changes the launchd state for bootstrap/bootout/kickstart) unless dry_run is on.
        """
        command = ["launchctl", *arguments]
        if self.dry_run:
            return None, f"would run: {' '.join(command)}"
        try:
            done = self.runner(command)
        except FileNotFoundError:
            raise RuntimeError("'launchctl' was not found: this only works on macOS") from None
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"'{' '.join(command)}' took too long") from None
        return done, f"ran: {' '.join(command)}"

    def is_loaded(self) -> bool:
        """Ask launchd whether our agent is currently loaded (`launchctl print` succeeds).

        Returns:
            True if loaded. False if not loaded, and also always False in --dry-run (nothing is asked).

        Raises:
            RuntimeError: from _launchctl (no launchctl, or timeout).
        """
        done, _ = self._launchctl("print", self.service)
        return bool(done and done.returncode == 0)

    # ---- the commands ---------------------------------------------------- #
    def install(self) -> list:
        """Write the agent file, (re)load it into launchd so the app starts now and at every login.

        Returns:
            Lines to print: what was written or would be written, the launchctl commands, and the permission hint
            (which Python file to add to Accessibility and Input Monitoring).

        Raises:
            RuntimeError: `launchctl bootstrap` returned an error, or launchctl is missing / too slow.

        Side effects:
            creates the log folder and ~/Library/LaunchAgents, writes the .plist, may `bootout` an older loaded copy,
            then `bootstrap` (which starts the app). None of this happens in --dry-run. macOS only; never run on a real Mac.
        """
        lines = []
        if self.dry_run:
            # `lines += [a, b]` appends several items to a list. plistlib.dumps returns BYTES; .decode() turns them into text so it can be printed.
            lines += [f"would write {self.file}", self.plist_bytes().decode()]
        else:
            self.config.autostart_log_dir.mkdir(parents=True, exist_ok=True)
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_bytes(self.plist_bytes())
            lines.append(f"wrote {self.file}")
        # Re-installing: if an older version is already loaded, launchctl bootstrap would fail ("already loaded"), so we bootout first. `_launchctl(...)[1]`
        # takes the SECOND item of the (done, text) pair it returns: the sentence to show.
        if not self.dry_run and self.is_loaded():  # re-installing: unload the old version first
            lines.append(self._launchctl("bootout", self.service)[1])
        done, text = self._launchctl("bootstrap", self.domain, str(self.file))
        lines.append(text)
        if done is not None and done.returncode != 0:
            raise RuntimeError(f"launchctl bootstrap failed: {(done.stderr or done.stdout).strip()}")
        lines += [
            "",
            "PERMISSIONS: when started at login there is no terminal, so macOS checks the Python program itself.",
            "In System Settings → Privacy & Security, in BOTH Accessibility (device control) and Input Monitoring, add:",
            f"    {real_python(self.python)}",
            f"Then:  {Path(sys.argv[0]).name} restart      and look at:  logs",
        ]
        return lines

    def stop(self) -> list:
        """Unload the agent (SIGTERM: the launcher leaves cleanly, exit 0) but KEEP the file: it comes back at the next login.

        WHY THIS EXISTS (Step 20.16, a real bug): a script that force-kills the launcher (`pkill -9 python`) before a shutdown makes launchd start a NEW copy
        at once, because the agent has KeepAlive {SuccessfulExit: false} = "restart me after a crash", and being killed by a signal IS a crash. The new copy ignores
        macOS's quit request, and the shutdown stops at "Python" in Force Quit. `stop` tells launchd "this one is wanted off", so nothing restarts it.
        """
        if not self.dry_run and not self.is_loaded():
            return ["not loaded: nothing to stop"]
        lines = [self._launchctl("bootout", self.service)[1]]
        lines.append("stopped; it starts again at the next login (or: install / restart)")
        return lines

    def uninstall(self) -> list:
        """Unload the agent (if loaded) and delete its .plist file.

        Returns:
            Lines to print: what was unloaded / deleted, or "nothing to uninstall".

        Raises:
            RuntimeError: from _launchctl (no launchctl, or timeout).

        Side effects:
            `launchctl bootout` (stops the app) and deletes the file. In --dry-run only says "would ...".
            Note: in --dry-run the bootout line is always shown, because is_loaded() is not asked.
        """
        lines = []
        if self.dry_run or self.is_loaded():
            lines.append(self._launchctl("bootout", self.service)[1])
        if self.file.exists():
            if self.dry_run:
                lines.append(f"would delete {self.file}")
            else:
                self.file.unlink()
                lines.append(f"deleted {self.file}")
        elif not lines:
            lines.append("nothing to uninstall")
        return lines

    def restart(self) -> list:
        """Stop and start the loaded agent at once (`launchctl kickstart -k`), e.g. after editing the configuration.

        Returns:
            One line: the command that ran (or "would run: ...").

        Raises:
            RuntimeError: kickstart failed (usually: not installed yet), or launchctl missing / too slow.

        Side effects:
            kills the running app and starts a new one. Not run on a real Mac.
        """
        done, text = self._launchctl("kickstart", "-k", self.service)
        if done is not None and done.returncode != 0:
            raise RuntimeError("could not restart (is it installed? try: install)")
        return [text]

    def status(self) -> list:
        """Report whether the agent file exists and whether launchd has it loaded.

        Returns:
            Lines to print: the file line, then either "not loaded" or "loaded" with state / pid / last exit code / runs,
            and the log path. In --dry-run it always says "not loaded" (nothing is asked).

        Side effects:
            runs `launchctl print` (read-only).
        """
        lines = [f"agent file: {self.file} ({'exists' if self.file.exists() else 'MISSING: run install'})"]
        done, _ = self._launchctl("print", self.service)
        if done is None or done.returncode != 0:
            return [*lines, "launchd: not loaded (it will start at the next login if the file exists)"]
        info = {}
        for line in done.stdout.splitlines():
            # str.partition(" = ") cuts at the FIRST " = " and returns (before, the separator, after); `sep` is empty if it was not found, so `if sep and ...`
            # skips every line that is not "key = value". We keep only four keys of launchctl's long report.
            key, sep, value = line.strip().partition(" = ")
            if sep and key in ("state", "pid", "last exit code", "runs"):
                info[key] = value
        lines.append("launchd: loaded, " + ", ".join(f"{k} {v}" for k, v in info.items()))
        lines.append(f"log: {self.log_file}")
        return lines

    def logs(self, count: int = 30) -> list:
        """Return the last lines of the log file.

        Args:
            count: how many lines from the end. Default 30.

        Returns:
            List of lines, or one "no log yet: <path>" line if the file does not exist.

        Side effects:
            reads the log file (bad bytes are replaced, never an error).
        """
        if not self.log_file.exists():
            return [f"no log yet: {self.log_file}"]
        return self.log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-count:]


def make_parser() -> argparse.ArgumentParser:
    """Build the command-line parser: one command word, plus --config FILE and --dry-run.

    Returns:
        An argparse.ArgumentParser. An unknown command word makes argparse print an error and exit with code 2.
    """
    parser = argparse.ArgumentParser(prog="mylauncher-autostart", description="start mylauncher at login")
    parser.add_argument("command", choices=["show", "install", "uninstall", "restart", "stop", "status", "logs"])
    parser.add_argument("--config", metavar="FILE")
    parser.add_argument("--dry-run", action="store_true", help="show what would happen, do nothing")
    return parser


def main(argv=None, runner=default_runner, home=None, uid=None, python=None) -> int:
    """Run one autostart command from the command line and print its lines.

    Args:
        argv: list of arguments. Default None = sys.argv[1:].
        runner, home, uid, python: passed to Autostart; they exist so tests can inject fakes. Defaults = the real system.

    Returns:
        Exit code: 0 ok, 1 a RuntimeError from launchctl, 2 the configuration could not be loaded.

    Side effects:
        prints to stdout / stderr; "show" changes nothing, the others may write files and run launchctl (see Autostart).
    """
    args = make_parser().parse_args(argv)
    config_path = find_config_path(args.config)
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    auto = Autostart(config, config_path, python=python, runner=runner, home=home, uid=uid, dry_run=args.dry_run)
    try:
        if args.command == "show":
            lines = [f"file: {auto.file}", auto.plist_bytes().decode(), f"load:   launchctl bootstrap {auto.domain} {auto.file}",
                     f"unload: launchctl bootout {auto.service}"]
        else:
            lines = getattr(auto, args.command)()
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
