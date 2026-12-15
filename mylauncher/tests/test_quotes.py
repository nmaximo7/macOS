"""Step 20.51: `ml quotes create/add` (cli/myquotes.py): your fortunes file, no network."""

import dataclasses
import io
import random
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myquotes as Q

FORTUNES = """%
The first principle is that you must not fool yourself and you are the easiest person to fool.
    -- Richard Feynman
%
A theorem about the integral of a vector field is a beautiful proof of nothing.
    -- Somebody Else
%
No author here so it is not a quote for an article at all.
%
Short.
    -- X
%
The computer was born to solve problems that did not exist before.
    -- Anonymous
"""
PAGE = "---\ntitle: Line integral\ncategories: Calculus maths\n---\n# The vector field\nWe compute an integral.\n"


class Base(unittest.TestCase):
    """Base class: temporary fortunes and page files and a config using them.

    setUp builds self.f, self.page and self.cfg. Used by Parsing, Adding, Command.
    """
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.f = self.root / "fortunes"
        self.f.write_text(FORTUNES, encoding="utf-8")
        self.page = self.root / "page.md"
        self.page.write_text(PAGE, encoding="utf-8")
        self.cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), quotes_fortunes=self.f, quotes_site_folder=None)

    def run_cmd(self, **kw):
        """Run `ml quotes` with fakes.

        Args:
            **kw: command-line options replacing the defaults (action "create").

        Returns:
            (exit code, stdout, stderr); the random generator is seeded (1).
        """
        args = types.SimpleNamespace(**{"action": "create", "text": [], "author": "", "count": 0, "topic": None, **kw})
        out, err = io.StringIO(), io.StringIO()
        with redirect_stderr(err):
            code = M.cmd_quotes(args, self.cfg, out=out, rng=random.Random(1))
        return code, out.getvalue(), err.getvalue()


class Parsing(Base):
    """Tests of "parsing" (test_quotes.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: parse and filter; topic and page; page words decide; used in site is excluded."""
    def test_parse_and_filter(self):
        """Checks: Parse and filter."""
        quotes = Q.parse_fortunes(FORTUNES)
        self.assertEqual(len(quotes), 5)
        self.assertEqual(quotes[0].author, "Richard Feynman")
        self.assertEqual([q.author for q in quotes if Q.acceptable(q)], ["Richard Feynman", "Somebody Else", "Anonymous"])

    def test_topic_and_page(self):
        """Checks: Topic and page."""
        self.assertEqual(Q.resolve_topic("tech").name, "technology")
        weights, front = Q.page_profile(self.page)
        self.assertIn("integral", weights)
        self.assertEqual(Q.resolve_topic("auto", front).name, "maths")

    def test_page_words_decide(self):
        """Checks: Page words decide."""
        chosen, _n, topic = Q.propose(self.f, self.page, 1, "auto", None, random.Random(0))
        self.assertEqual(chosen[0].author, "Somebody Else")
        self.assertEqual(topic.name, "maths")

    def test_used_in_site_is_excluded(self):
        """Checks: Used in site is excluded."""
        site = self.root / "content"
        site.mkdir()
        (site / "a.md").write_text("> A theorem about the integral of a vector field is a beautiful proof of nothing.")
        chosen, _n, _t = Q.propose(self.f, self.page, 3, "auto", site, random.Random(0))
        self.assertNotIn("Somebody Else", [q.author for q in chosen])

    def test_errors(self):
        """Checks: Errors."""
        with self.assertRaises(Q.QuotesError):
            Q.propose(self.root / "none", "", 3)
        with self.assertRaises(Q.QuotesError):
            Q.page_profile(self.root / "none.md")


class Adding(Base):
    """Tests of "adding" (test_quotes.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: exact format and default author; author ways and no double separator; no newline at end is fixed; duplicate and bad input."""
    def test_exact_format_and_default_author(self):
        """Checks: Exact format and default author."""
        before = self.f.read_text()
        Q.add_quote(self.f, "A brand new thought that is mine.")
        after = self.f.read_text()
        self.assertTrue(after.startswith(before))
        self.assertEqual(after[len(before):], "%\nA brand new thought that is mine.\n    -- Anonymous\n")

    def test_author_ways_and_no_double_separator(self):
        """Checks: Author ways and no double separator."""
        Q.add_quote(self.f, "Be kind to every person you meet. -- Plato")
        self.assertTrue(self.f.read_text().endswith("%\nBe kind to every person you meet.\n    -- Plato\n"))
        self.f.write_text("%\nOld one here with an author.\n    -- A\n%\n")
        Q.add_quote(self.f, "Another quote for the file.", "Bob")
        self.assertTrue(self.f.read_text().endswith("    -- A\n%\nAnother quote for the file.\n    -- Bob\n"))

    def test_no_newline_at_end_is_fixed(self):
        """Checks: No newline at end is fixed."""
        self.f.write_text("%\nOld one here with an author.\n    -- A")
        Q.add_quote(self.f, "Second quote for the file.")
        self.assertIn("    -- A\n%\nSecond", self.f.read_text())

    def test_duplicate_and_bad_input(self):
        """Checks: Duplicate and bad input."""
        with self.assertRaises(Q.QuotesError):
            Q.add_quote(self.f, "the computer was BORN to solve problems that did not exist before")
        with self.assertRaises(Q.QuotesError):
            Q.add_quote(self.f, "   ")
        with self.assertRaises(Q.QuotesError):
            Q.add_quote(self.f, "one\n%\ntwo")

    def test_new_file_and_folder(self):
        """Checks: New file and folder."""
        new = self.root / "sub" / "fortunes"
        Q.add_quote(new, "First line of a new file.")
        self.assertEqual(new.read_text(), "%\nFirst line of a new file.\n    -- Anonymous\n")
        folder = self.root / "dir"
        folder.mkdir()
        Q.add_quote(folder, "Quote in a folder somewhere.")
        self.assertTrue((folder / "mine").exists())


class Command(Base):
    """Tests of "command" (test_quotes.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: create prints and writes nothing; create without page; add and duplicate; missing file create."""
    def test_create_prints_and_writes_nothing(self):
        """Checks: Create prints and writes nothing."""
        before = self.f.read_text()
        code, out, _ = self.run_cmd(text=[str(self.page)], count=2)
        self.assertEqual(code, 0)
        self.assertIn("Somebody Else", out)
        self.assertIn("-- ", out)
        self.assertEqual(self.f.read_text(), before)

    def test_create_without_page(self):
        """Checks: Create without page."""
        code, out, _ = self.run_cmd()
        self.assertEqual(code, 0)
        self.assertIn("(general)", out)

    def test_add_and_duplicate(self):
        """Checks: Add and duplicate."""
        code, out, _ = self.run_cmd(action="add", text=["Fresh", "words", "of", "mine", "--", "Me"])
        self.assertEqual(code, 0)
        self.assertIn("Fresh words of mine", self.f.read_text())
        code, _o, err = self.run_cmd(action="add", text=["Fresh words of mine"])
        self.assertEqual(code, 1)
        self.assertIn("already", err)

    def test_missing_file_create(self):
        """Checks: Missing file create."""
        self.f.unlink()
        code, _o, err = self.run_cmd()
        self.assertEqual(code, 1)
        self.assertIn("not found", err)

    def test_launcher_rows(self):
        """Checks: Launcher rows."""
        self.assertEqual([i.id for i in M.quotes_items(self.cfg, "")], ["ai:quotes_create", "info:quotes_add"])
        rows = M.quotes_items(self.cfg, "add My new thought")
        self.assertEqual(rows[0].id, "ai:quotes_add")
        self.assertIn("quotes", rows[0].target)
        self.assertEqual(M.quotes_items(self.cfg, "create /x/page.md")[0].id, "ai:quotes_create")

    def test_config(self):
        """Checks: Config."""
        self.assertEqual(M.load_config(support.REAL_CONFIG).quotes_count, 3)


if __name__ == "__main__":
    unittest.main()
