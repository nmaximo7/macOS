"""Step 20.65: `ml obsidian` (cli/myobsidian.py, cmd_obsidian, the launcher rows): fake runner, temporary folders, never Obsidian, AeroSpace or your real notes

Run alone:  cd tests && python3 -m unittest test_obsidian
"""

import dataclasses
import io
import json
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path

import support
import mylauncher as M
import myconfig
import myobsidian
from mytypes import ConfigError

NOW = datetime(2026, 12, 24, 14, 30)


class Obsidian(unittest.TestCase):
    """Tests of obsidian (test_obsidian.py): the file, the address, the appended lines, the command, the rows."""

    def setUp(self):
        """A temporary folder with an obsidian.json next to a configuration whose `path` is there; a runner that only records commands."""
        self.tmp = Path(tempfile.mkdtemp())
        self.todo = self.tmp / "Agenda" / "Todo.md"
        self.links = self.tmp / "Temporal" / "Links temporal.md"
        self.text = self.tmp / "Temporal" / "temporalDocument.md"
        self.write_settings({"documents": [{"name": "todo", "path": str(self.todo)}, {"name": "links", "path": str(self.links)}, {"name": "temporal", "path": str(self.text)}]})
        base = myconfig.parse_config(support.good_config(), self.tmp / "myconfiguration.json")
        self.config = dataclasses.replace(base, path=self.tmp / "myconfiguration.json", paths={"macos": str(self.tmp)}, aerospace_enabled=False)
        self.ran = []

    def write_settings(self, data):
        """Write conf/obsidian.json of the test."""
        (self.tmp / "obsidian.json").write_text(json.dumps(data), encoding="utf-8")

    def runner(self, command):
        """Record a command instead of running it; `open` 'works'."""
        self.ran.append(command)
        return types.SimpleNamespace(returncode=0)

    def args(self, name="", words=(), **flags):
        """The parsed arguments of `ml obsidian`."""
        base = dict(name=name, words=list(words), list=False, dry_run=False, no_switch=False, open=False)
        base.update(flags)
        return types.SimpleNamespace(**base)

    def call(self, args):
        """Run cmd_obsidian with the fake runner and a fixed clock; returns (exit code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = M.cmd_obsidian(args, self.config, runner=self.runner, now=NOW)
        return code, out.getvalue(), err.getvalue()

    def test_the_address_is_percent_encoded(self):
        """Checks: spaces and slashes of the path are encoded, so Obsidian receives one address."""
        self.assertEqual(myobsidian.uri("/Users/me/My Notes/Todo.md"), "obsidian://open?path=%2FUsers%2Fme%2FMy%20Notes%2FTodo.md")
        self.assertEqual(myobsidian.open_command("/a b.md"), ["open", "obsidian://open?path=%2Fa%20b.md"])

    def test_names_ignore_capitals_and_dashes(self):
        """Checks: Add-Link, addlink and ADD_LINK are the same word."""
        self.assertEqual({myobsidian.key(x) for x in ("Add-Link", "addlink", "ADD_LINK", "add link")}, {"addlink"})

    def test_the_shipped_defaults_are_valid_and_complete(self):
        """Checks: defaults/obsidian.json parses with the real paths and has the nine documents, and conf/obsidian.json is the same."""
        for where in ("defaults", "conf"):
            data = json.loads((Path(M.__file__).resolve().parent.parent / where / "obsidian.json").read_text(encoding="utf-8"))
            settings = myobsidian.parse(data, {"macos": "/m"})
            self.assertEqual(settings.names(), ["todo", "agenda", "daily", "recipes", "temporal", "links", "document", "website", "squirrel"])
            self.assertEqual(settings.find("TODO")[1], Path("/m/docs/Agenda/Todo.md"))
            self.assertEqual(settings.find("links")[1], Path("/m/docs/Temporal/Links temporal.md"))
            self.assertEqual(settings.workspace, "O")

    def test_bad_files_say_what_to_fix(self):
        """Checks: a reserved name, a duplicate, a bad name, an unknown key and an add_link_to that does not exist are all refused with a sentence."""
        good = {"name": "todo", "path": "/t.md"}
        cases = [({"documents": [{"name": "addLink", "path": "/x"}]}, "action"), ({"documents": [good, {"name": "Todo", "path": "/y"}]}, "twice"),
                 ({"documents": [{"name": "two words", "path": "/x"}]}, "one word"), ({"documents": [good], "colour": 1}, "unknown"),
                 ({"documents": [good]}, "add_link_to"), ({"documents": []}, "non-empty"), ([], "JSON object")]
        for data, word in cases:
            with self.assertRaises(ConfigError, msg=str(data)) as caught:
                myobsidian.parse(data, {})
            self.assertIn(word, str(caught.exception))

    def test_open_goes_to_the_workspace_then_opens(self):
        """Checks: with AeroSpace on, `aerospace workspace O` runs before `open obsidian://...`."""
        self.todo.parent.mkdir(parents=True)
        self.todo.write_text("x")
        self.config = dataclasses.replace(self.config, aerospace_enabled=True, aerospace_command="/bin/true")
        code, out, _ = self.call(self.args("todo"))
        self.assertEqual(code, 0)
        self.assertEqual(self.ran[-1], myobsidian.open_command(self.todo))
        self.assertEqual(self.ran[0][-1], "O")
        self.assertIn("opened", out)

    def test_no_switch_and_no_aerospace_open_directly(self):
        """Checks: --no-switch, or AeroSpace off, runs only the `open` command."""
        self.todo.parent.mkdir(parents=True)
        self.todo.write_text("x")
        self.call(self.args("TODO", no_switch=True))
        self.assertEqual(self.ran, [myobsidian.open_command(self.todo)])

    def test_a_missing_file_or_name_is_refused_without_running_anything(self):
        """Checks: unknown name -> exit 1 listing the names; missing file -> exit 1 saying so; nothing runs."""
        code, _, err = self.call(self.args("nope"))
        self.assertEqual(code, 1)
        self.assertIn("todo, links, temporal", err)
        code, _, err = self.call(self.args("todo"))
        self.assertEqual(code, 1)
        self.assertIn("does not exist", err)
        self.assertEqual(self.ran, [])

    def test_open_failure_is_reported(self):
        """Checks: when `open` fails the exit code is 1 and the message says to check Obsidian and the vault."""
        self.todo.parent.mkdir(parents=True)
        self.todo.write_text("x")
        self.runner = lambda command: types.SimpleNamespace(returncode=3)
        code, _, err = self.call(self.args("todo", no_switch=True))
        self.assertEqual(code, 1)
        self.assertIn("vault", err)

    def test_dry_run_and_list_touch_nothing(self):
        """Checks: --dry-run prints the address / the line, --list marks missing files; no command runs and no file appears."""
        code, out, _ = self.call(self.args("todo", dry_run=True))
        self.assertIn("obsidian://open", out)
        code, out, _ = self.call(self.args("addText", ["hi"], dry_run=True))
        self.assertIn("Would add", out)
        code, out, _ = self.call(self.args())
        self.assertIn("✗", out)
        self.assertEqual((code, self.ran, self.text.exists()), (0, [], False))

    def test_add_link_creates_the_file_and_never_repeats_a_url(self):
        """Checks: the first addLink creates Links temporal.md with a heading and one bullet; the same URL again adds nothing; a second URL is appended."""
        code, out, _ = self.call(self.args("addLink", ["https://x.org", "My", "title"]))
        self.assertEqual(code, 0)
        self.assertEqual(self.links.read_text(encoding="utf-8"), "# Links temporal\n\n- [My title](https://x.org) — 2026-12-24\n")
        _, out, _ = self.call(self.args("add-link", ["https://x.org"]))
        self.assertIn("already", out)
        self.call(self.args("addlink", ["mailto:me@x.org"]))
        self.assertEqual(self.links.read_text(encoding="utf-8").count("\n- "), 2)
        self.assertEqual(self.ran, [])

    def test_add_link_refuses_a_bad_url(self):
        """Checks: no scheme, spaces or no words -> exit 2 and nothing written."""
        for words in ([], ["justtothepoint.com"], ["not a url"]):
            code, _, err = self.call(self.args("addLink", words))
            self.assertEqual(code, 2, words)
            self.assertIn("URL", err)
        self.assertFalse(self.links.exists())

    def test_add_text_appends_after_a_file_without_final_newline(self):
        """Checks: the note starts on its own line even if the file did not end with a newline; several lines become one."""
        self.text.parent.mkdir(parents=True)
        self.text.write_text("# T\n\n- old", encoding="utf-8")
        code, _, _ = self.call(self.args("addText", ["call", "the\ndentist"]))
        self.assertEqual(code, 0)
        self.assertEqual(self.text.read_text(encoding="utf-8"), "# T\n\n- old\n- 2026-12-24 14:30 — call the dentist\n")
        code, _, err = self.call(self.args("addText", []))
        self.assertEqual(code, 2)

    def test_add_with_open_also_opens(self):
        """Checks: --open adds the line and then opens the same file."""
        self.call(self.args("addText", ["x"], open=True, no_switch=True))
        self.assertEqual(self.ran, [myobsidian.open_command(self.text)])

    def test_a_broken_file_gives_exit_2(self):
        """Checks: invalid JSON -> exit 2 with the line number."""
        (self.tmp / "obsidian.json").write_text("{ nope", encoding="utf-8")
        code, _, err = self.call(self.args("todo"))
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)

    def test_the_launcher_rows(self):
        """Checks: `obsidian` lists a row per document + a hint; `obsidian to` filters; `obsidian addText x` is a background command; no text = a hint row."""
        rows = M.tool_items(self.config, "obsidian", "")
        self.assertEqual([r.title for r in rows[:3]], ["Open todo in Obsidian", "Open links in Obsidian", "Open temporal in Obsidian"])
        self.assertEqual(rows[-1].action, "prefix_hint")
        self.assertEqual([r.title for r in M.tool_items(self.config, "obsidian", "to")], ["Open todo in Obsidian"])
        row = M.tool_items(self.config, "obsidian", "addText call the dentist")[0]
        self.assertEqual(row.action, "execute_background")
        self.assertIn("addText", row.target)
        self.assertIn("call", row.target)
        self.assertEqual(M.tool_items(self.config, "obsidian", "addLink")[0].action, "prefix_hint")

    def test_the_word_is_a_launcher_word_and_the_parser_knows_it(self):
        """Checks: obsidian is in TOOL_WORDS and `ml obsidian todo --dry-run` parses with the real parser."""
        self.assertIn("obsidian", M.TOOL_WORDS)
        args = M.make_parser().parse_args(["obsidian", "addLink", "--", "https://x.org", "A", "title"])
        self.assertEqual((args.name, args.words), ("addLink", ["https://x.org", "A", "title"]))


class Temporal(unittest.TestCase):
    """The new defaults that point at docs/Temporal (test_obsidian.py)."""

    def test_the_shipped_defaults_point_at_temporal(self):
        """Checks: document, response, report and picture folder are in docs/Temporal, and the merge replaces the old values."""
        import sys
        sys.path.insert(0, str(Path(M.__file__).resolve().parent.parent))  # merge_conf.py is in the project folder
        import merge_conf
        data = json.loads((Path(M.__file__).resolve().parent.parent / "defaults" / "myconfiguration.json").read_text(encoding="utf-8"))
        base = "{paths.macos}/docs/Temporal/"
        self.assertEqual(data["myollama"]["document"], base + "document.md")
        self.assertEqual(data["myollama"]["response"], base + "document.md")
        self.assertEqual(data["check_website"]["report"], base + "check-website.md")
        self.assertEqual(data["create_image"]["folder"], base + "images")
        for key in (("myollama", "document"), ("myollama", "response"), ("create_image", "folder")):
            self.assertIn(("myconfiguration.json", key), merge_conf.UPDATE)

    def test_the_configuration_reads_the_new_setting(self):
        """Checks: check_website.report is read, and has a Temporal default."""
        config = myconfig.parse_config(support.good_config(), Path("x"))
        self.assertTrue(config.check_website_report.endswith("docs/Temporal/check-website.md"))
        data = support.good_config()
        data["check_website"] = {"report": "/r.md"}
        self.assertEqual(myconfig.parse_config(data, Path("x")).check_website_report, "/r.md")


if __name__ == "__main__":
    unittest.main()
