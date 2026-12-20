"""Step 20.61: `ml check-links [PAGE]` and the launcher word `check links` (cli/mylauncher.py): they run your myPython toolkit, never the real network.

Run alone:  cd tests && python3 -m unittest test_checklinks
"""

import dataclasses
import io
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import support
import mylauncher as M
import myconfig


class CheckLinks(unittest.TestCase):
    """Tests of check-links (test_checklinks.py): the command that is built, the refusals, the exit code, the launcher rows."""

    def setUp(self):
        """A fake toolkit folder (content_creation.py and .venv/bin/python are empty files) and a configuration whose paths.mypython points to it."""
        self.tmp = Path(tempfile.mkdtemp())
        self.toolkit = self.tmp / "myPython"
        (self.toolkit / ".venv" / "bin").mkdir(parents=True)
        (self.toolkit / ".venv" / "bin" / "python").write_text("")
        (self.toolkit / "content_creation.py").write_text("")
        self.config = self.with_paths({"macos": str(self.tmp), "mypython": str(self.toolkit)})

    def with_paths(self, paths):
        """A valid configuration whose resolved "paths" are exactly these (load_config fills them from the file; here we set them directly)."""
        return dataclasses.replace(myconfig.parse_config(support.good_config(), Path("x")), paths=paths)

    def args(self, page="", hide_ok=False, toolkit=""):
        """The parsed arguments of `ml check-links`."""
        return types.SimpleNamespace(page=page, hide_ok=hide_ok, toolkit=toolkit)

    def test_the_command_is_built_from_the_toolkit(self):
        """Checks: the command is your venv python running content_creation.py --only links, with the page and --hide-ok only when asked."""
        python = str(self.toolkit / ".venv" / "bin" / "python")
        self.assertEqual(M.check_links_command(self.toolkit), [python, "content_creation.py", "--only", "links"])
        self.assertEqual(M.check_links_command(self.toolkit, "calculus/x.md", True),
                         [python, "content_creation.py", "--only", "links", "--hide-ok", "calculus/x.md"])

    def test_it_runs_in_the_toolkit_folder_and_returns_the_exit_code(self):
        """Checks: the runner gets the toolkit as working folder (so its imports work); the exit code of the check is returned (0 fine, 1 problems)."""
        seen = []

        def runner(command, cwd):
            """A fake runner: record the call, answer exit code 1."""
            seen.append((command, cwd))
            return types.SimpleNamespace(returncode=1)

        with redirect_stderr(io.StringIO()):
            code = M.cmd_check_links(self.args("calculus/x.md"), self.config, runner=runner)
        self.assertEqual(code, 1)
        self.assertEqual(seen[0][1], str(self.toolkit))
        self.assertEqual(seen[0][0][-1], "calculus/x.md")

    def test_a_missing_toolkit_or_venv_is_explained_and_nothing_runs(self):
        """Checks: no content_creation.py or no .venv python = exit code 2, a sentence saying what to do, and no program started."""
        calls = []
        (self.toolkit / ".venv" / "bin" / "python").unlink()
        err = io.StringIO()
        with redirect_stderr(err):
            code = M.cmd_check_links(self.args(), self.config, runner=lambda c, d: calls.append(c))
        self.assertEqual(code, 2)
        self.assertIn("venv", err.getvalue())
        (self.toolkit / "content_creation.py").unlink()
        err = io.StringIO()
        with redirect_stderr(err):
            code = M.cmd_check_links(self.args(), self.config, runner=lambda c, d: calls.append(c))
        self.assertEqual(code, 2)
        self.assertIn("content_creation.py not found", err.getvalue())
        self.assertEqual(calls, [])

    def test_the_toolkit_option_wins_and_the_default_is_macos_mypython(self):
        """Checks: --toolkit overrides paths.mypython, and without paths.mypython the folder is paths.macos/myPython."""
        other = self.tmp / "other"
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(M.cmd_check_links(self.args(toolkit=str(other)), self.config, runner=lambda c, d: None), 2)
        self.assertIn(str(other), err.getvalue())
        seen = []
        with redirect_stderr(io.StringIO()):
            M.cmd_check_links(self.args(), self.with_paths({"macos": str(self.tmp)}), runner=lambda c, d: seen.append(d) or types.SimpleNamespace(returncode=0))
        self.assertEqual(seen, [str(self.toolkit)])

    def test_launcher_rows(self):
        """Checks: `check links` alone shows two rows (last page, type a page); with a page one row that runs ml check-links -- PAGE; 'check-links' is the same word."""
        rows = M.tool_items(self.config, "check_links", "")
        self.assertEqual([r.id for r in rows], ["ai:check_links_last", "info:check_links"])
        self.assertTrue(rows[0].target.endswith("check-links"), rows[0].target)
        row = M.tool_items(self.config, "check_links", "calculus/x.md")[0]
        self.assertTrue(row.target.endswith("check-links -- calculus/x.md"), row.target)
        self.assertEqual(M.normalize_query("Check-Links x.md"), "check_links x.md")
        self.assertEqual(M.normalize_query("check links"), "check_links")


if __name__ == "__main__":
    unittest.main()
