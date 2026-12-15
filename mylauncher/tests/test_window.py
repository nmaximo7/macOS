"""app/mywindow.py with a REAL tkinter window. Skipped when tkinter or a screen is not available."""

import unittest

import support

try:
    import tkinter as tk

    from mywindow import LauncherWindow, bring_to_front
except ImportError:  # tkinter not installed: macOS Homebrew needs  brew install python-tk
    tk = None

from myconfig import parse_config
from myengine import RunResult
from pathlib import Path


class FakeEngine:
    """Answers searches from a small list, and remembers what it was asked to run."""

    ITEMS = [
        {"id": "cmd:shutdown", "title": "Shutdown", "kind": "command", "confirm": True, "complete": "", "icon": "🔌", "badge": "Command", "subtitle": "Turn the Mac off"},
        {"id": "app:Obsidian", "title": "Run Obsidian", "kind": "app", "confirm": False, "complete": "", "icon": "🚀", "badge": "Application", "subtitle": "/Applications"},
        {"id": "app:Safari", "title": "Run Safari", "kind": "app", "confirm": False, "complete": "", "icon": "🚀", "badge": "Application", "subtitle": "/Applications"},
        {"id": "prefix:kill", "title": "Close an app (kill <name>)", "kind": "prefix", "confirm": False, "complete": "kill ", "icon": "💀", "badge": "Hint", "subtitle": ""},
    ]

    def __init__(self, run_results=None):
        """Create the fake engine.

        Args:
            run_results: list of RunResult answers that run() returns in order; the last one repeats forever.
                Default None = a single RunResult(True, "ok").
        """
        self.calls, self.searches = [], []
        self.run_results = list(run_results or [RunResult(True, "ok")])  # answers, in order; the last one repeats

    @property
    def ran(self):
        """Property: the ids of the items run so far, in order (first element of each recorded call)."""
        return [c[0] for c in self.calls]

    def search(self, text):
        """Act like Engine.search: filter ITEMS by title and shape an answer like the real CLI's JSON.

        Args:
            text: the typed text; matched case-insensitively against the titles.

        Returns:
            dict with query, completion (first result's title lowercased, or the text), results, mode and highlight.
            The mode comes from the first word only: "kill", "run" and ";" give special modes, anything else "normal".

        Side effects:
            Appends text to self.searches.

        Note: it is only a substring filter; the real ranking, scoring and fuzzy matching are not reproduced.
        """
        self.searches.append(text)
        results = [i for i in self.ITEMS if text.lower() in i["title"].lower()]  # ITEMS may be replaced per test
        first = text.split()[0].lower() if text.split() else ""
        mode, highlight = {"kill": ("kill", 4), "run": ("run", 3), ";": ("snippets", 1)}.get(first, ("normal", 0))
        return {"query": text, "completion": results[0]["title"].lower() if results else text, "results": results, "mode": mode, "highlight": highlight}

    def run(self, item_id, text="", force=False):
        """Act like Engine.run: record the call and return the next prepared RunResult.

        Args:
            item_id: id of the item to run, e.g. "app:Safari".
            text: the text typed at that moment (default "").
            force: True when the user already confirmed (default False).

        Returns:
            The next RunResult from run_results (the last one repeats). Nothing is really run.

        Side effects:
            Appends (item_id, text, force) to self.calls.
        """
        self.calls.append((item_id, text, force))
        return self.run_results.pop(0) if len(self.run_results) > 1 else self.run_results[0]


@unittest.skipIf(tk is None, "tkinter is not installed")
class Window(unittest.TestCase):
    """Tests of "window" (test_window.py): 17 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: show lists everything and takes the focus; typing filters; down and up move the selection; tab autocompletes."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no screen available")
        self.addCleanup(self.root.destroy)
        self.addCleanup(lambda: self.window.toast and self.window.toast.close())  # no timer may outlive the window
        self.engine = FakeEngine()
        self.answers = []  # what the user "clicks" in the confirmation question
        self.asked = []
        self.fronted = []
        config = parse_config(support.good_config(), Path("x"))

        def confirm(title, message, parent=None):
            """Fake confirmation dialog: record the question and return the next prepared answer.

            Args:
                title: dialog title (ignored).
                message: the question text; appended to self.asked.
                parent: parent window (ignored).

            Returns:
                The next value of self.answers (True = the user said yes).
            """
            self.asked.append(message)
            return self.answers.pop(0)

        self.styled = []
        self.config = config
        self.window = LauncherWindow(
            self.root, self.engine, config, front=lambda: self.fronted.append(1), confirm=confirm,
            style=lambda title, background: self.styled.append((title, background)) or True,
        )

    def listed(self):
        """The titles of the visible rows."""
        return [row[1] for row in self.window.list.texts()]

    def test_show_lists_everything_and_takes_the_focus(self):
        """Checks: Show lists everything and takes the focus."""
        self.window.show()
        self.assertTrue(self.window.visible)
        self.assertEqual(self.listed(), ["Shutdown", "Run Obsidian", "Run Safari", "Close an app (kill <name>)"])
        self.assertEqual(self.fronted, [1])

    def test_typing_filters(self):
        """Checks: Typing filters."""
        self.window.show()
        self.window.input.set("obs")
        self.assertEqual(self.listed(), ["Run Obsidian"])

    def test_down_and_up_move_the_selection(self):
        """Checks: Down and up move the selection."""
        self.window.show()
        self.window._move(+1)
        self.assertEqual(self.window.state.selected, 1)
        self.window._move(-1)
        self.window._move(-1)
        self.assertEqual(self.window.state.selected, 3)  # wrapped to the last of the four items

    def test_tab_autocompletes(self):
        """Checks: Tab autocompletes."""
        self.window.show()
        self.window.input.set("obs")
        self.assertEqual(self.window._autocomplete(), "break")
        self.assertEqual(self.window.input.get(), "run obsidian")

    def test_enter_runs_the_selected_item_and_hides(self):
        """Checks: Enter runs the selected item and hides."""
        self.window.show()
        self.window.input.set("saf")
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["app:Safari"])
        self.assertFalse(self.window.visible)
        self.assertEqual(self.asked, [])  # apps do not ask

    def test_shutdown_asks_and_no_does_nothing(self):
        """Checks: Shutdown asks and no does nothing."""
        self.window.show()
        self.window.input.set("shut")
        self.answers = [False]
        self.window._run_selected()
        self.assertEqual(self.asked, ["Shutdown: are you sure?"])
        self.assertEqual(self.engine.ran, [])
        self.assertTrue(self.window.visible)

    def test_shutdown_yes_runs(self):
        """Checks: Shutdown yes runs."""
        self.window.show()
        self.window.input.set("shut")
        self.answers = [True]
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["cmd:shutdown"])

    def test_failure_is_shown_and_window_stays(self):
        """Checks: Failure is shown and window stays."""
        self.engine.run_results = [RunResult(False, "boom")]
        self.window.show()
        self.window.input.set("saf")
        self.window._run_selected()
        self.assertTrue(self.window.visible)
        self.assertIn("boom", self.window.status.cget("text"))

    def test_snippet_text_is_shown_after_the_trigger(self):
        """Checks: Snippet text is shown after the trigger."""
        self.engine.ITEMS = [*FakeEngine.ITEMS, {"id": "snip:;bsite", "title": ";bsite", "kind": "snippet", "confirm": False, "complete": ";bsite", "subtitle": "https://justtothepoint.com/", "icon": "✂️", "badge": "Snippet"}]
        self.window.show()
        self.window.input.set(";bs")
        self.assertEqual(self.engine.search(";bs")["results"][0]["title"], ";bsite")
        self.window.input.set("")
        self.window.input.set(";bsite")
        self.assertEqual(self.window.list.texts(), [("✂️", ";bsite", "https://justtothepoint.com/", "Snippet")])

    def test_enter_on_a_hint_completes_instead_of_running(self):
        """Checks: Enter on a hint completes instead of running."""
        self.window.show()
        self.window.input.set("kill")  # only the hint matches
        self.assertEqual(self.listed(), ["Close an app (kill <name>)"])
        self.window._run_selected()
        self.assertEqual(self.window.input.get(), "kill ")
        self.assertEqual(self.engine.calls, [])
        self.assertTrue(self.window.visible)

    def test_the_typed_text_is_passed_to_the_engine(self):
        """Checks: The typed text is passed to the engine."""
        self.window.show()
        self.window.input.set("saf")
        self.window._run_selected()
        self.assertEqual(self.engine.calls, [("app:Safari", "saf", False)])

    def test_frozen_app_asks_to_force_quit_and_yes_forces(self):
        """Checks: Frozen app asks to force quit and yes forces."""
        self.engine.run_results = [RunResult(False, "Obsidian did not quit", needs_force=True), RunResult(True, "force quit")]
        self.window.show()
        self.window.input.set("obs")
        self.answers = [True]
        self.window._run_selected()
        self.assertIn("Force quit now?", self.asked[0])
        self.assertEqual(self.engine.calls, [("app:Obsidian", "obs", False), ("app:Obsidian", "obs", True)])
        self.assertFalse(self.window.visible)

    def test_frozen_app_and_no_leaves_it_alone(self):
        """Checks: Frozen app and no leaves it alone."""
        self.engine.run_results = [RunResult(False, "Obsidian did not quit", needs_force=True)]
        self.window.show()
        self.window.input.set("obs")
        self.answers = [False]
        self.window._run_selected()
        self.assertEqual(self.engine.calls, [("app:Obsidian", "obs", False)])
        self.assertTrue(self.window.visible)
        self.assertIn("did not quit", self.window.status.cget("text"))

    def test_enter_with_no_suggestions_does_nothing(self):
        """Checks: Enter with no suggestions does nothing."""
        self.window.show()
        self.window.input.set("qqq")
        self.window._run_selected()
        self.assertEqual(self.engine.ran, [])

    def test_engine_problem_is_shown_not_raised(self):
        """Checks: Engine problem is shown not raised."""
        def broken(text):
            """Fake engine search that always fails. Args: text: ignored. Raises: RuntimeError("engine down")."""
            raise RuntimeError("engine down")

        self.engine.search = broken
        self.window.refresh()
        self.assertIn("engine down", self.window.status.cget("text"))

    def test_escape_and_toggle(self):
        """Checks: Escape and toggle."""
        self.window.show()
        self.window.hide()
        self.assertFalse(self.window.visible)
        self.window.toggle()
        self.assertTrue(self.window.visible)
        self.window.toggle()
        self.assertFalse(self.window.visible)

    def test_show_resets_the_text(self):
        """Checks: Show resets the text."""
        self.window.show()
        self.window.input.set("obs")
        self.window.hide()
        self.window.show()
        self.assertEqual(self.window.input.get(), "")


@unittest.skipIf(tk is None, "tkinter is not installed")
class Look(Window):
    """The Raycast-like part: colours, rows with emoji, mode label, scrolling, no title-bar buttons."""

    def test_rows_have_emoji_title_info_and_label(self):
        """Checks: Rows have emoji title info and label."""
        self.window.show()
        self.assertEqual(self.window.list.texts()[0], ("🔌", "Shutdown", "Turn the Mac off", "Command"))
        self.assertEqual(self.window.list.texts()[3], ("💀", "Close an app (kill <name>)", "", "Hint"))

    def test_the_recognised_command_is_painted(self):
        """Checks: The recognised command is painted."""
        self.window.show()
        self.window.input.set("kill saf")
        ranges = self.window.input.text.tag_ranges("command")
        self.assertEqual([str(r) for r in ranges], ["1.0", "1.4"])  # "kill" only
        self.assertEqual(self.window.mode.cget("text"), "💀 Close an app")
        self.window.input.set("saf")
        self.assertEqual(self.window.input.text.tag_ranges("command"), ())  # nothing recognised: no colour
        self.assertEqual(self.window.mode.cget("text"), "")

    def test_highlight_never_goes_past_the_text(self):
        """Checks: Highlight never goes past the text."""
        self.window.show()
        self.window.input.set("run")  # the engine says 3 characters: that is all of it
        self.assertEqual([str(r) for r in self.window.input.text.tag_ranges("command")], ["1.0", "1.3"])

    def test_the_colour_comes_from_the_configuration(self):
        """Checks: The colour comes from the configuration."""
        self.assertEqual(str(self.window.input.text.tag_cget("command", "foreground")), "#ff9f0a")
        self.assertEqual(self.window.root.cget("bg"), "#1c1c1f")

    def test_the_window_is_styled_once_without_title_bar_buttons(self):
        """Checks: The window is styled once without title bar buttons."""
        self.window.show()
        self.window.hide()
        self.window.show()
        self.assertEqual(self.styled, [(self.config.window_title, "#1c1c1f")])

    def test_standard_style_leaves_the_normal_window(self):
        """Checks: Standard style leaves the normal window."""
        config = parse_config(support.good_config(window={"style": "standard"}), Path("x"))
        window = LauncherWindow(self.root, self.engine, config, front=lambda: None, style=lambda *a: self.styled.append(a))
        window.show()
        self.assertEqual(self.styled, [])

    def test_a_failed_styling_is_tried_again_next_time(self):
        """Checks: A failed styling is tried again next time."""
        calls = []
        window = LauncherWindow(self.root, self.engine, self.config, front=lambda: None, style=lambda *a: calls.append(a) and False)
        window.show()
        window.hide()
        window.show()
        self.assertEqual(len(calls), 2)

    def test_the_window_is_as_tall_as_its_rows(self):
        """Checks: The window is as tall as its rows."""
        self.window.show()
        tall = self.root.winfo_reqheight()
        self.window.input.set("shut")  # one result
        self.assertLess(self.root.winfo_reqheight(), tall)

    def test_a_long_list_scrolls_and_clicking_runs(self):
        """Checks: A long list scrolls and clicking runs."""
        many = [{"id": f"app:A{i}", "title": f"Run A{i}", "kind": "app", "confirm": False, "complete": "", "icon": "🚀", "badge": "Application", "subtitle": ""} for i in range(20)]
        self.engine.ITEMS = many
        self.window.show()
        self.assertEqual(len(self.window.list.texts()), 8)  # search.max_results rows on screen
        for _ in range(9):
            self.window._move(+1)
        self.assertEqual(self.window.state.selected, 9)
        self.assertEqual(self.listed()[-1], "Run A9")  # scrolled so the selected row is the last visible one
        self.window._clicked(0)  # the first visible row is now A2
        self.assertEqual(self.engine.ran, ["app:A2"])

    def test_a_long_subtitle_is_cut(self):
        """Checks: A long subtitle is cut."""
        self.engine.ITEMS = [{"id": "snip:;x", "title": ";x", "kind": "snippet", "confirm": False, "complete": ";x", "subtitle": "word " * 200, "icon": "✂️", "badge": "Snippet"}]
        self.window.show()
        self.assertLess(len(self.window.list.texts()[0][2]), 100)
        self.assertTrue(self.window.list.texts()[0][2].endswith("…"))

    HELP_ROW = {"id": "help:functions:deploy", "title": "deploy", "kind": "help", "confirm": False, "complete": "", "icon": "🧩",
                "badge": "Function", "subtitle": "rsync", "detail": "# Deploys\ndeploy() {\n  rsync\n}"}

    def test_enter_on_a_help_row_opens_the_full_text_and_enter_again_copies(self):
        """Checks: Enter on a help row opens the full text and enter again copies."""
        self.engine.ITEMS = [self.HELP_ROW]
        self.window.show()
        self.window._run_selected()
        self.assertIs(self.window.detail_item, self.window.state.current)
        self.assertEqual(self.window.detail.content(), "# Deploys\ndeploy() {\n  rsync\n}")
        self.assertFalse(self.window.list.frame.winfo_ismapped() and self.window.list.frame.winfo_manager())
        self.assertEqual(self.engine.ran, [])  # nothing copied yet
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["help:functions:deploy"])
        self.assertFalse(self.window.visible)

    def test_escape_goes_back_to_the_list_and_then_hides(self):
        """Checks: Escape goes back to the list and then hides."""
        self.engine.ITEMS = [self.HELP_ROW]
        self.window.show()
        self.window._run_selected()
        self.window._escape()
        self.assertIsNone(self.window.detail_item)
        self.assertEqual(self.window.list.frame.winfo_manager(), "pack")
        self.assertTrue(self.window.visible)
        self.window._escape()
        self.assertFalse(self.window.visible)

    def test_typing_closes_the_full_text(self):
        """Checks: Typing closes the full text."""
        self.engine.ITEMS = [self.HELP_ROW]
        self.window.show()
        self.window._run_selected()
        self.window.input.set("help")
        self.assertIsNone(self.window.detail_item)

    def test_arrows_scroll_the_full_text_instead_of_moving_the_selection(self):
        """Checks: Arrows scroll the full text instead of moving the selection."""
        self.engine.ITEMS = [dict(self.HELP_ROW, detail="\n".join(f"line {i}" for i in range(100)))]
        self.window.show()
        self.window._run_selected()
        self.window._move(+1)
        self.assertGreater(self.window.detail.text.yview()[0], 0)
        self.assertEqual(self.window.state.selected, 0)

    def test_a_help_row_without_detail_is_just_run(self):
        """Checks: A help row without detail is just run."""
        self.engine.ITEMS = [dict(self.HELP_ROW, detail="")]
        self.window.show()
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["help:functions:deploy"])

    def test_enter_on_a_snippet_group_writes_the_group(self):
        """Checks: Enter on a snippet group writes the group."""
        self.engine.ITEMS = [{"id": "group:;p", "title": ";p  prompts", "kind": "prefix", "confirm": False, "complete": ";p", "icon": "🧠", "badge": "Group", "subtitle": "3 snippet(s)"}]
        self.window.show()
        self.window._run_selected()
        self.assertEqual(self.window.input.get(), ";p")


@unittest.skipIf(tk is None, "tkinter is not installed")
class FrontTrick(unittest.TestCase):
    """Tests of "front trick" (test_window.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: asks system events for our pid; missing osascript is not an error."""
    def test_asks_system_events_for_our_pid(self):
        """Checks: Asks system events for our pid."""
        calls = []
        bring_to_front(runner=lambda command, **kw: calls.append(command), pid=4242)
        self.assertEqual(calls[0][0], "osascript")
        self.assertIn("unix id is 4242", calls[0][-1])

    def test_missing_osascript_is_not_an_error(self):
        """Checks: Missing osascript is not an error."""
        def missing(command, **kw):
            """Fake runner standing in for a Mac without osascript. Args: command: ignored. **kw: ignored. Raises: FileNotFoundError."""
            raise FileNotFoundError()

        bring_to_front(runner=missing)  # must not raise


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(tk is None, "tkinter is not installed")
class Toasts(Window):
    """Tests of "toasts" (test_window.py): 13 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a copy shows a toast with the message and it goes away; a snippet is pasted after the copy when paste is on; nothing is pasted when paste is off or the copy failed; a failing paste does not raise."""
    SECRET_ROW = {"id": "secret:KEY", "title": "KEY", "kind": "secret", "confirm": False, "complete": "secret KEY", "icon": "🔑",
                  "badge": "Secret", "subtitle": "••••••••abcd", "detail": "KEY\n\nsk-the-whole-value"}

    def test_a_copy_shows_a_toast_with_the_message_and_it_goes_away(self):
        """Checks: A copy shows a toast with the message and it goes away."""
        self.engine.ITEMS = [dict(Look.HELP_ROW, detail="")]
        self.engine.run_results = [RunResult(True, "deploy copied to the clipboard")]
        self.window.show()
        self.window._run_selected()
        self.assertIsNotNone(self.window.toast.window)
        self.assertIn("deploy copied", self.window.toast.window.winfo_children()[0].cget("text"))
        self.window.toast.close()
        self.assertIsNone(self.window.toast.window)

    SNIPPET_ROW = dict(Look.HELP_ROW, detail="", kind="snippet")

    def paste_window(self, paste_on):
        """Build a second LauncherWindow with the paste option switched on or off and a fake paste function.

        Args:
            paste_on: True/False for the config's expander "paste" setting (the delay is 0 so no waiting).

        Returns:
            The LauncherWindow. Side effects: resets self.pasted to [] (one 1 is appended for every paste); registers
            cleanup that closes its toast.
        """
        self.pasted = []
        config = parse_config(support.good_config(expander={"paste": paste_on, "paste_delay_ms": 0}), Path("x"))
        window = LauncherWindow(self.root, self.engine, config, front=lambda: None, style=lambda *a: False, paste=lambda: self.pasted.append(1))
        self.addCleanup(lambda: window.toast and window.toast.close())
        return window

    def test_a_snippet_is_pasted_after_the_copy_when_paste_is_on(self):
        """Checks: A snippet is pasted after the copy when paste is on."""
        self.engine.ITEMS = [self.SNIPPET_ROW]
        window = self.paste_window(True)
        window.show()
        window._run_selected()
        self.assertFalse(window.visible)
        self.root.update()  # the delayed paste (0 ms) runs
        self.root.after(50, self.root.quit)
        self.root.mainloop()
        self.assertEqual(self.pasted, [1])

    def test_nothing_is_pasted_when_paste_is_off_or_the_copy_failed(self):
        """Checks: Nothing is pasted when paste is off or the copy failed."""
        self.engine.ITEMS = [self.SNIPPET_ROW]
        window = self.paste_window(False)
        window.show()
        window._run_selected()
        self.engine.run_results = [RunResult(False, "boom")]
        window = self.paste_window(True)
        window.show()
        window._run_selected()
        self.root.after(50, self.root.quit)
        self.root.mainloop()
        self.assertEqual(self.pasted, [])

    def test_a_failing_paste_does_not_raise(self):
        """Checks: A failing paste does not raise."""
        window = self.paste_window(True)
        window.paste = lambda: 1 / 0
        window._paste()

    def test_the_toast_closes_itself_after_the_configured_seconds(self):
        """Checks: The toast closes itself after the configured seconds."""
        self.window.toast.seconds = 0.05
        self.window.toast.show("hi")
        self.root.update()
        self.root.after(200, self.root.quit)
        self.root.mainloop()
        self.assertIsNone(self.window.toast.window)

    def test_a_native_panel_is_used_when_there_is_one_and_closed_after(self):
        """Checks: A native panel is used when there is one and closed after."""
        class Panel:
            """Fake native toast panel (macOS NSPanel stand-in); remembers that it was closed in the class flag Panel.closed."""
            closed = False
            def orderOut_(self, _):
                """Record that the panel was closed. Args: _: the sender argument Cocoa passes (ignored)."""
                Panel.closed = True
        shown = []
        toast = type(self.window.toast)(self.root, self.window.theme, 0.05, 10, native=lambda text, theme, top: shown.append(text) or Panel())
        toast.show("hello")
        self.assertEqual(shown, ["hello"])
        self.assertIsNone(toast.window)  # no Tk window was made
        toast.close()
        self.assertTrue(Panel.closed)
        self.assertIsNone(toast.panel)

    def test_after_success_the_window_is_hidden(self):
        """Checks: After success the window is hidden."""
        self.window.show()
        self.window.input.set("run saf")
        self.window._run_selected()
        self.assertFalse(self.window.visible)

    def test_when_the_engine_fails_the_window_stays_with_the_text_and_the_error(self):
        """Checks: When the engine fails the window stays with the text and the error."""
        self.engine.run_results = [RunResult(False, "could not copy: boom")]
        self.window.show()
        self.window.input.set("run saf")
        self.window._run_selected()
        self.assertTrue(self.window.visible)
        self.assertEqual(self.window.input.get(), "run saf")
        self.assertIn("could not copy", self.window.status.cget("text"))

    def test_opening_an_app_shows_no_toast(self):
        """Checks: Opening an app shows no toast."""
        self.engine.run_results = [RunResult(True, "opened Safari")]
        self.window.show()
        self.window.input.set("run saf")
        self.window._run_selected()
        self.assertIsNone(self.window.toast.window)

    def test_toast_can_be_switched_off(self):
        """Checks: Toast can be switched off."""
        config = parse_config(support.good_config(notifications={"toast": False}), Path("x"))
        window = LauncherWindow(self.root, self.engine, config, front=lambda: None, style=lambda *a: True)
        self.assertIsNone(window.toast)

    def test_a_named_secret_is_copied_with_one_enter(self):
        """Checks: A named secret is copied with one enter."""
        self.engine.ITEMS = [self.SECRET_ROW]
        self.engine.run_results = [RunResult(True, "KEY copied to the clipboard (the clipboard is emptied in 30 s)")]
        self.window.show()
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["secret:KEY"])
        self.assertIn("KEY copied", self.window.toast.window.winfo_children()[0].cget("text"))

    def test_the_all_row_still_opens_its_detail_first(self):
        """Checks: The all row still opens its detail first."""
        self.engine.ITEMS = [dict(self.SECRET_ROW, id="secret:*all*", title="all")]
        self.window.show()
        self.window._run_selected()
        self.assertIn("sk-the-whole-value", self.window.detail.content())
        self.assertEqual(self.engine.ran, [])

    def test_the_masked_row_never_contains_the_value(self):
        """Checks: The masked row never contains the value."""
        self.engine.ITEMS = [self.SECRET_ROW]
        self.window.show()
        self.assertNotIn("sk-the-whole-value", " ".join(" ".join(r) for r in self.window.list.texts()))


class NotClosedByAccident(Window):
    """Tests of "not closed by accident" (test_window.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a close request hides the window and the program goes on; a quit request is ignored and logged."""
    def test_a_close_request_hides_the_window_and_the_program_goes_on(self):
        """Checks: A close request hides the window and the program goes on."""
        import mylauncher_app
        lines = []
        mylauncher_app.protect_from_closing(self.root, self.window, log=lines.append)
        self.window.show()
        self.root.tk.call(self.root.protocol("WM_DELETE_WINDOW"))  # what Tk does when the window is asked to close
        self.assertTrue(self.root.winfo_exists())
        self.assertFalse(self.window.visible)
        self.assertIn("CLOSE", lines[0])

    def test_a_quit_request_is_ignored_and_logged(self):
        """Checks: A quit request is ignored and logged."""
        import mylauncher_app
        lines = []
        mylauncher_app.protect_from_closing(self.root, self.window, log=lines.append)
        self.root.tk.call("::tk::mac::Quit")
        self.assertTrue(self.root.winfo_exists())
        self.assertIn("QUIT", lines[0])


class CountdownAndResults(Window):
    """Step 13: timers count down in the window; weather stays on screen like a help row."""

    def running_row(self, end):
        """Return a fake "running timer" result row.

        Args:
            end: the timer's end time (epoch seconds) stored as the row's "detail"; the window counts down to it.

        Returns:
            dict shaped like one search result of kind "timer_run".
        """
        return {"id": "timer-run:1", "title": "00:03:00", "kind": "timer_run", "confirm": False, "complete": "timer ", "icon": "⏱️", "badge": "Running",
                "subtitle": "3m timer", "detail": str(end)}

    def test_the_rows_count_down_second_by_second(self):
        """Checks: The rows count down second by second."""
        self.engine.ITEMS = [self.running_row(1000)]
        self.window.show()
        self.window.input.set("")
        self.window.refresh()
        self.window.tick(now=820)
        self.assertEqual(self.window.state.results[0]["title"], "00:03:00")
        self.window.tick(now=821)
        self.assertEqual(self.window.state.results[0]["title"], "00:02:59")
        self.window.tick(now=999.5)
        self.assertEqual(self.window.state.results[0]["title"], "00:00:01")

    def test_a_timer_that_rang_makes_the_window_ask_again(self):
        """Checks: A timer that rang makes the window ask again."""
        self.engine.ITEMS = [self.running_row(1000)]
        self.window.show()
        self.window.refresh()
        before = len(self.engine.searches)
        self.window.tick(now=1005)
        self.assertGreater(len(self.engine.searches), before)

    def test_no_work_when_hidden_or_no_timer(self):
        """Checks: No work when hidden or no timer."""
        self.window.tick(now=5)  # hidden: nothing happens, nothing fails
        self.window.show()
        self.window.tick(now=5)

    def test_starting_a_timer_keeps_the_window_open_on_the_list(self):
        """Checks: Starting a timer keeps the window open on the list."""
        self.engine.ITEMS = [{"id": "timer:180", "title": "Timer: 3m", "kind": "timer", "confirm": False, "complete": "timer 180", "icon": "⏱️", "badge": "Timer", "subtitle": ""}]
        self.engine.run_results = [RunResult(True, "timer of 3m started: it rings at 12:03:00")]
        self.window.show()
        self.window.input.set("timer")  # (the fake engine finds rows by their title)
        self.window._run_selected()
        self.assertTrue(self.window.visible)
        self.assertEqual(self.window.input.get().strip(), "timer")
        self.assertEqual(self.engine.searches[-1].strip(), "timer")  # it asked for the running timers
        self.assertIn("rings at 12:03:00", self.window.status.cget("text"))

    def test_cancelling_a_row_keeps_the_window_open(self):
        """Checks: Cancelling a row keeps the window open."""
        self.engine.ITEMS = [self.running_row(1000)]
        self.engine.run_results = [RunResult(True, "timer cancelled")]
        self.window.show()
        self.window._run_selected()
        self.assertEqual(self.engine.ran, ["timer-run:1"])
        self.assertTrue(self.window.visible)

    def test_weather_stays_on_screen_and_enter_closes_it(self):
        """Checks: Weather stays on screen and enter closes it."""
        self.engine.ITEMS = [{"id": "cmd:weather", "title": "weather", "kind": "command", "confirm": False, "complete": "", "icon": "🌤️", "badge": "Command", "subtitle": ""}]
        self.engine.run_results = [RunResult(True, "☀️ +21°C")]
        self.window.show()
        self.window.input.set("weather")
        self.window._run_selected()
        self.assertTrue(self.window.visible)
        self.assertIn("+21°C", self.window.detail.content())
        self.window._run_selected()  # Enter again: close, and do NOT run weather a second time
        self.assertFalse(self.window.visible)
        self.assertEqual(self.engine.ran, ["cmd:weather"])
