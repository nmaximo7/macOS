"""
myunlock.py - open a password app and unlock it with a secret kept in the macOS Keychain (Step 20.20).

WHY: you do not want to type the master password of KeePassXC or of the macOS "Passwords" app every time. The password already lives in the
Keychain (see mysecret.py), so one command can fetch it and hand it to the app:

    ml unlock keepassxc      ml unlock Passwords

WHAT YOU WRITE (conf/myconfiguration.json, section "unlock"): a list of pairs  app + key  (+ the database for KeePassXC):

    "unlock": {
      "apps": [
        {"app": "keepassxc", "key": "keypasswd", "database": "~/macOS/KeePassXC/Documents/Passwords/passwords.kdbx"},
        {"app": "Passwords", "key": "basic"}
      ]
    }

    app       the name you type after `ml unlock` (any case). "keepassxc" is KeePassXC; every other name is the NAME OF A MAC APP.
    key       the NAME of the secret in the Keychain (what `ml secret NAME` shows). The value is never written in any setting.
    database  KeePassXC only: the .kdbx file. (No key file is supported: the database is opened with the password alone.)
    wait      optional, seconds to wait before typing (default 2): the app needs a moment to show its lock screen.

TWO WAYS, because the two apps are different (read this to understand the code):

  1. KeePassXC has a command line option `--pw-stdin`: "Reads password of the database from stdin". So we start the program DIRECTLY and write
     the password into a PIPE. The password never appears in `ps`, in a log or in the shell history.
  2. The macOS Passwords app has no such option, and macOS does not let a program type into its lock screen (Step 20.21: real test, it did not work
     even with Accessibility and Input Monitoring enabled). So the DEFAULT ("mode": "clipboard") is: open the app, COPY the password to the clipboard,
     show a notification, and YOU press Command+V and Enter. The clipboard is emptied again after `clear_after` seconds (30), but only if it still
     holds the password (compared by a SHA-256 fingerprint, like `ml secret`). The older way stays available with "mode": "type": AppleScript types
     the password (System Events `keystroke`) followed by Return; it reaches osascript in an ENVIRONMENT VARIABLE (ML_UNLOCK_PW), never on a command
     line, and nothing is typed when the app was already running (it is probably unlocked and the password would land in a search box).

Everything that touches the system (starting programs, waiting, asking if an app runs) is a parameter, so the tests use fakes and never open
an app or touch the Keychain. NOT TESTED ON A REAL MAC: the pipe into KeePassXC and the keystrokes into Passwords.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

KEEPASSXC_PROGRAM = "/Applications/KeePassXC.app/Contents/MacOS/keepassxc"
DEFAULT_WAIT = 2.0
DEFAULT_CLEAR_AFTER = 30  # clipboard mode: seconds until the clipboard is emptied again (0 = never)
MODES = ("clipboard", "type")

# AppleScript that types the password found in the environment variable and presses Return (key code 36).
TYPE_SCRIPT = 'set pw to system attribute "ML_UNLOCK_PW"\ntell application "System Events"\n    keystroke pw\n    key code 36\nend tell'


@dataclass(frozen=True)
class UnlockApp:
    """One pair of conf/myconfiguration.json -> unlock.apps."""

    app: str
    key: str
    database: str = ""  # KeePassXC only
    wait: float = DEFAULT_WAIT  # type mode: seconds to wait for the lock screen
    mode: str = "clipboard"  # Mac apps: "clipboard" (copy the password, YOU paste it: reliable) or "type" (AppleScript types it: macOS often refuses)
    clear_after: int = DEFAULT_CLEAR_AFTER  # clipboard mode

    @property
    def is_keepassxc(self) -> bool:
        """True when this entry is KeePassXC (which needs its database path and has its own way to unlock)."""
        return self.app.lower() == "keepassxc"


def find_app(apps, name: str):
    """The UnlockApp called `name` (any case), or None."""
    wanted = (name or "").strip().lower()
    for entry in apps:
        if entry.app.lower() == wanted:
            return entry
    return None


def names(apps) -> str:
    """List the app names for a message.

    Args:
        apps: UnlockApp entries.

    Returns:
        "KeePassXC, Passwords" or "(none)".
    """
    return ", ".join(a.app for a in apps) or "(none)"


def unlock(entry: UnlockApp, password: str, program: str = KEEPASSXC_PROGRAM, *, popen=subprocess.Popen, run=subprocess.run,
           sleep=time.sleep, exists=os.path.exists) -> tuple:
    """Open the app and give it the password. Returns (ok, message). Every system call is a parameter (tests pass fakes)."""
    if entry.is_keepassxc:
        if not exists(program):
            return False, f"KeePassXC was not found at {program} (unlock.keepassxc_program)"
        database = str(Path(entry.database).expanduser()) if entry.database else ""
        if not database:
            return False, 'the keepassxc entry of unlock.apps needs "database": the path of your .kdbx file'
        if not exists(database):
            return False, f"the KeePassXC database does not exist: {database}"
        try:
            process = popen([program, "--pw-stdin", database], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            text=True, start_new_session=True)
            process.stdin.write(password + "\n")
            process.stdin.close()
        except OSError as exc:
            return False, f"could not start KeePassXC: {exc}"
        return True, f"KeePassXC is opening {database}"
    # Any other name is a Mac app.
    if entry.mode == "clipboard":
        return _clipboard(entry, password, run=run, popen=popen)
    # mode "type": open it, then type the password into its lock screen.
    was_running = run(["pgrep", "-xq", entry.app], capture_output=True).returncode == 0
    opened = run(["open", "-a", entry.app], capture_output=True, text=True)
    if opened.returncode != 0:
        return False, f"could not open {entry.app}: {(opened.stderr or '').strip() or 'open failed'}"
    if was_running:
        return True, f"{entry.app} was already open: I typed nothing (unlock it by hand, or quit it first)"
    sleep(entry.wait)
    typed = run(["osascript", "-e", TYPE_SCRIPT], capture_output=True, text=True, env={**os.environ, "ML_UNLOCK_PW": password})
    if typed.returncode != 0:
        why = (typed.stderr or "").strip().splitlines()[-1:] or ["osascript failed"]
        return False, (f"{entry.app} is open, but typing the password failed ({why[0]}). Allow the program that runs ml in "
                       "System Settings > Privacy & Security > Accessibility")
    return True, f"{entry.app} opened and the password typed"


def _notify(run, text: str) -> None:
    """A macOS notification (best effort: the favorite runs in the background, so this is how you learn what to do)."""
    try:
        run(["osascript", "-e", "on run argv", "-e", 'display notification (item 1 of argv) with title "mylauncher"', "-e", "end run", text], capture_output=True, text=True)
    except OSError:
        pass


def put_in_clipboard(text: str, clear_after: int, *, run, popen) -> tuple:
    """Copy `text` with pbcopy and, if clear_after > 0, start a background shell that empties the clipboard later ONLY IF it still holds `text`.

    Returns (ok, note): `note` is the problem when not ok, or a short sentence about the emptying when ok.
    SAFETY, in three details: (1) the text goes into pbcopy through its standard INPUT, never as an argument (`ps` would show it);
    (2) the background shell receives only a SHA-256 FINGERPRINT of the text, never the text; (3) it compares fingerprints before it clears, so
    if you copied something else meanwhile, your new clipboard is left alone. Shared by `ml unlock` (Passwords) and `ml copy-secrets` (bankinter)."""
    try:
        copied = run(["pbcopy"], input=text, capture_output=True, text=True)
    except OSError:
        return False, "the program 'pbcopy' was not found (is this a Mac?)"
    if copied.returncode != 0:
        return False, f"could not copy: {(copied.stderr or '').strip() or 'pbcopy failed'}"
    if clear_after <= 0:
        return True, ""
    fingerprint = hashlib.sha256(text.encode("utf-8")).hexdigest()
    script = f'sleep {int(clear_after)}; [ "$(pbpaste | /usr/bin/shasum -a 256)" = "{fingerprint}  -" ] && printf "" | pbcopy'
    try:
        popen(["/bin/sh", "-c", script], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        return True, "could not schedule emptying the clipboard: copy something else when you are done"
    return True, f"the clipboard is emptied in {int(clear_after)} s"


def _clipboard(entry: UnlockApp, password: str, *, run, popen) -> tuple:
    """Open the app, put the password in the clipboard, say so, and empty the clipboard later (only if it still holds the password)."""
    opened = run(["open", "-a", entry.app], capture_output=True, text=True)
    if opened.returncode != 0:
        return False, f"could not open {entry.app}: {(opened.stderr or '').strip() or 'open failed'}"
    ok, note = put_in_clipboard(password, entry.clear_after, run=run, popen=popen)
    if not ok:
        return False, f"could not copy the password: {note}"
    message = f"{entry.app} is open and its password is in the clipboard: press Command+V, then Enter" + (f" ({note})" if note else "")
    _notify(run, message)
    return True, message


def copy_secrets(names: list, values: list, sep: str, clear_after: int = DEFAULT_CLEAR_AFTER, *, run=subprocess.run, popen=subprocess.Popen) -> tuple:
    """`ml copy-secrets`: join the VALUES with `sep`, put them in the clipboard, and say (by notification and text) which NAMES were copied.

    The message and the notification contain only the names, never a value. Returns (ok, message). Used by the favorite `bankinter`: its two
    secrets (user name and password) arrive as ONE clip "user;password" that you paste into the login page. Plain on purpose: no typing into
    other programs, no automation, nothing that could press a button for you (Step 20.22: "nothing fancy, for security")."""
    ok, note = put_in_clipboard(sep.join(values), clear_after, run=run, popen=popen)
    if not ok:
        _notify(run, f"mylauncher: {note}")
        return False, note
    message = f"copied {len(names)} secret(s) ({sep.join(names)}) to the clipboard" + (f"; {note}" if note else "")
    _notify(run, message)
    return True, message
