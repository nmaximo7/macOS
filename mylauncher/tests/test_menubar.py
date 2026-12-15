"""app/mymenubar.py with a FAKE AppKit (the real one only exists on a Mac)."""

import sys
import unittest
from types import SimpleNamespace
from unittest import mock

import support  # noqa: F401
from mymenubar import DEFAULT_ENTRIES, MenuBar, load_appkit


def fake_appkit():
    """Build a fake AppKit namespace (and a log of what happened) so MenuBar can run without a Mac.

    Returns:
        (ns, log): ns is a SimpleNamespace shaped like the object load_appkit() returns (NSObject, NSMenu,
        NSMenuItem, NSStatusBar, NSApplication, objc.super, NSVariableStatusItemLength). log records
        what the code did: log.policy (activation policy set, None if never), log.items (status items
        created) and log.removed (status items removed).

    Note: only the few calls MenuBar makes are faked; nothing is drawn and no click can happen
    (tests call the target's chosen_ method by hand).
    """
    log = SimpleNamespace(policy=None, removed=[], items=[])

    class NSObject:
        """Fake of AppKit's NSObject: the base class MenuBar's click-handler class inherits from.

        Only supports the alloc().init() creation pattern; it has none of the real Objective-C machinery.
        """
        @classmethod
        def alloc(cls):
            """Create a new, empty instance (like Objective-C's +alloc). Returns the instance."""
            return cls()

        def init(self):
            """Finish creation (like Objective-C's -init). Returns self."""
            return self

    class Button:
        """Fake of the status item's button; only remembers the title it was given."""
        title = None

        def setTitle_(self, title):
            """Remember the title text (the real one would show it in the menu bar). Args: title: str."""
            self.title = title

    class StatusItem:
        """Fake of one status-bar item: owns a fake button and the menu set on it.

        Attributes:
            menu: the fake NSMenu given to setMenu_, None before that.
        """
        def __init__(self):
            """Create the fake button and an empty menu slot."""
            self._button, self.menu = Button(), None

        def button(self):
            """Return the fake button (tests read its .title)."""
            return self._button

        def setMenu_(self, menu):
            """Remember the menu the code attached. Args: menu: the fake NSMenu."""
            self.menu = menu

    class Bar:
        """Fake of the system status bar object: creates and removes status items, logging both in `log`."""
        def statusItemWithLength_(self, length):
            """Create a StatusItem, record it in log.items and return it. Args: length: ignored (the real one sets the width)."""
            item = StatusItem()
            log.items.append(item)
            return item

        def removeStatusItem_(self, item):
            """Record that the code removed an item (log.removed). Args: item: the StatusItem to remove."""
            log.removed.append(item)

    class NSStatusBar:
        """Fake of AppKit's NSStatusBar class (only the systemStatusBar() entry point)."""
        @staticmethod
        def systemStatusBar():
            """Return the fake Bar (a new one per call; they all share the same log)."""
            return Bar()

    class NSMenu:
        """Fake of NSMenu: just a list (`entries`) of the items added to it."""
        @classmethod
        def alloc(cls):
            """Create a new, empty menu. Returns the instance."""
            return cls()

        def init(self):
            """Reset `entries` to an empty list. Returns self."""
            self.entries = []
            return self

        def addItem_(self, entry):
            """Append a menu item to `entries`. Args: entry: a fake NSMenuItem."""
            self.entries.append(entry)

    class NSMenuItem:
        """Fake of NSMenuItem: stores the title, action name, key, target and represented value it is given.

        Tests read these attributes to check the menu and call target.chosen_(entry) to simulate a click.
        """
        @classmethod
        def alloc(cls):
            """Create a new, empty item. Returns the instance."""
            return cls()

        def initWithTitle_action_keyEquivalent_(self, title, action, key):
            """Store title, action and key equivalent. Returns self.

            Args:
                title: the text shown in the menu.
                action: selector name, MenuBar uses "chosen:".
                key: keyboard shortcut text (stored, not used).
            """
            self.title, self.action, self.key = title, action, key
            return self

        def setTarget_(self, target):
            """Store the object that should receive the click. Args: target: the handler instance."""
            self.target = target

        def setRepresentedObject_(self, value):
            """Store the word that identifies this entry (e.g. "toggle"). Args: value: any object."""
            self.value = value

        def representedObject(self):
            """Return the value stored by setRepresentedObject_; the click handler reads it to know which entry was chosen."""
            return self.value

    class NSApplication:
        """Fake of NSApplication; only sharedApplication() is supported."""
        @staticmethod
        def sharedApplication():
            """Return a tiny object whose setActivationPolicy_ stores the policy in log.policy (used to check "hide the dock icon")."""
            return SimpleNamespace(setActivationPolicy_=lambda p: setattr(log, "policy", p))

    ns = SimpleNamespace(
        objc=SimpleNamespace(super=super),
        NSApplication=NSApplication, NSMenu=NSMenu, NSMenuItem=NSMenuItem, NSObject=NSObject,
        NSStatusBar=NSStatusBar, NSVariableStatusItemLength=-1,
    )
    return ns, log


class Menu(unittest.TestCase):
    """Tests of "menu" (test_menubar.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: creates an icon with the title and the menu; choosing an entry calls back with its word; dock icon is kept by default and hidden on request; stop removes the icon once."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.ns, self.log = fake_appkit()
        self.chosen = []
        self.bar = MenuBar("⌘", self.chosen.append, appkit=self.ns)

    def test_creates_an_icon_with_the_title_and_the_menu(self):
        """Checks: Creates an icon with the title and the menu."""
        self.bar.start()
        item = self.log.items[0]
        self.assertEqual(item.button().title, "⌘")
        self.assertEqual([e.title for e in item.menu.entries], [text for text, _ in DEFAULT_ENTRIES])
        self.assertEqual({e.action for e in item.menu.entries}, {"chosen:"})

    def test_choosing_an_entry_calls_back_with_its_word(self):
        """Checks: Choosing an entry calls back with its word."""
        self.bar.start()
        entries = self.log.items[0].menu.entries
        for entry in entries:
            entry.target.chosen_(entry)  # what macOS does when you click
        self.assertEqual(self.chosen, ["toggle", "quit"])

    def test_dock_icon_is_kept_by_default_and_hidden_on_request(self):
        """Checks: Dock icon is kept by default and hidden on request."""
        self.bar.start()
        self.assertIsNone(self.log.policy)
        ns, log = fake_appkit()
        MenuBar("⌘", print, hide_dock=True, appkit=ns).start()
        self.assertEqual(log.policy, 1)

    def test_stop_removes_the_icon_once(self):
        """Checks: Stop removes the icon once."""
        self.bar.start()
        self.bar.stop()
        self.bar.stop()
        self.assertEqual(len(self.log.removed), 1)

    def test_stop_before_start_is_harmless(self):
        """Checks: Stop before start is harmless."""
        self.bar.stop()

    def test_custom_entries(self):
        """Checks: Custom entries."""
        bar = MenuBar("x", self.chosen.append, entries=(("Only", "one"),), appkit=self.ns)
        bar.start()
        self.assertEqual([e.title for e in self.log.items[0].menu.entries], ["Only"])


class Loading(unittest.TestCase):
    """Tests of "loading" (test_menubar.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: missing pyobjc gives the fix."""
    def test_missing_pyobjc_gives_the_fix(self):
        """Checks: Missing pyobjc gives the fix."""
        with mock.patch.dict(sys.modules, {"objc": None}):  # None makes "import objc" fail
            with self.assertRaises(RuntimeError) as ctx:
                load_appkit()
        self.assertIn("pyobjc-framework-Cocoa", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
