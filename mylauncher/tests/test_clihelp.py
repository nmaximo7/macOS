"""Step 20.64: the full manual of every `ml` command (`ml COMMAND -h`) and the friendly message of an incomplete command line.

The manuals are DATA (cli/mymanual_*.py). These tests are the guard that nothing is forgotten: every command has a manual, every option and
every positional word has an explanation AND a launcher-window line, every example is a command that really parses, and every document named
under "READ NEXT" exists.

Run alone:  cd tests && python3 -m unittest test_clihelp
"""

import argparse
import contextlib
import io
import os
import re
import shlex
import unittest
from pathlib import Path

import support  # noqa: F401 (puts cli/ on sys.path and installs the safety guards)
import mylauncher as M
import myclihelp as H

ROOT = Path(__file__).resolve().parent.parent


def commands(parser):
    """{canonical name: (subparser, [all names])} for every sub-command of the parser."""
    sub = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    out = {}
    for name, sp in sub.choices.items():
        for known in out.values():
            if known[0] is sp:
                known[1].append(name)
                break
        else:
            out[name] = (sp, [name])
    return out


def run_main(argv):
    """Run M.main(argv) with stdout/stderr captured: returns (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    os.environ["COLUMNS"] = "100"
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = M.main(argv)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class Manuals(unittest.TestCase):
    """The texts themselves."""

    @classmethod
    def setUpClass(cls):
        """Build the parser once."""
        os.environ["COLUMNS"] = "100"
        cls.parser = M.make_parser()
        cls.commands = commands(cls.parser)

    def test_every_command_has_a_manual_and_nothing_else_does(self):
        """Checks: the commands of the parser and the keys of MANUAL are the same set."""
        self.assertEqual(sorted(self.commands), sorted(H.MANUAL))

    def test_every_command_is_in_exactly_one_group_of_ml_h(self):
        """Checks: GROUPS lists each command once and names no command that does not exist."""
        listed = [name for _, names in H.GROUPS for name in names]
        self.assertEqual(sorted(listed), sorted(self.commands))
        self.assertEqual(len(listed), len(set(listed)))

    def test_every_manual_is_complete(self):
        """Checks: summary, what, gui_note, examples, exits, touches and see are present and not trivial for every command."""
        problems = []
        for name, manual in H.MANUAL.items():
            for key in ("summary", "what", "gui_note", "exits", "touches", "see"):
                if len(manual.get(key, "")) < 10:
                    problems.append(f"{name}: '{key}' is missing or too short")
            if not manual.get("examples"):
                problems.append(f"{name}: no examples")
            if len(manual["what"]) < 80:
                problems.append(f"{name}: 'what' is too short")
        self.assertEqual(problems, [])

    def test_every_option_and_word_is_explained_with_its_launcher_line(self):
        """Checks: for every option and positional word of every command there is an explanation of at least 25 characters and a `gui` entry (even if it says none)."""
        problems = []
        for name, (sp, _names) in self.commands.items():
            manual = H.MANUAL[name]
            for action in H.real_actions(sp):
                key = H.action_key(action)
                if key in H.COMMON_ARGS:
                    continue
                if len(manual["args"].get(key, "")) < 25:
                    problems.append(f"{name}: no (or too short an) explanation for {key}")
                if key not in manual["gui"]:
                    problems.append(f"{name}: no launcher line for {key} (write what to type, or say 'none (terminal only).')")
        self.assertEqual(problems, [])

    def test_no_explanation_for_something_that_does_not_exist(self):
        """Checks: every key of args and gui is a real option or word of the command (a renamed option cannot leave a stale text)."""
        for name, (sp, _names) in self.commands.items():
            real = {H.action_key(a) for a in H.real_actions(sp)}
            manual = H.MANUAL[name]
            for key in list(manual["args"]) + list(manual["gui"]):
                self.assertIn(key, real, f"{name}: the manual explains {key}, which the command does not have")

    def test_every_example_parses(self):
        """Checks: every example that starts with `ml ` is accepted by the real parser (valid options, valid choices, right number of words)."""
        count = 0
        for name, manual in H.MANUAL.items():
            for command, why in manual["examples"]:
                self.assertTrue(command.startswith("ml "), f"{name}: example {command!r} must start with `ml `")
                self.assertGreater(len(why), 8, f"{name}: example {command!r} has no explanation")
                argv = shlex.split(command)[1:]
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    try:
                        self.parser.parse_args(argv)
                    except SystemExit as exc:
                        self.fail(f"{name}: the example {command!r} is rejected by the parser: {err.getvalue()[:200]}")
                count += 1
        self.assertGreater(count, 100)

    def test_documents_named_under_read_next_exist(self):
        """Checks: every docs/NAME.md written in a manual's `see` is a real file."""
        for name, manual in H.MANUAL.items():
            for doc in re.findall(r"docs/([A-Za-z0-9_.-]+\.md)", manual["see"]):
                self.assertTrue((ROOT / "docs" / doc).is_file(), f"{name}: docs/{doc} does not exist")


class Output(unittest.TestCase):
    """What the user really sees."""

    def test_h_prints_the_full_manual_of_every_command(self):
        """Checks: `ml COMMAND -h` exits 0 and prints the description, every option, the launcher line of each, the examples and the exit codes; no line is wider than 110."""
        parser = M.make_parser()
        for name, (sp, _names) in commands(parser).items():
            code, out, err = run_main([name, "-h"])
            self.assertEqual(code, 0, name)
            self.assertIn("EXAMPLES", out, name)
            self.assertIn("EXIT CODES", out, name)
            self.assertIn("IN THE LAUNCHER WINDOW", out, name)
            for action in H.real_actions(sp):
                for option in action.option_strings:
                    self.assertIn(option, out, f"{name}: {option} not in the manual")
                self.assertIn("Launcher window:", out)
            self.assertLessEqual(max(len(line) for line in out.splitlines()), 110, name)

    def test_an_incomplete_command_prints_the_manual_and_exits_2(self):
        """Checks: `ml prayer` (action missing) prints the error AND the whole manual to stderr and exits 2, with nothing on stdout."""
        code, out, err = run_main(["prayer"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("the following arguments are required: action", err)
        self.assertIn("Nothing was done", err)
        self.assertIn("--refresh", err)
        self.assertIn("EXAMPLES", err)

    def test_a_wrong_option_and_a_wrong_choice_print_the_manual_too(self):
        """Checks: an unknown option and an invalid choice both end with exit 2 and the manual."""
        for argv in (["check-website", "--nope"], ["prayer", "dance"], ["tor", "explode"]):
            code, out, err = run_main(argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("EXAMPLES", err, argv)

    def test_ml_alone_and_ml_h_list_the_commands_by_topic(self):
        """Checks: `ml -h` lists every command under its topic; `ml` alone prints the same list with the error and exits 2."""
        code, out, err = run_main(["-h"])
        self.assertEqual(code, 0)
        for name in commands(M.make_parser()):
            self.assertRegex(out, rf"(?m)^  {re.escape(name)}\s", f"{name} is not in `ml -h`")
        self.assertIn("COMMANDS BY TOPIC", out)
        code, out, err = run_main([])
        self.assertEqual(code, 2)
        self.assertIn("COMMANDS BY TOPIC", err)
        self.assertIn("Nothing was done. Here are all the commands", err)

    def test_the_options_text_and_launcher_line_are_in_one_option(self):
        """Checks: --no-frontmatter of check-website shows its explanation and its `Launcher window:` line together."""
        _, out, _ = run_main(["check-website", "-h"])
        block = out[out.index("\n  --no-frontmatter"):out.index("\n  --no-build")]
        self.assertIn("Skip the front matter", block)
        self.assertIn("Launcher window: none.", block)

    def test_flow_wraps_paragraphs_and_keeps_bullets(self):
        """Checks: flow() joins a paragraph's lines and wraps them, gives bullets a hanging indent and merges their continuation lines."""
        text = "one two\nthree four five six seven\n\n* item one\n  continues here\n* item two"
        wrapped = H.flow(text, 20)
        self.assertEqual(wrapped.split("\n\n")[0], "one two three four\nfive six seven")
        self.assertEqual(wrapped.split("\n\n")[1], "* item one continues\n  here\n* item two")


if __name__ == "__main__":
    unittest.main()
