"""mykill.py and the kill_app action, against a pretend Mac (support.FakeSystem)."""

import unittest

import support
from myactions import RunOptions, run_item
from mykill import alive, applescript_quote, running_apps
from mytypes import Item

OBSIDIAN, GHOSTTY = "/Applications/Obsidian.app", "/Applications/Ghostty.app"
CODE = "/Applications/Visual Studio Code.app"


def system(**kw):
    """Build the pretend Mac used by these tests.

    Args:
        **kw: passed on to FakeSystem (quits, term_works, osascript_fails).

    Returns:
        a FakeSystem running Obsidian (812), Ghostty (20, 21), Code (77) and
        Python (5), plus noise processes (a helper, the Dock, a daemon).
    """
    s = support.FakeSystem({OBSIDIAN: [812], GHOSTTY: [20, 21], CODE: [77], "/Applications/Python.app": [5]}, **kw)
    s.add_noise()
    return s


class Listing(unittest.TestCase):
    """Tests of "listing" (test_kill.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: lists apps not helpers or system ui; pids are grouped and paths may contain spaces; protected names ignore case; ps missing means nothing running."""
    def test_lists_apps_not_helpers_or_system_ui(self):
        """Checks: Lists apps not helpers or system ui."""
        apps = running_apps(system(), protected=("python",))
        self.assertEqual([a.name for a in apps], ["Ghostty", "Obsidian", "Visual Studio Code"])

    def test_pids_are_grouped_and_paths_may_contain_spaces(self):
        """Checks: Pids are grouped and paths may contain spaces."""
        apps = {a.name: a for a in running_apps(system())}
        self.assertEqual(apps["Ghostty"].pids, (20, 21))
        self.assertEqual(apps["Visual Studio Code"].path, CODE)

    def test_protected_names_ignore_case(self):
        """Checks: Protected names ignore case."""
        self.assertNotIn("Python", [a.name for a in running_apps(system(), protected=("python",))])
        self.assertIn("Python", [a.name for a in running_apps(system(), protected=())])

    def test_ps_missing_means_nothing_running(self):
        """Checks: Ps missing means nothing running."""
        def broken(command):
            """A runner whose commands always fail as if `ps` did not exist.

            Raises:
                FileNotFoundError: always.
            """
            raise FileNotFoundError()

        self.assertEqual(running_apps(broken), [])
        self.assertEqual(alive(broken, [1]), [])

    def test_alive(self):
        """Checks: Alive."""
        s = system()
        self.assertEqual(alive(s, [812, 999]), [812])
        self.assertEqual(alive(s, []), [])

    def test_applescript_quote(self):
        """Checks: Applescript quote."""
        self.assertEqual(applescript_quote('/A "b"\\c'), '/A \\"b\\"\\\\c')


def kill(path, s, **opts):
    """Run the kill action for one app path and return its Result.

    Args:
        path: the .app path, e.g. OBSIDIAN.
        s: the FakeSystem (it is the runner).
        **opts: RunOptions fields (force, grace...); `sleep` defaults to
            "do not wait".

    Returns:
        the Result of run_item (ok flag and message).
    """
    name = path.rsplit("/", 1)[-1].removesuffix(".app")
    item = Item(f"kill:{name}", f"Kill {name}", "kill", "kill_app", target=path)
    options = RunOptions(sleep=opts.pop("sleep", lambda seconds: None), **opts)
    return run_item(item, runner=s, options=options)


class Killing(unittest.TestCase):
    """Tests of "killing" (test_kill.py): 10 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: polite quit works; waits for a slow app; frozen app asks instead of forcing; grace period is respected."""
    def test_polite_quit_works(self):
        """Checks: Polite quit works."""
        s = system()
        result = kill(OBSIDIAN, s)
        self.assertTrue(result.ok)
        self.assertFalse(result.needs_force)
        self.assertNotIn(812, s.procs)
        osascript = next(c for c in s.calls if c[0] == "osascript")
        self.assertIn(f'tell application "{OBSIDIAN}" to quit', osascript[-1])
        self.assertFalse(any(c[0] == "kill" for c in s.calls))  # never force when it was not needed

    def test_waits_for_a_slow_app(self):
        """Checks: Waits for a slow app."""
        s = system(quits=False)
        ticks = []

        def sleep(seconds):  # the app quits by itself after the third look
            """Fake sleep: counts the waits and makes the app quit after the third.

            Args:
                seconds: the wait length, recorded in `ticks`.
            """
            ticks.append(seconds)
            if len(ticks) == 3:
                s.procs.pop(812)

        result = kill(OBSIDIAN, s, sleep=sleep)
        self.assertTrue(result.ok)
        self.assertEqual(len(ticks), 3)
        self.assertFalse(any(c[0] == "kill" for c in s.calls))

    def test_frozen_app_asks_instead_of_forcing(self):
        """Checks: Frozen app asks instead of forcing."""
        s = system(quits=False, term_works=False)
        result = kill(OBSIDIAN, s, grace=2)
        self.assertFalse(result.ok)
        self.assertTrue(result.needs_force)
        self.assertIn("--force", result.message)
        self.assertIn(812, s.procs)  # still there: nothing was forced
        self.assertFalse(any(c[:2] == ["kill", "-KILL"] for c in s.calls))

    def test_grace_period_is_respected(self):
        """Checks: Grace period is respected."""
        s = system(quits=False, term_works=False)
        waits = []
        kill(OBSIDIAN, s, grace=1, sleep=waits.append)
        self.assertEqual(len(waits), 4)  # 1 second / 0.25 s

    def test_force_goes_straight_to_kill_minus_kill(self):
        """Checks: Force goes straight to kill minus kill."""
        s = system(quits=False, term_works=False)
        result = kill(OBSIDIAN, s, force=True)
        self.assertTrue(result.ok)
        self.assertNotIn(812, s.procs)
        self.assertFalse(any(c[0] == "osascript" for c in s.calls))  # no polite request this time
        self.assertIn(["kill", "-KILL", "812"], s.calls)

    def test_auto_force(self):
        """Checks: Auto force."""
        s = system(quits=False, term_works=False)
        result = kill(GHOSTTY, s, grace=1, auto_force=True)
        self.assertTrue(result.ok)
        self.assertEqual(s.procs.keys() & {20, 21}, set())
        self.assertIn(["kill", "-KILL", "20", "21"], s.calls)

    def test_refused_apple_event_falls_back_to_term(self):
        """Checks: Refused apple event falls back to term."""
        s = system(osascript_fails=True)
        result = kill(OBSIDIAN, s)
        self.assertTrue(result.ok)
        self.assertIn(["kill", "-TERM", "812"], s.calls)

    def test_a_process_that_survives_even_kill_is_reported(self):
        """Checks: A process that survives even kill is reported."""
        s = system(quits=False, term_works=False)
        original = s.__call__

        def stubborn(command):
            """Runner that ignores `kill -KILL` (the app survives), everything else normal.

            Args:
                command: the command as a list.

            Returns:
                a successful no-op result for kill -KILL, otherwise the FakeSystem answer.
            """
            if command[:2] == ["kill", "-KILL"]:
                return original(["true"])  # pretend KILL did nothing
            return original(command)

        result = kill(OBSIDIAN, stubborn, force=True)
        self.assertFalse(result.ok)
        self.assertIn("could not force quit", result.message)

    def test_not_running(self):
        """Checks: Not running."""
        s = system()
        s.procs.pop(812)
        result = kill(OBSIDIAN, s)
        self.assertFalse(result.ok)
        self.assertIn("not running", result.message)
        self.assertFalse(any(c[0] == "osascript" for c in s.calls))

    def test_dry_run_touches_nothing(self):
        """Checks: Dry run touches nothing."""
        s = system()
        item = Item("kill:Obsidian", "Kill Obsidian", "kill", "kill_app", target=OBSIDIAN)
        result = run_item(item, runner=s, dry_run=True)
        self.assertTrue(result.ok)
        self.assertEqual(s.calls, [])
        self.assertIn("Would run", result.message)


if __name__ == "__main__":
    unittest.main()
