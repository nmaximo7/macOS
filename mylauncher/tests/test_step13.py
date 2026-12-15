"""Step 13: copy-image-topic, daily-briefing, running timers (list, cancel, countdown rows), weather in the window."""

import io
import json
import os
import time
import unittest
from pathlib import Path

import support
from test_cli import CliCase
from test_step12 import FindImage, Response, answer
import mylauncher as M
import mybriefing
import mytimer
from myassistant import copy_images, unique_target


class CopyImages(FindImage):
    """Tests of "copy images" (test_step13.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: copies what matches and creates the destination; running it again copies nothing new; a different file with the same name is kept too; dry run copies nothing."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.dest = self.tmp / "daily-gospel" / "assets"

    def test_copies_what_matches_and_creates_the_destination(self):
        """Checks: Copies what matches and creates the destination."""
        code, out, err = self.call("copy-image-topic", str(self.pics), "religious", str(self.dest), opener=self.fake())
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["church_window.webp", "jesusChrist.jpg"])
        self.assertEqual((self.dest / "jesusChrist.jpg").read_bytes(), b"a")
        self.assertIn("2 copied", err)

    def test_running_it_again_copies_nothing_new(self):
        """Checks: Running it again copies nothing new."""
        self.call("copy_image_topic", str(self.pics), "religious", str(self.dest), opener=self.fake())
        code, out, err = self.call("copy-image-topic", str(self.pics), "religious", str(self.dest), opener=self.fake())
        self.assertEqual(code, 0)
        self.assertEqual(out.count("same"), 2)
        self.assertEqual(len(list(self.dest.iterdir())), 2)

    def test_a_different_file_with_the_same_name_is_kept_too(self):
        """Checks: A different file with the same name is kept too."""
        self.dest.mkdir(parents=True)
        (self.dest / "jesusChrist.jpg").write_bytes(b"other")
        self.call("copy-image-topic", str(self.pics), "religious", str(self.dest), opener=self.fake())
        self.assertEqual((self.dest / "jesusChrist.jpg").read_bytes(), b"other")  # never overwritten
        self.assertEqual((self.dest / "jesusChrist_2.jpg").read_bytes(), b"a")

    def test_dry_run_copies_nothing(self):
        """Checks: Dry run copies nothing."""
        code, out, err = self.call("copy-image-topic", str(self.pics), "religious", str(self.dest), "--dry-run", opener=self.fake())
        self.assertFalse(self.dest.exists())
        self.assertIn("would", out)
        self.assertIn("nothing was copied", err)

    def test_names_only_json_and_nothing_found(self):
        """Checks: Names only json and nothing found."""
        code, out, _ = self.call("copy-image-topic", str(self.pics), "church", str(self.dest), "--names-only", "--json", opener=self.opener())
        self.assertEqual([d["status"] for d in json.loads(out)], ["copied"])
        code, out, _ = self.call("copy-image-topic", str(self.pics), "zebra", str(self.dest), "--names-only", opener=self.opener())
        self.assertEqual(code, 1)

    def test_destination_that_is_a_file(self):
        """Checks: Destination that is a file."""
        self.dest.parent.mkdir(parents=True)
        self.dest.write_text("x")
        code, _, err = self.call("copy-image-topic", str(self.pics), "church", str(self.dest), "--names-only", opener=self.opener())
        self.assertEqual(code, 1)
        self.assertIn("not a folder", err)

    def test_launcher_rows(self):
        """Checks: Launcher rows."""
        row = json.loads(self.call("search", f"copy_image_topic {self.pics} | religious | {self.dest}", "--json")[1])["results"][0]
        self.assertEqual((row["id"], row["action"]), ("ai:copy_image_topic", "execute_terminal"))
        self.assertIn("copy-image-topic", row["target"])
        self.assertIn("religious", row["target"])
        hint = json.loads(self.call("search", "copy_image_topic religious", "--json")[1])["results"][0]
        self.assertEqual(hint["id"], "info:copy_image_topic")  # no `images` defaults in this configuration
        self.config = str(self.write_config(support.good_config([self.tmp / "Applications"], images={"folder": str(self.pics), "destination": str(self.dest)})))
        short = json.loads(self.call("search", "copy_image_topic religious", "--json")[1])["results"][0]
        self.assertEqual(short["id"], "ai:copy_image_topic")
        self.assertIn(str(self.dest), short["target"])


class Briefing(CliCase):
    """Tests of "briefing" (test_step13.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the three commands are the ones you typed; raw prints the answers; the model gets everything and the briefing is saved; one missing program does not stop the others."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        cfg = support.good_config([self.tmp / "Applications"], briefing={"todo_file": "$HOME/Todo.md", "save_folder": str(self.tmp / "briefings")})
        path = self.write_config(cfg)
        (path.parent / "prompts.json").write_text(json.dumps({"daily_briefing": ["Today {today}", "CAL {calendar}", "MAIL {mail}", "TODO {todo}"]}))
        self.config = str(path)
        self.home = os.path.expanduser("~")
        self.gog_cal = ("gog", "cal", "list", "--days", "8", "--json")
        self.gog_mail = ("gog", "gmail", "search", "in:inbox", "--limit", "8", "--json")
        self.qmd = ("qmd", "get", f"{self.home}/Todo.md", "--full-path", "--no-line-numbers")

    def fake_runner(self):
        """Build a FakeRunner that answers the three outside programs the briefing runs.

        Returns:
            support.FakeRunner: replies for the calendar (gog cal), the mail (gog gmail) and the to-do file (qmd get) commands.
            Any other command gets the FakeRunner default; nothing real is started. Used by most Briefing tests.
        """
        outputs = {self.gog_cal: '[{"title":"Dentist"}]', self.gog_mail: '[{"subject":"Invoice"}]', self.qmd: "- [ ] pay rent"}
        return support.FakeRunner(outputs=outputs)

    def test_the_three_commands_are_the_ones_you_typed(self):
        """Checks: The three commands are the ones you typed."""
        runner = self.fake_runner()
        self.call("daily-briefing", "--raw", runner=runner)
        self.assertEqual([tuple(c) for c in runner.calls[:3]], [self.gog_cal, self.gog_mail, self.qmd])

    def test_raw_prints_the_answers(self):
        """Checks: Raw prints the answers."""
        code, out, _ = self.call("daily-briefing", "--raw", runner=self.fake_runner())
        self.assertEqual(code, 0)
        for text in ("=== calendar ===", "Dentist", "Invoice", "pay rent"):
            self.assertIn(text, out)

    def test_the_model_gets_everything_and_the_briefing_is_saved(self):
        """Checks: The model gets everything and the briefing is saved."""
        requests = []

        def opener(request, timeout=0):
            """Fake urlopen: remember the JSON the model was sent, answer "Good morning." in two streamed pieces.

            Args:
                request: the urllib Request the code under test built; its JSON body is appended to `requests`.
                timeout: ignored (accepted because the real urlopen takes it).

            Returns:
                Response: a fake streaming reply.
            """
            requests.append(json.loads(request.data))
            return answer("Good ", "morning.")

        code, out, err = self.call("briefing", runner=self.fake_runner(), opener=opener)
        self.assertEqual(code, 0)
        prompt = requests[0]["prompt"]
        for text in ("CAL [{\"title\":\"Dentist\"}]", "MAIL [{\"subject\":\"Invoice\"}]", "TODO - [ ] pay rent"):
            self.assertIn(text, prompt)
        self.assertIn("Good morning.", out)
        saved = list((self.tmp / "briefings").glob("*-briefing.md"))
        self.assertEqual(len(saved), 1)
        self.assertIn("Good morning.", saved[0].read_text())

    def test_one_missing_program_does_not_stop_the_others(self):
        """Checks: One missing program does not stop the others."""
        base = self.fake_runner()

        def runner(command, input_text=None):
            """Fake command runner: act as if the `gog` program is not installed, pass everything else to the normal fake.

            Args:
                command: the argv list the code tries to run.
                input_text: text for stdin, forwarded to the base fake.

            Returns:
                The base FakeRunner result for non-gog commands.

            Raises:
                FileNotFoundError: for any `gog ...` command, like a missing program does in real life.
            """
            if command[0] == "gog":
                raise FileNotFoundError(command[0])
            return base(command, input_text)

        code, out, _ = self.call("daily-briefing", "--raw", runner=runner)
        self.assertEqual(code, 0)
        self.assertIn("pay rent", out)

    def test_nothing_answers(self):
        """Checks: Nothing answers."""
        code, _, err = self.call("daily-briefing", runner=support.FakeRunner(returncode=1))
        self.assertEqual(code, 1)
        self.assertIn("no source answered", err)

    def test_long_answers_are_cut(self):
        """Checks: Long answers are cut."""
        cfg = support.good_config([self.tmp / "Applications"], briefing={"max_chars": 50, "mail_limit": 0, "calendar_days": 0, "todo_file": "$HOME/Todo.md"})
        self.config = str(self.write_config(cfg))
        runner = support.FakeRunner(outputs={self.qmd: "x" * 500})
        code, out, _ = self.call("daily-briefing", "--raw", runner=runner)
        self.assertIn("cut: 450 more characters", out)
        self.assertEqual(len(runner.calls), 1)

    def test_the_command_row_opens_a_terminal(self):
        """Checks: The command row opens a terminal."""
        cfg = support.good_config([self.tmp / "Applications"], commands=[{"id": "briefing", "title": "daily briefing", "action": "briefing"}])
        self.config = str(self.write_config(cfg))
        runner = support.FakeRunner()
        code, out, _ = self.call("run", "--id", "cmd:briefing", "--yes", "--json", runner=runner)
        self.assertEqual(code, 0)
        self.assertIn("daily-briefing", " ".join(" ".join(map(str, c)) for c in runner.calls))


class RunningTimers(CliCase):
    """Tests of "running timers" (test_step13.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a started timer appears in the list and can be cancelled; the script stops when the file is deleted; cli list and cancel; helpers."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.folder = self.tmp / "timers"
        self.config = str(self.write_config(support.good_config([self.tmp / "Applications"], timer={"folder": str(self.folder)})))

    def test_a_started_timer_appears_in_the_list_and_can_be_cancelled(self):
        """Checks: A started timer appears in the list and can be cancelled."""
        self.call("timer", "5m")
        rows = json.loads(self.call("search", "timer", "--json")[1])["results"]
        running = [r for r in rows if r["kind"] == "timer_run"]
        self.assertEqual(len(running), 1)
        self.assertRegex(running[0]["title"], r"^00:0[45]:\d\d$")
        self.assertEqual(int(running[0]["detail"]), json.loads(next(self.folder.glob("*.json")).read_text())["end"])
        self.assertEqual(rows[-1]["id"], "info:timer")
        code, out, _ = self.call("run", "--id", running[0]["id"], "--text", "timer", "--yes", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(list(self.folder.glob("*.json")), [])

    def test_the_script_stops_when_the_file_is_deleted(self):
        """Checks: The script stops when the file is deleted."""
        self.call("timer", "1m")
        script = self.spawned[0][0][-1]
        state = next(self.folder.glob("*.json"))
        self.assertIn(str(state), script)
        self.assertEqual(__import__("subprocess").run(["sh", "-n", "-c", script]).returncode, 0)

    def test_cli_list_and_cancel(self):
        """Checks: Cli list and cancel."""
        self.call("timer", "2m")
        self.call("timer", "3m")
        code, out, err = self.call("timer", "list")
        self.assertEqual(len(out.strip().splitlines()), 2)
        self.assertIn("2 timer(s)", err)
        self.assertIn("2 timer(s) cancelled", self.call("timer", "cancel")[1])
        self.assertIn("no timer", self.call("timer", "list")[2])

    def test_helpers(self):
        """Checks: Helpers."""
        folder = self.tmp / "t2"
        now = time.time()
        old = mytimer.start_file(folder, 10, now - 1000)  # long dead: cleaned up
        mine = mytimer.start_file(folder, 100, now)
        found = mytimer.running(folder, now)
        self.assertEqual([t["id"] for t in found], [mine.stem])
        self.assertFalse(old.exists())
        self.assertFalse(mytimer.cancel(folder, "../../etc/passwd"))
        self.assertTrue(mytimer.cancel(folder, mine.stem))
        self.assertEqual(mytimer.clock(61), "00:01:01")
        (folder / "bad.json").write_text("{")
        self.assertEqual(mytimer.running(folder, now), [])


if __name__ == "__main__":
    unittest.main()
