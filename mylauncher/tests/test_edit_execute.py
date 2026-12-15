"""Step 8: the `edit` command (conf/edit.json) and the `execute` command (conf/execute.json)."""

import json
import unittest
from pathlib import Path

import support
from test_cli import CliCase
from myactions import RunOptions, execute_background, execute_terminal, edit_file
from myconfig import ConfigError, parse_config
from myedit import expand, parse_edit, split_description
from myexecute import background_script, parse_execute, plain, source_prefix, terminal_script
from mytypes import Item


class EditExecuteCase(CliCase):
    """Shared base class for the edit / execute CLI tests: a CliCase (temp folder, fake runner) with helpers to write data files and search."""
    def put(self, name, data):
        """Write a JSON data file into the temp folder (e.g. the edit.json or execute.json list).

        Args:
            name: file name inside self.tmp.
            data: any JSON-serialisable object (list or dict).
        """
        (self.tmp / name).write_text(json.dumps(data), encoding="utf-8")

    def configure(self, **sections):
        """Rewrite the configuration with extra sections (edit / execute)."""
        self.config = str(self.write_config(support.good_config([self.tmp / "Applications"], **sections)))

    def search(self, text):
        """Run `ml search <text> --json` through the CLI and return the parsed JSON (dict with "results"). Args: text: the query."""
        code, out, _ = self.call("search", text, "--json")
        return json.loads(out)

    def titles(self, text):
        """Return only the titles of the results of search(text), in order. Args: text: the query. Returns: list of str."""
        return [r["title"] for r in self.search(text)["results"]]


class Parsing(unittest.TestCase):
    """Tests of "parsing" (test_edit_execute.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: name comes from the description before the comma; edit entries; edit errors name the entry; execute entries and errors."""
    def test_name_comes_from_the_description_before_the_comma(self):
        """Checks: Name comes from the description before the comma."""
        self.assertEqual(split_description("AeroSpace, an i3-like tiling window manager"), ("AeroSpace", "an i3-like tiling window manager"))
        self.assertEqual(split_description("zsh aliases"), ("zsh aliases", ""))

    def test_edit_entries(self):
        """Checks: Edit entries."""
        (a, b) = parse_edit([
            {"description": "AeroSpace, a tiling manager", "emoji": "🪟", "path": "~/a.toml"},
            {"name": "notes", "description": "my notes, daily", "path": "/n"},
        ])
        self.assertEqual((a.name, a.description, a.emoji, a.path), ("AeroSpace", "a tiling manager", "🪟", "~/a.toml"))
        self.assertEqual((b.name, b.description, b.emoji), ("notes", "my notes, daily", ""))  # an explicit name keeps the whole description

    def test_edit_errors_name_the_entry(self):
        """Checks: Edit errors name the entry."""
        for data, text in (
            ({}, "must be a list"),
            ([3], r"edit.json\[0\] must be an object"),
            ([{"path": "/x"}], r"edit.json\[0\] needs a description"),
            ([{"description": "a"}], r"edit.json\[0\].path"),
            ([{"description": "a", "path": 3}], r"\.path"),
            ([{"description": 3, "path": "/x"}], r"\.description must be text"),
            ([{"description": "a", "emoji": 1, "path": "/x"}], r"\.emoji must be text"),
        ):
            with self.subTest(data=data), self.assertRaisesRegex(ConfigError, text):
                parse_edit(data)

    def test_execute_entries_and_errors(self):
        """Checks: Execute entries and errors."""
        (e,) = parse_execute([{"description": "shutdown my computer", "command": " shutdown mac --now ", "confirm": True, "terminal": False}])
        self.assertEqual((e.name, e.command, e.confirm, e.terminal), ("shutdown my computer", "shutdown mac --now", True, False))
        self.assertIsNone(parse_execute([{"description": "x", "command": "y"}])[0].terminal)  # "use the default"
        for data, text in (
            ([{"description": "x"}], r"\.command must be text"),
            ([{"description": "x", "command": "  "}], r"\.command"),
            ([{"description": "x", "command": "y", "terminal": "yes"}], r"\.terminal must be true or false"),
            ([{"description": "x", "command": "y", "confirm": 1}], r"\.confirm must be true or false"),
            ([{"command": "y"}], "needs a description"),
        ):
            with self.subTest(data=data), self.assertRaisesRegex(ConfigError, text):
                parse_execute(data)


class Expanding(support.TempDirCase):
    """Tests of "expanding" (test_edit_execute.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: plain path is kept even if missing; wildcards give one row per existing file hidden ones skipped; skill files are labelled with their folder; tilde is expanded."""
    def test_plain_path_is_kept_even_if_missing(self):
        """Checks: Plain path is kept even if missing."""
        (label, path), = expand(parse_edit([{"description": "a", "path": str(self.tmp / "nope.txt")}])[0])
        self.assertEqual((label, path), ("", self.tmp / "nope.txt"))

    def test_wildcards_give_one_row_per_existing_file_hidden_ones_skipped(self):
        """Checks: Wildcards give one row per existing file hidden ones skipped."""
        for name in ("base.yml", "sub/more.yml", ".hidden/secret.yml", "sub/.dot.yml", "notes.txt"):
            file = self.tmp / "esp" / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("x")
        entry = parse_edit([{"description": "espanso", "path": f"{self.tmp}/esp/**/*.yml"}])[0]
        self.assertEqual([label for label, _ in expand(entry)], ["base.yml", "more.yml"])

    def test_skill_files_are_labelled_with_their_folder(self):
        """Checks: Skill files are labelled with their folder."""
        for skill in ("docs", "slides"):
            (self.tmp / "skills" / skill).mkdir(parents=True)
            (self.tmp / "skills" / skill / "SKILL.md").write_text("x")
        entry = parse_edit([{"description": "skills", "path": f"{self.tmp}/skills/**/SKILL.md"}])[0]
        self.assertEqual([label for label, _ in expand(entry)], ["docs", "slides"])

    def test_tilde_is_expanded(self):
        """Checks: Tilde is expanded."""
        (label, path), = expand(parse_edit([{"description": "a", "path": "~/x.txt"}])[0])
        self.assertTrue(path.is_absolute())


class EditSearch(EditExecuteCase):
    """Tests of "edit search" (test_edit_execute.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: edit lists everything in file order; tab keeps the word; rows have emoji description and path; filtering by name description or path."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        (self.tmp / "aero.toml").write_text("x")
        (self.tmp / "skills" / "docs").mkdir(parents=True)
        (self.tmp / "skills" / "docs" / "SKILL.md").write_text("x")
        self.put("edit.json", [
            {"description": "AeroSpace, an i3-like tiling window manager", "emoji": "🪟", "path": str(self.tmp / "aero.toml")},
            {"description": "skills, OpenClaw skills", "emoji": "🧠", "path": f"{self.tmp}/skills/**/SKILL.md"},
            {"description": "ghost, a file that is not there yet", "path": str(self.tmp / "ghost.txt")},
        ])
        self.configure()

    def test_edit_lists_everything_in_file_order(self):
        """Checks: Edit lists everything in file order."""
        data = self.search("edit")
        self.assertEqual((data["mode"], data["highlight"]), ("edit", 4))
        self.assertEqual([r["title"] for r in data["results"]], ["AeroSpace", "skills · docs", "ghost"])

    def test_tab_keeps_the_word(self):
        """Checks: Tab keeps the word."""
        self.assertEqual(self.search("edit aero")["completion"], "edit AeroSpace")
        self.assertEqual(self.search("edit openclaw")["completion"], "edit skills · docs")
        self.assertEqual(self.search("edit skills · docs")["results"][0]["title"], "skills · docs")  # what Tab wrote finds it again

    def test_rows_have_emoji_description_and_path(self):
        """Checks: Rows have emoji description and path."""
        rows = {r["title"]: r for r in self.search("edit")["results"]}
        row = rows["AeroSpace"]
        self.assertEqual((row["icon"], row["badge"], row["kind"], row["action"]), ("🪟", "File", "edit", "edit_file"))
        self.assertIn("an i3-like tiling window manager", row["subtitle"])
        self.assertIn("aero.toml", row["subtitle"])
        self.assertEqual(rows["skills · docs"]["icon"], "🧠")
        self.assertEqual(rows["ghost"]["icon"], "📝")  # the default for the kind
        self.assertEqual(rows["ghost"]["badge"], "Missing")
        self.assertIn("(not found)", rows["ghost"]["subtitle"])

    def test_filtering_by_name_description_or_path(self):
        """Checks: Filtering by name description or path."""
        self.assertEqual(self.titles("edit aero"), ["AeroSpace"])
        self.assertEqual(self.titles("edit tiling"), ["AeroSpace"])  # a word of the description
        self.assertEqual(self.titles("edit openclaw"), ["skills · docs"])
        self.assertEqual(self.titles("edit zzz"), [])

    def test_the_hint_is_found_while_typing_the_word(self):
        """Checks: The hint is found while typing the word."""
        data = self.search("ed")
        self.assertEqual(data["mode"], "normal")
        self.assertIn("prefix:edit", [r["id"] for r in data["results"]])

    def test_enter_opens_the_file_in_the_editor(self):
        """Checks: Enter opens the file in the editor."""
        code, out, _ = self.call("run", "--id", f"edit:AeroSpace:{self.tmp / 'aero.toml'}", "--text=edit aero", "--yes", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(self.runner.calls[-1], ["open", "-a", "Visual Studio Code", str(self.tmp / "aero.toml")])

    def test_run_by_words(self):
        """Checks: Run by words."""
        code, _, _ = self.call("run", "edit", "aero", "--yes")
        self.assertEqual(code, 0)
        self.assertEqual(self.runner.calls[-1][-1], str(self.tmp / "aero.toml"))

    def test_editor_from_the_configuration(self):
        """Checks: Editor from the configuration."""
        self.configure(edit={"editor": "TextEdit"})
        self.call("run", "edit", "aero", "--yes")
        self.assertEqual(self.runner.calls[-1][:3], ["open", "-a", "TextEdit"])
        self.configure(edit={"editor": ["nvim", "{path}"]})
        self.call("run", "edit", "aero", "--yes")
        self.assertEqual(self.runner.calls[-1], ["nvim", str(self.tmp / "aero.toml")])

    def test_a_missing_file_is_not_opened(self):
        """Checks: A missing file is not opened."""
        code, out, _ = self.call("run", "edit", "ghost", "--yes", "--json")
        self.assertNotEqual(code, 0)
        self.assertIn("file not found", out)
        self.assertEqual(self.runner.calls, [])


class EditorAction(support.TempDirCase):
    """Tests of "editor action" (test_edit_execute.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: fallback to the default text editor when the editor fails; fallback when the program does not exist; dry run runs nothing and does not need the file."""
    def item(self):
        """Create a small file f.txt in the temp folder and return an "edit_file" Item that targets it.

        Returns:
            Item with id "edit:f" whose target is the path of f.txt.
        """
        (self.tmp / "f.txt").write_text("x")
        return Item("edit:f", "f", "edit", "edit_file", target=str(self.tmp / "f.txt"))

    def test_fallback_to_the_default_text_editor_when_the_editor_fails(self):
        """Checks: Fallback to the default text editor when the editor fails."""
        results = iter([1, 0])  # `open -a Missing` fails, `open -t` works

        def runner(command, input_text=None):
            """Fake runner whose first call fails (return code 1, the editor) and second call works (`open -t`).

            Args:
                command: argv list to "run".
                input_text: stdin text, ignored.

            Returns:
                The FakeRunner result with the next return code from `results` (1 then 0).
            """
            return support.FakeRunner(returncode=next(results))(command)

        result = edit_file(self.item(), runner=runner)
        self.assertTrue(result.ok)
        self.assertEqual(result.command[:2], ["open", "-t"])
        self.assertIn("did not work", result.message)

    def test_fallback_when_the_program_does_not_exist(self):
        """Checks: Fallback when the program does not exist."""
        calls = []

        def runner(command, input_text=None):
            """Fake runner: raises FileNotFoundError for the program "nvim" (not installed), succeeds for anything else.

            Args:
                command: argv list; every command is also appended to `calls`.
                input_text: stdin text, ignored.

            Returns:
                A FakeRunner result for every other program.

            Raises:
                FileNotFoundError: when command[0] == "nvim".
            """
            calls.append(command)
            if command[0] == "nvim":
                raise FileNotFoundError
            return support.FakeRunner()(command)

        self.assertTrue(edit_file(self.item(), runner=runner, options=RunOptions(editor_command=("nvim", "{path}"))).ok)
        self.assertEqual(calls[-1][:2], ["open", "-t"])

    def test_dry_run_runs_nothing_and_does_not_need_the_file(self):
        """Checks: Dry run runs nothing and does not need the file."""
        runner = support.FakeRunner()
        item = Item("edit:g", "g", "edit", "edit_file", target="/nonexistent/g.txt")
        result = edit_file(item, runner=runner, dry_run=True)
        self.assertTrue(result.ok)
        self.assertEqual(runner.calls, [])
        self.assertIn("Visual Studio Code", result.message)


class ExecuteSearch(EditExecuteCase):
    """Tests of "execute search" (test_edit_execute.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: execute lists the commands; tab keeps the word; rows; filter."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.put("execute.json", [
            {"description": "help, my help script", "emoji": "📚", "command": "sh ~/macOS/scripts/help.sh -all", "terminal": True},
            {"description": "shutdown my computer", "emoji": "🔌", "command": "shutdown mac --now", "confirm": True},
            {"description": "content_creation, check & improve a Hugo page", "command": "content_creation"},
        ])
        self.configure()

    def test_execute_lists_the_commands(self):
        """Checks: Execute lists the commands."""
        data = self.search("execute")
        self.assertEqual((data["mode"], data["highlight"]), ("execute", 7))
        self.assertEqual([r["title"] for r in data["results"]], ["help", "shutdown my computer", "content_creation"])

    def test_tab_keeps_the_word(self):
        """Checks: Tab keeps the word."""
        data = self.search("execute")
        self.assertEqual(data["completion"], "execute help")  # not "help": Tab must not replace the word
        self.assertEqual(self.search("execute shut")["completion"], "execute shutdown my computer")

    def test_rows(self):
        """Checks: Rows."""
        rows = {r["title"]: r for r in self.search("execute")["results"]}
        self.assertEqual((rows["help"]["icon"], rows["help"]["badge"], rows["help"]["action"]), ("📚", "Terminal", "execute_terminal"))
        self.assertIn("my help script", rows["help"]["subtitle"])
        self.assertIn("sh ~/macOS/scripts/help.sh -all", rows["help"]["subtitle"])
        self.assertEqual((rows["shutdown my computer"]["badge"], rows["shutdown my computer"]["confirm"]), ("Background", True))
        self.assertEqual(rows["content_creation"]["icon"], "▶️")

    def test_filter(self):
        """Checks: Filter."""
        self.assertEqual(self.titles("execute hugo"), ["content_creation"])
        self.assertEqual(self.titles("execute shut"), ["shutdown my computer"])

    def test_default_terminal_setting_applies_to_entries_that_do_not_say(self):
        """Checks: Default terminal setting applies to entries that do not say."""
        self.configure(execute={"terminal": True})
        rows = {r["title"]: r for r in self.search("execute")["results"]}
        self.assertEqual(rows["content_creation"]["action"], "execute_terminal")

    def test_a_background_command_is_spawned_with_the_zsh_script(self):
        """Checks: A background command is spawned with the zsh script."""
        code, out, _ = self.call("run", "execute", "content", "--yes", "--json")
        self.assertEqual(code, 0)
        (command, log), = self.spawned
        self.assertEqual(command[:2], ["/bin/zsh", "-lc"])
        self.assertIn("content_creation", command[2])
        self.assertIn(".zsh_functions", command[2])  # the functions file is loaded first
        self.assertTrue(log.endswith("content_creation.log"))
        self.assertEqual(self.runner.calls, [])  # nothing waited for

    def test_a_terminal_command_goes_through_the_terminal_command(self):
        """Checks: A terminal command goes through the terminal command."""
        code, _, _ = self.call("run", "execute", "help", "--yes")
        self.assertEqual(code, 0)
        command = self.runner.calls[-1]
        self.assertEqual(command[:4], ["open", "-na", "Ghostty", "--args"])
        self.assertIn("help.sh -all", command[-1])
        self.assertIn("Press Enter to close", command[-1])
        self.assertEqual(self.spawned, [])

    def test_the_dangerous_one_asks_first(self):
        """Checks: The dangerous one asks first."""
        code, _, _ = self.call("run", "execute", "shutdown", answers=["n"])
        self.assertNotEqual(code, 0)
        self.assertEqual(self.spawned, [])
        code, _, _ = self.call("run", "execute", "shutdown", answers=["y"])
        self.assertEqual(code, 0)
        self.assertEqual(len(self.spawned), 1)

    def test_dry_run_shows_the_command_and_starts_nothing(self):
        """Checks: Dry run shows the command and starts nothing."""
        code, out, _ = self.call("run", "execute", "content", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("content_creation", out)
        self.assertEqual((self.spawned, self.runner.calls), ([], []))


class ExecuteActions(support.TempDirCase):
    """Tests of "execute actions" (test_edit_execute.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: background script runs in a subshell notifies and keeps the exit code; names cannot break out of the quotes; source prefix quotes paths and ignores missing files; terminal script waits for enter."""
    ITEM = Item("execute:x", "my script", "execute", "execute_background", target="echo hi; echo there")

    def test_background_script_runs_in_a_subshell_notifies_and_keeps_the_exit_code(self):
        """Checks: Background script runs in a subshell notifies and keeps the exit code."""
        script = background_script("my script", "echo hi", ("~/.zsh_functions",))
        self.assertTrue(script.startswith("( [ -f "))
        self.assertIn("echo hi\n)", script)  # a trailing comment in the command cannot swallow the closing parenthesis
        self.assertIn('code=$?', script)
        self.assertIn("display notification", script)
        self.assertIn("mylauncher: my script", script)
        self.assertTrue(script.endswith('exit "$code"'))
        self.assertNotIn("osascript", background_script("x", "y", (), notify=False))

    def test_names_cannot_break_out_of_the_quotes(self):
        """Checks: Names cannot break out of the quotes."""
        self.assertEqual(plain('a"b\\c$d`e'), "abcde")
        script = background_script('evil"; rm -rf ~; "', "true", ())
        self.assertNotIn('evil"', script)

    def test_source_prefix_quotes_paths_and_ignores_missing_files(self):
        """Checks: Source prefix quotes paths and ignores missing files."""
        prefix = source_prefix(["~/my functions"])
        self.assertIn("[ -f ", prefix)
        self.assertIn("'", prefix)  # a path with a space is quoted
        self.assertEqual(source_prefix([]), "")

    def test_terminal_script_waits_for_enter(self):
        """Checks: Terminal script waits for enter."""
        script = terminal_script("ls", ())
        self.assertIn("read", script.splitlines())
        self.assertIn("exit code $code", script)

    def test_background_spawn_gets_the_log_path_and_reports_it(self):
        """Checks: Background spawn gets the log path and reports it."""
        spawned = []
        options = RunOptions(log_dir=self.tmp / "logs", spawn=lambda command, log: spawned.append((command, log)))
        result = execute_background(self.ITEM, options=options)
        self.assertTrue(result.ok)
        self.assertEqual(spawned[0][1], self.tmp / "logs" / "my_script.log")
        self.assertIn("my_script.log", result.message)

    def test_spawn_failure_is_reported(self):
        """Checks: Spawn failure is reported."""
        def boom(command, log):
            """Fake `spawn` that always fails. Args: command: ignored. log: ignored. Raises: PermissionError("no")."""
            raise PermissionError("no")

        result = execute_background(self.ITEM, options=RunOptions(spawn=boom))
        self.assertFalse(result.ok)
        self.assertIn("could not start", result.message)

    def test_terminal_failure_falls_back_to_the_background(self):
        """Checks: Terminal failure falls back to the background."""
        spawned = []
        options = RunOptions(spawn=lambda command, log: spawned.append(command), log_dir=self.tmp)
        for runner in (support.FakeRunner(returncode=1), support.FakeRunner(error=FileNotFoundError())):
            spawned.clear()
            result = execute_terminal(self.ITEM, runner=runner, options=options)
            self.assertTrue(result.ok)
            self.assertEqual(len(spawned), 1)
            self.assertIn("terminal command did not work", result.message)

    def test_the_real_default_spawn_starts_a_program_and_writes_its_log(self):
        """Checks: The real default spawn starts a program and writes its log."""
        import sys
        import time
        from myactions import default_spawn

        log = self.tmp / "out" / "run.log"
        default_spawn([sys.executable, "-c", "print('hello from the child')"], log)
        for _ in range(100):  # the child runs on its own: wait for it a little
            if log.exists() and "hello" in log.read_text():
                break
            time.sleep(0.05)
        self.assertIn("hello from the child", log.read_text())


class ConfigSections(unittest.TestCase):
    """Tests of "config sections" (test_edit_execute.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults; editor forms; execute settings; the five words must all differ."""
    def parse(self, **sections):
        """Parse a config made from the good test config plus the given sections.

        Args:
            **sections: config sections to add or override, e.g. edit={...}.

        Returns:
            The parsed Config (its folder is the fake /x/conf, so edit.json defaults to /x/conf/edit.json).
            Raises ConfigError when a section is invalid (tests rely on that).
        """
        return parse_config(support.good_config(**sections), Path("/x/conf/myconfiguration.json"))

    def test_defaults(self):
        """Checks: Defaults."""
        c = self.parse()
        self.assertEqual((c.edit_word, c.execute_word), ("edit", "execute"))
        self.assertEqual(c.edit_path, Path("/x/conf/edit.json"))  # next to the configuration
        self.assertEqual(c.edit_editor, ("open", "-a", "Visual Studio Code", "{path}"))
        self.assertEqual((c.execute_shell, c.execute_terminal), (("/bin/zsh", "-lc"), False))

    def test_editor_forms(self):
        """Checks: Editor forms."""
        self.assertEqual(self.parse(edit={"editor": "TextEdit"}).edit_editor, ("open", "-a", "TextEdit", "{path}"))
        self.assertEqual(self.parse(edit={"editor": ["code", "{path}"]}).edit_editor, ("code", "{path}"))
        for bad in (["nvim"], [], 3, ""):
            with self.subTest(bad=bad), self.assertRaisesRegex(ConfigError, "edit.editor"):
                self.parse(edit={"editor": bad})

    def test_execute_settings(self):
        """Checks: Execute settings."""
        c = self.parse(execute={"shell": ["/bin/bash", "-c"], "source": [], "terminal": True, "notify": False, "file": "/abs/e.json"})
        self.assertEqual((c.execute_shell, c.execute_source, c.execute_terminal, c.execute_notify, c.execute_path), (("/bin/bash", "-c"), (), True, False, Path("/abs/e.json")))
        with self.assertRaisesRegex(ConfigError, "execute.shell"):
            self.parse(execute={"shell": []})
        with self.assertRaisesRegex(ConfigError, "execute.terminal_command"):
            self.parse(execute={"terminal_command": ["open", "Ghostty"]})

    def test_the_five_words_must_all_differ(self):
        """Checks: The five words must all differ."""
        with self.assertRaisesRegex(ConfigError, "must all be different"):
            self.parse(edit={"word": "help"})
        with self.assertRaisesRegex(ConfigError, "must all be different"):
            self.parse(execute={"word": "run"})
        with self.assertRaisesRegex(ConfigError, "edit.word"):
            self.parse(edit={"word": "two words"})


class Favorites(EditExecuteCase):
    """Step 20.17: `favorites` = your short list (conf/favorites.json), built on the `execute` machinery."""

    LIST = [
        {"description": "shutdown, switch off the three computers", "emoji": "🔌", "command": "shutdownmac --now", "terminal": True, "confirm": True},
        {"description": "content_creation, check and improve a Hugo page", "emoji": "✍️", "command": "content_creation", "terminal": True},
        {"description": "prayer_website, publish today's prayer", "emoji": "🌐", "command": "bash ~/macOS/mylauncher/cli/ml daily-gospel-post", "terminal": True, "confirm": True},
        {"description": "prayer_facebook, today's prayer as a Facebook post", "emoji": "📘", "command": "bash ~/macOS/mylauncher/cli/ml daily-gospel-facebook", "terminal": True},
    ]

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.put("favorites.json", self.LIST)
        self.put("execute.json", [{"description": "other, not a favorite", "command": "true"}])
        self.configure()

    def test_the_word_lists_the_favorites_in_the_order_of_the_file(self):
        """Checks: The word lists the favorites in the order of the file."""
        data = self.search("favorites")
        self.assertEqual((data["mode"], data["highlight"]), ("favorites", 9))
        self.assertEqual([r["title"] for r in data["results"]], ["shutdown", "content_creation", "prayer_website", "prayer_facebook"])
        self.assertNotIn("other", [r["title"] for r in data["results"]])  # execute.json is a different list

    def test_rows_ids_badges_and_tab(self):
        """Checks: Rows ids badges and tab."""
        rows = {r["title"]: r for r in self.search("favorites")["results"]}
        self.assertEqual(rows["shutdown"]["id"], "favorites:shutdown")
        self.assertEqual((rows["shutdown"]["icon"], rows["shutdown"]["badge"], rows["shutdown"]["confirm"], rows["shutdown"]["action"]),
                         ("🔌", "Terminal", True, "execute_terminal"))
        self.assertFalse(rows["prayer_facebook"]["confirm"])
        self.assertEqual(self.search("favorites")["completion"], "favorites shutdown")  # Tab keeps the word
        self.assertEqual(self.search("favorites cont")["completion"], "favorites content_creation")

    def test_filter(self):
        """Checks: Filter."""
        self.assertEqual(sorted(self.titles("favorites prayer")), ["prayer_facebook", "prayer_website"])  # both; the order between equal matches is not promised
        self.assertEqual(self.titles("favorites facebook"), ["prayer_facebook"])

    def test_the_hint_row_is_found_by_typing_part_of_the_word(self):
        """Checks: The hint row is found by typing part of the word."""
        self.assertIn("Favorites (favorites)", self.titles("favor"))

    def test_the_shutdown_asks_first_and_runs_nothing_when_you_say_no(self):
        """Checks: The shutdown asks first and runs nothing when you say no."""
        code, _, _ = self.call("run", "favorites", "shutdown", answers=["n"])
        self.assertNotEqual(code, 0)
        self.assertEqual((self.spawned, self.runner.calls), ([], []))
        code, _, _ = self.call("run", "favorites", "shutdown", answers=["y"])
        self.assertEqual(code, 0)
        command = self.runner.calls[-1]
        self.assertEqual(command[:4], ["open", "-na", "Ghostty", "--args"])
        self.assertIn("shutdownmac --now", command[-1])
        self.assertIn(".zsh_functions", command[-1])  # your functions file is loaded first: that is where shutdownmac lives

    def test_a_list_word_alone_never_runs_the_first_entry(self):
        """Checks: A list word alone never runs the first entry."""
        for word in ("favorites", "execute"):
            with self.subTest(word=word):
                code, out, err = self.call("run", word, "--yes")
                self.assertEqual(code, 2)
                self.assertIn("say which one", err + out)
                self.assertEqual((self.spawned, self.runner.calls), ([], []))

    def test_dry_run_shows_the_command_and_starts_nothing(self):
        """Checks: Dry run shows the command and starts nothing."""
        code, out, _ = self.call("run", "favorites", "content", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("content_creation", out)
        self.assertEqual((self.spawned, self.runner.calls), ([], []))

    def test_the_prayer_favorites_call_the_real_ml_subcommands(self):
        """Checks: The prayer favorites call the real ml subcommands."""
        import mylauncher as M
        names = [a for a in M.make_parser()._actions if a.__class__.__name__ == "_SubParsersAction"][0].choices
        for entry in self.LIST[2:]:
            self.assertIn(entry["command"].split()[-1], names)  # daily-gospel-post / daily-gospel-facebook exist (underscores would not)

    SHIPPED = ["shutdown", "content_creation", "todo obsidian", "daily obsidian", "maintain_mac", "gemini",
               "google flow", "webserver", "arch_maintain", "keepassxc", "passwords", "bankinter", "facebook", "gmail", "antigravity", "openclaw", "shortcuts", "youtube"]

    def test_the_shipped_list(self):
        """Checks: The shipped list."""
        from myexecute import load_execute
        root = Path(__file__).resolve().parent.parent
        for where in ("defaults",):  # conf/ is YOUR copy (you may reorder it); only the shipped defaults/ is tested
            entries = {e.name: e for e in load_execute(root / where / "favorites.json")}
            self.assertEqual(list(entries), self.SHIPPED, where)
            # the dangerous or irreversible ones ask first; the harmless "open this page" ones do not
            self.assertEqual({n for n, e in entries.items() if e.confirm}, {"shutdown", "maintain_mac", "arch_maintain"}, where)
            # Obsidian lives in AeroSpace workspace O, Zen in Z
            self.assertEqual({n: e.workspace for n, e in entries.items() if e.workspace},
                             {"todo obsidian": "O", "daily obsidian": "O", "gemini": "Z", "google flow": "Z", "bankinter": "Z", "facebook": "Z", "gmail": "Z", "antigravity": "G", "openclaw": "V"}, where)
            # Step 20.47: these five are words of their own (type bankinter, not favorites bankinter)
            self.assertEqual([n for n, e in entries.items() if e.direct], ["bankinter", "facebook", "gmail", "antigravity", "openclaw", "shortcuts"], where)
            self.assertIn("'https://mail.google.com/mail/u/0/#inbox'", entries["gmail"].command)  # quoted: an unquoted # starts a comment in zsh
            self.assertIn("maintain-mac.sh --run --yes", entries["maintain_mac"].command)
            kp = entries["keepassxc"].command
            # Step 20.20: the password and the database path are NOT in the command any more: `ml unlock` reads them (Keychain + unlock.apps)
            self.assertEqual(kp, "bash {mylauncher}/cli/ml unlock keepassxc")
            self.assertEqual(entries["passwords"].command, "bash {mylauncher}/cli/ml unlock Passwords")
            self.assertFalse(entries["keepassxc"].terminal or entries["passwords"].terminal)
            self.assertEqual(entries["webserver"].command, "start_remote_webserver")
            self.assertIn("weekly-tasks.py", entries["arch_maintain"].command)
            self.assertIn("/mnt/data/justtothepoint/mypython", entries["arch_maintain"].command)
            self.assertIn("vault=docs&file=assets%2FDaily%20Tasks%2C%20Basic%20recipes", entries["daily obsidian"].command)
            self.assertIn("path=%2FUsers%2Fnmaximo7%2FmacOS%2Fdocs%2Fassets%2FTodo.md", entries["todo obsidian"].command)

    def test_every_shipped_command_is_valid_shell_once_wrapped(self):
        """`sh -n` only READS the script (no command runs): it catches a missing quote or brace in any favorite, with and without the workspace switch."""
        import subprocess
        from myexecute import background_script, load_execute, terminal_script
        root = Path(__file__).resolve().parent.parent
        self.configure(aerospace={"enabled": True, "command": "/bin/sh"})
        for item in self.search("favorites")["results"]:
            for script in (background_script(item["title"], item["target"], ("~/.zsh_functions",)), terminal_script(item["target"], ("~/.zsh_functions",))):
                done = subprocess.run(["sh", "-n"], input=script, capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, f"{item['title']}: {done.stderr}")

    def test_a_workspace_is_switched_to_only_after_the_command_worked(self):
        """Checks: A workspace is switched to only after the command worked."""
        self.put("favorites.json", [{"description": "gemini, in Zen", "command": "open -a Zen https://gemini.google.com", "workspace": "Z"}])
        self.configure(aerospace={"enabled": True, "command": "/bin/sh"})
        (row,) = self.search("favorites")["results"]
        self.assertTrue(row["target"].startswith("{ open -a Zen https://gemini.google.com\n} && /bin/sh workspace Z"), row["target"])
        self.assertEqual(row["subtitle"], "in Zen  ·  open -a Zen https://gemini.google.com")  # the row still shows the plain command
        code, out, _ = self.call("run", "favorites", "gemini", "--dry-run")
        self.assertIn("workspace Z", out)

    def test_no_switch_when_aerospace_is_off_or_missing(self):
        """Checks: No switch when aerospace is off or missing."""
        self.put("favorites.json", [{"description": "gemini, in Zen", "command": "open -a Zen https://gemini.google.com", "workspace": "Z"}])
        self.configure()  # aerospace off by default
        (row,) = self.search("favorites")["results"]
        self.assertEqual(row["target"], "open -a Zen https://gemini.google.com")
        self.configure(aerospace={"enabled": True, "command": "/nonexistent/aerospace"})
        from unittest import mock
        import myaerospace
        # find_command also tries the usual Homebrew places, which DO exist on your Mac: say "not found" explicitly, so the test means the same everywhere
        with mock.patch.object(myaerospace, "find_command", return_value=""):
            (row,) = self.search("favorites")["results"]
        self.assertNotIn("workspace", row["target"])  # not found anywhere: the page still opens, we just do not switch

    def test_a_bad_workspace_is_reported(self):
        """Checks: A bad workspace is reported."""
        for bad in (3, "two words", " O"):
            with self.subTest(bad=bad):
                self.put("favorites.json", [{"description": "x, y", "command": "true", "workspace": bad}])
                code, out, err = self.call("search", "x")
                self.assertEqual(code, 2)
                self.assertIn("favorites.json[0].workspace", err + out)

    def test_the_word_cannot_clash_with_another(self):
        """Checks: The word cannot clash with another."""
        self.configure(favorites={"word": "execute"})
        code, out, err = self.call("search", "x")
        self.assertEqual(code, 2)
        self.assertIn("different words", err + out)

    def test_a_missing_file_means_an_empty_list_and_doctor_reports_it(self):
        """Checks: A missing file means an empty list and doctor reports it."""
        (self.tmp / "favorites.json").unlink()
        self.assertEqual(self.titles("favorites"), [])
        code, out, _ = self.call("doctor")
        self.assertIn("favorites: 0 entries", out)
        self.assertIn("file not found", out)

    def test_a_mistake_in_the_file_names_it(self):
        """Checks: A mistake in the file names it."""
        self.put("favorites.json", [{"description": "x"}])
        code, out, err = self.call("search", "x")
        self.assertEqual(code, 2)
        self.assertIn("favorites.json[0]", err + out)

    def test_help_has_the_word(self):
        """Checks: Help has the word."""
        code, out, _ = self.call("help", "launcher")
        self.assertIn("favorites", out)  # (the GUI / CLI / Example lines of every word are checked by DocsStayComplete in test_step19)


class FilesAndDoctor(EditExecuteCase):
    """Tests of "files and doctor" (test_edit_execute.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: bad json names the file; a quicklink cannot use the new words; doctor reports both files the editor and missing files; help launcher lists the new words."""
    def test_bad_json_names_the_file(self):
        """Checks: Bad json names the file."""
        (self.tmp / "edit.json").write_text("[{", encoding="utf-8")
        code, out, err = self.call("search", "x")
        self.assertEqual(code, 2)
        self.assertIn("edit.json", err + out)

    def test_a_quicklink_cannot_use_the_new_words(self):
        """Checks: A quicklink cannot use the new words."""
        self.put("quicklinks.json", [{"keyword": "edit", "url": "https://x.test/{query}"}])
        code, out, err = self.call("search", "x")
        self.assertEqual(code, 2)
        self.assertIn("reserved", err + out)

    def test_doctor_reports_both_files_the_editor_and_missing_files(self):
        """Checks: Doctor reports both files the editor and missing files."""
        self.put("edit.json", [{"description": "ghost, nothing here", "path": str(self.tmp / "ghost")}])
        self.put("execute.json", [{"description": "a", "command": "b"}])
        code, out, _ = self.call("doctor")
        self.assertIn("edit: 1 entry", out)
        self.assertIn("execute: 1 entry", out)
        self.assertIn("editor: Visual Studio Code", out)
        self.assertIn("1 file(s) do not exist: ghost", out)

    def test_help_launcher_lists_the_new_words(self):
        """Checks: Help launcher lists the new words."""
        code, out, _ = self.call("help", "launcher")
        self.assertIn("edit", out)
        self.assertIn("execute", out)


if __name__ == "__main__":
    unittest.main()
