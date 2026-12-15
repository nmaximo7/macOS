"""mylauncher.py: the command line, end to end (fake apps, fake runner)."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

import support
import mylauncher as M


class CliCase(support.TempDirCase):
    """Base class for CLI tests: fake apps, a config file, a FakeRunner.

    setUp creates self.config (path as text), self.runner and self.spawned. Use
    self.call(...) to run the whole CLI and get (exit code, stdout, stderr).
    """
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        folder = self.make_apps("Applications", "Obsidian", "Safari", "Zen", "Visual Studio Code")
        self.config = str(self.write_config(support.good_config([folder])))
        self.runner = support.FakeRunner()
        self.spawned = []  # (command, log file) of every program started "in the background"

    def call(self, *args, answers=(), runner=None, opener=None):
        """Run the CLI; return (exit code, stdout, stderr)."""
        answers = iter(answers)

        def ask(prompt):
            """Fake for the interactive question: return the next prepared answer.

            Args:
                prompt: the question (ignored).

            Returns:
                the next item of `answers`.

            Raises:
                EOFError: when no answers are left (like a closed terminal).
            """
            try:
                return next(answers)
            except StopIteration:
                raise EOFError from None

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = M.main([*args, "--config", self.config], runner=runner or self.runner, ask=ask, sleep=lambda seconds: None,
                         spawn=lambda command, log: self.spawned.append((command, str(log))), opener=opener)
        return code, out.getvalue(), err.getvalue()


class Listing(CliCase):
    """Tests of "listing" (test_cli.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: list json; list text."""
    def test_list_json(self):
        """Checks: List json."""
        code, out, _ = self.call("list", "--json")
        ids = [i["id"] for i in json.loads(out)]
        self.assertEqual(code, 0)
        self.assertEqual(ids[0], "cmd:shutdown")
        self.assertIn("app:Obsidian", ids)
        self.assertEqual(len(ids), 26)  # (+3 in Step 20.45: explain_openrouter, deep_study_openrouter, describe_image_openrouter) shutdown, 12 command words (favorites added in 20.17) (kill ... run, about, timer, explain, deep_study, describe_image), 4 apps (copy_image_topic too)

    def test_list_text(self):
        """Checks: List text."""
        code, out, _ = self.call("list")
        self.assertIn("Run Obsidian", out)
        self.assertIn("26 item(s)", out)


class Searching(CliCase):
    """Tests of "searching" (test_cli.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: search json has results and completion; search without words lists everything up to the limit; limit comes from the configuration by default; no match is exit 1."""
    def test_search_json_has_results_and_completion(self):
        """Checks: Search json has results and completion."""
        code, out, _ = self.call("search", "OBS", "--json")
        data = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(data["query"], "OBS")
        self.assertEqual(data["completion"], "run obsidian")
        self.assertEqual([r["id"] for r in data["results"]], ["app:Obsidian"])
        self.assertEqual(data["results"][0]["score"], 60)

    def test_search_without_words_lists_everything_up_to_the_limit(self):
        """Checks: Search without words lists everything up to the limit."""
        _, out, _ = self.call("search", "--json", "--limit", "2")
        self.assertEqual(len(json.loads(out)["results"]), 2)

    def test_limit_comes_from_the_configuration_by_default(self):
        """Checks: Limit comes from the configuration by default."""
        data = support.good_config()
        data["search"]["max_results"] = 1
        data["apps"]["folders"] = [str(self.tmp / "Applications")]
        self.config = str(self.write_config(data))
        _, out, _ = self.call("search", "--json")
        self.assertEqual(len(json.loads(out)["results"]), 1)

    def test_no_match_is_exit_1(self):
        """Checks: No match is exit 1."""
        code, out, _ = self.call("search", "qqq")
        self.assertEqual(code, 1)
        self.assertIn("no match", out)

    def test_several_words(self):
        """Checks: Several words."""
        _, out, _ = self.call("search", "run", "obs", "--json")
        self.assertEqual(json.loads(out)["query"], "run obs")

    def test_complete(self):
        """Checks: Complete."""
        code, out, _ = self.call("complete", "saf")
        self.assertEqual((code, out.strip()), (0, "run safari"))


class Running(CliCase):
    """Tests of "running" (test_cli.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: run best match; run by id; dry run; unknown id and no match."""
    def test_run_best_match(self):
        """Checks: Run best match."""
        code, out, _ = self.call("run", "obs")
        self.assertEqual(code, 0)
        self.assertEqual(self.runner.calls[0][0], "open")
        self.assertTrue(self.runner.calls[0][1].endswith("Obsidian.app"))

    def test_run_by_id(self):
        """Checks: Run by id."""
        code, _, _ = self.call("run", "--id", "app:Zen")
        self.assertEqual(code, 0)
        self.assertTrue(self.runner.calls[0][1].endswith("Zen.app"))

    def test_dry_run(self):
        """Checks: Dry run."""
        code, out, _ = self.call("run", "obs", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(self.runner.calls, [])
        self.assertIn("dry run", out)

    def test_unknown_id_and_no_match(self):
        """Checks: Unknown id and no match."""
        self.assertEqual(self.call("run", "--id", "app:Nope")[0], 1)
        self.assertEqual(self.call("run", "qqq")[0], 1)
        self.assertEqual(self.runner.calls, [])

    def test_run_without_anything_to_run(self):
        """Checks: Run without anything to run."""
        code, _, err = self.call("run")
        self.assertEqual(code, 2)
        self.assertIn("say what to run", err)

    def test_failing_command_is_exit_1(self):
        """Checks: Failing command is exit 1."""
        code, out, _ = self.call("run", "obs", runner=support.FakeRunner(returncode=1, stderr="boom"))
        self.assertEqual(code, 1)
        self.assertIn("boom", out)


class Confirmation(CliCase):
    """Tests of "confirmation" (test_cli.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: shutdown asks and no means nothing happens; empty answer is no; no one to answer is no; yes shuts down."""
    def test_shutdown_asks_and_no_means_nothing_happens(self):
        """Checks: Shutdown asks and no means nothing happens."""
        code, out, _ = self.call("run", "shutdown", answers=["n"])
        self.assertEqual(code, 1)
        self.assertIn("cancelled", out)
        self.assertEqual(self.runner.calls, [])

    def test_empty_answer_is_no(self):
        """Checks: Empty answer is no."""
        self.assertEqual(self.call("run", "shutdown", answers=[""])[0], 1)
        self.assertEqual(self.runner.calls, [])

    def test_no_one_to_answer_is_no(self):
        """Checks: No one to answer is no."""
        self.assertEqual(self.call("run", "shutdown")[0], 1)  # answers exhausted -> EOFError
        self.assertEqual(self.runner.calls, [])

    def test_yes_shuts_down(self):
        """Checks: Yes shuts down."""
        for answer in ("y", "YES"):
            self.runner.calls.clear()
            with self.subTest(answer=answer):
                self.spawned.clear()
                code, _, _ = self.call("run", "shutdown", answers=[answer])
                self.assertEqual(code, 0)
                self.assertIn('to shut down', self.spawned[0][0][2])  # the sequence of mypower.py, started in the background

    def test_dash_dash_yes_skips_the_question(self):
        """Checks: Dash dash yes skips the question."""
        code, _, _ = self.call("run", "--id", "cmd:shutdown", "--yes")
        self.assertEqual(code, 0)
        self.assertIn('to shut down', self.spawned[0][0][2])

    def test_dry_run_does_not_ask(self):
        """Checks: Dry run does not ask."""
        code, out, _ = self.call("run", "shutdown", "--dry-run")
        self.assertEqual(code, 0)
        self.assertNotIn("sure", out)

    def test_json_mode_never_asks_but_refuses_without_yes(self):
        """Checks: Json mode never asks but refuses without yes."""
        code, out, _ = self.call("run", "--id", "cmd:shutdown", "--json")
        self.assertEqual(code, 1)
        self.assertIn("--yes", json.loads(out)["error"])
        self.assertEqual(self.runner.calls, [])

    def test_apps_never_ask(self):
        """Checks: Apps never ask."""
        self.assertEqual(self.call("run", "obs")[0], 0)  # no answers given: it would fail if it asked


class Configuration(CliCase):
    """Tests of "configuration" (test_cli.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: bad configuration is exit 2 with a message; missing configuration; config command shows path and content."""
    def test_bad_configuration_is_exit_2_with_a_message(self):
        """Checks: Bad configuration is exit 2 with a message."""
        data = support.good_config()
        data["search"]["max_results"] = "many"
        self.config = str(self.write_config(data))
        code, _, err = self.call("list")
        self.assertEqual(code, 2)
        self.assertIn("search.max_results", err)

    def test_missing_configuration(self):
        """Checks: Missing configuration."""
        self.config = str(self.tmp / "nope.json")
        self.assertEqual(self.call("list")[0], 2)

    def test_config_command_shows_path_and_content(self):
        """Checks: Config command shows path and content."""
        code, out, _ = self.call("config", "--json")
        data = json.loads(out)
        self.assertEqual((code, data["path"]), (0, self.config))
        self.assertEqual(data["config"]["hotkey"]["key"], "d")


class Doctor(CliCase):
    """Tests of "doctor" (test_cli.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: doctor on a good configuration; doctor reports a bad configuration instead of crashing; missing app folder is only a warning."""
    def test_doctor_on_a_good_configuration(self):
        """Checks: Doctor on a good configuration."""
        code, out, _ = self.call("doctor")
        self.assertEqual(code, 0)
        self.assertIn("4 application(s) found", out)
        self.assertIn("command+shift+d", out)

    def test_doctor_reports_a_bad_configuration_instead_of_crashing(self):
        """Checks: Doctor reports a bad configuration instead of crashing."""
        self.config = str(self.tmp / "nope.json")
        code, out, _ = self.call("doctor")
        self.assertEqual(code, 1)
        self.assertIn("✘", out)
        self.assertIn("not found", out)

    def test_missing_app_folder_is_only_a_warning(self):
        """Checks: Missing app folder is only a warning."""
        data = support.good_config([self.tmp / "Applications", self.tmp / "nope"])
        self.config = str(self.write_config(data))
        code, out, _ = self.call("doctor")
        self.assertEqual(code, 0)
        self.assertIn("does not exist", out)


class ExecutableBits(CliCase):
    """Tests of "executable bits" (test_cli.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: doctor mentions wrappers that lost their executable bit."""
    def test_doctor_mentions_wrappers_that_lost_their_executable_bit(self):
        """Checks: Doctor mentions wrappers that lost their executable bit."""
        import os

        wrapper = support.ROOT / "app" / "mylauncher-autostart"
        before = wrapper.stat().st_mode
        try:
            os.chmod(wrapper, 0o644)
            _, out, _ = self.call("doctor")
            self.assertIn("app/mylauncher-autostart is not executable", out)
            self.assertIn("chmod a+x app/mylauncher-autostart", out)
            self.assertEqual(self.call("doctor")[0], 0)  # a warning, not an error
            os.chmod(wrapper, before | 0o111)
            self.assertNotIn("not executable", self.call("doctor")[1])
        finally:
            os.chmod(wrapper, before)


class RealProject(unittest.TestCase):
    """Tests of "real project" (test_cli.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the shipped configuration builds items."""
    def test_the_shipped_configuration_builds_items(self):
        """Checks: The shipped configuration builds items."""
        from myconfig import load_config

        items = M.build_items(load_config(support.REAL_CONFIG))
        self.assertEqual(items[0].id, "cmd:shutdown")  # the command always comes first, apps (if any) after


if __name__ == "__main__":
    unittest.main()
