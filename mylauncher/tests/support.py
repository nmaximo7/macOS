"""Shared helpers for the tests (no test cases in here).

What is in this file:
    ROOT, CLI, APP, REAL_CONFIG   paths of the project; importing this module also puts cli/ and app/ on
                                  sys.path, so tests can `import myconfig` just as the scripts do.
    good_config(...)              a valid configuration dictionary that never touches the real ~/Library.
    TempDirCase                   a TestCase with a throw-away folder in self.tmp (+ make_apps, write_config...).
    FakeRunner                    replaces "run a command": records commands, returns ready-made results.
    FakeKeychain                  FakeRunner that also pretends to be the macOS Keychain (`security`).
    FakeSystem                    a pretend Mac for the kill tests (processes, ps, osascript, kill).

Typical use:
    import support
    class MyTest(support.TempDirCase):
        def test_open(self):
            folder = self.make_apps("Apps", "Obsidian")           # <tmp>/Apps/Obsidian.app
            path = self.write_config(support.good_config([folder]))
            runner = support.FakeRunner()                          # then pass runner=runner to the code
            ...
            self.assertEqual(runner.calls, [["open", str(folder / "Obsidian.app")]])

Used by: almost every test file (`import support`).
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "cli"
APP = ROOT / "app"
for folder in (CLI, APP):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))  # so that "import myconfig" works, exactly as when the scripts run

REAL_CONFIG = ROOT / "conf" / "myconfiguration.json"

# ---------------------------------------------------------------------------------------------------------------------------------------------
# THE GUARD (Step 20.54). A test must never touch the real Mac: Keychain, clipboard, notifications, other apps, Docker, Ollama, ssh...
# On 2026-12-15 two tests that were written on Linux (where `security` does not exist, so the call quietly failed) ran the REAL `security` on
# your Mac and asked you for passwords. Now every program in BLOCKED_PROGRAMS behaves in the tests as it does on Linux: "not installed"
# (FileNotFoundError, and shutil.which() finds nothing), whatever the operating system. Tests use fakes (FakeRunner...) instead.
# Importing support installs the guard once; set MYLAUNCHER_TESTS_ALLOW_REAL=1 only if you really want to see the real programs.
# ---------------------------------------------------------------------------------------------------------------------------------------------
import os
import shutil
import subprocess
import sys

BLOCKED_PROGRAMS = frozenset({
    "security", "osascript", "open", "pbcopy", "pbpaste", "launchctl", "sips", "screencapture", "killall", "pkill", "say", "afplay", "caffeinate",
    "docker", "ollama", "ssh", "scp", "shutdown", "pmset", "aerospace", "defaults", "networksetup", "brew", "mflux-generate", "terminal-notifier",
})
BLOCKED_CALLS: list = []  # every refused command, for the report of `tests/run_on_mac.py`


def _blocked_name(command) -> str:
    """Return the program name of a command (list or string) if it is in BLOCKED_PROGRAMS, else ''."""
    first = command if isinstance(command, (str, bytes, os.PathLike)) else (command[0] if command else "")
    name = os.path.basename(os.fsdecode(first).split()[0]) if os.fsdecode(first).strip() else ""
    return name if (name in BLOCKED_PROGRAMS or name.startswith("mflux")) else ""


def install_guard() -> None:
    """Make the real system programs of BLOCKED_PROGRAMS unavailable to the tests (idempotent; does nothing when MYLAUNCHER_TESTS_ALLOW_REAL=1)."""
    if os.environ.get("MYLAUNCHER_TESTS_ALLOW_REAL") == "1" or getattr(subprocess.Popen, "_guarded", False):
        return
    real_init, real_which = subprocess.Popen.__init__, shutil.which

    def guarded_init(self, args, *a, **k):
        name = _blocked_name(args)
        if name:
            BLOCKED_CALLS.append(" ".join(map(str, args))[:120] if not isinstance(args, (str, bytes)) else str(args)[:120])
            raise FileNotFoundError(2, f"{name}: blocked by the test guard (tests/support.py), as if it were not installed")
        return real_init(self, args, *a, **k)

    def guarded_which(cmd, *a, **k):
        base = os.path.basename(str(cmd))
        return None if (base in BLOCKED_PROGRAMS or base.startswith("mflux")) else real_which(cmd, *a, **k)

    # Step 20.55: the Cocoa libraries too. A test that drew a REAL toast / window style / menu bar made windows flash on your screen and, with
    # Tk 9.1, killed Python (-[NSApplication macOSVersion]: unrecognized selector). Setting a module to None makes `import AppKit` raise ImportError,
    # exactly as on Linux, where the code is written to carry on. Tests that need them pass a fake (the `appkit=` argument).
    for module in ("AppKit", "Quartz", "objc", "Foundation", "PyObjCTools", "CoreFoundation"):
        sys.modules.setdefault(module, None)
    subprocess.Popen.__init__ = guarded_init
    subprocess.Popen._guarded = True
    shutil.which = guarded_which


install_guard()


def good_config(folders=(), **changes) -> dict:
    """Return a valid configuration dictionary that is safe to use in tests.

    Args:
        folders: application folders for apps.folders (Paths or strings; default none).
        **changes: top-level sections that REPLACE the default ones, e.g.
            good_config(search={"max_results": 3}). A replaced "expander", "power", "timer" or
            "notifications" dict is still topped up with the safe defaults below.

    Returns:
        a new dict (a fresh one on every call) that parse_config accepts.

    Side effects:
        creates one temporary "timers-..." folder (never removed) so timers are never written to the
        real ~/.config/mylauncher/timers.

    Note:
        History, help cache, expander log/paste and the power lock file are switched off or pointed
        at empty values so that no test writes into the real ~/Library. The toast is switched ON.

    Example:
        support.good_config([tmp / "Apps"], search={"max_results": 3})["search"]["max_results"] -> 3
    """
    data = {
        "hotkey": {"modifiers": ["command", "shift"], "key": "d"},
        "apps": {"folders": [str(f) for f in folders], "exclude": []},
        "search": {"max_results": 8, "ignore_accents": True, "fuzzy": True},
        # History OFF by default, so no test can ever write into the real ~/Library (tests that need it switch it on with a tmp file).
        "usage": {"enabled": False},
        # No help answers are remembered in tests (the cache lives in the real ~/Library otherwise).
        "help": {"cache_seconds": 0},
        "commands": [
            {"id": "shutdown", "title": "Shutdown", "action": "shutdown", "keywords": ["power off"], "confirm": True}
        ],
    }
    data.update(changes)
    if isinstance(data.get("expander", {}), dict):
        data["expander"] = {"copy_log": "", "paste": False, **data.get("expander", {})}
    if isinstance(data.get("power", {}), dict):
        data["power"] = {"lock_file": "", **data.get("power", {})}  # no marker file in the real ~/Library
    if isinstance(data.get("myollama", {}), dict):
        import tempfile
        safe = tempfile.mkdtemp(prefix="myollama-")  # Step 20.58: `prayer create` and `myollama` WRITE ~/document.txt: tests must never touch the real one
        data["myollama"] = {"document": f"{safe}/document.txt", "response": f"{safe}/document.txt", **data.get("myollama", {})}
    if isinstance(data.get("timer", {}), dict):
        import tempfile
        data["timer"] = {"folder": tempfile.mkdtemp(prefix="timers-"), **data.get("timer", {})}  # never the real ~/.config/mylauncher/timers
    if isinstance(data.get("notifications", {}), dict):
        data["notifications"] = {"toast": True, **data.get("notifications", {})}  # the toast is off by default; most window tests want it on  # tests never write into the real ~/Library/Logs
    return data


class TempDirCase(unittest.TestCase):
    """A test case with a fresh temporary folder in self.tmp (deleted afterwards).

    Subclass it and use self.tmp (a Path) for any file a test needs. Helpers: make_apps,
    write_quicklinks, write_config. Used by most CLI test classes (CliCase builds on it).
    """

    def setUp(self):
        """Create self.tmp, a fresh empty folder that is deleted when the test ends.

        Runs before every test method. The folder is removed through addCleanup, so it is
        cleaned up even when the test fails. Subclasses that override setUp must call
        super().setUp() first (CliCase does).

        Side effects:
            creates a real temporary directory (removed again after the test).
        """
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = Path(holder.name)

    def make_apps(self, folder: str, *names: str) -> Path:
        """Create fake applications (empty folders called X.app) and return their parent folder.

        Args:
            folder: name of the folder inside self.tmp (created if missing).
            *names: application names WITHOUT ".app".

        Returns:
            Path of <tmp>/<folder>; pass it to good_config([...]) as an apps folder.

        Example:
            self.make_apps("Applications", "Safari") -> <tmp>/Applications, containing Safari.app/
        """
        parent = self.tmp / folder
        parent.mkdir(parents=True, exist_ok=True)
        for name in names:
            (parent / f"{name}.app").mkdir(exist_ok=True)
        return parent

    def write_quicklinks(self, data) -> Path:
        """Write quicklinks.json next to config.json (where the default setting looks for it).

        Args:
            data: the list (or any JSON value, even a wrong one to test errors) to store.

        Returns:
            Path of <tmp>/quicklinks.json.
        """
        path = self.tmp / "quicklinks.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def write_config(self, data: dict) -> Path:
        """Write `data` as JSON to <tmp>/config.json and return that path.

        Args:
            data: a configuration dictionary, usually from good_config().

        Returns:
            Path of the file; tests pass str(path) to the program as `--config`.

        Example:
            path = self.write_config(good_config([apps_folder]))
        """
        path = self.tmp / "config.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path


class FakeRunner:
    """Replaces "really run a command": it only remembers what it was asked to run.

    The code under test takes a `runner(command, input_text=None)` argument; give it a FakeRunner
    and nothing real (open, osascript, pbcopy, security...) ever runs. Afterwards look at `calls`.

    Example:
        runner = support.FakeRunner(outputs={("pbpaste",): "hello"})
        runner(["open", "x"])            # -> result with returncode 0
        runner.calls                     # -> [["open", "x"]]
        FakeRunner(returncode=1, stderr="boom")(["x"]).stderr  -> "boom"
    """

    def __init__(self, returncode: int = 0, stderr: str = "", error: Exception | None = None, outputs: dict | None = None):
        """Create the fake; every argument decides how the pretend commands behave.

        Args:
            returncode: exit code every command returns (0 = success).
            stderr: text every command returns on standard error (empty = none).
            error: if set, an exception INSTANCE that is raised on every call instead
                of returning (for example FileNotFoundError() = "program does not exist").
            outputs: {command tuple: stdout text}; what a given command prints. Commands
                not listed print "".

        Attributes:
            calls: every command received, in order (list of lists).
            inputs: every non-None `input_text` received (what was sent to pbcopy).
        """
        self.outputs = outputs or {}  # {("zsh", "-ic", "alias"): "ll='ls -la'\n"}: what a command prints
        self.calls, self.inputs = [], []  # inputs = the text sent to a command's standard input (pbcopy)
        self.returncode, self.stderr, self.error = returncode, stderr, error

    def __call__(self, command, input_text=None):
        """Pretend to run `command`: remember it and return a ready-made result.

        The signature matches the real runner of the program, so the fake can be passed
        wherever the code takes `runner=`.

        Args:
            command: the program and its arguments, e.g. ["open", "/Applications/X.app"].
            input_text: text for the command's standard input (stored in self.inputs).

        Returns:
            SimpleNamespace(returncode, stderr, stdout), like subprocess.CompletedProcess.
            "pbpaste" without a listed output returns the text last given to any
            command (a tiny clipboard).

        Raises:
            the exception given as `error` in __init__, if any.

        Note:
            Not reproduced: real processes, timing, a different result per command
            (apart from `outputs`), or any validation of the arguments.
        """
        self.calls.append(command)
        if input_text is not None:
            self.inputs.append(input_text)
        if self.error:
            raise self.error
        from types import SimpleNamespace

        stdout = self.outputs.get(tuple(command), "")
        if tuple(command) == ("pbpaste",) and tuple(command) not in self.outputs and self.inputs:
            stdout = self.inputs[-1]  # a clipboard that holds what pbcopy was given last
        return SimpleNamespace(returncode=self.returncode, stderr=self.stderr, stdout=stdout)


class FakeKeychain(FakeRunner):
    """FakeRunner + a pretend macOS Keychain: `security add-generic-password` stores, `find-generic-password -w` reads (exit 44 = not found).

    Example:
        kc = support.FakeKeychain({"u": "alice"})
        kc(["security", "find-generic-password", "-a", "u", "-w"]).stdout  -> "alice" plus a newline
        kc(["security", "find-generic-password", "-a", "zz", "-w"]).returncode  -> 44
    """

    def __init__(self, store: dict | None = None, **kw):
        """Create the fake Keychain; the other arguments go to FakeRunner.

        Args:
            store: starting content {account: password}; copied, so the caller's dict
                is never changed. Default: an empty Keychain.
            **kw: returncode, stderr, error or outputs, passed on to FakeRunner (they
                apply to commands that are not `security`).

        Attributes:
            store: {account: value}, what is "in the Keychain" right now.
        """
        super().__init__(**kw)
        self.store = dict(store or {})  # {account: value}

    def __call__(self, command, input_text=None):
        """Handle `security` commands against self.store; pass everything else on.

        Understood: `security add-generic-password ... -a ACCOUNT ... VALUE` (the value
        is the LAST argument) and any other `security ... -a ACCOUNT` command, which
        is treated as `find-generic-password -w`.

        Args:
            command: the program and its arguments.
            input_text: standard input text, only used by non-security commands.

        Returns:
            SimpleNamespace(returncode, stdout, stderr). A stored account returns exit 0
            and the value plus a newline on stdout (as the real tool does); an unknown
            account returns exit 44 with "not found".

        Note:
            Not reproduced: the -s service name (accounts alone are the key), -U
            (update), deleting, access prompts, or locked keychains.
        """
        from types import SimpleNamespace

        if command and command[0] == "security":
            self.calls.append(command)
            account = command[command.index("-a") + 1]
            if command[1] == "add-generic-password":
                self.store[account] = command[-1]
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            if account in self.store:
                return SimpleNamespace(returncode=0, stdout=self.store[account] + "\n", stderr="")
            return SimpleNamespace(returncode=44, stdout="", stderr="not found")
        return super().__call__(command, input_text)


class FakeSystem:
    """A tiny pretend Mac for the kill tests: processes, `ps`, `osascript ... quit` and `kill`.

    Pass it as the runner: kill(path, FakeSystem({path: [812]})). After the code ran, look at
    `procs` (who is still alive) and `calls` (what was asked).

    apps: {"/Applications/Obsidian.app": [812, 813]}  (the pids of each application)
    quits:       does a polite "quit" make the app disappear?
    term_works:  does kill -TERM make it disappear? (kill -KILL always does)
    osascript_fails: pretend macOS refuses the Apple event (Automation permission denied)
    """

    def __init__(self, apps=None, quits=True, term_works=True, osascript_fails=False):
        """Create the pretend Mac and fill its process table.

        Args:
            apps: {app path: [pids]}; each pid becomes a process
                "<path>/Contents/MacOS/<AppName> --flag". Default: nothing running.
            quits: True = a polite `osascript ... quit` removes the app's processes.
            term_works: True = `kill -TERM` removes processes (`kill -KILL` always does).
            osascript_fails: True = osascript fails with the Automation-permission error.

        Attributes:
            procs: {pid: command line}; calls: every command received; clipboard: the
                text last sent as input_text (what pbcopy would hold).
        """
        self.procs = {}  # pid -> full command line, like `ps` prints it
        for path, pids in (apps or {}).items():
            name = path.rsplit("/", 1)[-1].removesuffix(".app")
            for pid in pids:
                self.procs[pid] = f"{path}/Contents/MacOS/{name} --flag"
        self.quits, self.term_works, self.osascript_fails = quits, term_works, osascript_fails
        self.calls = []
        self.clipboard = None

    def add_noise(self):
        """Processes that must NOT be listed: a helper inside an app, the Dock, a plain program."""
        self.procs[900] = "/Applications/Chrome.app/Contents/Frameworks/Helper.app/Contents/MacOS/Helper --type=gpu"
        self.procs[901] = "/System/Library/CoreServices/Dock.app/Contents/MacOS/Dock"
        self.procs[902] = "/usr/sbin/cfprefsd agent"

    def __call__(self, command, input_text=None):
        """Pretend to run one command (ps, osascript, kill, pbpaste, anything else).

        Args:
            command: the program and its arguments.
            input_text: text for standard input; kept as the fake clipboard.

        Returns:
            SimpleNamespace(returncode, stdout, stderr).
            `ps -axo ...` lists "pid command" for every process; `ps -p 1,2` lists the
            given pids that still exist; `osascript` (when it works and quits is True)
            removes every process whose command starts with the quoted app path that
            is the first quoted text of command[2]; `kill -TERM/-KILL pid...` removes
            processes as configured; "pbpaste" returns the fake clipboard; any other
            command (e.g. `open`) just succeeds.

        Note:
            Not reproduced: other `ps` options, signals other than TERM/KILL, process
            start-up time, permissions, children or zombie processes.
        """
        from types import SimpleNamespace

        self.calls.append(command)
        if input_text is not None:
            self.clipboard = input_text  # pbcopy
        done = lambda rc=0, out="", err="": SimpleNamespace(returncode=rc, stdout=out, stderr=err)  # noqa: E731
        program = command[0]
        if program == "pbpaste":
            return done(out=self.clipboard)
        if program == "ps" and command[1] == "-axo":
            return done(out="".join(f"{pid:>6} {cmd}\n" for pid, cmd in self.procs.items()))
        if program == "ps" and command[1] == "-p":
            wanted = [int(p) for p in command[2].split(",")]
            return done(out="".join(f"{pid:>6}\n" for pid in wanted if pid in self.procs))
        if program == "osascript":
            if self.osascript_fails:
                return done(1, err="execution error: Not authorized to send Apple events (-1743)")
            if self.quits:
                path = command[2].split('"')[1]
                for pid in [p for p, c in self.procs.items() if c.startswith(path + "/")]:
                    del self.procs[pid]
            return done()
        if program == "kill":
            killed = command[1] == "-KILL" or (command[1] == "-TERM" and self.term_works)
            if killed:
                for pid in command[2:]:
                    self.procs.pop(int(pid), None)
            return done()
        return done()  # "open" and anything else: success
