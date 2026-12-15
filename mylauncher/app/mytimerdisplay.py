"""The timer on the screen: a BIG clock in the last seconds, and confetti when the time is up.

Two Cocoa panels (PyObjC), like the toast: borderless, on top of everything, on every Space, and click-through
(you can keep working under them). Tk windows do not show when the launcher window is hidden, so Tk is not used.

TimerDisplay is the small brain (no Cocoa): once a second it gets the list of running timers and decides
  * show / update / close the big clock (only while the soonest timer has <= big_clock_seconds left),
  * confetti + "Time is up" when a timer that was about to ring is gone (a cancelled timer disappears too, but long before 0).
The panels are made by two factory functions that the tests replace, so the logic is tested without a Mac.

GUIDED TOUR: a BRAIN (TimerDisplay) and two BODIES (ClockPanel, ConfettiPanel), joined by two FACTORIES (make_clock, make_confetti).
  TimerDisplay.update     the brain; app calls it every second with the list of running timers. It decides: finished? show the clock? close it?
  ClockPanel              a big rounded Cocoa panel with a 150-point monospaced label; show(text) changes the digits, close() hides it.
  ConfettiPanel           a full-screen transparent panel with a CAEmitterLayer: a Core Animation object that spawns many small coloured rectangles that fall.
  make_clock / make_confetti    try to build the panel; return None on any problem. The brain treats None as "no picture": the menu bar and the notification still work.
The pattern is THE SAME as the toast (chapter 15): logic with no Mac code, panels behind injected factories, a fake in the tests.
HOW DOES THE BRAIN KNOW A TIMER RANG, when the timer's file is simply gone? `last` remembers {timer id: seconds left} from the previous second. A timer that was in
`last` and is not in `current` has vanished. If it had <= FINISH_WINDOW + 1 (4) seconds left at its last sighting, it RANG; if it had much more, somebody CANCELLED it.
A guess based on the last sighting, but a good one: the cancel and the ring leave the same trace (the file is deleted), only the remaining time tells them apart.
`celebrate` shows 00:00:00, starts confetti, and uses `after` twice: at 2.5 s stop emitting (paper already in the air keeps falling), at 9 s clean up.
`after` is a parameter, root.after in the app and a recording fake in tests (the same idea as `sleep` elsewhere).
Try it on a Mac:   python3 app/mylauncher_app.py --timer-test      (6 seconds, then the big clock, then confetti)
"""
from __future__ import annotations

import math
import random
import sys

import mytimer
from mytheme import hex_to_rgb

_WARNED: set = set()  # the failures already printed (see make_clock)
FINISH_WINDOW = 3  # a timer that vanishes with <= 3 s left has rung; any other disappearance is a cancel
COLORS = ((1.0, 0.27, 0.35), (1.0, 0.8, 0.1), (0.2, 0.8, 0.4), (0.2, 0.6, 1.0), (0.7, 0.4, 1.0), (1.0, 0.55, 0.1))


class ClockPanel:
    """A big rounded clock in the middle of the screen (a Cocoa panel)."""

    def __init__(self, theme):
        """Create the panel and its label (150 pt monospaced digits, centred on the main screen, above other windows).

        Args:
            theme: the `Theme` (the text colour is used).

        Raises:
            ImportError or Cocoa errors when PyObjC/AppKit is missing (make_clock catches them).
        """
        import AppKit as ak
        self.ak = ak
        self.label = ak.NSTextField.labelWithString_("00:00:00")
        self.label.setFont_(ak.NSFont.monospacedDigitSystemFontOfSize_weight_(150, ak.NSFontWeightBold))
        self.label.setTextColor_(ak.NSColor.colorWithSRGBRed_green_blue_alpha_(*hex_to_rgb(theme.text), 1))
        self.label.setAlignment_(ak.NSTextAlignmentCenter)
        self.label.sizeToFit()
        pad = 50
        width, height = self.label.frame().size.width + 2 * pad, self.label.frame().size.height + 2 * pad
        screen = ak.NSScreen.mainScreen().frame()
        rect = ak.NSMakeRect(screen.origin.x + (screen.size.width - width) / 2, screen.origin.y + (screen.size.height - height) / 2, width, height)
        self.panel = ak.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(rect, 0, ak.NSBackingStoreBuffered, False)
        self.panel.setLevel_(ak.NSStatusWindowLevel)
        self.panel.setOpaque_(False)
        self.panel.setHasShadow_(True)
        self.panel.setIgnoresMouseEvents_(True)
        self.panel.setReleasedWhenClosed_(False)
        self.panel.setCollectionBehavior_((1 << 0) | (1 << 8))
        self.panel.setBackgroundColor_(ak.NSColor.colorWithSRGBRed_green_blue_alpha_(*hex_to_rgb(theme.input_background), 0.94))
        self.panel.contentView().setWantsLayer_(True)
        self.panel.contentView().layer().setCornerRadius_(40)
        self.label.setFrameOrigin_(ak.NSMakePoint(pad, pad))
        self.panel.contentView().addSubview_(self.label)
        self.panel.orderFrontRegardless()

    def show(self, text: str) -> None:
        """Show the text on the clock (and make the panel visible)."""
        self.label.setStringValue_(text)

    def close(self) -> None:
        """Hide the panel."""
        self.panel.orderOut_(None)


class ConfettiPanel:
    """A full-screen, click-through panel with a CAEmitterLayer: coloured paper falls from the top edge."""

    def __init__(self):
        """Create the full-screen transparent panel and start the emitter.

        Raises:
            ImportError or Cocoa errors when AppKit/Quartz is missing (make_confetti catches them).
        """
        import AppKit as ak
        import Quartz as q
        screen = ak.NSScreen.mainScreen().frame()
        self.panel = ak.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(screen, 0, ak.NSBackingStoreBuffered, False)
        self.panel.setLevel_(ak.NSStatusWindowLevel + 1)
        self.panel.setOpaque_(False)
        self.panel.setBackgroundColor_(ak.NSColor.clearColor())
        self.panel.setHasShadow_(False)
        self.panel.setIgnoresMouseEvents_(True)
        self.panel.setReleasedWhenClosed_(False)
        self.panel.setCollectionBehavior_((1 << 0) | (1 << 8))
        view = self.panel.contentView()
        view.setWantsLayer_(True)
        self.emitter = q.CAEmitterLayer.layer()
        self.emitter.setFrame_(view.bounds())
        self.emitter.setEmitterPosition_((screen.size.width / 2, screen.size.height + 20))
        self.emitter.setEmitterSize_((screen.size.width, 1))
        self.emitter.setEmitterShape_(q.kCAEmitterLayerLine)
        cells = []
        for r, g, b in COLORS:
            image = ak.NSImage.alloc().initWithSize_((14, 9))
            image.lockFocus()
            ak.NSColor.colorWithSRGBRed_green_blue_alpha_(r, g, b, 1).setFill()
            ak.NSBezierPath.fillRect_(((0, 0), (14, 9)))
            image.unlockFocus()
            cg = image.CGImageForProposedRect_context_hints_(None, None, None)[0]
            cell = q.CAEmitterCell.emitterCell()
            cell.setContents_(cg)
            cell.setBirthRate_(40)
            cell.setLifetime_(7)
            cell.setVelocity_(-260)  # towards the bottom (the layer's y axis points up)
            cell.setVelocityRange_(120)
            cell.setEmissionRange_(math.pi / 3)
            cell.setEmissionLongitude_(math.pi / 2)
            cell.setYAcceleration_(-120)
            cell.setSpin_(3)
            cell.setSpinRange_(6)
            cell.setScale_(1.4)
            cell.setScaleRange_(0.8)
            cells.append(cell)
        self.emitter.setEmitterCells_(cells)
        view.layer().addSublayer_(self.emitter)
        self.panel.orderFrontRegardless()

    def stop_emitting(self) -> None:
        """Stop creating new confetti; the pieces already in the air keep falling."""
        self.emitter.setBirthRate_(0)  # the paper already in the air keeps falling

    def close(self) -> None:
        """Remove the confetti panel."""
        self.panel.orderOut_(None)


def make_clock(theme):
    """Create the big clock, or None when it cannot be made.

    Args:
        theme: the `Theme`.

    Returns:
        A `ClockPanel`, or None (not macOS, or PyObjC missing). The reason is printed once per kind of error, not every second.
    """
    if sys.platform != "darwin":
        return None
    try:
        return ClockPanel(theme)
    except Exception as error:  # no PyObjC / API change: the menu bar and the notification still work
        # Said ONCE per kind of error: update() asks for the clock again every second while it is wanted, and the same line four times (seen on a real Mac, where
        # Homebrew's python has no AppKit) only hides the useful part: start the launcher with the project's venv (`mlapp`).
        if str(error) not in _WARNED:
            _WARNED.add(str(error))
            print(f"[timer] big clock failed ({error}); is this the project's virtual environment? (`mlapp` uses it)", file=sys.stderr, flush=True)
        return None


def make_confetti():
    """Create the confetti, or None when it cannot be made (not macOS, or PyObjC missing; the reason is printed)."""
    if sys.platform != "darwin":
        return None
    try:
        return ConfettiPanel()
    except Exception as error:
        print(f"[timer] confetti failed ({error})", file=sys.stderr, flush=True)
        return None


class TimerDisplay:
    """Shows the big clock in the last seconds of timers and confetti when one ends.

    How to use: `TimerDisplay(config, theme, after)`; call `update(timers, now)` every second with `mytimer.running(...)`. The factories are
    parameters so tests pass fakes. `after(ms, fn)` is Tk's root.after.
    """
    def __init__(self, config, theme, after, clock_factory=make_clock, confetti_factory=make_confetti):
        """after(milliseconds, function): the Tk root.after (or a fake in the tests)."""
        self.config, self.theme, self.after = config, theme, after
        self.clock_factory, self.confetti_factory = clock_factory, confetti_factory
        self.clock = None
        self.last = {}  # timer id -> last remaining seconds we saw
        self.messages = []  # for the log / tests
        self._celebrating = False

    def update(self, timers: list, now: float) -> None:
        """Called every second with mytimer.running(...)."""
        # A dict comprehension: {id: remaining seconds} of the timers that exist NOW. `finished` is a list of ids seen before and gone now with little time left.
        current = {t["id"]: t["remaining"] for t in timers}
        finished = [i for i, left in self.last.items() if i not in current and left <= FINISH_WINDOW + 1]
        self.last = current
        if finished and self.config.timer_confetti:
            self.celebrate()
            return
        # mytimer.running returns timers sorted by time left, so [0] is the soonest. The big clock appears only in the last `big_clock_seconds` seconds.
        soonest = timers[0] if timers else None
        if (self.config.timer_big_clock and soonest is not None and soonest["remaining"] <= self.config.timer_big_clock_seconds):
            self._show_clock(mytimer.clock(max(0, soonest["remaining"])))
        elif self.clock is not None and not self._celebrating:
            self._close_clock()

    def _show_clock(self, text: str) -> None:
        """Show `text` on the big clock, creating the clock the first time; does nothing when no clock can be made."""
        if self.clock is None:
            self.clock = self.clock_factory(self.theme)
            if self.clock is None:
                return
        self.clock.show(text)

    def _close_clock(self) -> None:
        """Close the big clock if it is open."""
        if self.clock is not None:
            self.clock.close()
            self.clock = None

    def celebrate(self) -> None:
        """Time is up: 00:00:00 for a few seconds and confetti all over the screen."""
        self._celebrating = True
        self._show_clock(mytimer.clock(0))
        confetti = self.confetti_factory()
        self.messages.append("confetti")

        # Two small closures (they see `confetti` of the enclosing method), scheduled with `after`. Each tests `is not None`: the confetti factory may have failed.
        def stop_emitting():
            """Timer callback: stop creating new confetti."""
            if confetti is not None:
                confetti.stop_emitting()

        def finish():
            """Timer callback at the end of the celebration: remove the confetti and the clock, and allow the next celebration."""
            if confetti is not None:
                confetti.close()
            self._close_clock()
            self._celebrating = False

        self.after(2500, stop_emitting)
        self.after(9000, finish)
