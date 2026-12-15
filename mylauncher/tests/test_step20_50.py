"""Step 20.50: app names after the workspaces, edit goes to a workspace, the shortcuts window floats itself."""

import dataclasses
import sys
import tempfile
import types
import unittest
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myactions as A
import myshortcuts as S

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import myshortcuts_app as APP  # noqa: E402

AERO = "[mode.main.binding]\nalt-t = 'workspace T'\nalt-shift-c = 'move-node-to-workspace C'\nalt-x = 'workspace X'\n"


class Names(unittest.TestCase):
    """Tests of "names" (test_step20_50.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: default apps and override; with app; aerospace rows show the app."""
    def test_default_apps_and_override(self):
        """Checks: Default apps and override."""
        cfg = M.load_config(support.REAL_CONFIG)
        apps = dict(cfg.shortcuts_workspace_apps)
        self.assertEqual((apps["T"], apps["Z"], apps["C"]), ("Ghostty", "Zen", "VSCode"))
        self.assertTrue(cfg.shortcuts_float)
        self.assertEqual(cfg.edit_workspace, "C")

    def test_with_app(self):
        """Checks: With app."""
        apps = {"T": "Ghostty"}
        self.assertEqual(S.with_app("Go to workspace T", apps), "Go to workspace T (Ghostty)")
        self.assertEqual(S.with_app("Move the window to workspace t", apps), "Move the window to workspace t (Ghostty)")
        self.assertEqual(S.with_app("Go to workspace X", apps), "Go to workspace X")
        self.assertEqual(S.with_app("Focus the window left", apps), "Focus the window left")

    def test_aerospace_rows_show_the_app(self):
        """Checks: Aerospace rows show the app."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.toml"
            path.write_text(AERO)
            if S.tomllib is None:
                self.skipTest("no tomllib")
            rows, _ = S.aerospace_rows(path, {"T": "Ghostty", "C": "VSCode"})
        self.assertEqual([r.action for r in rows], ["Go to workspace T (Ghostty)", "Move the window to workspace C (VSCode)", "Go to workspace X"])


class EditWorkspace(unittest.TestCase):
    """Tests of "edit workspace" (test_step20_50.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: switches first; not when off or empty; dry run says it."""
    def run_edit(self, workspace, aerospace, dry=False):
        calls = []
        tmp = tempfile.NamedTemporaryFile(suffix=".md")
        self.addCleanup(tmp.close)
        item = types.SimpleNamespace(target=tmp.name, title="t", id="x")
        options = A.RunOptions(aerospace=aerospace, edit_workspace=workspace, aerospace_command="/bin/echo")

        def runner(cmd):
            calls.append(cmd)
            return types.SimpleNamespace(returncode=0, stderr="")
        result = A.edit_file(item, runner, dry, options)
        return calls, result

    def test_switches_first(self):
        """Checks: Switches first."""
        calls, result = self.run_edit("C", True)
        self.assertEqual(calls[0][1:], ["workspace", "C"])
        self.assertEqual(calls[1][:2], ["open", "-a"])

    def test_not_when_off_or_empty(self):
        """Checks: Not when off or empty."""
        self.assertEqual(len(self.run_edit("C", False)[0]), 1)
        self.assertEqual(len(self.run_edit("", True)[0]), 1)

    def test_dry_run_says_it(self):
        """Checks: Dry run says it."""
        calls, result = self.run_edit("C", True, dry=True)
        self.assertEqual(calls, [])
        self.assertIn("aerospace workspace C then", result.message)


class Floating(unittest.TestCase):
    """Tests of "floating" (test_step20_50.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: runs layout floating; failure is logged not raised; no program."""
    def cfg(self):
        return dataclasses.replace(M.load_config(support.REAL_CONFIG), aerospace_command="/bin/echo")

    def test_runs_layout_floating(self):
        """Checks: Runs layout floating."""
        seen = []
        ok = APP.make_floating(self.cfg(), log=lambda m: None, run=lambda cmd, **k: seen.append(cmd) or types.SimpleNamespace(returncode=0, stderr=""))
        self.assertTrue(ok)
        self.assertEqual(seen[0][1:], ["layout", "floating"])

    def test_failure_is_logged_not_raised(self):
        """Checks: Failure is logged not raised."""
        logs = []
        self.assertFalse(APP.make_floating(self.cfg(), log=logs.append, run=lambda cmd, **k: types.SimpleNamespace(returncode=1, stderr="boom\n")))
        self.assertIn("boom", logs[0])
        self.assertFalse(APP.make_floating(self.cfg(), log=logs.append, run=lambda cmd, **k: (_ for _ in ()).throw(OSError("x"))))

    def test_no_program(self):
        """Checks: No program."""
        cfg = dataclasses.replace(self.cfg(), aerospace_command="/nonexistent/zzz-aerospace")
        import myaerospace
        old = myaerospace.KNOWN_PLACES
        myaerospace.KNOWN_PLACES = ()
        try:
            self.assertFalse(APP.make_floating(cfg, log=lambda m: None))
        finally:
            myaerospace.KNOWN_PLACES = old


if __name__ == "__main__":
    unittest.main()
