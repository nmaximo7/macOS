"""Step 20.13: the guided tour (docs/03-implementation.md) cannot silently fall behind: every source file of cli/ and app/ must have a section."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TourStaysComplete(unittest.TestCase):
    """Tests of "tour stays complete" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: every source file is in a heading of the tour; the status line says the tour is complete only when it is."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tour = (ROOT / "docs" / "03-implementation.md").read_text(encoding="utf-8")
        self.headings = [line for line in self.tour.splitlines() if line.startswith("#")]

    def sources(self):
        """List the .py file names in cli/, app/ and tools/ (sorted), to compare with the names in the module tour docs."""
        return sorted(p.name for folder in ("cli", "app", "tools") for p in (ROOT / folder).glob("*.py"))

    def test_every_source_file_is_in_a_heading_of_the_tour(self):
        # A file can be named in a section title ("### 11.1 `mykill.py` ...") or in the title of the chapter that groups it
        # ("## Chapter 12 — ... `myassistant.py` ..."); either way it must be written between backticks in a heading.
        # `mychrome.py` etc. are also accepted when the heading lists the name without ".py" in the chapter title.
        """Checks: Every source file is in a heading of the tour."""
        missing = []
        for name in self.sources():
            stem = name[:-3]
            if not any(f"`{name}`" in h or f"`{stem}.py`" in h or re.search(rf"`{re.escape(stem)}`", h) for h in self.headings):
                missing.append(name)
        self.assertEqual(missing, [], "the tour has no heading for: " + ", ".join(missing))

    def test_the_status_line_says_the_tour_is_complete_only_when_it_is(self):
        """Checks: The status line says the tour is complete only when it is."""
        if "The tour is complete" in self.tour:
            self.assertNotIn("| next |", self.tour)
            self.assertNotIn("| later |", self.tour)


if __name__ == "__main__":
    unittest.main()


class SharedColourHelper(unittest.TestCase):
    """Step 20.14: ONE hex_to_rgb (in mytheme); the toast, the chrome and the timer display use it instead of private copies."""

    def test_values_with_and_without_hash(self):
        """Checks: Values with and without hash."""
        import sys
        sys.path.insert(0, str(ROOT / "app"))
        from mytheme import hex_to_rgb
        self.assertEqual(hex_to_rgb("#ff0000"), (1.0, 0.0, 0.0))
        self.assertEqual(hex_to_rgb("00ff00"), (0.0, 1.0, 0.0))
        r, g, b = hex_to_rgb("#ff9f0a")
        self.assertAlmostEqual(g, 0.6235, places=3)
        self.assertAlmostEqual(b, 0.0392, places=3)

    def test_no_private_copy_is_left(self):
        """Checks: No private copy is left."""
        for name in ("mychrome", "mytoast", "mytimerdisplay"):
            source = (ROOT / "app" / f"{name}.py").read_text(encoding="utf-8")
            self.assertNotIn("def _rgb", source, name)
            self.assertNotIn("def hex_to_rgb", source, name)
        self.assertIn("def hex_to_rgb", (ROOT / "app" / "mytheme.py").read_text(encoding="utf-8"))


class HotkeyStartFailure(unittest.TestCase):
    """Step 20.15, from a real log: Homebrew's python has no Quartz. The failure must be named once, not retried every 2 seconds for ever."""

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        import sys
        sys.path.insert(0, str(ROOT / "app"))

    def test_missing_quartz_is_named_and_the_listener_is_not_left_half_started(self):
        """Checks: Missing quartz is named and the listener is not left half started."""
        import sys
        import myhotkey
        blocked = {"Quartz": None}  # a None entry in sys.modules makes `import Quartz` raise ImportError, on any machine
        saved = {k: sys.modules.get(k) for k in blocked}
        sys.modules.update(blocked)
        try:
            listener = myhotkey.HotkeyListener(["command"], "d", lambda: None)
            with self.assertRaises(RuntimeError) as caught:
                listener.start()
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v
        self.assertIn("Quartz", str(caught.exception))
        self.assertIn("mlapp", str(caught.exception))
        self.assertIsNone(listener._listener)
        self.assertTrue(listener.healthy(), "nothing was started, so there is nothing for the watchdog to restart")


class ClockFailureIsSaidOnce(unittest.TestCase):
    """Tests of "clock failure is said once" (test_step20.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the same failure is printed once."""
    def test_the_same_failure_is_printed_once(self):
        """Checks: The same failure is printed once."""
        import io
        import sys
        from unittest import mock
        sys.path.insert(0, str(ROOT / "app"))
        sys.path.insert(0, str(ROOT / "cli"))
        import mytimerdisplay as D
        D._WARNED.clear()
        err = io.StringIO()
        with mock.patch.object(D.sys, "platform", "darwin"), mock.patch.object(D, "ClockPanel", side_effect=ImportError("No module named 'AppKit'")), \
                mock.patch.object(D.sys, "stderr", err):
            results = [D.make_clock(object()) for _ in range(4)]
        self.assertEqual(results, [None] * 4)
        self.assertEqual(err.getvalue().count("big clock failed"), 1)
        self.assertIn("mlapp", err.getvalue())


class DocsIndexIsComplete(unittest.TestCase):
    """Step 20.16: every page of docs/ is listed in docs/README.md (a page nobody can find does not exist)."""

    def test_every_doc_page_is_in_the_readme(self):
        """Checks: Every doc page is in the readme."""
        readme = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        missing = [p.name for p in sorted((ROOT / "docs").glob("*.md")) if p.name != "README.md" and p.name not in readme]
        self.assertEqual(missing, [], "docs/README.md does not mention: " + ", ".join(missing))

    def test_the_troubleshooting_page_explains_the_shutdown_loop(self):
        """Checks: The troubleshooting page explains the shutdown loop."""
        text = (ROOT / "docs" / "05-troubleshooting.md").read_text(encoding="utf-8")
        for needle in ("KeepAlive", "launchctl bootout", "pkill -9", "mylauncher-autostart stop"):
            self.assertIn(needle, text)


class MergeFavorites(unittest.TestCase):
    """Step 20.19, from a real unzip: `merge_conf.py` left an existing favorites.json alone, so the new version never brought its new favorites."""

    def run_merge(self, mine, dry=False):
        """Run merge_conf.py's main() on a temporary copy of the project.

        Args:
            mine: list of favourites to write as the user's conf/favorites.json, or None for no file.
            dry: True passes --dry-run (nothing should be written).

        Returns:
            tuple: (temp folder Path, the json module, so the test can read the result files). Asserts exit code 0.

        Side effects: copies defaults/ into a new temp folder and points merge_conf.HERE at it; the real conf/ is not touched.
        """
        import importlib.util
        import json
        import shutil
        import tempfile
        spec = importlib.util.spec_from_file_location("merge_conf", ROOT / "merge_conf.py")
        mc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mc)
        tmp = Path(tempfile.mkdtemp())
        (tmp / "conf").mkdir()
        shutil.copytree(ROOT / "defaults", tmp / "defaults")
        if mine is not None:
            (tmp / "conf" / "favorites.json").write_text(json.dumps(mine), encoding="utf-8")
        mc.HERE = tmp
        self.assertEqual(mc.main(["--dry-run"] if dry else []), 0)
        return tmp, json

    def test_new_favorites_are_added_and_yours_are_untouched(self):
        """Checks: New favorites are added and yours are untouched."""
        mine = [{"description": "shutdown, MY OWN shutdown", "command": "my-own-command", "confirm": True},
                {"description": "my_private, something only I have", "command": "true"}]
        tmp, json = self.run_merge(mine)
        got = json.loads((tmp / "conf" / "favorites.json").read_text(encoding="utf-8"))
        self.assertEqual(got[:2], mine)  # same entries, same order, same text
        names = [e["description"].split(",")[0] for e in got]
        self.assertEqual(len(names), len(set(names)), "no favorite is added twice")
        for needed in ("content_creation", "todo obsidian", "keepassxc", "arch_maintain"):
            self.assertIn(needed, names)
        self.assertNotIn("shutdown", names[2:])  # yours has that name: the shipped one is NOT added
        self.assertTrue((tmp / "conf" / "favorites.json.bak").exists())

    def test_second_run_changes_nothing_and_dry_run_writes_nothing(self):
        """Checks: Second run changes nothing and dry run writes nothing."""
        tmp, json = self.run_merge([{"description": "mine, x", "command": "true"}], dry=True)
        self.assertEqual(json.loads((tmp / "conf" / "favorites.json").read_text(encoding="utf-8")), [{"description": "mine, x", "command": "true"}])
        self.assertFalse((tmp / "conf" / "favorites.json.bak").exists())

    def test_no_file_means_a_copy(self):
        """Checks: No file means a copy."""
        tmp, json = self.run_merge(None)
        self.assertEqual((tmp / "conf" / "favorites.json").read_text(encoding="utf-8"), (ROOT / "defaults" / "favorites.json").read_text(encoding="utf-8"))


# --------------------------------------------------------------------------------------------------------------------------------------
# Step 20.20: unlock (KeePassXC / Passwords), the docker list, the fixed searx.sh and mysearx.py
# --------------------------------------------------------------------------------------------------------------------------------------
import json as _json
import os as _os
import subprocess as _subprocess
import sys as _sys
import tempfile as _tempfile
import importlib.util as _importlib_util

_sys.path.insert(0, str(ROOT / "cli"))
import myunlock  # noqa: E402


class FakeProcess:
    """Fake child process with a stdin you can write to; records what was written and whether stdin was closed.

    Used by Unlock.run_unlock as the fake result of popen (KeePassXC reading the password from a pipe).
    """
    def __init__(self):
        """Start with nothing written, not closed; stdin is the object itself."""
        self.written = []
        self.closed = False
        self.stdin = self

    def write(self, text):
        """Remember the text written to stdin."""
        self.written.append(text)

    def close(self):
        """Remember that stdin was closed."""
        self.closed = True


class Unlock(unittest.TestCase):
    """Tests of "unlock" (test_step20.py): 10 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: keepassxc gets the password through a pipe never on a command line; keepassxc problems are said in words; passwords app opened then typed with the password in the environment; an app that was already open gets no keystrokes."""
    KP = myunlock.UnlockApp("keepassxc", "keypasswd", "/db/passwords.kdbx")
    PW = myunlock.UnlockApp("Passwords", "basic", wait=0, mode="type")
    CB = myunlock.UnlockApp("Passwords", "basic")  # the default mode: clipboard

    def run_unlock(self, entry, *, exists=lambda p: True, running=False, open_code=0, typed_code=0, copy_code=0):
        """Call myunlock.unlock with fake pgrep/open/osascript/pbcopy/popen so no real program runs.

        Args:
            entry: the unlock entry dict under test.
            exists: fake os.path.exists-like function (default: every path exists).
            running: True makes `pgrep` report the app as running.
            open_code, typed_code, copy_code: exit codes of the fake open, osascript (typing) and pbcopy commands.

        Returns:
            tuple: ((ok, message) from unlock, list of (command, kwargs) calls, list of (command, kwargs, FakeProcess) popen calls).
        The password used is the fake "s3cret"; the sleep function does nothing.
        """
        calls, procs = [], []

        def run(cmd, **kw):
            """Fake subprocess.run: record the call and return a CompletedProcess whose exit code depends on the program name."""
            calls.append((cmd, kw))
            code = {"pgrep": 0 if running else 1, "open": open_code, "osascript": typed_code, "pbcopy": copy_code}[cmd[0]]
            return _subprocess.CompletedProcess(cmd, code, "", "boom" if code else "")

        def popen(cmd, **kw):
            """Fake subprocess.Popen: record the call and return a FakeProcess."""
            procs.append((cmd, kw, FakeProcess()))
            return procs[-1][2]

        result = myunlock.unlock(entry, "s3cret", "/kp/keepassxc", popen=popen, run=run, sleep=lambda s: None, exists=exists)
        return result, calls, procs

    def test_keepassxc_gets_the_password_through_a_pipe_never_on_a_command_line(self):
        """Checks: Keepassxc gets the password through a pipe never on a command line."""
        (ok, message), calls, procs = self.run_unlock(self.KP)
        self.assertTrue(ok)
        cmd, kw, proc = procs[0]
        self.assertEqual(cmd, ["/kp/keepassxc", "--pw-stdin", "/db/passwords.kdbx"])
        self.assertEqual(proc.written, ["s3cret\n"])
        self.assertTrue(proc.closed)
        self.assertNotIn("s3cret", " ".join(cmd) + message)

    def test_keepassxc_problems_are_said_in_words(self):
        """Checks: Keepassxc problems are said in words."""
        ok, message = self.run_unlock(self.KP, exists=lambda p: p != "/kp/keepassxc")[0]
        self.assertFalse(ok); self.assertIn("not found", message)
        ok, message = self.run_unlock(self.KP, exists=lambda p: p != "/db/passwords.kdbx")[0]
        self.assertFalse(ok); self.assertIn("database does not exist", message)
        ok, message = self.run_unlock(myunlock.UnlockApp("keepassxc", "k"))[0]
        self.assertFalse(ok); self.assertIn("needs", message)

    def test_passwords_app_opened_then_typed_with_the_password_in_the_environment(self):
        """Checks: Passwords app opened then typed with the password in the environment."""
        (ok, message), calls, _ = self.run_unlock(self.PW)
        self.assertTrue(ok)
        names = [c[0][0] for c in calls]
        self.assertEqual(names, ["pgrep", "open", "osascript"])
        osascript_cmd, kw = calls[2]
        self.assertNotIn("s3cret", " ".join(osascript_cmd))  # not in `ps`
        self.assertEqual(kw["env"]["ML_UNLOCK_PW"], "s3cret")

    def test_an_app_that_was_already_open_gets_no_keystrokes(self):
        """Checks: An app that was already open gets no keystrokes."""
        (ok, message), calls, _ = self.run_unlock(self.PW, running=True)
        self.assertTrue(ok)
        self.assertNotIn("osascript", [c[0][0] for c in calls])
        self.assertIn("typed nothing", message)

    def test_bad_mode_or_clear_after_are_refused_in_the_config(self):
        """Checks: Bad mode or clear after are refused in the config."""
        from myconfig import ConfigError, parse_unlock_apps
        with self.assertRaisesRegex(ConfigError, "mode"):
            parse_unlock_apps([{"app": "Passwords", "key": "basic", "mode": "magic"}])
        with self.assertRaisesRegex(ConfigError, "clear_after"):
            parse_unlock_apps([{"app": "Passwords", "key": "basic", "clear_after": -1}])
        (a,) = parse_unlock_apps([{"app": "Passwords", "key": "basic"}])
        self.assertEqual((a.mode, a.clear_after), ("clipboard", 30))

    def test_typing_failure_points_at_the_accessibility_permission(self):
        """Checks: Typing failure points at the accessibility permission."""
        ok, message = self.run_unlock(self.PW, typed_code=1)[0]
        self.assertFalse(ok)
        self.assertIn("Accessibility", message)
        ok, message = self.run_unlock(self.PW, open_code=1)[0]
        self.assertFalse(ok)
        self.assertIn("could not open", message)

    def test_the_default_for_a_mac_app_is_the_clipboard(self):
        """Checks: The default for a mac app is the clipboard."""
        self.assertEqual(self.CB.mode, "clipboard")
        (ok, message), calls, procs = self.run_unlock(self.CB)
        self.assertTrue(ok)
        self.assertIn("Command+V", message)
        names = [c[0][0] for c in calls]
        self.assertEqual(names[:2], ["open", "pbcopy"])
        self.assertNotIn("pgrep", names)
        self.assertEqual(calls[1][1]["input"], "s3cret")  # through stdin of pbcopy, never an argument
        self.assertIn("osascript", names)  # the notification tells you what to do
        self.assertNotIn("s3cret", " ".join(" ".join(c[0]) for c in calls))
        cmd = procs[0][0]  # the background emptying of the clipboard: only a fingerprint, never the password
        self.assertEqual(cmd[:2], ["/bin/sh", "-c"])
        self.assertIn("sleep 30", cmd[2])
        self.assertNotIn("s3cret", cmd[2])
        import hashlib
        self.assertIn(hashlib.sha256(b"s3cret").hexdigest(), cmd[2])
        self.assertNotIn("keystroke", " ".join(" ".join(c[0]) for c in calls))  # nothing is typed

    def test_clipboard_never_cleared_when_clear_after_is_zero_and_failures_are_said(self):
        """Checks: Clipboard never cleared when clear after is zero and failures are said."""
        (ok, message), calls, procs = self.run_unlock(myunlock.UnlockApp("Passwords", "basic", clear_after=0))
        self.assertTrue(ok)
        self.assertEqual(procs, [])
        ok, message = self.run_unlock(self.CB, copy_code=1)[0]
        self.assertFalse(ok); self.assertIn("could not copy", message)
        ok, message = self.run_unlock(self.CB, open_code=1)[0]
        self.assertFalse(ok); self.assertIn("could not open", message)

    def test_find_app_ignores_case(self):
        """Checks: Find app ignores case."""
        apps = (self.KP, self.PW)
        self.assertIs(myunlock.find_app(apps, "PASSWORDS"), self.PW)
        self.assertIs(myunlock.find_app(apps, " KeePassXC "), self.KP)
        self.assertIsNone(myunlock.find_app(apps, "nothing"))

    def test_the_shipped_configuration_has_both_pairs_and_no_password(self):
        """Checks: The shipped configuration has both pairs and no password."""
        for name in ("defaults",):  # conf/ holds YOUR paths (your own kdbx file name)
            data = _json.loads((ROOT / name / "myconfiguration.json").read_text(encoding="utf-8"))
            apps = {a["app"]: a for a in data["unlock"]["apps"]}
            self.assertEqual(apps["keepassxc"]["key"], "keypasswd")
            self.assertTrue(apps["keepassxc"]["database"].endswith("passwords.kdbx"))
            self.assertEqual(apps["Passwords"]["key"], "basic")
            self.assertEqual(apps["Passwords"]["mode"], "clipboard")
            self.assertNotIn("password", _json.dumps(data["unlock"]).replace("keypasswd", "").replace("passwords.kdbx", "").replace("Passwords", ""))


class DockerList(unittest.TestCase):
    """Tests of "docker list" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the list has the requested commands; every command is valid shell."""
    def entries(self, folder):
        """Read docker.json in a folder of the project and return it parsed.

        Args:
            folder: sub-folder of the project root, e.g. "defaults".
        """
        return _json.loads((ROOT / folder / "docker.json").read_text(encoding="utf-8"))

    def test_the_list_has_the_requested_commands(self):
        """Checks: The list has the requested commands."""
        for folder in ("conf", "defaults"):
            names = [e["description"].split(",")[0] for e in self.entries(folder)]
            self.assertEqual(names[:2], ["searx start", "searx stop"])
            self.assertIn("quit", names)
            by_name = {e["description"].split(",")[0]: e for e in self.entries(folder)}
            self.assertIn("searx.sh start", by_name["searx start"]["command"])
            self.assertIn("stop --all", by_name["searx stop"]["command"])  # always quits Docker Desktop, even with other containers

    def test_every_command_is_valid_shell(self):
        """Checks: Every command is valid shell."""
        for entry in self.entries("conf"):
            done = _subprocess.run(["sh", "-n", "-c", entry["command"]], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, entry["command"] + done.stderr)


class SearxScript(unittest.TestCase):
    """scripts/searx.sh run for real with FAKE docker / osascript / pgrep / pkill / sleep, so nothing real is touched."""

    SCRIPT = ROOT / "scripts" / "searx.sh"

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = Path(_tempfile.mkdtemp())
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.state = self.tmp / "running"
        self.state.write_text("1")
        self.log = self.tmp / "log"
        self.log.write_text("")
        S, L = self.state, self.log
        stubs = {
            "pgrep": f'[ -f {S} ]',
            "sleep": "exit 0",
            "osascript": f'echo "osascript $*" >> {L}; [ -f {self.tmp}/stubborn ] || rm -f {S}',
            "pkill": f'echo "pkill $*" >> {L}; case "$1" in -9) rm -f {S};; esac; [ -f {self.tmp}/hopeless ] || case "$1" in -9) :;; *) rm -f {S};; esac',
            "docker": (f'case "$1" in info) [ -f {S} ];; ps) echo c1; echo c2;; desktop) exit 1;; version) exit 0;; '
                       f'*) echo "docker $*" >> {L};; esac'),
        }
        for name, body in stubs.items():
            f = self.bin / name
            f.write_text("#!/bin/sh\n" + body + "\n")
            f.chmod(0o755)

    def run_script(self, *args, **env):
        """Run scripts/searx.sh with bash in a sandbox of stub programs.

        Args:
            *args: arguments for the script.
            **env: extra environment variables.

        Returns:
            CompletedProcess: with captured text output. PATH starts with the stub folder self.bin; SEARX_HOME is in the temp folder; 60 s timeout.
        """
        e = dict(_os.environ, PATH=f"{self.bin}:/usr/bin:/bin", SEARX_HOME=str(self.tmp / "home"), SEARX_CONF="/nonexistent", DOCKER_QUIT_WAIT="4", NO_COLOR="1", **env)
        return _subprocess.run(["bash", str(self.SCRIPT), *args], capture_output=True, text=True, env=e, timeout=60)

    def test_it_is_valid_bash(self):
        """Checks: It is valid bash."""
        self.assertEqual(_subprocess.run(["bash", "-n", str(self.SCRIPT)]).returncode, 0)

    def test_stop_all_stops_every_container_and_quits_docker_even_when_others_run(self):
        """Checks: Stop all stops every container and quits docker even when others run."""
        done = self.run_script("stop", "--all")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        log = self.log.read_text()
        self.assertIn("docker stop c1 c2", log)  # the other containers are stopped politely first
        self.assertIn('osascript -e quit app "Docker"', log)  # the normal Quit, not a kill
        self.assertNotIn("pkill", log)
        self.assertFalse(self.state.exists())

    def test_quit_does_the_same_without_searxng(self):
        """Checks: Quit does the same without searxng."""
        done = self.run_script("quit")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("docker stop c1 c2", self.log.read_text())
        self.assertFalse(self.state.exists())

    def test_the_old_stop_still_leaves_docker_alone_when_it_was_not_started_by_the_script(self):
        """Checks: The old stop still leaves docker alone when it was not started by the script."""
        done = self.run_script("stop")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn("osascript", self.log.read_text())
        self.assertTrue(self.state.exists())

    def test_sigkill_is_the_very_last_resort(self):
        """Checks: Sigkill is the very last resort."""
        (self.tmp / "stubborn").write_text("")  # the normal Quit does nothing
        (self.tmp / "hopeless").write_text("")  # SIGTERM does nothing either
        done = self.run_script("quit")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        pkills = [line for line in self.log.read_text().splitlines() if line.startswith("pkill")]
        self.assertTrue(pkills[0].startswith("pkill -f"), pkills)  # first the polite SIGTERM
        self.assertTrue(any(" -9 " in line + " " for line in pkills), pkills)  # then, only then, -9
        self.assertLess(next(i for i, l in enumerate(pkills) if "-9" not in l), next(i for i, l in enumerate(pkills) if "-9" in l))
        self.assertIn("virtual machine", done.stderr + done.stdout)  # the warning about the virtual machine

    def test_help_lists_the_new_commands(self):
        """Checks: Help lists the new commands."""
        out = self.run_script("help").stdout
        self.assertIn("stop --all", out)
        self.assertIn("searx.sh quit", out)


def load_mysearx():
    """Import extras/mysearx.py as a fresh module and return it (it is not on sys.path as a normal module).

    Note: registers it in sys.modules first because @dataclass looks its own module up there.
    """
    spec = _importlib_util.spec_from_file_location("mysearx_extra", ROOT / "extras" / "mysearx.py")
    module = _importlib_util.module_from_spec(spec)
    _sys.modules["mysearx_extra"] = module  # @dataclass looks its own module up here
    spec.loader.exec_module(module)
    return module


class MySearxGather(unittest.TestCase):
    """Tests of "my searx gather" (test_step20.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults are gentler; video pages never use a download place and failures are replaced; the pause doubles after too many requests and is capped; the pause stays when no engine complains."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.m = load_mysearx()
        self.cfg = self.m.SearxConfig(fetch=True, fetch_pages=2, pages=1, delay=2.5)

    def response(self, urls, unresponsive=()):
        """Build a fake SearxResponse.

        Args:
            urls: list of result URLs (titles are t0, t1, ...).
            unresponsive: names of search engines that did not answer.

        Returns:
            SearxResponse: query "q", total_found = number of urls.
        """
        return self.m.SearxResponse(query="q", results=[self.m.SearxResult(title=f"t{n}", url=u) for n, u in enumerate(urls)],
                                    unresponsive=list(unresponsive), total_found=len(urls))

    def test_defaults_are_gentler(self):
        """Checks: Defaults are gentler."""
        self.assertEqual((self.m.DEFAULT_DELAY, self.m.DEFAULT_PAGES), (2.5, 1))

    def test_video_pages_never_use_a_download_place_and_failures_are_replaced(self):
        """Checks: Video pages never use a download place and failures are replaced."""
        urls = ["https://www.youtube.com/watch?v=1", "https://youtu.be/2", "https://a.example/1", "https://b.example/2", "https://c.example/3", "https://d.example/4"]
        fetched = []

        def fake_fetch(url, max_chars=0, timeout=0):
            """Fake page fetcher: record the URL, fail for the first example URL, otherwise return "text of <url>".

            Raises:
                SearxError: "HTTP 403" for https://a.example/1.
            """
            fetched.append(url)
            if url == "https://a.example/1":
                raise self.m.SearxError("HTTP 403")
            return "text of " + url

        self.m.search = lambda *a, **k: self.response(urls)
        self.m.fetch_page_text = fake_fetch
        self.m._sleep = lambda s: None
        out = self.m.gather("q", config=self.cfg)
        self.assertFalse(any("youtu" in u for u in fetched), fetched)
        self.assertEqual(sorted(out.pages), ["https://b.example/2", "https://c.example/3"])  # a failed page was replaced by the next ones
        self.assertTrue(any("a.example" in e and "403" in e for e in out.errors))

    def test_the_pause_doubles_after_too_many_requests_and_is_capped(self):
        """Checks: The pause doubles after too many requests and is capped."""
        sleeps = []
        self.m._sleep = sleeps.append
        self.m.search = lambda *a, **k: self.response(["https://x.example/%d" % len(sleeps)], ["brave: too many requests"])
        self.m.gather(["a", "b", "c", "d", "e", "f", "g", "h"], config=self.m.SearxConfig(fetch=False, pages=1, delay=2.5))
        # the first search is answered with a complaint, so the wait BEFORE the second one is already doubled
        self.assertEqual(sleeps[:4], [5.0, 10.0, 20.0, 20.0])
        self.assertEqual(max(sleeps), self.m.MAX_DELAY)

    def test_the_pause_stays_when_no_engine_complains(self):
        """Checks: The pause stays when no engine complains."""
        sleeps = []
        self.m._sleep = sleeps.append
        self.m.search = lambda *a, **k: self.response(["https://x.example/%d" % len(sleeps)])
        self.m.gather(["a", "b", "c"], config=self.m.SearxConfig(fetch=False, pages=1, delay=2.5))
        self.assertEqual(sleeps, [2.5, 2.5])


# --------------------------------------------------------------------------------------------------------------------------------------
# Step 20.21: the polite SearXNG search (ml searx / docker search_searx), Zen on start, content_creation without searx
# --------------------------------------------------------------------------------------------------------------------------------------
import mysearxsearch as mss  # noqa: E402


class PoliteSearch(unittest.TestCase):
    """Tests of "polite search" (test_step20.py): 10 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: one request and the excluded sites are hidden; denied waits 30 60 120 and stops after four denials; it recovers when the engines answer after a wait; a captcha calls you and opens the browser and asks."""
    S = mss.SearxSettings()

    def data(self, urls=(), notes=()):
        """Build a fake SearXNG JSON answer.

        Args:
            urls: result URLs (titles T0, T1, ...; content "<b>text</b> n").
            notes: strings "engine: reason" turned into unresponsive_engines entries.

        Returns:
            dict: like SearXNG's real JSON, with only the fields the code reads.
        """
        return {"results": [{"title": f"T{n}", "url": u, "content": "<b>text</b> " + str(n)} for n, u in enumerate(urls)], "unresponsive_engines": [list(n.split(": ", 1)) for n in notes]}

    def run_search(self, answers, ask=None):
        """answers: a list of fetch() results, one per request. Returns (Answer or exception, log)."""
        log, queue = [], list(answers)
        fakes = dict(fetch=lambda q, s: (log.append(("fetch", q)), queue.pop(0))[1], sleep=lambda t: log.append(("sleep", t)), say=lambda t: log.append(("say", t)),
                     notify=lambda t: log.append(("notify", t)), open_page=lambda u, b: log.append(("open", u, b)), ask=ask)
        try:
            return mss.search("properties of groups", self.S, **fakes), log
        except mss.SearxProblem as exc:
            return exc, log

    def test_one_request_and_the_excluded_sites_are_hidden(self):
        """Checks: One request and the excluded sites are hidden."""
        answer, log = self.run_search([self.data(["https://www.youtube.com/watch?v=1", "https://a.example/x", "https://facebook.com/p", "https://b.example/y"])])
        self.assertEqual([u for _t, u, _s in answer.results], ["https://a.example/x", "https://b.example/y"])
        self.assertEqual(answer.dropped, 2)
        self.assertEqual([e for e in log if e[0] == "fetch"], [("fetch", "properties of groups")])  # ONE request
        self.assertEqual(answer.results[0][2], "text 1")  # html in the snippet is removed
        self.assertIn("hidden", mss.format_answer(answer, "q"))

    def test_denied_waits_30_60_120_and_stops_after_four_denials(self):
        """Checks: Denied waits 30 60 120 and stops after four denials."""
        denied = self.data(notes=["brave: too many requests"])
        result, log = self.run_search([denied] * 4)
        self.assertIsInstance(result, mss.SearxProblem)
        self.assertEqual([e[1] for e in log if e[0] == "sleep"], [30, 60, 120])  # no wait after the last one
        self.assertEqual(len([e for e in log if e[0] == "fetch"]), 4)  # never a fifth request
        self.assertIn("4 times", str(result))
        self.assertIn("docker searx restart", str(result))

    def test_it_recovers_when_the_engines_answer_after_a_wait(self):
        """Checks: It recovers when the engines answer after a wait."""
        result, log = self.run_search([self.data(notes=["duckduckgo: Suspended: too many requests"]), self.data(["https://a.example/x"])])
        self.assertEqual(len(result.results), 1)
        self.assertEqual([e[1] for e in log if e[0] == "sleep"], [30])

    def test_a_captcha_calls_you_and_opens_the_browser_and_asks(self):
        """Checks: A captcha calls you and opens the browser and asks."""
        asked = []
        result, log = self.run_search([self.data(notes=["duckduckgo: CAPTCHA"]), self.data(["https://a.example/x"])], ask=lambda p: asked.append(p) or "")
        self.assertEqual(len(result.results), 1)
        kinds = [e[0] for e in log]
        self.assertIn("notify", kinds)
        opened = [e for e in log if e[0] == "open"][0]
        self.assertTrue(opened[1].startswith("https://duckduckgo.com/?q=properties%20of%20groups"), opened)
        self.assertEqual(opened[2], "Zen")
        self.assertEqual(len(asked), 1)

    def test_q_at_the_captcha_question_stops(self):
        """Checks: Q at the captcha question stops."""
        result, log = self.run_search([self.data(notes=["brave: CAPTCHA"])] * 3, ask=lambda p: "q")
        self.assertIsInstance(result, mss.SearxProblem)
        self.assertEqual(len([e for e in log if e[0] == "fetch"]), 1)
        self.assertIn("search.brave.com", [e for e in log if e[0] == "open"][0][1])

    def test_no_results_and_nobody_complained_is_an_honest_answer_without_waiting(self):
        """Checks: No results and nobody complained is an honest answer without waiting."""
        result, log = self.run_search([self.data()])
        self.assertEqual(result.results, [])
        self.assertEqual([e for e in log if e[0] == "sleep"], [])
        self.assertIn("No results", mss.format_answer(result, "q"))

    def test_only_excluded_results_are_said(self):
        """Checks: Only excluded results are said."""
        result, _ = self.run_search([self.data(["https://youtube.com/a"])])
        self.assertIsInstance(result, mss.SearxProblem)
        self.assertIn("excluded", str(result))

    def test_empty_question_and_denial_words(self):
        """Checks: Empty question and denial words."""
        with self.assertRaises(mss.SearxProblem):
            mss.search("   ", self.S, fetch=lambda q, s: {})
        for note in ("brave: too many requests", "x: CAPTCHA", "wikidata: Suspended: access denied"):
            self.assertTrue(mss.is_denied([note]))
        self.assertFalse(mss.is_denied(["x: timeout"]))

    def test_the_settings_are_checked(self):
        """Checks: The settings are checked."""
        from myconfig import ConfigError, parse_searx
        s = parse_searx({})
        self.assertEqual((s.max_denials, s.wait_seconds, s.browser), (4, 30.0, "Zen"))
        for bad in ({"url": "localhost"}, {"results": 0}, {"max_denials": 2.5}, {"exclude": [1]}, {"wait_seconds": "x"}):
            with self.assertRaises(ConfigError, msg=str(bad)):
                parse_searx(bad)

    def test_the_cli_command_exists_and_says_what_is_missing(self):
        """Checks: The cli command exists and says what is missing."""
        done = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), "searx"], capture_output=True, text=True, cwd=str(ROOT), stdin=_subprocess.DEVNULL)
        self.assertEqual(done.returncode, 2)
        self.assertIn("say what to search for", done.stderr)


class DockerSearchRow(unittest.TestCase):
    """Tests of "docker search row" (test_step20.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the row runs ml searx with one safely quoted word; without a question it refuses; the list shows search searx restart and the start opens zen in workspace z."""
    def run_ml(self, *args):
        """Run cli/mylauncher.py as a real subprocess.

        Args:
            *args: command-line arguments.

        Returns:
            tuple: (exit code, stdout, stderr) run in the project root.
        """
        done = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), *args], capture_output=True, text=True, cwd=str(ROOT))
        return done.returncode, done.stdout, done.stderr

    def test_the_row_runs_ml_searx_with_one_safely_quoted_word(self):
        """Checks: The row runs ml searx with one safely quoted word."""
        code, out, _ = self.run_ml("run", "docker search_searx it's $HOME; rm -rf x", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("ml searx -- 'it'\"'\"'s $HOME; rm -rf x'", out)

    def test_without_a_question_it_refuses(self):
        """Checks: Without a question it refuses."""
        code, _, err = self.run_ml("run", "docker search_searx", "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("what to search", err)

    def test_the_list_shows_search_searx_restart_and_the_start_opens_zen_in_workspace_z(self):
        """Checks: The list shows search searx restart and the start opens zen in workspace z."""
        for folder in ("conf", "defaults"):
            entries = {e["description"].split(",")[0]: e for e in _json.loads((ROOT / folder / "docker.json").read_text(encoding="utf-8"))}
            self.assertIn("search_searx", entries)
            self.assertIn("searx.sh restart", entries["searx restart"]["command"])
            start = entries["searx start"]
            self.assertIn('open -a "Zen" "http://localhost:8080/"', start["command"])
            self.assertTrue(start["command"].index("searx.sh start") < start["command"].index("open -a"))
            self.assertIn("&&", start["command"])  # Zen opens only when the start WORKED
            self.assertEqual(start["workspace"], "Z")


class MergeOldShipped(unittest.TestCase):
    """Tests of "merge old shipped" (test_step20.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the old searx start is upgraded but an edited one is not."""
    def test_the_old_searx_start_is_upgraded_but_an_edited_one_is_not(self):
        """Checks: The old searx start is upgraded but an edited one is not."""
        import importlib.util, tempfile, shutil
        spec = importlib.util.spec_from_file_location("merge_conf21", ROOT / "merge_conf.py")
        mc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mc)
        new = _json.loads((ROOT / "defaults" / "docker.json").read_text(encoding="utf-8"))
        old = [{"description": "searx start, old", "command": "bash ~/macOS/scripts/searx.sh start", "terminal": True}]
        log = []
        self.assertTrue(mc.merge_favorites(old, new, log))
        self.assertIn("open -a", old[0]["command"])
        mine = [{"description": "searx start, mine", "command": "bash ~/macOS/scripts/searx.sh start --my-own-flag", "terminal": True}]
        mc.merge_favorites(mine, new, [])
        self.assertEqual(mine[0]["command"], "bash ~/macOS/scripts/searx.sh start --my-own-flag")


class SearxShReconfigure(SearxScript):
    """Tests of "searx sh reconfigure" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: reconfigure keeps the secret key and saves the old file; without an old file a new secret is made."""
    def test_reconfigure_keeps_the_secret_key_and_saves_the_old_file(self):
        """Checks: Reconfigure keeps the secret key and saves the old file."""
        home = self.tmp / "home"
        (home / "config").mkdir(parents=True)
        (home / "config" / "settings.yml").write_text('server:\n  secret_key: "keepme123"\n  limiter: false\n')
        done = self.run_script("reconfigure")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        text = (home / "config" / "settings.yml").read_text()
        self.assertIn('secret_key: "keepme123"', text)
        self.assertIn("suspended_times", text)
        self.assertIn("SearxEngineTooManyRequests: 900", text)
        self.assertIn("- json", text)
        self.assertEqual(len(list((home / "config").glob("settings.yml.bak-*"))), 1)

    def test_without_an_old_file_a_new_secret_is_made(self):
        """Checks: Without an old file a new secret is made."""
        done = self.run_script("reconfigure")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        import re
        text = (self.tmp / "home" / "config" / "settings.yml").read_text()
        self.assertTrue(re.search(r'secret_key: "[0-9a-f]{8,}"', text))


class MySearxPatience(MySearxGather):
    """Tests of "my searx patience" (test_step20.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults; patient search waits 30 60 120 then stops after four; patient search captcha calls you and opens zen; an honest empty answer is returned without waiting."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.log = []
        self.m._sleep = lambda t: self.log.append(("sleep", t))

    def cfg2(self, **kw):
        """Build a SearxConfig for the patience tests: no page fetching, 1 page, 2.5 s delay.

        Args:
            **kw: more SearxConfig fields.
        """
        return self.m.SearxConfig(fetch=False, pages=1, delay=2.5, **kw)

    def test_defaults(self):
        """Checks: Defaults."""
        self.assertEqual((self.m.DEFAULT_QUERIES, self.m.MAX_DENIALS, self.m.DENIAL_WAIT), (2, 4, 30.0))

    def test_patient_search_waits_30_60_120_then_stops_after_four(self):
        """Checks: Patient search waits 30 60 120 then stops after four."""
        self.m.search = lambda *a, **k: self.response([], ["brave: too many requests"])
        with self.assertRaises(self.m.SearxError) as caught:
            self.m.patient_search("Isomorphism", config=self.cfg2(), say=lambda t: None, attention=lambda t: None, open_page=lambda u, b: None)
        self.assertEqual([e[1] for e in self.log], [30, 60, 120])
        self.assertIn("4 times", str(caught.exception))

    def test_patient_search_captcha_calls_you_and_opens_zen(self):
        """Checks: Patient search captcha calls you and opens zen."""
        calls = []
        replies = iter([self.response([], ["duckduckgo: CAPTCHA"]), self.response(["https://a.example/x"])])
        self.m.search = lambda *a, **k: next(replies)
        out = self.m.patient_search("Isomorphism", config=self.cfg2(), say=lambda t: None, attention=lambda t: calls.append(("attention", t)),
                                    open_page=lambda u, b: calls.append(("open", u, b)), ask=lambda p: "")
        self.assertEqual(len(out.results), 1)
        self.assertEqual(calls[0][0], "attention")
        self.assertEqual(calls[1][2], "Zen")
        self.assertIn("duckduckgo.com", calls[1][1])

    def test_an_honest_empty_answer_is_returned_without_waiting(self):
        """Checks: An honest empty answer is returned without waiting."""
        self.m.search = lambda *a, **k: self.response([], [])
        out = self.m.patient_search("zzzz", config=self.cfg2(), say=lambda t: None)
        self.assertEqual(out.results, [])
        self.assertEqual(self.log, [])

    def test_gather_stops_after_four_denials_and_never_makes_a_fifth_request(self):
        """Checks: Gather stops after four denials and never makes a fifth request."""
        made = []
        self.m.search = lambda q, **k: (made.append(q), self.response([], ["google: Suspended: too many requests"]))[1]
        with self.assertRaises(self.m.SearxError):
            self.m.gather(["a", "b", "c", "d", "e", "f"], config=self.cfg2())
        self.assertEqual(len(made), 4)
        self.assertEqual([t for _k, t in self.log], [30.0, 60.0, 120.0])  # long waits that double, not 2.5 s


class ContentCreationWithoutSearx(unittest.TestCase):
    """Tests of "content creation without searx" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: no reference to searx is left except the pointer in the docstring; the steps and options."""
    def load(self):
        """Import extras/content_creation.py as a fresh module and return it (registered in sys.modules first)."""
        spec = _importlib_util.spec_from_file_location("content_creation_x", ROOT / "extras" / "content_creation.py")
        module = _importlib_util.module_from_spec(spec)
        _sys.modules["content_creation_x"] = module
        spec.loader.exec_module(module)
        return module

    def test_no_reference_to_searx_is_left_except_the_pointer_in_the_docstring(self):
        """Checks: No reference to searx is left except the pointer in the docstring."""
        text = (ROOT / "extras" / "content_creation.py").read_text(encoding="utf-8")
        code = text.split('"""', 2)[2]  # everything after the module docstring
        self.assertNotIn("searx", code.lower())
        self.assertNotIn("research", code.lower())

    def test_the_steps_and_options(self):
        """Checks: The steps and options."""
        import types
        try:
            import rich.console, rich.text  # noqa: F401  the real one, when it is installed
        except ImportError:  # a stand-in: the module only needs Console and Text
            for name in ("rich", "rich.console", "rich.text"):
                _sys.modules[name] = types.ModuleType(name)
            _sys.modules["rich.console"].Console = lambda *a, **k: None
            _sys.modules["rich.text"].Text = lambda *a, **k: None
        module = self.load()
        self.assertEqual(module.STEP_KEYS, ["frontmatter", "latex", "links", "images", "quotes", "render", "expand"])
        self.assertEqual(module.how_to_fix(module.StepResult("searx", "x", module.UNCHECKED, "boom")), [])


# --------------------------------------------------------------------------------------------------------------------------------------
# Step 20.22: {mylauncher}, Tor in Docker, copy-secrets (bankinter), youtube_stats
# --------------------------------------------------------------------------------------------------------------------------------------
import mytor  # noqa: E402
import myexecute  # noqa: E402

_sys.path.insert(0, str(ROOT / "tools"))


class SelfContainedPlaceholder(unittest.TestCase):
    """Tests of "self contained placeholder" (test_step20.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: expand; the install dir is this folder; new shipped entries do not depend on where the folder lives; a row gets the real folder."""
    def test_expand(self):
        """Checks: Expand."""
        self.assertEqual(myexecute.expand_placeholder("bash {mylauncher}/cli/ml x", Path("/a/b")), "bash /a/b/cli/ml x")
        self.assertEqual(myexecute.expand_placeholder("{mylauncher}/a {mylauncher}/b", Path("/x y")), "'/x y'/a '/x y'/b")  # a folder with a space stays ONE word
        self.assertEqual(myexecute.expand_placeholder("no placeholder", Path("/a")), "no placeholder")

    def test_the_install_dir_is_this_folder(self):
        """Checks: The install dir is this folder."""
        self.assertEqual(myexecute.INSTALL_DIR, ROOT)
        self.assertEqual(mytor.INSTALL_DIR, ROOT)

    def test_new_shipped_entries_do_not_depend_on_where_the_folder_lives(self):
        """Checks: New shipped entries do not depend on where the folder lives."""
        for folder, name in (("defaults", "docker.json"), ("defaults", "favorites.json"), ("conf", "docker.json"), ("conf", "favorites.json")):
            for entry in _json.loads((ROOT / folder / name).read_text(encoding="utf-8")):
                n = entry["description"].split(",")[0]
                if n.startswith("tor ") or n in ("bankinter", "youtube"):
                    self.assertIn("{mylauncher}", entry["command"], n)
                    self.assertNotIn("~/macOS", entry["command"], n)

    def test_a_row_gets_the_real_folder(self):
        """Checks: A row gets the real folder."""
        done = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), "run", "docker tor start", "--dry-run"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertIn(f"bash {ROOT}/cli/ml tor start", done.stdout)
        self.assertNotIn("{mylauncher}", done.stdout)


class TorFakes(unittest.TestCase):
    """Tests of "tor fakes" (test_step20.py): 13 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the compose file ships and is local only; start boots docker then compose then waits for the port; start problems are said; docker that never starts stops the wait."""
    CF = str(ROOT / "docker" / "tor" / "compose.yaml")
    S = mytor.TorSettings(compose_file=CF, port=9055, monitor_urls=("https://a.example", "https://b.example"))

    def cp(self, code=0, out="", err=""):
        """Make a fake CompletedProcess.

        Args:
            code: return code. out: stdout text. err: stderr text.
        """
        return _subprocess.CompletedProcess([], code, out, err)

    def fake_run(self, table, log):
        """table: function(cmd) -> CompletedProcess"""
        def run(cmd, **kw):
            """Fake subprocess.run: record (command, kwargs) in `log` and answer with the table function."""
            log.append((list(cmd), kw))
            return table(cmd)
        return run

    def test_the_compose_file_ships_and_is_local_only(self):
        """Checks: The compose file ships and is local only."""
        text = (ROOT / "docker" / "tor" / "compose.yaml").read_text(encoding="utf-8")
        self.assertIn("image: dockurr/tor", text)
        self.assertIn('"127.0.0.1:${TOR_PORT:-9050}:9050"', text)  # never published on the Wi-Fi
        self.assertIn("restart: unless-stopped", text)
        self.assertEqual(mytor.TorSettings().compose_path, ROOT / "docker" / "tor" / "compose.yaml")

    def test_start_boots_docker_then_compose_then_waits_for_the_port(self):
        """Checks: Start boots docker then compose then waits for the port."""
        log, state = [], {"docker": False, "tries": 0}

        def table(cmd):
            """Fake command table: `docker info` succeeds only after `open` was run; everything else succeeds."""
            if cmd[:2] == ["docker", "info"]:
                return self.cp(0 if state["docker"] else 1)
            if cmd[0] == "open":
                state["docker"] = True
            return self.cp(0)

        def is_open(host, port):
            """Fake port check: false twice, then true (counts the tries in state)."""
            state["tries"] += 1
            return state["tries"] >= 3

        slept, said = [], []
        result = mytor.start(self.S, run=self.fake_run(table, log), sleep=slept.append, say=said.append, is_open=is_open, app=ROOT)
        cmds = [c for c, _ in log]
        self.assertIn(["open", "-g", "-a", "Docker"], cmds)
        up = next((c, kw) for c, kw in log if c[:2] == ["docker", "compose"])
        self.assertEqual(up[0], ["docker", "compose", "-f", self.CF, "up", "-d"])
        self.assertEqual(up[1]["env"]["TOR_PORT"], "9055")
        self.assertIn("127.0.0.1:9055", result)
        self.assertEqual(slept, [2, 2])  # two polls of the port

    def test_start_problems_are_said(self):
        """Checks: Start problems are said."""
        with self.assertRaises(mytor.TorProblem) as c:
            mytor.start(mytor.TorSettings(compose_file="/nope/compose.yaml"), run=lambda *a, **k: self.cp())
        self.assertIn("missing", str(c.exception))
        log = []
        real = mytor.TorSettings(compose_file=str(ROOT / "docker/tor/compose.yaml"))
        with self.assertRaises(mytor.TorProblem) as c:  # docker is up, `compose up` fails
            mytor.start(real, run=self.fake_run(lambda cmd: self.cp(0) if cmd[1] == "info" else self.cp(1, err="boom"), log), sleep=lambda s: None, say=lambda t: None, is_open=lambda h, p: False, app=ROOT)
        self.assertIn("compose up failed", str(c.exception))
        with self.assertRaises(mytor.TorProblem) as c:  # never answers
            mytor.start(mytor.TorSettings(compose_file=str(ROOT / "docker/tor/compose.yaml"), start_wait=5), run=lambda cmd, **k: self.cp(0), sleep=lambda s: None, say=lambda t: None, is_open=lambda h, p: False, app=ROOT)
        self.assertIn("does not answer", str(c.exception))

    def test_docker_that_never_starts_stops_the_wait(self):
        """Checks: Docker that never starts stops the wait."""
        with self.assertRaises(mytor.TorProblem) as c:
            mytor.ensure_docker(mytor.TorSettings(docker_wait=6), run=lambda cmd, **k: self.cp(1 if cmd[:2] == ["docker", "info"] else 0), sleep=lambda s: None, say=lambda t: None, app=ROOT)
        self.assertIn("did not start", str(c.exception))
        with self.assertRaises(mytor.TorProblem):
            mytor.ensure_docker(self.S, run=lambda cmd, **k: self.cp(1), sleep=lambda s: None, say=lambda t: None, app=Path("/definitely/not/here"))

    def test_stop(self):
        """Checks: Stop."""
        log = []
        text = mytor.stop(self.S, run=self.fake_run(lambda cmd: self.cp(0), log))
        self.assertEqual(log[-1][0], ["docker", "compose", "-f", self.CF, "down"])
        self.assertIn("still open", text)
        self.assertIn("not running", mytor.stop(self.S, run=lambda cmd, **k: self.cp(1)))

    def ip_table(self, tor_ip="9.9.9.9", is_tor=True, codes=None):
        """Make a command table that fakes the `curl` calls of the Tor monitoring.

        Args:
            tor_ip: IP the Tor check page reports through the proxy.
            is_tor: value of IsTor reported through the proxy.
            codes: dict url -> HTTP code text; "000" simulates a connection failure (curl exit 7). Default code is "200".

        Returns:
            function: table(cmd) -> CompletedProcess, to pass to fake_run. Direct (non-proxy) checks always show IP 1.1.1.1, IsTor False.
        """
        codes = codes or {}

        def table(cmd):
            """Fake curl: answer /api/ip with the Tor check JSON (proxy or direct) and other URLs with their status code."""
            url = cmd[-1]
            if url.endswith("/api/ip"):
                if "--socks5-hostname" in cmd:
                    return self.cp(0, _json.dumps({"IsTor": is_tor, "IP": tor_ip}))
                return self.cp(0, _json.dumps({"IsTor": False, "IP": "1.1.1.1"}))
            code = codes.get(url, "200")
            return self.cp(0 if code != "000" else 7, code if code != "000" else "", "Failed to connect" if code == "000" else "")
        return table

    def test_monitoring_all_good(self):
        """Checks: Monitoring all good."""
        ok, report = mytor.monitoring(self.S, run=self.fake_run(self.ip_table(), []), is_open=lambda h, p: True)
        self.assertTrue(ok)
        self.assertIn("without Tor : 1.1.1.1", report)
        self.assertIn("through Tor : 9.9.9.9   (through Tor, as it should)", report)
        self.assertIn("UP: https://a.example returned HTTP 200", report)

    def test_monitoring_down_403_and_same_ip(self):
        """Checks: Monitoring down 403 and same ip."""
        ok, report = mytor.monitoring(self.S, run=self.fake_run(self.ip_table(codes={"https://a.example": "403", "https://b.example": "000"}), []), is_open=lambda h, p: True)
        self.assertFalse(ok)
        self.assertIn("DOWN or unexpected: https://a.example returned HTTP 403", report)
        self.assertIn("refuse Tor exit nodes", report)
        self.assertIn("returned HTTP 000 (Failed to connect)", report)
        ok, report = mytor.monitoring(self.S, run=self.fake_run(self.ip_table(tor_ip="1.1.1.1", is_tor=False), []), is_open=lambda h, p: True)
        self.assertFalse(ok)
        self.assertIn("not going through Tor", report)

    def test_a_3xx_is_up_and_urls_can_be_given(self):
        """Checks: A 3xx is up and urls can be given."""
        ok, report = mytor.monitoring(self.S, ["https://c.example"], run=self.fake_run(self.ip_table(codes={"https://c.example": "301"}), []), is_open=lambda h, p: True)
        self.assertTrue(ok)
        self.assertIn("https://c.example returned HTTP 301", report)
        self.assertNotIn("a.example", report)

    def test_monitoring_without_tor_says_what_to_do(self):
        """Checks: Monitoring without tor says what to do."""
        with self.assertRaises(mytor.TorProblem) as c:
            mytor.monitoring(self.S, is_open=lambda h, p: False)
        self.assertIn("docker tor start", str(c.exception))

    def test_curl_uses_socks5_hostname_so_tor_resolves_the_name(self):
        """Checks: Curl uses socks5 hostname so tor resolves the name."""
        cmd = mytor.curl_command(self.S, "https://x", through_tor=True, body=False)
        self.assertEqual(cmd[cmd.index("--socks5-hostname") + 1], "127.0.0.1:9055")
        self.assertIn("--max-time", cmd)
        self.assertEqual(cmd[-1], "https://x")
        self.assertNotIn("--socks5-hostname", mytor.curl_command(self.S, "https://x", through_tor=False, body=True))

    def test_main_action_exit_codes(self):
        """Checks: Main action exit codes."""
        code, text = mytor.main_action("monitoring", self.S, is_open=lambda h, p: False)
        self.assertEqual(code, 1)
        self.assertEqual(mytor.main_action("nonsense", self.S)[0], 2)

    def test_the_tor_settings_are_checked(self):
        """Checks: The tor settings are checked."""
        from myconfig import ConfigError, parse_tor
        t = parse_tor({})
        self.assertEqual((t.port, t.monitor_urls, t.timeout), (9050, ("https://justtothepoint.com",), 30.0))
        for bad in ({"port": 0}, {"port": 70000}, {"port": 9050.5}, {"monitor_urls": []}, {"monitor_urls": ["justtothepoint.com"]}, {"ip_check_url": "x"}, {"timeout": "a"}):
            with self.assertRaises(ConfigError, msg=str(bad)):
                parse_tor(bad)

    def test_the_cli_commands_exist(self):
        """Checks: The cli commands exist."""
        done = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), "tor", "monitoring"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(done.returncode, 1)
        self.assertIn("docker tor start", done.stdout + done.stderr)


class CopySecrets(unittest.TestCase):
    """Tests of "copy secrets" (test_step20.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the values are joined and only names are said; a copy failure is reported and nothing is scheduled; clear after zero schedules nothing; the shipped bankinter favorite is plain."""
    def run_copy(self, copy_code=0, **kw):
        """Call myunlock.copy_secrets with fake pbcopy and popen.

        Args:
            copy_code: exit code of the fake pbcopy (non-zero = failure with stderr "nope").
            **kw: more arguments for copy_secrets.

        Returns:
            tuple: ((ok, message), list of (command, kwargs) run calls, list of popen commands). The fake secrets are made up.
        """
        calls, procs = [], []

        def run(cmd, **k):
            """Fake subprocess.run: record the call; pbcopy returns copy_code, everything else succeeds."""
            calls.append((cmd, k))
            return _subprocess.CompletedProcess(cmd, copy_code if cmd[0] == "pbcopy" else 0, "", "nope" if copy_code and cmd[0] == "pbcopy" else "")

        def popen(cmd, **k):
            """Fake Popen: record the command and return None (nothing is started)."""
            procs.append(cmd)
            return None

        return myunlock.copy_secrets(["bankinterUsername", "bankinterPassword"], ["u5er", "p@ss;word"], ";", run=run, popen=popen, **kw), calls, procs

    def test_the_values_are_joined_and_only_names_are_said(self):
        """Checks: The values are joined and only names are said."""
        (ok, message), calls, procs = self.run_copy()
        self.assertTrue(ok)
        self.assertEqual(calls[0][0], ["pbcopy"])
        self.assertEqual(calls[0][1]["input"], "u5er;p@ss;word")  # through stdin of pbcopy
        everything = message + " ".join(" ".join(c[0]) for c in calls) + " ".join(procs[0])
        self.assertNotIn("p@ss", everything)
        self.assertNotIn("u5er", everything)
        self.assertIn("bankinterUsername;bankinterPassword", message)
        self.assertIn("emptied in 30 s", message)
        import hashlib
        self.assertIn(hashlib.sha256(b"u5er;p@ss;word").hexdigest(), procs[0][2])

    def test_a_copy_failure_is_reported_and_nothing_is_scheduled(self):
        """Checks: A copy failure is reported and nothing is scheduled."""
        (ok, message), calls, procs = self.run_copy(copy_code=1)
        self.assertFalse(ok)
        self.assertIn("could not copy", message)
        self.assertEqual(procs, [])

    def test_clear_after_zero_schedules_nothing(self):
        """Checks: Clear after zero schedules nothing."""
        (ok, message), calls, procs = self.run_copy(clear_after=0)
        self.assertTrue(ok)
        self.assertEqual(procs, [])

    def test_the_shipped_bankinter_favorite_is_plain(self):
        """Checks: The shipped bankinter favorite is plain."""
        for folder in ("conf", "defaults"):
            entries = {e["description"].split(",")[0]: e for e in _json.loads((ROOT / folder / "favorites.json").read_text(encoding="utf-8"))}
            b = entries["bankinter"]
            self.assertTrue(b["command"].startswith('open -a "Zen" "https://bancaonline.bankinter.com/gestion/login.xhtml" && '))
            self.assertIn("copy-secrets --sep ';' bankinterUsername bankinterPassword", b["command"])
            self.assertEqual(b["workspace"], "Z")
            self.assertFalse(b["terminal"])
            for word in ("keystroke", "osascript", "playwright", "type"):
                self.assertNotIn(word, b["command"])  # nothing fancy: no typing, no automation
            done = _subprocess.run(["sh", "-n", "-c", b["command"].replace("{mylauncher}", "/x")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_cli_without_names_says_how(self):
        """Checks: The cli without names says how."""
        done = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), "copy-secrets"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(done.returncode, 2)
        self.assertIn("ml copy-secrets", done.stderr)


import youtube_stats as ys  # noqa: E402

SAMPLE = """Channel dashboard
Your channel
Views   602
Current subscribers
12
Latest comments
@anna
•
2 weeks ago
Great video, thanks for the clear explanation of the group homomorphism!
@bob
•
1 month ago
Thanks
@anna
•
2 weeks ago
Great video, thanks for the clear explanation of the group homomorphism!
@carla
•
3 months ago
Please do ring theory next
"""


class YoutubeParse(unittest.TestCase):
    """Tests of "youtube parse" (test_step20.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: numbers and comments; max comments and suffixes; missing values are none never invented; render plain and coloured."""
    def test_numbers_and_comments(self):
        """Checks: Numbers and comments."""
        s = ys.parse_stats(SAMPLE)
        self.assertEqual((s.views_28_days, s.subscribers), ("602", "12"))
        self.assertEqual([c.author for c in s.comments], ["@anna", "@bob", "@carla"])  # the duplicate is dropped
        self.assertEqual(s.comments[1].when, "1 month ago")
        self.assertEqual(s.comments[2].text, "Please do ring theory next")

    def test_max_comments_and_suffixes(self):
        """Checks: Max comments and suffixes."""
        self.assertEqual(len(ys.parse_stats(SAMPLE, max_comments=2).comments), 2)
        s = ys.parse_stats("Views  1.2K\nCurrent subscribers\n3,456")
        self.assertEqual((s.views_28_days, s.subscribers), ("1.2K", "3,456"))

    def test_missing_values_are_none_never_invented(self):
        """Checks: Missing values are none never invented."""
        s = ys.parse_stats("nothing useful here")
        self.assertEqual((s.views_28_days, s.subscribers, s.comments), (None, None, []))
        text = ys.render(s, now="T")
        self.assertIn("not found", text)
        self.assertIn("none visible", text)
        self.assertIn("English", text)

    def test_render_plain_and_coloured(self):
        """Checks: Render plain and coloured."""
        s = ys.parse_stats(SAMPLE)
        plain = ys.render(s, color=False, now="2026-11-29 16:00")
        self.assertNotIn("\033", plain)
        box = plain.splitlines()[:4]
        self.assertEqual(len({len(line) for line in box}), 1, box)  # the box is a rectangle
        for expected in ("602", "12", "@anna", "· 2 weeks ago", "Please do ring theory next", "Views, last 28 days", "Current subscribers"):
            self.assertIn(expected, plain)
        self.assertIn("\033[", ys.render(s, color=True, now="x"))

    def test_long_comments_are_wrapped(self):
        """Checks: Long comments are wrapped."""
        s = ys.Stats("1", "2", [ys.Comment("@a", "now", "word " * 60)])
        for line in ys.render(s, width=60, now="x").splitlines():
            self.assertLessEqual(len(line), 62)


class FakePage:
    """Fake Playwright page: shows prepared texts one after the other; logs visits."""
    def __init__(self, texts):
        """Keep the list of page texts and an empty list of visited (url, wait_until)."""
        self.texts = list(texts)
        self.visited = []

    def goto(self, url, wait_until=None):
        """Log the visit; no page is loaded."""
        self.visited.append((url, wait_until))

    def wait_for_load_state(self, state, timeout=0):
        """Remember the (state, timeout) asked for."""
        self.state = (state, timeout)

    def locator(self, selector):
        """Return a fake locator whose inner_text() gives the next prepared text (the last one is repeated)."""
        page = self
        return type("L", (), {"inner_text": lambda self, timeout=0: page.texts.pop(0) if len(page.texts) > 1 else page.texts[0]})()


class FakeContext:
    """Fake browser context with one page; tracks whether it was closed."""
    def __init__(self, page):
        """Keep the page in .pages; closed is False."""
        self.pages = [page]
        self.closed = False

    def close(self):
        """Remember that the browser was closed."""
        self.closed = True


def fake_factory(context, launches):
    """Build a fake playwright factory for youtube_stats.run.

    Args:
        context: the FakeContext to hand out.
        launches: list that receives the keyword arguments of each launch_persistent_context call.

    Returns:
        function: factory() -> a with-able object. No real browser is started.
    """
    class P:
        """Fake playwright object whose chromium.launch_persistent_context records its arguments and returns the context."""
        chromium = type("C", (), {"launch_persistent_context": staticmethod(lambda **kw: (launches.append(kw), context)[1])})()

    class Manager:
        """Fake context manager returned by the factory; enters as P."""
        def __enter__(self):
            """Enter the with block and return the fake playwright object P."""
            return P

        def __exit__(self, *a):
            """Leave the with block without hiding exceptions."""
            return False
    return lambda: Manager()


class YoutubeRun(unittest.TestCase):
    """Tests of "youtube run" (test_step20.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: signed in already; not signed in asks once and then reads; yes mode never asks and still closes chrome; chrome is closed even when reading crashes."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = Path(_tempfile.mkdtemp())

    def run_it(self, texts, **kw):
        """Run youtube_stats.run with a fake page and browser.

        Args:
            texts: texts the fake page shows one after the other.
            **kw: more arguments for run().

        Returns:
            tuple: (stats, page, context, launches, asked). `asked` collects the questions put to the user (answered with "").
        """
        page = FakePage(texts)
        context = FakeContext(page)
        launches = []
        asked = []
        stats = ys.run(self.tmp / "profile", ask=lambda p: asked.append(p) or "", say=lambda t: None, playwright_factory=fake_factory(context, launches), **kw)
        return stats, page, context, launches, asked

    def test_signed_in_already(self):
        """Checks: Signed in already."""
        stats, page, context, launches, asked = self.run_it([SAMPLE])
        self.assertEqual(stats.subscribers, "12")
        self.assertEqual(page.visited, [("https://studio.youtube.com/", "domcontentloaded")])
        self.assertEqual(asked, [])  # nothing to ask when the dashboard is already there
        self.assertTrue(context.closed)
        opts = launches[0]
        self.assertEqual(opts["channel"], "chrome")  # YOUR Google Chrome, never the bundled Chromium
        self.assertFalse(opts["headless"])
        self.assertIn("--disable-blink-features=AutomationControlled", opts["args"])
        self.assertTrue((self.tmp / "profile").is_dir())

    def test_not_signed_in_asks_once_and_then_reads(self):
        """Checks: Not signed in asks once and then reads."""
        stats, page, context, launches, asked = self.run_it(["Sign in to continue", SAMPLE])
        self.assertEqual(stats.views_28_days, "602")
        self.assertEqual(len(asked), 1)
        self.assertIn("Sign in", asked[0])

    def test_yes_mode_never_asks_and_still_closes_chrome(self):
        """Checks: Yes mode never asks and still closes chrome."""
        page = FakePage(["Sign in to continue"])
        context = FakeContext(page)
        with self.assertRaises(SystemExit) as c:
            ys.run(self.tmp / "p", assume_yes=True, ask=lambda p: self.fail("asked"), say=lambda t: None, playwright_factory=fake_factory(context, []))
        self.assertIn("not signed in", str(c.exception))
        self.assertTrue(context.closed)

    def test_chrome_is_closed_even_when_reading_crashes(self):
        """Checks: Chrome is closed even when reading crashes."""
        class Broken(FakePage):
            """Fake page whose reading always crashes."""
            def wait_for_load_state(self, state, timeout=0):
                """Always fail.

                Raises:
                    RuntimeError: always ("boom").
                """
                raise RuntimeError("boom")
        context = FakeContext(Broken([""]))
        with self.assertRaises(RuntimeError):
            ys.run(self.tmp / "p", ask=lambda p: "", say=lambda t: None, playwright_factory=fake_factory(context, []))
        self.assertTrue(context.closed)

    def test_chrome_missing_is_explained(self):
        """Checks: Chrome missing is explained."""
        def factory():
            """Fake factory whose browser launch fails as if Chrome is not installed."""
            class P:
                """Fake playwright whose launch raises RuntimeError("Chromium distribution 'chrome' is not found")."""
                chromium = type("C", (), {"launch_persistent_context": staticmethod(lambda **kw: (_ for _ in ()).throw(RuntimeError("Chromium distribution 'chrome' is not found")))})()

            class M:
                """Fake context manager that enters as P."""
                def __enter__(self):
                    """Enter the with block and return P."""
                    return P

                def __exit__(self, *a):
                    """Leave the with block without hiding exceptions."""
                    return False
            return M()
        with self.assertRaises(SystemExit) as c:
            ys.run(self.tmp / "p", playwright_factory=factory)
        self.assertIn("Google Chrome", str(c.exception))

    def test_the_profile_is_outside_the_project_folder(self):
        """Checks: The profile is outside the project folder."""
        self.assertNotIn(str(ROOT), str(ys.DEFAULT_PROFILE))  # it holds your Google cookies: it must never travel with the zip or a git commit

    def test_the_favorite_and_the_requirements_file(self):
        """Checks: The favorite and the requirements file."""
        entries = {e["description"].split(",")[0]: e for e in _json.loads((ROOT / "defaults" / "favorites.json").read_text(encoding="utf-8"))}
        self.assertIn("tools/youtube_stats.py", entries["youtube"]["command"])
        self.assertTrue(entries["youtube"]["terminal"])
        self.assertEqual((ROOT / "tools" / "requirements-youtube.txt").read_text().strip(), "playwright")


# --------------------------------------------------------------------------- #
# Step 20.23: paths, migration, adopt-scripts, export / import                #
# --------------------------------------------------------------------------- #
import zipfile as _zipfile  # noqa: E402
import mypaths  # noqa: E402
import mypackage  # noqa: E402
from myconfig import ConfigError as _ConfigError  # noqa: E402

_sys.path.insert(0, str(ROOT))
import merge_conf as _merge_conf  # noqa: E402


class PathsResolve(unittest.TestCase):
    """Tests of "paths resolve" (test_step20.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: names refer to each other; unknown name and cycle are reported; expand text and tree with skip; shipped config has no literal macos outside paths."""
    def test_names_refer_to_each_other(self):
        """Checks: Names refer to each other."""
        got = mypaths.resolve({"a": "/x", "b": "{paths.a}/y"})
        self.assertEqual(got["b"], "/x/y")

    def test_unknown_name_and_cycle_are_reported(self):
        """Checks: Unknown name and cycle are reported."""
        with self.assertRaises(_ConfigError) as ctx:
            mypaths.resolve({"a": "{paths.nope}"})
        self.assertIn("nope", str(ctx.exception))
        with self.assertRaises(_ConfigError) as ctx:
            mypaths.resolve({"a": "{paths.b}", "b": "{paths.a}"})
        self.assertIn("cycle", str(ctx.exception))

    def test_expand_text_and_tree_with_skip(self):
        """Checks: Expand text and tree with skip."""
        paths = {"s": "/s"}
        self.assertEqual(mypaths.expand("{paths.s}/x", paths), "/s/x")
        tree = {"paths": {"s": "{paths.t}"}, "k": ["{paths.s}/a"]}
        out = mypaths.expand_tree(tree, paths, skip=("paths",))
        self.assertEqual(out["k"], ["/s/a"])
        self.assertEqual(out["paths"], {"s": "{paths.t}"})
        with self.assertRaises(_ConfigError):
            mypaths.expand("{paths.zzz}", paths)

    def test_shipped_config_has_no_literal_macos_outside_paths(self):
        """Checks: Shipped config has no literal macos outside paths."""
        data = _json.loads((ROOT / "defaults" / "myconfiguration.json").read_text(encoding="utf-8"))
        data.pop("paths")
        self.assertNotIn("~/macOS", _json.dumps(data))


class MigrationRewrite(unittest.TestCase):
    """Tests of "migration rewrite" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: old literals become placeholders and it is idempotent; rewrite tree skips the paths section."""
    def test_old_literals_become_placeholders_and_it_is_idempotent(self):
        """Checks: Old literals become placeholders and it is idempotent."""
        old = "bash ~/macOS/mylauncher/cli/ml unlock keepassxc"
        new = _merge_conf.rewrite_text(old)
        self.assertEqual(new, "bash {mylauncher}/cli/ml unlock keepassxc")
        self.assertEqual(_merge_conf.rewrite_text(new), new)

    def test_rewrite_tree_skips_the_paths_section(self):
        """Checks: Rewrite tree skips the paths section."""
        data = {"paths": {"macos": "~/macOS"}, "x": "~/macOS/scripts/a.sh"}
        out = _merge_conf.rewrite_tree(data, [], skip=("paths",))
        self.assertEqual(out["paths"]["macos"], "~/macOS")
        self.assertIn("{paths.", out["x"])


class AdoptScripts(unittest.TestCase):
    """Tests of "adopt scripts" (test_step20.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: copies never overwrites never deletes; missing source and setting switch."""
    def test_copies_never_overwrites_never_deletes(self):
        """Checks: Copies never overwrites never deletes."""
        with _tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "src", Path(tmp) / "dst"
            src.mkdir()
            (src / "help.sh").write_text("one")
            (src / "searx.conf").write_text("c")
            (src / "notes.txt").write_text("not a script")
            dst.mkdir()
            (dst / "help.sh").write_text("mine")
            copied, kept = mypackage.adopt_scripts(src, dst)
            self.assertEqual(copied, ["searx.conf"])
            self.assertEqual(kept, ["help.sh"])
            self.assertEqual((dst / "help.sh").read_text(), "mine")
            self.assertTrue((src / "help.sh").exists())
            self.assertFalse((dst / "notes.txt").exists())
            mypackage.adopt_scripts(src, dst, force=True)
            self.assertEqual((dst / "help.sh").read_text(), "one")

    def test_missing_source_and_setting_switch(self):
        """Checks: Missing source and setting switch."""
        with _tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(mypackage.PackageProblem):
                mypackage.adopt_scripts(Path(tmp) / "nope", Path(tmp) / "d")
            conf = Path(tmp) / "c.json"
            conf.write_text(_json.dumps({"paths": {"scripts": "{paths.macos}/scripts"}}))
            self.assertTrue(mypackage.switch_scripts_setting(conf))
            self.assertFalse(mypackage.switch_scripts_setting(conf))
            self.assertEqual(_json.loads(conf.read_text())["paths"]["scripts"], "{mylauncher}/scripts")
            self.assertTrue(conf.with_suffix(".json.bak").exists())


class ExportImport(unittest.TestCase):
    """Tests of "export import" (test_step20.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: export contents and checklist has names not values; round trip and no overwrite; unsafe zips are refused; cli commands exist."""
    def make_tree(self, root):
        """Create a small fake project tree (code, config, a venv, caches, a backup, a script) under root.

        Args:
            root: an existing temp folder Path. Used to test which files the export includes or leaves out.
        """
        for rel, text in {"cli/a.py": "x", "conf/myconfiguration.json": "{}", ".venv/lib/big": "z", "cli/__pycache__/a.pyc": "b",
                          "conf/x.json.bak": "o", ".DS_Store": "d", "scripts/searx.sh": "s"}.items():
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)

    def test_export_contents_and_checklist_has_names_not_values(self):
        """Checks: Export contents and checklist has names not values."""
        with _tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "p", Path(tmp) / "o" / "x.zip"
            self.make_tree(root)
            mypackage.export_package(root, out, secret_names=["bankinterPassword"], path_values={"macos": "~/macOS"}, version="9", now="T")
            names = _zipfile.ZipFile(out).namelist()
            self.assertEqual(sorted(n for n in names if n != "mylauncher/PORTABLE-CHECKLIST.md"),
                             ["mylauncher/cli/a.py", "mylauncher/conf/myconfiguration.json", "mylauncher/scripts/searx.sh"])
            text = _zipfile.ZipFile(out).read("mylauncher/PORTABLE-CHECKLIST.md").decode()
            self.assertIn("ml secret-set bankinterPassword", text)
            names2 = mypackage.export_package(root, out, include_conf=False)
            self.assertNotIn("mylauncher/conf/myconfiguration.json", _zipfile.ZipFile(out).namelist())
            self.assertGreater(names2, 0)

    def test_round_trip_and_no_overwrite(self):
        """Checks: Round trip and no overwrite."""
        with _tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "p", Path(tmp) / "x.zip"
            self.make_tree(root)
            mypackage.export_package(root, out)
            target, count = mypackage.import_package(out, Path(tmp) / "new")
            self.assertTrue((target / "cli" / "a.py").exists())
            with self.assertRaises(mypackage.PackageProblem):
                mypackage.import_package(out, Path(tmp) / "new")
            (target / ".venv").mkdir()
            (target / ".venv" / "keep").write_text("k")
            mypackage.import_package(out, Path(tmp) / "new", force=True)
            self.assertTrue((target / ".venv" / "keep").exists())

    def test_unsafe_zips_are_refused(self):
        """Checks: Unsafe zips are refused."""
        with _tempfile.TemporaryDirectory() as tmp:
            for name, members in {"slip": ["mylauncher/../../evil"], "abs": ["/etc/evil"], "two": ["a/x", "b/y"]}.items():
                z = Path(tmp) / f"{name}.zip"
                with _zipfile.ZipFile(z, "w") as bundle:
                    for m in members:
                        bundle.writestr(m, "x")
                with self.assertRaises(mypackage.PackageProblem, msg=name):
                    mypackage.import_package(z, Path(tmp) / "out")
            self.assertFalse((Path(tmp).parent / "evil").exists())

    def test_cli_commands_exist(self):
        """Checks: Cli commands exist."""
        for sub in ("export", "import", "adopt-scripts"):
            r = _subprocess.run([_sys.executable, str(ROOT / "cli" / "mylauncher.py"), sub, "--help"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, sub + r.stderr)
