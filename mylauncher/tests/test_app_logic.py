"""app/: everything of the window that does NOT need a screen (state, engine client, hotkey)."""

import json
import subprocess
import unittest
from types import SimpleNamespace

import support  # noqa: F401  (puts cli/ and app/ on the import path)
from myengine import Engine, EngineError, RunResult
from myhotkey import HotkeyListener, HotkeyMatcher, describe, normalise, permission_report, watch_keys
from mystate import LauncherState

ANSWER = {
    "query": "s",
    "completion": "shutdown",
    "results": [{"id": "cmd:shutdown", "title": "Shutdown", "confirm": True}, {"id": "app:Safari", "title": "Run Safari", "confirm": False}],
}


class State(unittest.TestCase):
    """Tests of "state" (test_app_logic.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: starts on the best match; move wraps around; new answer resets the selection; empty state is safe."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.state = LauncherState()
        self.state.set_answer(ANSWER)

    def test_starts_on_the_best_match(self):
        """Checks: Starts on the best match."""
        self.assertEqual(self.state.current["id"], "cmd:shutdown")

    def test_move_wraps_around(self):
        """Checks: Move wraps around."""
        self.state.move(+1)
        self.assertEqual(self.state.current["id"], "app:Safari")
        self.state.move(+1)
        self.assertEqual(self.state.selected, 0)
        self.state.move(-1)
        self.assertEqual(self.state.selected, 1)

    def test_new_answer_resets_the_selection(self):
        """Checks: New answer resets the selection."""
        self.state.move(+1)
        self.state.set_answer(ANSWER)
        self.assertEqual(self.state.selected, 0)

    def test_empty_state_is_safe(self):
        """Checks: Empty state is safe."""
        self.state.clear()
        self.state.move(+1)
        self.assertIsNone(self.state.current)

    def test_tab_text(self):
        """Checks: Tab text."""
        self.assertEqual(self.state.tab_text("s"), "shutdown")
        self.state.clear()
        self.assertEqual(self.state.tab_text("qqq"), "qqq")


class FakeProcess:
    """Remembers the command it was given and answers with prepared output."""

    def __init__(self, stdout="", stderr="", error=None):
        """Store what the fake should answer.

        Args:
            stdout: text returned as the process output (default "").
            stderr: text returned as the error output (default "").
            error: an exception object to raise instead of answering (default None = no error).
        """
        self.calls, self.stdout, self.stderr, self.error = [], stdout, stderr, error

    def __call__(self, command, **kwargs):
        """Act like subprocess.run: record the command and return the prepared answer (this is the Engine's `runner`).

        Args:
            command: the argv list that would have been run; appended to self.calls.
            **kwargs: ignored (capture_output, timeout ...).

        Returns:
            SimpleNamespace(stdout, stderr, returncode=0). The return code is always 0: failures are simulated with `error`.

        Raises:
            The `error` given to the constructor, if any.
        """
        self.calls.append(command)
        if self.error:
            raise self.error
        return SimpleNamespace(stdout=self.stdout, stderr=self.stderr, returncode=0)


class EngineClient(unittest.TestCase):
    """Tests of "engine client" (test_app_logic.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: search builds the command and reads json; option looking text stays text; empty text searches everything; engine error is reported."""
    def engine(self, process, config=None):
        """Build an Engine that runs the fake process instead of the real CLI.

        Args:
            process: a FakeProcess (used as the runner).
            config: config file path passed to the Engine, or None.

        Returns:
            Engine using python "PY" and script "SCRIPT" (fake names; nothing is executed).
        """
        return Engine(config_path=config, runner=process, python="PY", script="SCRIPT")

    def test_search_builds_the_command_and_reads_json(self):
        """Checks: Search builds the command and reads json."""
        process = FakeProcess(json.dumps(ANSWER))
        answer = self.engine(process, config="/c.json").search("obs")
        self.assertEqual(process.calls[0], ["PY", "SCRIPT", "search", "--json", "--config", "/c.json", "--", "obs"])
        self.assertEqual(answer["completion"], "shutdown")

    def test_option_looking_text_stays_text(self):
        """Checks: Option looking text stays text."""
        process = FakeProcess(json.dumps(ANSWER))
        self.engine(process).search("--help")
        self.assertEqual(process.calls[0][-2:], ["--", "--help"])

    def test_empty_text_searches_everything(self):
        """Checks: Empty text searches everything."""
        process = FakeProcess(json.dumps(ANSWER))
        self.engine(process).search("   ")
        self.assertEqual(process.calls[0], ["PY", "SCRIPT", "search", "--json"])

    def test_engine_error_is_reported(self):
        """Checks: Engine error is reported."""
        with self.assertRaises(EngineError):
            self.engine(FakeProcess(json.dumps({"error": "bad config"}))).search("x")

    def test_garbage_output(self):
        """Checks: Garbage output."""
        with self.assertRaises(EngineError) as ctx:
            self.engine(FakeProcess("Traceback...", stderr="ValueError: boom")).search("x")
        self.assertIn("boom", str(ctx.exception))

    def test_cannot_start_or_too_slow(self):
        """Checks: Cannot start or too slow."""
        for error in (FileNotFoundError("PY"), subprocess.TimeoutExpired("PY", 15)):
            with self.subTest(error=type(error).__name__), self.assertRaises(EngineError):
                self.engine(FakeProcess(error=error)).search("x")

    def test_run_always_passes_yes_and_id(self):
        """Checks: Run always passes yes and id."""
        process = FakeProcess(json.dumps({"item": {}, "result": {"ok": True, "message": "done"}}))
        self.assertEqual(self.engine(process).run("app:Safari"), RunResult(True, "done", False))
        self.assertEqual(process.calls[0], ["PY", "SCRIPT", "run", "--json", "--id", "app:Safari", "--yes"])

    def test_run_passes_the_typed_text_and_force(self):
        """Checks: Run passes the typed text and force."""
        process = FakeProcess(json.dumps({"item": {}, "result": {"ok": True, "message": "done"}}))
        self.engine(process).run("link:yt", "yt -lofi", force=True)
        # "--text=..." is ONE argument, so text that starts with "-" cannot be mistaken for an option.
        self.assertEqual(process.calls[0][3:], ["--json", "--id", "link:yt", "--yes", "--text=yt -lofi", "--force"])

    def test_run_failure_and_needs_force(self):
        """Checks: Run failure and needs force."""
        self.assertEqual(self.engine(FakeProcess(json.dumps({"error": "no item"}))).run("x"), RunResult(False, "no item"))
        answer = {"item": {}, "result": {"ok": False, "message": "frozen", "needs_force": True}}
        self.assertEqual(self.engine(FakeProcess(json.dumps(answer))).run("kill:X", "kill x"), RunResult(False, "frozen", True))


class Key:
    """A fake pynput key: special keys have a .name (Key.cmd), letters have a .char."""

    def __init__(self, name=None, char=None):
        """Store the key's attributes. Args: name: for special keys such as "cmd" or "tab" (default None). char: for letters such as "d" (default None)."""
        self.name, self.char = name, char


CMD, CMD_R, SHIFT, ALT, TAB = Key("cmd"), Key("cmd_r"), Key("shift"), Key("alt"), Key("tab")
D, UPPER_D = Key(char="d"), Key(char="D")


class Hotkey(unittest.TestCase):
    """Tests of "hotkey" (test_app_logic.py): 13 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: describe; normalise; fires on the combination; the exact sequence seen on the real mac."""
    def matcher(self, modifiers=("command",), key="d"):
        """Create a HotkeyMatcher whose callback just records a fire.

        Args:
            modifiers: modifier names, default ("command",).
            key: the letter key, default "d".

        Returns:
            The HotkeyMatcher. Side effect: resets self.fired to [] (one 1 is appended for every time the hotkey fires).
        """
        self.fired = []
        return HotkeyMatcher(modifiers, key, lambda: self.fired.append(1))

    def test_describe(self):
        """Checks: Describe."""
        self.assertEqual(describe(("command",), "d"), "command+d")

    def test_normalise(self):
        """Checks: Normalise."""
        self.assertEqual(normalise(CMD), ("modifier", "command"))
        self.assertEqual(normalise(CMD_R), ("modifier", "command"))  # right Command counts too
        self.assertEqual(normalise(Key("alt_gr")), ("modifier", "option"))
        self.assertEqual(normalise(Key("ctrl_l")), ("modifier", "control"))
        self.assertEqual(normalise(UPPER_D), ("key", "d"))
        self.assertIsNone(normalise(TAB))
        self.assertIsNone(normalise(Key()))

    def test_fires_on_the_combination(self):
        """Checks: Fires on the combination."""
        m = self.matcher()
        m.press(CMD)
        m.press(D)
        self.assertEqual(self.fired, [1])

    def test_the_exact_sequence_seen_on_the_real_mac(self):
        # --keys printed: cmd pressed, d pressed, cmd released, d released
        """Checks: The exact sequence seen on the real mac."""
        m = self.matcher()
        for action, key in (("p", CMD), ("p", D), ("r", CMD), ("r", D)):
            (m.press if action == "p" else m.release)(key)
        self.assertEqual(self.fired, [1])

    def test_the_letter_alone_does_nothing(self):
        """Checks: The letter alone does nothing."""
        m = self.matcher()
        m.press(D)
        self.assertEqual(self.fired, [])

    def test_extra_modifiers_do_not_fire(self):
        """Checks: Extra modifiers do not fire."""
        m = self.matcher()
        m.press(CMD)
        m.press(SHIFT)
        m.press(UPPER_D)  # Command+Shift+D is another shortcut
        self.assertEqual(self.fired, [])

    def test_several_modifiers_in_any_order(self):
        """Checks: Several modifiers in any order."""
        m = self.matcher(("command", "shift"))
        m.press(SHIFT)
        m.press(CMD)
        m.press(UPPER_D)
        self.assertEqual(self.fired, [1])

    def test_holding_the_key_fires_once_and_again_after_release(self):
        """Checks: Holding the key fires once and again after release."""
        m = self.matcher()
        m.press(CMD)
        m.press(D)
        m.press(D)  # auto-repeat
        self.assertEqual(self.fired, [1])
        m.release(D)
        m.press(D)  # pressed again, Command still down
        self.assertEqual(self.fired, [1, 1])

    def test_releasing_the_modifier_disarms(self):
        """Checks: Releasing the modifier disarms."""
        m = self.matcher()
        m.press(CMD)
        m.release(CMD)
        m.press(D)
        self.assertEqual(self.fired, [])

    def test_unrelated_keys_are_ignored(self):
        """Checks: Unrelated keys are ignored."""
        m = self.matcher()
        m.press(CMD)
        m.press(TAB)  # Command+Tab: switching apps
        m.release(TAB)
        self.assertEqual(self.fired, [])

    def test_listener_connects_pynput_to_the_matcher_and_stops(self):
        """Checks: Listener connects pynput to the matcher and stops."""
        made = {}

        class FakeListener:
            """Fake pynput Listener (callbacks style): remembers the callbacks and whether start/stop were called.

            It listens to no real keyboard; the test calls made["press"] / made["release"] itself.
            """
            def __init__(self, on_press, on_release):
                """Save the callbacks in the shared `made` dict (key "press", "release", "obj").

                Args:
                    on_press: function called with a key when it is pressed.
                    on_release: function called with a key when it is released.
                """
                made["press"], made["release"], made["obj"] = on_press, on_release, self
                self.started = self.stopped = False

            def start(self):
                """Record that start() was called (self.started = True)."""
                self.started = True

            def stop(self):
                """Record that stop() was called (self.stopped = True)."""
                self.stopped = True

        pressed = []
        listener = HotkeyListener(("command",), "d", lambda: pressed.append(1), factory=FakeListener)
        listener.start()
        self.assertTrue(made["obj"].started)
        made["press"](CMD)
        made["press"](D)  # "type" the keys through pynput's callbacks
        self.assertEqual(pressed, [1])
        listener.stop()
        self.assertTrue(made["obj"].stopped)
        listener.stop()  # stopping twice is harmless

    def test_default_listener_is_our_own_quartz_tap_not_pynput(self):
        """pynput's Listener can kill Python on recent macOS: the default must not touch it (here: no Quartz, so a clear error)."""
        import sys
        from unittest import mock

        with mock.patch.dict(sys.modules, {"pynput": None, "Quartz": None}):
            with self.assertRaises(RuntimeError) as ctx:
                HotkeyListener(("command",), "d", lambda: None).start()
        self.assertIn("Quartz", str(ctx.exception))  # Step 20.15: the missing library is NAMED (it used to say "keyboard tap ... permission?")

    def test_tap_switched_off_by_macos_is_switched_on_again(self):
        """Checks: Tap switched off by macos is switched on again."""
        import sys
        from unittest import mock
        from myhotkey import QuartzTap

        seen = []
        fake = mock.MagicMock()
        tap = QuartzTap(lambda t, e: seen.append(t) or e)
        tap._tap = "tap"
        captured = {}
        fake.CGEventTapCreate.side_effect = lambda *a: captured.setdefault("cb", a[4]) and "tap"
        fake.CFRunLoopRun.side_effect = lambda: captured["cb"](None, 0xFFFFFFFE, "ev", None)
        with mock.patch.dict(sys.modules, {"Quartz": fake}):
            tap._ready = __import__("threading").Event()
            tap._run()
        fake.CGEventTapEnable.assert_called_with("tap", True)
        self.assertEqual(seen, [0xFFFFFFFE])


class TapStopSafety(unittest.TestCase):
    """Tests of "tap stop safety" (test_app_logic.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the crash of 2026-11-17 12:28: CGEventTapEnable(None, True) is a segfault."""
    def test_a_disabled_event_after_stop_never_touches_a_cleared_tap(self):
        """The crash of 2026-11-17 12:28: CGEventTapEnable(None, True) is a segfault."""
        import sys, threading
        from unittest import mock
        from myhotkey import QuartzTap

        fake = mock.MagicMock()
        captured = {}
        fake.CGEventTapCreate.side_effect = lambda *a: captured.setdefault("cb", a[4]) and "tap"
        tap = QuartzTap(lambda t, e: e)

        def run_loop():
            """Replacement for the macOS run loop: stop the tap, then deliver two "tap disabled" events to its callback.

            This reproduces the order that once crashed the app (disabled event arriving after stop()). The assertions after it
            check that the tap was never re-enabled with None.
            """
            tap.stop()  # stop() arrives while macOS still delivers events
            captured["cb"](None, 0xFFFFFFFE, "ev", None)
            captured["cb"](None, 0xFFFFFFFF, "ev", None)

        fake.CFRunLoopRun.side_effect = run_loop
        with mock.patch.dict(sys.modules, {"Quartz": fake}):
            tap._ready = threading.Event()
            tap._run()
        for call in fake.CGEventTapEnable.call_args_list:
            self.assertIsNotNone(call.args[0])
        self.assertNotIn(mock.call("tap", True), fake.CGEventTapEnable.call_args_list[1:])  # not re-enabled after stop


class Swallow(unittest.TestCase):
    """The hotkey is taken away from the application in front (so Ghostty does not split/open a tab)."""

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.fired = []
        self.events = {"down_d": ({"command"}, "d", False), "repeat_d": ({"command"}, "d", True), "up_d": ({"command"}, "d", False),
                       "down_shift_d": ({"command", "shift"}, "d", False), "down_x": ({"command"}, "x", False), "plain_d": (set(), "d", False)}
        self.listener = HotkeyListener(("command",), "d", lambda: self.fired.append(1), swallow=True, reader=lambda event: self.events[event])

    def test_the_hotkey_is_swallowed_and_fires_once(self):
        """Checks: The hotkey is swallowed and fires once."""
        self.assertIsNone(self.listener.intercept(10, "down_d"))
        self.assertEqual(self.fired, [1])

    def test_autorepeat_is_swallowed_but_does_not_fire_again(self):
        """Checks: Autorepeat is swallowed but does not fire again."""
        self.listener.intercept(10, "down_d")
        self.assertIsNone(self.listener.intercept(10, "repeat_d"))
        self.assertEqual(self.fired, [1])

    def test_key_up_of_a_swallowed_key_is_swallowed_and_rearms(self):
        """Checks: Key up of a swallowed key is swallowed and rearms."""
        self.listener.intercept(10, "down_d")
        self.assertIsNone(self.listener.intercept(11, "up_d"))
        self.listener.intercept(10, "down_d")
        self.assertEqual(self.fired, [1, 1])

    def test_other_keys_pass_through(self):
        """Checks: Other keys pass through."""
        for event in ("down_shift_d", "down_x", "plain_d"):  # other modifiers, other key, no modifier
            with self.subTest(event=event):
                self.assertEqual(self.listener.intercept(10, event), event)
        self.assertEqual(self.listener.intercept(11, "plain_d"), "plain_d")  # an unrelated key-up
        self.assertEqual(self.listener.intercept(12, "down_d"), "down_d")  # modifier-change events are never touched
        self.assertEqual(self.fired, [])

    def test_a_bug_in_the_reader_lets_the_event_through(self):
        """Checks: A bug in the reader lets the event through."""
        def boom(event):
            """Fake event reader that always fails, to prove intercept() lets the event through. Args: event: ignored. Raises: ValueError."""
            raise ValueError("x")

        listener = HotkeyListener(("command",), "d", lambda: None, swallow=True, reader=boom)
        self.assertEqual(listener.intercept(10, "e"), "e")

    def test_pynput_callbacks_and_intercept_do_not_double_fire(self):
        """Checks: Pynput callbacks and intercept do not double fire."""
        self.listener.matcher.press(CMD)
        self.listener.intercept(10, "down_d")
        self.listener.matcher.press(D)  # in case pynput reports the same press as well
        self.assertEqual(self.fired, [1])

    def test_start_passes_darwin_intercept_and_reports_it(self):
        """Checks: Start passes darwin intercept and reports it."""
        seen = {}

        class FakeListener:
            """Fake listener that records the keyword arguments it was created with (e.g. darwin_intercept) in `seen`."""
            def __init__(self, **kwargs):
                """Record the options. Args: **kwargs: the listener options (copied into the test's `seen` dict)."""
                seen.update(kwargs)

            def start(self):
                """Pretend to start; does nothing."""
                pass

        self.listener._factory = FakeListener
        self.listener.start()
        self.assertEqual(seen["darwin_intercept"], self.listener.intercept)
        self.assertTrue(self.listener.swallowing)

    def test_old_pynput_without_darwin_intercept_still_works(self):
        """Checks: Old pynput without darwin intercept still works."""
        class OldListener:
            """Fake of an OLD pynput Listener whose constructor only accepts on_press and on_release (no darwin_intercept).

            Creating it with darwin_intercept would raise TypeError, which is what the test uses to check the fallback.
            """
            def __init__(self, on_press, on_release):
                """Accept the two callbacks and ignore them. Args: on_press, on_release: callbacks (unused)."""
                pass

            def start(self):
                """Pretend to start; does nothing."""
                pass

        self.listener._factory = OldListener
        self.listener.start()
        self.assertFalse(self.listener.swallowing)

    def test_without_swallow_nothing_is_passed(self):
        """Checks: Without swallow nothing is passed."""
        seen = {}

        class FakeListener:
            """Fake listener that records the keyword arguments it was created with, so the test can check what was NOT passed."""
            def __init__(self, **kwargs):
                """Record the options. Args: **kwargs: the listener options (copied into the test's `seen` dict)."""
                seen.update(kwargs)

            def start(self):
                """Pretend to start; does nothing."""
                pass

        HotkeyListener(("command",), "d", lambda: None, factory=FakeListener).start()
        self.assertNotIn("darwin_intercept", seen)


class Diagnostics(unittest.TestCase):
    """Tests of "diagnostics" (test_app_logic.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: not a mac reports nothing; report on a mac; failing checks do not crash; watch keys prints presses and releases."""
    def test_not_a_mac_reports_nothing(self):
        """Checks: Not a mac reports nothing."""
        self.assertEqual(permission_report(platform="linux"), [])

    def test_report_on_a_mac(self):
        """Checks: Report on a mac."""
        report = permission_report("darwin", accessibility=lambda: True, monitoring=lambda: 0)
        self.assertEqual([s for s, _ in report], ["✔", "✔"])
        report = permission_report("darwin", accessibility=lambda: False, monitoring=lambda: 1)
        self.assertEqual([s for s, _ in report], ["✘", "✘"])
        self.assertIn("NOT granted", report[0][1])
        self.assertIn("not asked", permission_report("darwin", lambda: True, lambda: 2)[1][1])

    def test_failing_checks_do_not_crash(self):
        """Checks: Failing checks do not crash."""
        def boom():
            """Fake permission check that always fails. Raises: OSError("no such framework"), like a missing macOS framework."""
            raise OSError("no such framework")

        self.assertEqual([s for s, _ in permission_report("darwin", boom, boom)], ["!", "!"])

    def test_watch_keys_prints_presses_and_releases(self):
        """Checks: Watch keys prints presses and releases."""
        lines = []

        class FakeListener:
            """Fake pynput Listener for watch_keys: stores the two callbacks and whether it was started."""
            def __init__(self, on_press, on_release):
                """Store the callbacks. Args: on_press: called with a key on press. on_release: called with a key on release."""
                self.on_press, self.on_release, self.started = on_press, on_release, False

            def start(self):
                """Record that start() was called (self.started = True)."""
                self.started = True

        listener = watch_keys(printer=lines.append, factory=FakeListener)
        self.assertTrue(listener.started)
        listener.on_press("KEY_A")
        listener.on_release("KEY_A")
        self.assertEqual(lines, ["pressed   'KEY_A'", "released  'KEY_A'"])


if __name__ == "__main__":
    unittest.main()


class Scrolling(unittest.TestCase):
    """Tests of "scrolling" (test_app_logic.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: mode and highlight come from the answer; only the rows that fit are visible; moving down scrolls the least possible; moving up scrolls back."""
    def state(self, count, rows=3):
        """Create a LauncherState with `count` fake results (ids "0", "1" ...), mode "run" and highlight 3.

        Args:
            count: how many results the fake answer holds.
            rows: how many rows fit on screen (default 3).

        Returns:
            The LauncherState.
        """
        state = LauncherState(rows=rows)
        state.set_answer({"results": [{"id": str(i)} for i in range(count)], "mode": "run", "highlight": 3})
        return state

    def test_mode_and_highlight_come_from_the_answer(self):
        """Checks: Mode and highlight come from the answer."""
        state = self.state(1)
        self.assertEqual((state.mode, state.highlight), ("run", 3))
        state.clear()
        self.assertEqual((state.mode, state.highlight), ("normal", 0))

    def test_only_the_rows_that_fit_are_visible(self):
        """Checks: Only the rows that fit are visible."""
        state = self.state(10)
        self.assertEqual([r["id"] for r in state.visible], ["0", "1", "2"])

    def test_moving_down_scrolls_the_least_possible(self):
        """Checks: Moving down scrolls the least possible."""
        state = self.state(10)
        for _ in range(3):
            state.move(+1)
        self.assertEqual((state.selected, state.top, state.visible_selected), (3, 1, 2))

    def test_moving_up_scrolls_back(self):
        """Checks: Moving up scrolls back."""
        state = self.state(10)
        for _ in range(4):
            state.move(+1)
        for _ in range(4):
            state.move(-1)
        self.assertEqual((state.selected, state.top), (0, 0))

    def test_wrapping_around_scrolls_to_the_end_and_to_the_start(self):
        """Checks: Wrapping around scrolls to the end and to the start."""
        state = self.state(10)
        state.move(-1)  # from the first to the last
        self.assertEqual((state.selected, state.top), (9, 7))
        state.move(+1)
        self.assertEqual((state.selected, state.top), (0, 0))

    def test_clicking_a_visible_row(self):
        """Checks: Clicking a visible row."""
        state = self.state(10)
        state.move(+1), state.move(+1), state.move(+1)
        state.select_visible(0)
        self.assertEqual(state.current["id"], "1")
        state.select_visible(99)  # outside: ignored
        self.assertEqual(state.current["id"], "1")


class Theme(unittest.TestCase):
    """Tests of "theme" (test_app_logic.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: shorten; row texts give the subtitle the room that is left; mode labels."""
    def test_shorten(self):
        """Checks: Shorten."""
        from mytheme import shorten

        self.assertEqual(shorten("short", 10), "short")
        self.assertEqual(shorten("a  long\ntext here", 8), "a long…")
        self.assertEqual(shorten("anything", 1), "")
        self.assertEqual(shorten("", 5), "")

    def test_row_texts_give_the_subtitle_the_room_that_is_left(self):
        """Checks: Row texts give the subtitle the room that is left."""
        from mytheme import row_texts

        icon, title, subtitle, badge = row_texts({"icon": "🚀", "title": "Run X", "subtitle": "z" * 100, "badge": "Application"}, 40)
        self.assertEqual((icon, title, badge), ("🚀", "Run X", "Application"))
        self.assertEqual(len(subtitle), 40 - 5 - 11 - 6)
        self.assertTrue(subtitle.endswith("…"))

    def test_mode_labels(self):
        """Checks: Mode labels."""
        from mytheme import mode_label

        self.assertEqual(mode_label("kill"), "💀 Close an app")
        self.assertEqual(mode_label("normal"), "")


class Chrome(unittest.TestCase):
    """mychrome.apply_style with a pretend AppKit: we check WHAT it asks Cocoa to do."""

    class Button:
        """Fake window button (the red/yellow/green dots); only remembers whether it was hidden."""
        def __init__(self):
            """Create the button, not hidden."""
            self.hidden = False

        def setHidden_(self, value):
            """Record the hidden flag (what Cocoa's setHidden_ would receive). Args: value: bool."""
            self.hidden = value

    class Window:
        """Fake NSWindow: has a title, three buttons, and records every setXxx call made on it in `calls`."""
        def __init__(self, title, buttons):
            """Store the window data.

            Args:
                title: the window title text.
                buttons: dict or list indexed by the button kind (what standardWindowButton_ receives).
            """
            self._title, self.buttons, self.calls = title, buttons, []

        def title(self):
            """Return the window title (the code finds OUR window by this)."""
            return self._title

        def standardWindowButton_(self, which):
            """Return the fake button for the given kind. Args: which: index/key into the buttons given to the constructor."""
            return self.buttons[which]

        def __getattr__(self, name):
            """Accept any `setSomething(value)` call and record (name, value) in self.calls; other missing attributes raise AttributeError.

            This is how the tests check what the code asked Cocoa to change without implementing every NSWindow method.
            """
            if name.startswith("set"):
                return lambda value: self.calls.append((name, value))
            raise AttributeError(name)

    def appkit(self, windows):
        """Build a fake AppKit module (NSApp, NSColor) for apply_style.

        Args:
            windows: list of fake windows that NSApp.windows() should return.

        Returns:
            A class with attributes NSApp and NSColor, used where the real AppKit would be passed.
        """
        class NSColor:
            """Fake NSColor class; only the colour constructor used by mychrome."""
            @staticmethod
            def colorWithSRGBRed_green_blue_alpha_(r, g, b, a):
                """Return a tuple ("color", r, g, b, a) with r, g, b rounded to 2 decimals instead of a real NSColor."""
                return ("color", round(r, 2), round(g, 2), round(b, 2), a)

        class NSApp:
            """Fake NSApp object; only windows() exists."""
            @staticmethod
            def windows():
                """Return the list of windows given to appkit()."""
                return windows

        return type("FakeAppKit", (), {"NSApp": NSApp, "NSColor": NSColor})

    def test_hides_the_three_buttons_and_the_title(self):
        """Checks: Hides the three buttons and the title."""
        from mychrome import apply_style

        buttons = [self.Button() for _ in range(3)]
        window = self.Window("mylauncher", buttons)
        other = self.Window("other", [self.Button() for _ in range(3)])
        logged = []
        self.assertTrue(apply_style("mylauncher", "#1c1c1f", self.appkit([other, window]), logged.append))
        self.assertTrue(all(b.hidden for b in buttons))
        self.assertFalse(any(b.hidden for b in other.buttons))  # only OUR window
        names = dict(window.calls)
        self.assertEqual(names["setTitleVisibility_"], 1)
        self.assertTrue(names["setTitlebarAppearsTransparent_"])
        self.assertTrue(names["setMovableByWindowBackground_"])
        self.assertEqual(names["setBackgroundColor_"][0], "color")
        self.assertEqual(logged, [])

    def test_no_such_window_or_a_failure_keeps_the_normal_window(self):
        """Checks: No such window or a failure keeps the normal window."""
        from mychrome import apply_style

        logged = []
        self.assertFalse(apply_style("mylauncher", "#000000", self.appkit([]), logged.append))
        self.assertIn("no window called", logged[0])

        class Broken(self.Window):
            """A window whose setTitleVisibility_ fails, to show that a Cocoa error is logged and apply_style returns False."""
            def setTitleVisibility_(self, value):
                """Always fail. Args: value: ignored. Raises: RuntimeError("objc error")."""
                raise RuntimeError("objc error")

        logged.clear()
        self.assertFalse(apply_style("mylauncher", "#000000", self.appkit([Broken("mylauncher", [None] * 3)]), logged.append))
        self.assertIn("objc error", logged[0])

    def test_missing_pyobjc_is_explained(self):
        """Checks: Missing pyobjc is explained."""
        import sys
        from unittest import mock
        from mychrome import apply_style

        logged = []
        with mock.patch.dict(sys.modules, {"AppKit": None}):
            self.assertFalse(apply_style("x", "#000000", None, logged.append))
        self.assertIn("pyobjc", logged[0])

    def test_hex_to_rgb(self):
        """Checks: Hex to rgb."""
        from mychrome import hex_to_rgb

        self.assertEqual(hex_to_rgb("#ff0000"), (1.0, 0.0, 0.0))
