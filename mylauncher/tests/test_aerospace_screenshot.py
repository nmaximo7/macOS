"""Step 10: AeroSpace workspaces when an app opens, `reboot`, and the two `screenshot` commands (+ help screenshot)."""

import json
import os
import plistlib
import stat
import subprocess
import unittest
from unittest import mock
from pathlib import Path

import support
import myaerospace
import myhelp
from myactions import RunOptions, run_item, screenshot_script
from myconfig import ConfigError, parse_config
from mytypes import Item
from test_cli import CliCase

TOML = """\
[[on-window-detected]]
if.app-id = 'com.microsoft.VSCode'
run = 'move-node-to-workspace C'

[[on-window-detected]]
if.app-id = 'app.zen-browser.zen'
run = ['layout floating', 'move-node-to-workspace --focus-follows-window B']

[[on-window-detected]]
if.app-name-regex-substring = 'obsidian'
run = 'move-node-to-workspace O'

[[on-window-detected]]
if.app-id = 'com.apple.finder'
run = 'layout floating'
"""


class Rules(support.TempDirCase):
    """Tests of "rules" (test_aerospace_screenshot.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: rules are read from the toml; missing or broken file is a problem not a crash; explicit choice beats the toml and names are case insensitive; app id then name regex then nothing."""
    def toml(self, text=TOML):
        """Write an aerospace.toml into the temp folder.

        Args:
            text: the file content (default: the TOML sample at the top of this file).

        Returns:
            Path: the written file.
        """
        path = self.tmp / "aerospace.toml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_rules_are_read_from_the_toml(self):
        """Checks: Rules are read from the toml."""
        rules, problem = myaerospace.read_rules(self.toml())
        self.assertEqual(problem, "")
        self.assertEqual(
            rules,
            [myaerospace.Rule("C", "com.microsoft.VSCode"), myaerospace.Rule("B", "app.zen-browser.zen"), myaerospace.Rule("O", "", "obsidian")],
        )  # the finder rule moves nothing: not a workspace rule

    def test_missing_or_broken_file_is_a_problem_not_a_crash(self):
        """Checks: Missing or broken file is a problem not a crash."""
        self.assertIn("does not exist", myaerospace.read_rules(self.tmp / "nope.toml")[1])
        self.assertIn("cannot read", myaerospace.read_rules(self.toml("[[oops"))[1])

    def test_explicit_choice_beats_the_toml_and_names_are_case_insensitive(self):
        """Checks: Explicit choice beats the toml and names are case insensitive."""
        rules, _ = myaerospace.read_rules(self.toml())
        ws = myaerospace.workspace_for("/x/Code.app", "Visual Studio Code", {"visual studio code": "Z"}, rules, read_id=lambda p: "com.microsoft.VSCode")
        self.assertEqual(ws, "Z")

    def test_app_id_then_name_regex_then_nothing(self):
        """Checks: App id then name regex then nothing."""
        rules, _ = myaerospace.read_rules(self.toml())
        ids = {"/x/Code.app": "com.microsoft.VSCode", "/x/Obsidian.app": "md.obsidian", "/x/Safari.app": "com.apple.Safari"}
        read = lambda p: ids[p]
        self.assertEqual(myaerospace.workspace_for("/x/Code.app", "Visual Studio Code", {}, rules, read), "C")
        self.assertEqual(myaerospace.workspace_for("/x/Obsidian.app", "Obsidian", {}, rules, read), "O")
        self.assertEqual(myaerospace.workspace_for("/x/Safari.app", "Safari", {}, rules, read), "")

    def test_bundle_id_is_read_from_info_plist(self):
        """Checks: Bundle id is read from info plist."""
        app = self.tmp / "Code.app"
        (app / "Contents").mkdir(parents=True)
        (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "com.microsoft.VSCode"}))
        self.assertEqual(myaerospace.bundle_id(app), "com.microsoft.VSCode")
        self.assertEqual(myaerospace.bundle_id(self.tmp / "none.app"), "")

    def test_find_command_uses_path_then_the_usual_places(self):
        """Checks: Find command uses path then the usual places."""
        self.assertEqual(myaerospace.find_command("aerospace", which=lambda c: "/p/aerospace"), "/p/aerospace")
        self.assertEqual(myaerospace.find_command("aerospace", which=lambda c: None, exists=lambda p: p == "/opt/homebrew/bin/aerospace"), "/opt/homebrew/bin/aerospace")
        self.assertEqual(myaerospace.find_command("aerospace", which=lambda c: None, exists=lambda p: False), "")


class OpeningAnApp(support.TempDirCase):
    """Tests of "opening an app" (test_aerospace_screenshot.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: it goes to the workspace FIRST and then opens the app; run prefix in the title is not part of the name; a setting of your own wins; off means a plain open."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.app = self.tmp / "Visual Studio Code.app"
        (self.app / "Contents").mkdir(parents=True)
        (self.app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "com.microsoft.VSCode"}))
        self.toml = self.tmp / "aerospace.toml"
        self.toml.write_text(TOML, encoding="utf-8")
        self.program = self.tmp / "aerospace"
        self.program.write_text("#!/bin/sh\n")
        self.program.chmod(0o755)
        self.item = Item(id="app:code", title="Visual Studio Code", kind="app", action="open_app", target=str(self.app))

    def options(self, **changes):
        """Build RunOptions that use the fake AeroSpace program and the temp toml.

        Args:
            **changes: RunOptions fields to override, e.g. aerospace=False.

        Returns:
            RunOptions: with aerospace on, aerospace_command = self.program and aerospace_config = self.toml.
        """
        base = dict(aerospace=True, aerospace_command=str(self.program), aerospace_config=self.toml)
        return RunOptions(**{**base, **changes})

    def test_it_goes_to_the_workspace_FIRST_and_then_opens_the_app(self):
        """Checks: It goes to the workspace FIRST and then opens the app."""
        runner = support.FakeRunner()
        result = run_item(self.item, runner, options=self.options())
        self.assertTrue(result.ok)
        self.assertEqual([tuple(c) for c in runner.calls], [(str(self.program), "workspace", "C"), ("open", str(self.app))])
        self.assertEqual(result.message, "opened Visual Studio Code (AeroSpace workspace C)")

    def test_run_prefix_in_the_title_is_not_part_of_the_name(self):
        """Checks: Run prefix in the title is not part of the name."""
        runner = support.FakeRunner()
        item = Item(id="app:code", title="Run Visual Studio Code", kind="app", action="open_app", target=str(self.app))
        run_item(item, runner, options=self.options())
        self.assertEqual(runner.calls[0][1:], ["workspace", "C"])

    def test_a_setting_of_your_own_wins(self):
        """Checks: A setting of your own wins."""
        runner = support.FakeRunner()
        run_item(self.item, runner, options=self.options(aerospace_workspaces=(("Visual Studio Code", "Q"),)))
        self.assertEqual(runner.calls[0][2], "Q")

    def test_off_means_a_plain_open(self):
        """Checks: Off means a plain open."""
        runner = support.FakeRunner()
        result = run_item(self.item, runner, options=self.options(aerospace=False))
        self.assertEqual([tuple(c) for c in runner.calls], [("open", str(self.app))])
        self.assertEqual(result.message, "opened Visual Studio Code")

    def test_an_app_without_a_rule_just_opens(self):
        """Checks: An app without a rule just opens."""
        other = self.tmp / "Safari.app"
        other.mkdir()
        runner = support.FakeRunner()
        run_item(Item(id="app:s", title="Safari", kind="app", action="open_app", target=str(other)), runner, options=self.options())
        self.assertEqual([c[0] for c in runner.calls], ["open"])

    def test_when_aerospace_cannot_switch_the_app_still_opens_and_the_message_says_why(self):
        """Checks: When aerospace cannot switch the app still opens and the message says why."""
        class Runner(support.FakeRunner):
            """Fake runner whose `aerospace workspace ...` command fails (as if the AeroSpace server is not running)."""
            def __call__(self, command, input_text=None):
                """Run the command via the normal fake, but turn any `workspace` command into a failure.

                Args:
                    command: argv list; only command[1] == "workspace" is changed.
                    input_text: stdin text, passed on.

                Returns:
                    The fake's result with returncode 1 and stderr "Can't connect to AeroSpace server" for workspace commands.
                """
                done = super().__call__(command, input_text)
                if command[1:2] == ["workspace"]:
                    done.returncode, done.stderr = 1, "Can't connect to AeroSpace server"
                return done

        runner = Runner()
        result = run_item(self.item, runner, options=self.options())
        self.assertTrue(result.ok)
        self.assertEqual(runner.calls[-1][0], "open")
        self.assertIn("could not switch to workspace C: Can't connect to AeroSpace server", result.message)

    def test_a_program_that_is_not_installed_does_not_stop_the_app(self):
        """Checks: A program that is not installed does not stop the app."""
        import myaerospace
        runner = support.FakeRunner()
        with mock.patch.object(myaerospace, "KNOWN_PLACES", ()):  # a real AeroSpace on your Mac must not be found either
            result = run_item(self.item, runner, options=self.options(aerospace_command="/nowhere/aerospace"))
        self.assertTrue(result.ok)
        self.assertEqual([c[0] for c in runner.calls], ["open"])
        self.assertIn("was not found", result.message)

    def test_dry_run_says_what_it_would_do_and_runs_nothing(self):
        """Checks: Dry run says what it would do and runs nothing."""
        runner = support.FakeRunner()
        result = run_item(self.item, runner, dry_run=True, options=self.options())
        self.assertEqual(runner.calls, [])
        self.assertIn("aerospace workspace C", result.message)


class Settings(support.TempDirCase):
    """Tests of "settings" (test_aerospace_screenshot.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults are off and validated; bad values are named."""
    def test_defaults_are_off_and_validated(self):
        """Checks: Defaults are off and validated."""
        config = parse_config(support.good_config(), Path("x"))
        self.assertFalse(config.aerospace_enabled)
        self.assertEqual((config.screenshot_dir, config.screenshot_clipboard, config.screenshot_delay), ("auto", False, 1))
        config = parse_config(support.good_config(aerospace={"enabled": True, "workspaces": {"Zen": "B"}}), Path("x"))
        self.assertEqual((config.aerospace_enabled, config.aerospace_workspaces), (True, (("Zen", "B"),)))

    def test_bad_values_are_named(self):
        """Checks: Bad values are named."""
        for changes, text in (
            ({"aerospace": {"enabled": "yes"}}, "aerospace.enabled"),
            ({"aerospace": {"workspaces": {"Zen": 2}}}, "aerospace.workspaces.Zen"),
            ({"screenshot": {"delay_seconds": 99}}, "screenshot.delay_seconds"),
            ({"screenshot": {"clipboard": "no"}}, "screenshot.clipboard"),
        ):
            with self.assertRaises(ConfigError) as caught:
                parse_config(support.good_config(**changes), Path("x"))
            self.assertIn(text, str(caught.exception))


class Reboot(unittest.TestCase):
    """Tests of "reboot" (test_aerospace_screenshot.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: reboot asks system events to restart."""
    def test_reboot_asks_system_events_to_restart(self):
        """Checks: Reboot asks system events to restart."""
        runner = support.FakeRunner()
        result = run_item(Item(id="cmd:reboot", title="Reboot", kind="command", action="reboot"), runner, options=RunOptions(power_force=False))
        self.assertEqual(runner.calls[-1], ["osascript", "-e", 'tell application "System Events" to restart'])
        self.assertTrue(result.ok)


class Screenshots(support.TempDirCase):
    """The shell script is really run here, with a fake `screencapture` that records how it was called."""

    def run_script(self, region, clipboard=False, cancel=False, notify=False):
        """Run the screenshot shell script for real, with a fake `screencapture` first in PATH.

        Args:
            region: True = let the mouse pick an area; False = full screen.
            clipboard: ask the script to copy to the clipboard too.
            cancel: make the fake behave as if the user pressed Esc (no file is created).
            notify: ask the script to show a notification.

        Returns:
            tuple: (CompletedProcess of the script, text of the arguments screencapture received, the shots folder Path).

        Note: the folder name has a space on purpose; the fake does NOT take a picture, it only creates an empty .png.
        """
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir(exist_ok=True)
        fake = bin_dir / "screencapture"
        fake.write_text(
            '#!/bin/sh\necho "$@" > "$FAKE_ARGS"\n'
            'if [ -z "$FAKE_CANCEL" ]; then for last; do :; done; case "$last" in *.png) : > "$last";; esac; fi\n'
        )
        fake.chmod(0o755)
        folder = self.tmp / "shots dir"  # a space in the folder name on purpose
        script = screenshot_script(region, str(folder), clipboard, 1, notify, "none")
        env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "FAKE_ARGS": str(self.tmp / "args")}
        if cancel:
            env["FAKE_CANCEL"] = "1"
        done = subprocess.run(["/bin/sh", "-c", script], env=env, capture_output=True, text=True)
        args = (self.tmp / "args").read_text().strip() if (self.tmp / "args").exists() else ""
        return done, args, folder

    def test_full_screen_waits_one_second_and_saves_a_png_with_the_macos_name(self):
        """Checks: Full screen waits one second and saves a png with the macos name."""
        done, args, folder = self.run_script(region=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(args.startswith("-x -T 1 "), args)
        files = list(folder.glob("Screenshot ????-??-?? at ??.??.??.png"))
        self.assertEqual(len(files), 1)

    def test_region_lets_the_mouse_choose_the_area(self):
        """Checks: Region lets the mouse choose the area."""
        done, args, folder = self.run_script(region=True)
        self.assertTrue(args.startswith("-x -i -s "), args)
        self.assertEqual(len(list(folder.glob("*.png"))), 1)

    def test_pressing_esc_is_not_an_error_message_about_permissions(self):
        """Checks: Pressing esc is not an error message about permissions."""
        done, args, folder = self.run_script(region=True, cancel=True)
        self.assertNotEqual(done.returncode, 0)  # nothing was saved
        self.assertEqual(list(folder.glob("*.png")), [])

    def test_clipboard_mode_saves_no_file(self):
        """Checks: Clipboard mode saves no file."""
        done, args, folder = self.run_script(region=False, clipboard=True)
        self.assertIn("-c", args.split())
        self.assertFalse(folder.exists())

    def test_the_action_starts_it_in_the_background_and_does_not_wait(self):
        """Checks: The action starts it in the background and does not wait."""
        spawned = []
        runner = support.FakeRunner(outputs={("defaults", "read", "com.apple.screencapture", "location"): "/Users/me/Pictures/Shots\n"})
        options = RunOptions(spawn=lambda command, log: spawned.append((command, str(log))), log_dir=Path("/tmp/x"))
        result = run_item(Item(id="cmd:r", title="screenshot region", kind="command", action="screenshot_region"), runner, options=options)
        self.assertTrue(result.ok)
        self.assertEqual(spawned[0][0][:2], ["/bin/sh", "-c"])
        self.assertIn("/Users/me/Pictures/Shots", spawned[0][0][2])  # the folder macOS itself uses
        self.assertIn("-i -s", spawned[0][0][2])
        self.assertIn("Esc cancels", result.message)

    def test_a_folder_in_the_settings_beats_the_macos_one(self):
        """Checks: A folder in the settings beats the macos one."""
        spawned = []
        options = RunOptions(spawn=lambda c, l: spawned.append(c), screenshot_dir="/tmp/mine")
        run_item(Item(id="cmd:f", title="screenshot full_screen", kind="command", action="screenshot_full"), support.FakeRunner(), options=options)
        self.assertIn("/tmp/mine", spawned[0][2])


class Commands(CliCase):
    """Tests of "commands" (test_aerospace_screenshot.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: typing screenshot lists the two options; typing the option narrows it down; reboot asks for confirmation; a screenshot runs through the cli without asking."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.cfg = support.good_config(
            [self.tmp / "Applications"],
            commands=[
                {"id": "reboot", "title": "Reboot", "action": "reboot", "keywords": ["restart"], "confirm": True},
                {"id": "screenshot_full_screen", "title": "screenshot full_screen", "action": "screenshot_full", "keywords": ["screenshot"]},
                {"id": "screenshot_region", "title": "screenshot region", "action": "screenshot_region", "keywords": ["screenshot"]},
            ],
        )
        self.config = str(self.write_config(self.cfg))

    def titles(self, text):
        """Run `ml search <text> --json` and return the titles of the result rows."""
        code, out, _ = self.call("search", text, "--json")
        return [r["title"] for r in json.loads(out)["results"]]

    def test_typing_screenshot_lists_the_two_options(self):
        """Checks: Typing screenshot lists the two options."""
        self.assertEqual(self.titles("screenshot")[:2], ["screenshot full_screen", "screenshot region"])

    def test_typing_the_option_narrows_it_down(self):
        """Checks: Typing the option narrows it down."""
        self.assertEqual(self.titles("screenshot reg")[0], "screenshot region")
        self.assertEqual(self.titles("screenshot full")[0], "screenshot full_screen")

    def test_reboot_asks_for_confirmation(self):
        """Checks: Reboot asks for confirmation."""
        code, out, _ = self.call("run", "--id", "cmd:reboot", answers=["n"])
        self.assertNotEqual(code, 0)
        self.assertEqual(self.runner.calls, [])
        code, out, _ = self.call("run", "--id", "cmd:reboot", "--yes")
        self.assertIn("to restart", self.spawned[0][0][2])

    def test_a_screenshot_runs_through_the_cli_without_asking(self):
        """Checks: A screenshot runs through the cli without asking."""
        code, out, _ = self.call("run", "--id", "cmd:screenshot_region", "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.spawned), 1)


class HelpScreenshot(unittest.TestCase):
    """Tests of "help screenshot" (test_aerospace_screenshot.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the topic exists and has synonyms; it lists the macos shortcuts; it explains the two launcher commands and the permission."""
    def rows(self):
        """Return the screenshot rows that the help screen builds from a good config and a fake runner."""
        config = parse_config(support.good_config(), Path("x"))
        return myhelp.screenshot_rows(config, support.FakeRunner())[0]

    def test_the_topic_exists_and_has_synonyms(self):
        """Checks: The topic exists and has synonyms."""
        self.assertIn("screenshot", myhelp.TOPICS)
        for word in ("screenshots", "screen", "capture"):
            self.assertEqual(myhelp.SYNONYMS[word], "screenshot")

    def test_it_lists_the_macos_shortcuts(self):
        """Checks: It lists the macos shortcuts."""
        titles = [r.title for r in self.rows()]
        for shortcut in ("⇧⌘3", "⇧⌘4", "⇧⌘5"):
            self.assertIn(shortcut, titles)
        text = " ".join(r.detail for r in self.rows())
        self.assertIn("⌃⇧⌘3", text)  # with Control: to the clipboard
        self.assertIn("Space", text)  # window mode

    def test_it_explains_the_two_launcher_commands_and_the_permission(self):
        """Checks: It explains the two launcher commands and the permission."""
        titles = [r.title for r in self.rows()]
        self.assertIn("screenshot full_screen", titles)
        self.assertIn("screenshot region", titles)
        self.assertTrue(any("Screen Recording" in r.subtitle or "Screen Recording" in r.detail for r in self.rows()))


class PowerSequence(support.TempDirCase):
    """reboot / shutdown even when something refuses to quit (mypower.py)."""

    PS = ("ps", "-axo", "pid=,command=")
    PGREP = ("pgrep", "-f", "mylauncher_app.py")

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        listing = (
            "  500 /Applications/Ghostty.app/Contents/MacOS/ghostty\n"
            "  501 /Applications/Visual Studio Code.app/Contents/MacOS/Electron\n"
            "  777 /opt/homebrew/Cellar/python@3.13/3.13.1/Frameworks/Python.framework/Versions/3.13/Resources/Python.app/Contents/MacOS/Python app/mylauncher_app.py\n"
        )
        self.runner = support.FakeRunner(outputs={self.PS: listing, self.PGREP: "777\n888\n"})
        self.spawned = []
        self.item = Item(id="cmd:reboot", title="Reboot", kind="command", action="reboot")

    def options(self, **changes):
        """Build RunOptions for the power sequence tests.

        Args:
            **changes: RunOptions fields to override.

        Returns:
            RunOptions: where spawn only records (command, log) in self.spawned instead of starting anything, and the lock and logs go to the temp folder.
        """
        base = dict(spawn=lambda c, l: self.spawned.append((c, str(l))), power_lock=self.tmp / "power.lock", log_dir=self.tmp)
        return RunOptions(**{**base, **changes})

    def test_every_app_is_closed_politely_then_force_quit_then_the_restart(self):
        """Checks: Every app is closed politely then force quit then the restart."""
        result = run_item(self.item, self.runner, options=self.options())
        self.assertTrue(result.ok)
        script = self.spawned[0][0][2]
        self.assertIn('tell application "/Applications/Ghostty.app" to quit', script)  # polite first
        self.assertIn("kill -KILL 500", script)  # Ghostty with btop/ssh running: refused, so it is force quit
        self.assertIn("kill -KILL 501", script)
        self.assertNotIn("777", script)  # the launcher itself is never in the list (protected: python)
        self.assertLess(script.index("quit"), script.index("sleep 8"))
        self.assertLess(script.index("kill -KILL 500"), script.index("to restart"))  # the restart comes LAST
        self.assertTrue(script.rstrip().endswith("tell application \"System Events\" to restart'"))

    def test_the_other_copies_of_the_launcher_are_killed_first(self):
        """Checks: The other copies of the launcher are killed first."""
        run_item(self.item, self.runner, options=self.options())
        kills = [c for c in self.runner.calls if c[:2] == ["kill", "-KILL"]]
        self.assertEqual(len(kills), 1)
        self.assertIn("888", kills[0])  # 777 is... also another copy here (the test's parent is not 777): both are listed
        self.assertTrue(set(kills[0][2:]) <= {"777", "888"})

    def test_a_second_request_within_two_minutes_is_refused(self):
        """Checks: A second request within two minutes is refused."""
        self.assertTrue(run_item(self.item, self.runner, options=self.options()).ok)
        again = run_item(self.item, self.runner, options=self.options())
        self.assertFalse(again.ok)
        self.assertIn("already requested", again.message)
        self.assertEqual(len(self.spawned), 1)

    def test_an_old_marker_does_not_block(self):
        """Checks: An old marker does not block."""
        import time
        lock = self.tmp / "power.lock"
        lock.write_text("1")
        old = time.time() - 600
        os.utime(lock, (old, old))
        self.assertTrue(run_item(self.item, self.runner, options=self.options()).ok)

    def test_force_off_only_removes_copies_and_asks_politely(self):
        """Checks: Force off only removes copies and asks politely."""
        result = run_item(self.item, self.runner, options=self.options(power_force=False))
        self.assertTrue(result.ok)
        self.assertEqual(self.spawned, [])
        self.assertEqual(self.runner.calls[-1][0], "osascript")

    def test_dry_run_touches_nothing(self):
        """Checks: Dry run touches nothing."""
        runner = support.FakeRunner()
        result = run_item(self.item, runner, dry_run=True, options=self.options())
        self.assertEqual((runner.calls, self.spawned), ([], []))
        self.assertFalse((self.tmp / "power.lock").exists())
        self.assertIn("force quit after 8 s", result.message)

    def test_script_syntax_is_valid_shell(self):
        """Checks: Script syntax is valid shell."""
        import mypower
        from mykill import RunningApp
        script = mypower.power_script([RunningApp('My "App"', '/Applications/My "App".app', (5, 6))], True, 3, ["echo", "restart now"])
        done = subprocess.run(["/bin/sh", "-n", "-c", script], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)


class OneCopyOnly(support.TempDirCase):
    """Tests of "one copy only" (test_aerospace_screenshot.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the second copy finds the lock and names the first."""
    def test_the_second_copy_finds_the_lock_and_names_the_first(self):
        """Checks: The second copy finds the lock and names the first."""
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
        import myinstance
        first, _ = myinstance.acquire(self.tmp / "app.lock")
        self.assertIsNotNone(first)
        second, other = myinstance.acquire(self.tmp / "app.lock")
        self.assertIsNone(second)
        self.assertEqual(other, str(os.getpid()))
        first.close()  # the first copy ends: the lock is free again
        third, _ = myinstance.acquire(self.tmp / "app.lock")
        self.assertIsNotNone(third)
        third.close()


class QuitRequests(unittest.TestCase):
    """Tests of "quit requests" (test_aerospace_screenshot.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a quit during a power off is accepted and otherwise ignored."""
    def test_a_quit_during_a_power_off_is_accepted_and_otherwise_ignored(self):
        """Checks: A quit during a power off is accepted and otherwise ignored."""
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
        import mylauncher_app

        class Root:
            """Fake Tk root: counts quit() calls and remembers registered commands, so no window is needed."""
            def __init__(self):
                """Start with no quits and no registered commands."""
                self.quits, self.commands = 0, {}
            def protocol(self, *a):
                """Accept and ignore a protocol(...) registration (window-close handler)."""
                pass
            def createcommand(self, name, func):
                """Remember the command `func` registered under `name` so the test can call it."""
                self.commands[name] = func
            def quit(self):
                """Count a quit request."""
                self.quits += 1

        window = type("W", (), {"hide": lambda self: None})()
        for allowed, expected in ((False, 0), (True, 1)):
            root = Root()
            lines = []
            mylauncher_app.protect_from_closing(root, window, log=lines.append, may_quit=lambda: allowed)
            root.commands["::tk::mac::Quit"]()
            self.assertEqual(root.quits, expected)
