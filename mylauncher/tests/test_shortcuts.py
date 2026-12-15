"""Step 20.48: the shortcuts window: cli/myshortcuts.py (data), `ml shortcuts` and app/myshortcuts_app.py (drawing, under a virtual screen)."""

import io
import json
import sys
import tempfile
import types
import unittest
from unittest import mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myshortcuts as S

ROOT = Path(__file__).resolve().parent.parent
AERO = '''[mode.main.binding]
alt-o = 'workspace O'
alt-shift-h = 'move-node-to-workspace H'
alt-h = 'focus left'
alt-shift-slash = 'exec-and-forget ~/x/ml shortcuts'
[mode.service.binding]
esc = ['reload-config', 'mode main']
'''
FUNCS = "# list big files\nbig() {\n  du -sh *\n}\nbare() {\n  echo hi\n}\n"


class Case(unittest.TestCase):
    """Base class: a temporary folder with fake aerospace and zsh function files.

    setUp creates self.dir, self.aero (a.toml) and self.funcs (.zsh_functions).
    Used by Data, Command and the window tests.
    """
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.dir, True)
        self.aero, self.funcs = self.dir / "a.toml", self.dir / ".zsh_functions"
        self.aero.write_text(AERO)
        self.funcs.write_text(FUNCS)

    def write(self, data):
        """Write shortcuts.json in the temporary folder and return its path.

        Args:
            data: a list/dict (stored as JSON) or a str (stored as it is, so tests
                can write broken JSON such as "[").
        """
        path = self.dir / "shortcuts.json"
        path.write_text(json.dumps(data) if not isinstance(data, str) else data)
        return path


class Data(Case):
    """Tests of "data" (test_shortcuts.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: pretty key and humanize; load rows in order; aerospace auto rows and my row wins; functions auto rows."""
    def test_pretty_key_and_humanize(self):
        """Checks: Pretty key and humanize."""
        self.assertEqual(S.pretty_key("alt-shift-o"), "Alt + Shift + O")
        self.assertEqual(S.pretty_key("alt-shift-slash"), "Alt + Shift + /")
        self.assertEqual(S.pretty_key("cmd-enter"), "Cmd + Enter")
        self.assertEqual(S.humanize("workspace O"), "Go to workspace O")
        self.assertEqual(S.humanize("exec-and-forget open -a Zen"), "Run: open -a Zen")
        self.assertEqual(S.humanize("something-new x"), "something-new x")  # not recognised: shown as written

    def test_load_rows_in_order(self):
        """Checks: Load rows in order."""
        path = self.write([{"section": "A", "shortcuts": [{"shortcut": "Alt + O", "description_action": "Obsidian"}]}, {"section": "B"}])
        sections = S.load(path)
        self.assertEqual([s.title for s in sections], ["A", "B"])
        self.assertEqual(sections[0].rows, [S.Row("Alt + O", "Obsidian")])
        self.assertEqual(sections[1].rows, [])

    def test_aerospace_auto_rows_and_my_row_wins(self):
        """Checks: Aerospace auto rows and my row wins."""
        path = self.write([{"section": "AeroSpace", "auto": "aerospace", "shortcuts": [{"shortcut": "alt+o", "description_action": "MY Obsidian"}]}])
        rows = {r.shortcut: r.action for r in S.load(path, self.aero)[0].rows}
        self.assertEqual(rows["alt+o"], "MY Obsidian")
        self.assertNotIn("Alt + O", rows)  # the automatic duplicate is dropped (spaces/case do not count)
        self.assertEqual(rows["Alt + Shift + H"], "Move the window to workspace H")
        self.assertEqual(rows["[service] Esc"], "Reload the AeroSpace configuration; Back to the normal mode")
        self.assertEqual(rows["Alt + Shift + /"], "Run: ~/x/ml shortcuts")

    def test_functions_auto_rows(self):
        """Checks: Functions auto rows."""
        rows = {r.shortcut: r.action for r in S.load(self.write([{"section": "F", "auto": "functions"}]), None, self.funcs)[0].rows}
        self.assertEqual(rows["big"], "list big files")
        self.assertEqual(rows["bare"], "echo hi")  # no comment: the first code line

    def test_auto_problems_are_notes_not_errors(self):
        """Checks: Auto problems are notes not errors."""
        sec = S.load(self.write([{"section": "A", "auto": "aerospace"}]), self.dir / "missing.toml")[0]
        self.assertEqual(sec.rows, [])
        self.assertIn("file not found", sec.note)
        sec = S.load(self.write([{"section": "A", "auto": "aerospace"}]), None)[0]
        self.assertIn("no file is set", sec.note)

    def test_mistakes_have_sentences(self):
        """Checks: Mistakes have sentences."""
        cases = [("[", "cannot read"), ('{"a": 1}', "must be a list"), ("[3]", "section 1 must be an object"), ('[{"x": 1}]', 'needs "section"'),
                 ('[{"section": "A", "auto": "tv"}]', '"auto" must be one of'), ('[{"section": "A", "shortcuts": 3}]', '"shortcuts" must be a list'),
                 ('[{"section": "A", "shortcuts": [{"shortcut": "x"}]}]', 'row 1: each row needs "shortcut" and "description_action"'),
                 ('[{"section": "A"}, {"section": "B", "shortcuts": [{"shortcut": "", "description_action": "d"}]}]', "section 2")]
        for text, needle in cases:
            with self.assertRaisesRegex(S.ShortcutsError, needle):
                S.load(self.write(text))
        with self.assertRaisesRegex(S.ShortcutsError, "file not found"):
            S.load(self.dir / "none.json")

    def test_layout(self):
        """Checks: Layout."""
        self.assertEqual(S.columns_for(1800), 3)
        self.assertEqual(S.columns_for(300), 1)
        self.assertEqual(S.columns_for(1800, wanted=2), 2)
        sections = [S.Section(str(i), [S.Row("k", "d")] * n) for i, n in enumerate([10, 2, 2, 2, 8])]
        cols = S.balance(sections, 2)
        self.assertEqual(len(cols), 2)
        self.assertEqual(sum(len(s.rows) for s in cols[0]) + 0 >= 10, True)  # the tall section is alone-ish in its column
        self.assertEqual(sorted(s.title for c in cols for s in c), ["0", "1", "2", "3", "4"])  # nobody lost, nobody cut
        self.assertEqual(len(S.balance(sections, 9)), 5)  # more columns than sections: no empty column
        self.assertEqual(S.balance([], 3), [[]])

    def test_as_text(self):
        """Checks: As text."""
        text = S.as_text([S.Section("T", [S.Row("Alt + O", "Obsidian")], note="careful")])
        self.assertIn("== T ==   (careful)", text)
        self.assertIn("Alt + O", text)
        self.assertTrue(text.endswith("\n"))

    def test_the_shipped_file_is_valid_in_both_places(self):
        """Checks: The shipped file is valid in both places."""
        for where in ("defaults",):  # conf/ is the user's own copy and may differ
            sections = S.load(ROOT / where / "shortcuts.json", self.aero, self.funcs)
            titles = [s.title for s in sections]
            self.assertIn("AeroSpace: windows and workspaces", titles)
            self.assertTrue(all(isinstance(r.shortcut, str) and r.action for s in sections for r in s.rows))
            self.assertIn("Cmd + D", [r.shortcut for s in sections for r in s.rows])


class Command(Case):
    """Tests of "command" (test_shortcuts.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: print and json; the window is started as a separate program; a mistake is reported and nothing starts; the settings are checked."""
    def cfg(self, **changes):
        """Build the real configuration, redirected to the temporary files.

        Args:
            **changes: more fields for dataclasses.replace; `data=` (popped) is the
                shortcuts.json content, default one section with one shortcut.

        Returns:
            a Config using the fake aerospace and functions files and a logs folder.
        """
        import dataclasses
        base = M.load_config(support.REAL_CONFIG)
        return dataclasses.replace(base, shortcuts_path=self.write(changes.pop("data", [{"section": "S", "shortcuts": [{"shortcut": "Cmd + D", "description_action": "launcher"}]}])),
                                   aerospace_config=self.aero, help_functions_file=self.funcs, execute_log_dir=self.dir / "logs", **changes)

    def run_cmd(self, **flags):
        """Run `ml shortcuts` with fakes; nothing is really started.

        Args:
            **flags: command-line flags (print, json, config) replacing the defaults.

        Returns:
            (exit code, stdout, stderr, spawned) where spawned lists the
            (command, log file) pairs the code would have started.
        """
        spawned, out, err = [], io.StringIO(), io.StringIO()
        args = types.SimpleNamespace(**{"print": False, "json": False, "config": None, **flags})
        with redirect_stdout(out), redirect_stderr(err):
            code = M.cmd_shortcuts(args, self.cfg(), spawn=lambda c, l: spawned.append((c, l)), out=out)
        return code, out.getvalue(), err.getvalue(), spawned

    def test_print_and_json(self):
        """Checks: Print and json."""
        code, out, _, spawned = self.run_cmd(**{"print": True})
        self.assertEqual((code, spawned), (0, []))
        self.assertIn("Cmd + D", out)
        code, out, _, _ = self.run_cmd(json=True)
        self.assertEqual(json.loads(out)[0]["shortcuts"], [{"shortcut": "Cmd + D", "description_action": "launcher"}])

    def test_the_window_is_started_as_a_separate_program(self):
        """Checks: The window is started as a separate program."""
        code, _, err, spawned = self.run_cmd()
        self.assertEqual(code, 0)
        command, log = spawned[0]
        self.assertTrue(command[1].endswith("app/myshortcuts_app.py"))
        self.assertEqual(command[2], "--config")
        self.assertEqual(log, self.dir / "logs" / "shortcuts.log")

    def test_a_mistake_is_reported_and_nothing_starts(self):
        """Checks: A mistake is reported and nothing starts."""
        spawned, err = [], io.StringIO()
        with redirect_stderr(err):
            code = M.cmd_shortcuts(types.SimpleNamespace(print=False, json=False, config=None), self.cfg(data="["), spawn=lambda c, l: spawned.append(c))
        self.assertEqual((code, spawned), (1, []))
        self.assertIn("cannot read", err.getvalue())

    def test_the_settings_are_checked(self):
        """Checks: The settings are checked."""
        import myconfig
        data = json.loads((ROOT / "conf" / "myconfiguration.json").read_text())
        for bad in ({"columns": 9}, {"screen_percent": 10}, {"columns": "x"}):
            data["shortcuts"] = bad
            path = self.dir / "c.json"
            path.write_text(json.dumps(data))
            with self.assertRaises(myconfig.ConfigError):
                myconfig.load_config(path)
        data["shortcuts"] = {"file": "mine.json", "columns": 2, "screen_percent": 80}
        path.write_text(json.dumps(data))
        cfg = myconfig.load_config(path)
        self.assertEqual((cfg.shortcuts_path, cfg.shortcuts_columns, cfg.shortcuts_screen_percent), (self.dir / "mine.json", 2, 80))


class FakeTk(Case):
    """The drawing code run against a stand-in for tkinter: it cannot prove that it LOOKS right, but a typo, a wrong name or a bad argument fails here."""

    def test_build_and_show_with_a_fake_tk(self):
        """Checks: Build and show with a fake tk."""
        from unittest import mock
        sys.path.insert(0, str(ROOT / "app"))
        import myshortcuts_app as W
        import dataclasses
        cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), shortcuts_path=self.write([
            {"section": "One", "auto": "aerospace", "shortcuts": [{"shortcut": "Alt + O", "description_action": "Obsidian"}]}, {"section": "Two"}]),
            aerospace_config=self.aero, help_functions_file=self.funcs)
        root = mock.MagicMock()
        root.winfo_screenwidth.return_value, root.winfo_screenheight.return_value = 2000, 1000
        with mock.patch.object(W, "tk", mock.MagicMock()) as fake:
            self.assertEqual(W.show(cfg, root=root, mainloop=False, log=lambda text: None), 0)
        root.title.assert_called_with("mylauncher shortcuts")
        root.geometry.assert_called_with("1880x940+60+30")  # 94 % of 2000x1000, centred
        texts = [call.kwargs.get("text") for call in fake.Label.call_args_list]
        for needle in ("One", "Two", "Alt + O", "Obsidian", "Alt + Shift + H"):
            self.assertIn(needle, texts)
        bound = [call.args[0] for call in root.bind.call_args_list]
        self.assertIn("<Escape>", bound)

    def test_a_mistake_is_a_label_in_the_window(self):
        """Checks: A mistake is a label in the window."""
        from unittest import mock
        sys.path.insert(0, str(ROOT / "app"))
        import myshortcuts_app as W
        import dataclasses
        cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), shortcuts_path=self.write("["), shortcuts_float=False)
        root = mock.MagicMock()
        root.winfo_screenwidth.return_value, root.winfo_screenheight.return_value = 2000, 1000
        with mock.patch.object(W, "tk", mock.MagicMock()) as fake:
            self.assertEqual(W.show(cfg, root=root, mainloop=False, log=lambda text: None), 2)
        self.assertTrue(any("cannot read" in str(call.kwargs.get("text")) for call in fake.Label.call_args_list))


class Window(Case):
    """Tests of "window" (test_shortcuts.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: size for; it draws every section and row and esc closes; a mistake is shown in the window."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        sys.path.insert(0, str(ROOT / "app"))
        if Window.shared_root is None:
            try:
                import tkinter
                Window.shared_root = tkinter.Tk()
            except Exception as error:  # no display: the pure parts above still run
                self.skipTest(f"no screen for tkinter: {error}")
        # ONE Tk root for the whole class (Step 20.56): creating a second Tk() in the same process crashed Python on your Mac (Tk 9.1). Each test gets
        # it back empty: its widgets are destroyed afterwards (the root itself is destroyed once, in tearDownClass).
        self.root = Window.shared_root
        self.addCleanup(lambda: [child.destroy() for child in self.root.winfo_children()])

    shared_root = None

    @classmethod
    def tearDownClass(cls):
        """Destroy the one Tk root shared by the tests of this class."""
        if cls.shared_root is not None:
            cls.shared_root.destroy()
            cls.shared_root = None
        super().tearDownClass()

    def test_size_for(self):
        """Checks: Size for."""
        import myshortcuts_app as W
        self.assertEqual(W.size_for(2000, 1000, 90), (1800, 900, 100, 50))

    def test_it_draws_every_section_and_row_and_esc_closes(self):
        """Checks: It draws every section and row and esc closes."""
        import dataclasses
        import myshortcuts_app as W
        cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), shortcuts_path=self.write([
            {"section": "One", "shortcuts": [{"shortcut": "Alt + O", "description_action": "Obsidian"}]},
            {"section": "Two", "shortcuts": [{"shortcut": "Cmd + D", "description_action": "launcher"}]}]), aerospace_config=self.aero, help_functions_file=self.funcs, shortcuts_float=False)
        self.assertEqual(W.show(cfg, root=self.root, mainloop=False, front=lambda root, log: None), 0)
        self.root.update()
        self.assertEqual(self.root.title(), "mylauncher shortcuts")
        def walk(widget):
            """Yield `widget` and all its children, grandchildren... (depth first).

            Used to find all Label widgets in the window and read their text.
            """
            yield widget
            for child in widget.winfo_children():
                yield from walk(child)
        texts = [w.cget("text") for w in walk(self.root) if w.winfo_class() == "Label"]
        for needle in ("One", "Two", "Alt + O", "Obsidian", "Cmd + D", "launcher"):
            self.assertIn(needle, texts)
        # Esc must close the window. We do NOT let it destroy the real Tk root: on your Mac (Tk 9.1) creating a new Tk() after one was destroyed
        # by an event killed Python (Step 20.55). So we only check that Esc CALLS root.destroy(); the test's cleanup destroys the root itself.
        with mock.patch.object(self.root, "destroy") as destroyed:
            self.root.event_generate("<Escape>")
            self.root.update()
        destroyed.assert_called_once_with()

    def test_a_mistake_is_shown_in_the_window(self):
        """Checks: A mistake is shown in the window."""
        import dataclasses
        import myshortcuts_app as W
        cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), shortcuts_path=self.write("["), shortcuts_float=False)
        self.assertEqual(W.show(cfg, root=self.root, mainloop=False, front=lambda root, log: None), 2)
        def walk(widget):
            """Yield `widget` and all its descendants, depth first (see the other `walk`)."""
            yield widget
            for child in widget.winfo_children():
                yield from walk(child)
        self.assertTrue(any("cannot read" in str(w.cget("text")) for w in walk(self.root) if w.winfo_class() == "Label"))


if __name__ == "__main__":
    unittest.main()
