"""myactions.py: doing things (with a fake runner: nothing real is ever run)."""

import unittest

import support
from myactions import ACTIONS, COMMAND_ACTIONS, RunOptions, run_item
from mytypes import Item


class Opening(support.TempDirCase):
    """Tests of "opening" (test_actions.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: open runs the open command; dry run runs nothing; app that disappeared; command failure shows the error."""
    def item(self, path):
        """Make an "open app" Item pointing at `path`."""
        return Item("app:X", "Run X", "app", "open_app", target=str(path))

    def test_open_runs_the_open_command(self):
        """Checks: Open runs the open command."""
        folder = self.make_apps("A", "X")
        runner = support.FakeRunner()
        result = run_item(self.item(folder / "X.app"), runner=runner)
        self.assertTrue(result.ok)
        self.assertEqual(runner.calls, [["open", str(folder / "X.app")]])

    def test_dry_run_runs_nothing(self):
        """Checks: Dry run runs nothing."""
        runner = support.FakeRunner()
        result = run_item(self.item("/Applications/X.app"), runner=runner, dry_run=True)
        self.assertTrue(result.ok)
        self.assertEqual(runner.calls, [])
        self.assertIn("Would run: open /Applications/X.app", result.message)

    def test_app_that_disappeared(self):
        """Checks: App that disappeared."""
        runner = support.FakeRunner()
        result = run_item(self.item(self.tmp / "gone.app"), runner=runner)
        self.assertFalse(result.ok)
        self.assertIn("does not exist", result.message)
        self.assertEqual(runner.calls, [])

    def test_command_failure_shows_the_error(self):
        """Checks: Command failure shows the error."""
        folder = self.make_apps("A", "X")
        result = run_item(self.item(folder / "X.app"), runner=support.FakeRunner(returncode=1, stderr="boom"))
        self.assertFalse(result.ok)
        self.assertIn("boom", result.message)

    def test_missing_program(self):
        """Checks: Missing program."""
        folder = self.make_apps("A", "X")
        result = run_item(self.item(folder / "X.app"), runner=support.FakeRunner(error=FileNotFoundError()))
        self.assertFalse(result.ok)
        self.assertIn("'open' was not found", result.message)

    def test_paths_with_spaces_stay_one_argument(self):
        """Checks: Paths with spaces stay one argument."""
        folder = self.make_apps("My Apps", "Visual Studio Code")
        runner = support.FakeRunner()
        run_item(self.item(folder / "Visual Studio Code.app"), runner=runner)
        self.assertEqual(len(runner.calls[0]), 2)


class Shutdown(unittest.TestCase):
    """Tests of "shutdown" (test_actions.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the polite way uses system events directly; dry run does not shut down."""
    ITEM = Item("cmd:shutdown", "Shutdown", "command", "shutdown", confirm=True)

    def test_the_polite_way_uses_system_events_directly(self):
        """Checks: The polite way uses system events directly."""
        runner = support.FakeRunner()
        self.assertTrue(run_item(self.ITEM, runner=runner, options=RunOptions(power_force=False)).ok)
        self.assertEqual(runner.calls[-1][0], "osascript")
        self.assertIn("shut down", runner.calls[-1][-1])

    def test_dry_run_does_not_shut_down(self):
        """Checks: Dry run does not shut down."""
        runner = support.FakeRunner()
        run_item(self.ITEM, runner=runner, dry_run=True)
        self.assertEqual(runner.calls, [])


class DefaultRunner(unittest.TestCase):
    """default_runner really starts a program: here the harmless `cat`, which prints what it receives."""

    def test_input_is_sent_as_utf_8_and_lang_is_set_for_the_command(self):
        """Checks: Input is sent as utf 8 and lang is set for the command."""
        import shutil

        from myactions import default_runner

        if not shutil.which("env") or not shutil.which("cat"):
            self.skipTest("needs env and cat")
        done = default_runner(["cat"], input_text="línea ñ 😀\n")
        self.assertEqual((done.returncode, done.stdout), (0, "línea ñ 😀\n"))
        # LANG is forced to UTF-8 when we send text (pbcopy needs it when macOS starts us at login)
        done = default_runner(["env"], input_text="")
        self.assertIn("LANG=en_US.UTF-8", done.stdout)

    def test_without_input_the_environment_is_left_alone(self):
        """Checks: Without input the environment is left alone."""
        import os
        import shutil

        from myactions import default_runner

        if not shutil.which("env"):
            self.skipTest("needs env")
        done = default_runner(["env"])
        self.assertEqual("LANG=en_US.UTF-8" in done.stdout, os.environ.get("LANG") == "en_US.UTF-8")


class OpenUrl(unittest.TestCase):
    """Tests of "open url" (test_actions.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: opens web addresses; refuses anything that is not http."""
    def item(self, url):
        """Make an "open url" quicklink Item whose target is `url`."""
        return Item("link:x", "Search x", "quicklink", "open_url", target=url)

    def test_opens_web_addresses(self):
        """Checks: Opens web addresses."""
        runner = support.FakeRunner()
        self.assertTrue(run_item(self.item("https://a.test/?q=1"), runner=runner).ok)
        self.assertEqual(runner.calls, [["open", "https://a.test/?q=1"]])

    def test_refuses_anything_that_is_not_http(self):
        """Checks: Refuses anything that is not http."""
        for url in ("file:///etc/passwd", "javascript:alert(1)", "/Applications/Safari.app", "ftp://x.test", ""):
            runner = support.FakeRunner()
            with self.subTest(url=url):
                result = run_item(self.item(url), runner=runner)
                self.assertFalse(result.ok)
                self.assertEqual(runner.calls, [])


class OpenUrlInTab(unittest.TestCase):
    """Tests of "open url in tab" (test_actions.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: uses the browser command with the url filled in; falls back to open when the program is missing; falls back to open when the command fails; dry run shows the browser command and runs nothing."""
    URL = "https://a.test/?q=1"
    ITEM = Item("link:x", "Search x", "quicklink", "open_url", target=URL)
    BROWSER = ("/Applications/Zen.app/Contents/MacOS/zen", "-new-tab", "{url}")

    def run_it(self, runner, dry_run=False):
        """Run the open-URL item with the browser_command option set.

        Args:
            runner: the command runner (fake).
            dry_run: True = only describe, do not run.

        Returns:
            the Result of run_item.
        """
        return run_item(self.ITEM, runner=runner, dry_run=dry_run, options=RunOptions(browser_command=self.BROWSER))

    def test_uses_the_browser_command_with_the_url_filled_in(self):
        """Checks: Uses the browser command with the url filled in."""
        runner = support.FakeRunner()
        result = self.run_it(runner)
        self.assertTrue(result.ok)
        self.assertEqual(runner.calls, [["/Applications/Zen.app/Contents/MacOS/zen", "-new-tab", self.URL]])
        self.assertIn("new tab", result.message)

    def test_falls_back_to_open_when_the_program_is_missing(self):
        """Checks: Falls back to open when the program is missing."""
        calls = []

        def runner(command, input_text=None):
            """Runner where every command except `open` does not exist.

            Records each command in `calls`; the browser command raises
            FileNotFoundError, `open` succeeds.
            """
            calls.append(command)
            if command[0] != "open":
                raise FileNotFoundError
            return support.FakeRunner()(command)

        result = self.run_it(runner)
        self.assertTrue(result.ok)
        self.assertEqual(calls[-1], ["open", self.URL])

    def test_falls_back_to_open_when_the_command_fails(self):
        """Checks: Falls back to open when the command fails."""
        results = iter([1, 0])

        def runner(command, input_text=None):
            """Runner that fails first (exit 1) and succeeds the second time.

            Args:
                command: program and arguments.
                input_text: unused.
            """
            return support.FakeRunner(returncode=next(results))(command)

        self.assertTrue(self.run_it(runner).ok)

    def test_dry_run_shows_the_browser_command_and_runs_nothing(self):
        """Checks: Dry run shows the browser command and runs nothing."""
        runner = support.FakeRunner()
        result = self.run_it(runner, dry_run=True)
        self.assertEqual(runner.calls, [])
        self.assertIn("-new-tab", result.message)

    def test_still_refuses_non_http(self):
        """Checks: Still refuses non http."""
        runner = support.FakeRunner()
        item = Item("x", "x", "quicklink", "open_url", target="file:///etc/passwd")
        self.assertFalse(run_item(item, runner=runner, options=RunOptions(browser_command=self.BROWSER)).ok)
        self.assertEqual(runner.calls, [])


class Registry(unittest.TestCase):
    """Tests of "registry" (test_actions.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: unknown action; every command action exists and open app is registered."""
    def test_unknown_action(self):
        """Checks: Unknown action."""
        result = run_item(Item("x", "X", "command", "explode"), runner=support.FakeRunner())
        self.assertFalse(result.ok)
        self.assertIn("unknown action", result.message)

    def test_every_command_action_exists_and_open_app_is_registered(self):
        # If you add a function to ACTIONS but forget COMMAND_ACTIONS (or the reverse), this test tells you.
        """Checks: Every command action exists and open app is registered."""
        self.assertIn("open_app", ACTIONS)
        for name in COMMAND_ACTIONS:
            self.assertIn(name, ACTIONS)
        for name in ("open_url", "kill_app", "prefix_hint"):
            self.assertIn(name, ACTIONS)


if __name__ == "__main__":
    unittest.main()
