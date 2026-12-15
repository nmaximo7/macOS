"""myhistory.py: the memory of what you use."""

import json
import unittest

import support
from myhistory import History


class Memory(support.TempDirCase):
    """Tests of "memory" (test_history.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: starts empty; record counts and creates folders; top is sorted most used first; disabled does nothing."""
    def history(self, enabled=True):
        """Return a History in <tmp>/sub/usage.json (the folder does not exist yet).

        Args:
            enabled: False = a disabled history.
        """
        return History(self.tmp / "sub" / "usage.json", enabled)

    def test_starts_empty(self):
        """Checks: Starts empty."""
        self.assertEqual(self.history().counts(), {})

    def test_record_counts_and_creates_folders(self):
        """Checks: Record counts and creates folders."""
        h = self.history()
        self.assertTrue(h.record("app:Obsidian"))
        h.record("app:Obsidian")
        h.record("cmd:shutdown")
        self.assertEqual(h.counts(), {"app:Obsidian": 2, "cmd:shutdown": 1})
        self.assertEqual(json.loads(h.path.read_text())["version"], 1)

    def test_top_is_sorted_most_used_first(self):
        """Checks: Top is sorted most used first."""
        h = self.history()
        for item, times in (("a", 1), ("b", 3), ("c", 3)):
            for _ in range(times):
                h.record(item)
        self.assertEqual(h.top(), [("b", 3), ("c", 3), ("a", 1)])
        self.assertEqual(h.top(1), [("b", 3)])

    def test_disabled_does_nothing(self):
        """Checks: Disabled does nothing."""
        h = self.history(enabled=False)
        self.assertFalse(h.record("x"))
        self.assertFalse(h.path.exists())
        self.assertEqual(h.counts(), {})

    def test_damaged_files_mean_no_history(self):
        """Checks: Damaged files mean no history."""
        h = self.history()
        h.path.parent.mkdir(parents=True)
        cases = [
            ("not json", {}),
            ("[]", {}),
            ('{"counts": 5}', {}),
            ('{"counts": {"a": "x", "b": -1, "c": 2}}', {"c": 2}),  # only valid entries survive
            ("", {}),
        ]
        for text, expected in cases:
            h.path.write_text(text)
            with self.subTest(text=text):
                self.assertEqual(h.counts(), expected)

    def test_a_damaged_file_is_repaired_by_the_next_record(self):
        """Checks: A damaged file is repaired by the next record."""
        h = self.history()
        h.path.parent.mkdir(parents=True)
        h.path.write_text("garbage")
        h.record("a")
        self.assertEqual(h.counts(), {"a": 1})

    def test_unwritable_location_is_ignored(self):
        """Checks: Unwritable location is ignored."""
        blocker = self.tmp / "file"
        blocker.write_text("I am a file, not a folder")
        self.assertFalse(History(blocker / "usage.json").record("a"))  # no exception

    def test_clear(self):
        """Checks: Clear."""
        h = self.history()
        h.record("a")
        h.clear()
        self.assertEqual(h.counts(), {})
        h.clear()  # clearing twice is fine

    def test_no_temporary_file_is_left_behind(self):
        """Checks: No temporary file is left behind."""
        h = self.history()
        h.record("a")
        self.assertEqual([p.name for p in h.path.parent.iterdir()], ["usage.json"])


if __name__ == "__main__":
    unittest.main()
