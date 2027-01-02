"""Step 20.75: `ml fix-front-matter` (cli/myfixfm.py). Fake pages and a fake Ollama in temporary folders only.

Run alone:  cd tests && python3 -m unittest test_fixfm
"""

import json
import tempfile
import types
import unittest
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myassistant
import myfixfm as F

PAGE = """---
title: "Windows tips"
keywords: old, bad
author: Me
# a comment
weight:
description: "Keep me"
---
# Heading

Some text about windows and how to use it.
"""


class Pieces(unittest.TestCase):
    """The small functions."""

    def test_split_and_render_roundtrip(self):
        """Checks: split_page + parse_blocks + render give the page back byte for byte."""
        front, rest = F.split_page(PAGE)
        self.assertEqual(F.render(F.parse_blocks(front), rest), PAGE)
        self.assertIsNone(F.split_page("no front matter\n"))
        self.assertIsNone(F.split_page("+++\ntitle = 'x'\n+++\n"))

    def test_set_field_replaces_and_inserts_in_the_usual_order(self):
        """Checks: an existing field is replaced in place; a missing language goes right after keywords."""
        front, rest = F.split_page(PAGE)
        blocks = F.parse_blocks(front)
        F.set_field(blocks, "keywords", "keywords: a, b")
        F.set_field(blocks, "language", "language: en")
        F.set_field(blocks, "weight", "weight: 5")
        text = F.render(blocks, rest)
        self.assertLess(text.index("keywords: a, b"), text.index("language: en"))
        self.assertLess(text.index("language: en"), text.index("author: Me"))
        self.assertLess(text.index("weight: 5"), text.index("description:"))
        self.assertIn("# a comment", text)
        self.assertNotIn("old, bad", text)

    def test_block_list_values_are_replaced_whole(self):
        """Checks: a keywords field written as a '- item' list is replaced by ONE line, not left half there."""
        page = "---\ntitle: T\nkeywords:\n  - a\n  - b\nweight: 3\n---\nbody\n"
        front, rest = F.split_page(page)
        blocks = F.parse_blocks(front)
        self.assertEqual(F.block_value(blocks, "keywords"), "a, b")
        F.set_field(blocks, "keywords", "keywords: x, y")
        self.assertEqual(F.render(blocks, rest), "---\ntitle: T\nkeywords: x, y\nweight: 3\n---\nbody\n")

    def test_weight_is_random_looking_but_stable(self):
        """Checks: 1..1000, the same for the same path, different for different paths."""
        values = {F.weight_for(f"content/p{n}.md") for n in range(50)}
        self.assertTrue(all(1 <= v <= 1000 for v in values))
        self.assertGreater(len(values), 30)
        self.assertEqual(F.weight_for("content/a.md"), F.weight_for("content/a.md"))

    def test_clean_keywords_and_scalar(self):
        """Checks: lowercase, no duplicates, macOS kept, limit, quoting of unsafe text."""
        self.assertEqual(F.clean_keywords(["Python", "python", "macOS", "a: b", "#tag"], 20), "python, macOS, a b, tag")
        self.assertEqual(F.clean_keywords("x, y, z", 2), "x, y")
        self.assertEqual(F.scalar("a, b"), "a, b")
        self.assertEqual(F.scalar("yes"), '"yes"')

    def test_parse_answer(self):
        """Checks: JSON inside text, a bad language falls back to a word count, no keywords is an error."""
        good = F.parse_answer('Here: {"language": "es", "keywords": ["uno", "dos"]}', "x", 20)
        self.assertEqual(good, {"language": "es", "keywords": "uno, dos"})
        guessed = F.parse_answer('{"language": "th", "keywords": ["a"]}', "el perro de la casa y el gato", 20)
        self.assertEqual(guessed["language"], "es")
        for bad in ("no json", '{"language": "en", "keywords": []}'):
            with self.assertRaises(ValueError):
                F.parse_answer(bad, "x", 20)

    def test_long_code_is_shortened_for_the_model(self):
        """Checks: only the first 6 lines of a code block go to the model."""
        body = "text\n```python\n" + "\n".join(f"line{n}" for n in range(50)) + "\n```\nend"
        short = F.shorten_code(body)
        self.assertIn("line5", short)
        self.assertNotIn("line6", short)
        self.assertIn("end", short)


class Site(unittest.TestCase):
    """A fake site with three pages and a fake Ollama."""

    def setUp(self):
        """root/content with an English page, a Spanish page lacking everything, and a TOML page."""
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "site"
        (self.root / "content" / "software").mkdir(parents=True)
        self.page = self.root / "content" / "software" / "windows.md"
        self.page.write_text(PAGE, encoding="utf-8")
        self.es = self.root / "content" / "software" / "hola.md"
        self.es.write_text("---\ntitle: Hola\nlanguage: th\n---\nEl perro de la casa.\n", encoding="utf-8")
        (self.root / "content" / "software" / "toml.md").write_text("+++\ntitle = 'x'\n+++\nbody\n", encoding="utf-8")
        self.calls = []

    def ask(self, prompt):
        """A fake model: Spanish when the page says 'perro', else English."""
        self.calls.append(prompt)
        spanish = "perro" in prompt
        return json.dumps({"language": "es" if spanish else "en", "keywords": ["clave uno", "Clave dos"] if spanish else ["windows", "tips", "Windows"]})

    def options(self, **kw):
        """Options of myfixfm.run."""
        base = dict(paths=[], apply=False, list_only=False, limit=0, only=(), max_keywords=20, weight_top=1000, model="m",
                    report=str(self.tmp / "report.md"), backup=str(self.tmp / "backup"), cache=str(self.tmp / "cache.json"))
        base.update(kw)
        return base

    def run_it(self, **kw):
        """Run and return (exit code, printed text)."""
        lines = []
        return F.run(None, self.root, self.options(**kw), self.ask, out=lines.append), "\n".join(lines)

    def test_a_menu_page_is_described_by_the_titles_of_its_section(self):
        """An `_index.md` with no text gets the titles of its folder's pages (and of the sub-folders' index pages) in the question; a long page does not."""
        (self.root / "content" / "software" / "_index.md").write_text("---\ntitle: Software\n---\n", encoding="utf-8")
        (self.root / "content" / "software" / "sub").mkdir()
        (self.root / "content" / "software" / "sub" / "_index.md").write_text("---\ntitle: Sub section\n---\n", encoding="utf-8")
        (self.root / "content" / "software" / "long.md").write_text("---\ntitle: Long\n---\n" + "A long article about windows. " * 30, encoding="utf-8")
        pages, _ = F.scan(self.root)
        by = {p["rel"]: p for p in pages}
        menu = by["content/software/_index.md"]["material"]
        self.assertIn("PAGES IN THIS SECTION", menu)
        self.assertIn("- Windows tips", menu)
        self.assertIn("- Sub section", menu)
        self.assertNotIn("PAGES IN THIS SECTION", by["content/software/long.md"]["material"])

    def test_list_only_never_asks_the_model(self):
        """Checks: --list names the missing fields, skips TOML pages in the count, asks nothing."""
        code, text = self.run_it(list_only=True)
        self.assertEqual(code, 0)
        self.assertIn("2 page(s) with YAML front matter", text)
        self.assertIn("1 skipped", text)
        self.assertIn("content/software/hola.md: missing keywords, weight", text)
        self.assertEqual(self.calls, [])

    def test_preview_writes_only_the_report_and_cache(self):
        """Checks: nothing in the pages changes; the report shows before/after; the cache exists."""
        code, text = self.run_it()
        self.assertEqual(code, 0)
        self.assertEqual(self.page.read_text(encoding="utf-8"), PAGE)
        report = (self.tmp / "report.md").read_text(encoding="utf-8")
        self.assertIn("windows, tips", report)
        self.assertIn("content/software/toml.md: no YAML front matter", report)
        self.assertTrue((self.tmp / "cache.json").is_file())
        self.assertIn("Looks right?", text)

    def test_apply_rewrites_front_matter_only_and_backs_up(self):
        """Checks: keywords, language and weight are set; title, author, comment, description and the article are untouched; the original is backed up."""
        code, text = self.run_it(apply=True)
        self.assertEqual(code, 0)
        written = self.page.read_text(encoding="utf-8")
        self.assertIn("keywords: windows, tips", written)
        self.assertIn("language: en", written)
        self.assertRegex(written, r"weight: \d+\n")
        self.assertNotIn("weight:\n", written)
        for kept in ('title: "Windows tips"', "author: Me", "# a comment", 'description: "Keep me"', "# Heading\n\nSome text about windows"):
            self.assertIn(kept, written)
        self.assertEqual((self.tmp / "backup" / "content" / "software" / "windows.md").read_text(encoding="utf-8"), PAGE)
        spanish = self.es.read_text(encoding="utf-8")
        self.assertIn("language: es", spanish)
        self.assertNotIn("language: th", spanish)
        self.assertIn("keywords: clave uno, clave dos", spanish)
        self.assertEqual(spanish.count("language:"), 1)

    def test_apply_after_a_preview_does_not_ask_again_and_gives_the_same_weight(self):
        """Checks: the second run uses the cache; the weight written equals the one previewed; a third run changes nothing."""
        self.run_it()
        asked = len(self.calls)
        self.run_it(apply=True)
        self.assertEqual(len(self.calls), asked)
        weight = F.weight_for("content/software/windows.md")
        self.assertIn(f"weight: {weight}\n", self.page.read_text(encoding="utf-8"))
        code, text = self.run_it(apply=True)
        self.assertIn("0 page(s) change", text)

    def test_featured_image_gives_the_default_picture_only_to_pages_without_one(self):
        """Checks: --only featured_image asks no model, fills only a missing/empty featured_image, keeps others, and is refused when the picture file does not exist."""
        self.page.write_text(PAGE.replace("weight:", "featured_image: /x/mine.jpg\nweight:"), encoding="utf-8")
        code, text = self.run_it(only=("featured_image",), apply=True)
        self.assertEqual(code, 2)
        self.assertIn("is not in", text)
        picture = self.root / "static" / "maths" / "images" / "multiverseai.jpg"
        picture.parent.mkdir(parents=True)
        picture.write_bytes(b"x")
        code, text = self.run_it(only=("featured_image",), apply=True)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.calls, [])
        self.assertIn("featured_image: /x/mine.jpg", self.page.read_text(encoding="utf-8"))
        self.assertIn("featured_image: /maths/images/multiverseai.jpg", self.es.read_text(encoding="utf-8"))
        self.assertNotIn("keywords", self.es.read_text(encoding="utf-8"))

    def test_only_weight_needs_no_model(self):
        """Checks: --only weight fills the weights and never calls the model."""
        self.run_it(apply=True, only=("weight",))
        self.assertEqual(self.calls, [])
        self.assertRegex(self.page.read_text(encoding="utf-8"), r"weight: \d+\n")
        self.assertNotIn("language: en", self.page.read_text(encoding="utf-8"))

    def test_limit_and_a_stopped_run(self):
        """Checks: --limit 1 asks once and counts the rest; Ctrl+C keeps what was answered."""
        code, text = self.run_it(limit=1)
        self.assertEqual(len(self.calls), 1)
        self.assertIn("1 left for a later run", text)
        count = []

        def interrupted(prompt):
            """First answer fine, then Ctrl+C."""
            count.append(1)
            if len(count) == 2:
                raise KeyboardInterrupt
            return self.ask(prompt)

        (self.tmp / "cache.json").unlink()
        lines = []
        self.assertEqual(F.run(None, self.root, self.options(), interrupted, out=lines.append), 1)
        self.assertEqual(len(json.loads((self.tmp / "cache.json").read_text(encoding="utf-8"))), 1)

    def test_three_failures_stop_the_run(self):
        """Checks: a model that always fails is asked 3 times at most."""
        for n in range(4):
            (self.root / "content" / f"x{n}.md").write_text(f"---\ntitle: x{n}\n---\nbody {n}\n", encoding="utf-8")
        calls = []

        def broken(prompt):
            """A model that fails."""
            calls.append(1)
            raise myassistant.AssistantError("down")

        lines = []
        self.assertEqual(F.run(None, self.root, self.options(), broken, out=lines.append), 1)
        self.assertEqual(len(calls), 3)

    def test_a_page_edited_after_the_scan_is_not_written(self):
        """Checks: safe_write refuses when the page differs from what was read."""
        pages, _ = F.scan(self.root)
        self.page.write_text(PAGE + "edited\n", encoding="utf-8")
        page = [p for p in pages if p["rel"].endswith("windows.md")][0]
        page["new"] = {"language": "en"}
        import myfixalt
        self.assertIn("changed since", myfixalt.safe_write(page["page"], page["text"], F.new_text(page), self.root, self.tmp / "b"))


class Command(Site):
    """cmd_fix_front_matter and the launcher rows."""

    def setUp(self):
        """The site plus a configuration."""
        super().setUp()
        import dataclasses
        import myconfig
        base = myconfig.parse_config(support.good_config(), Path("x"))
        self.config = dataclasses.replace(base, paths={"macos": str(self.tmp), "mypython": str(self.tmp / "none")})

    def args(self, **kw):
        """Parsed arguments of `ml fix-front-matter`."""
        base = dict(paths=[], apply=False, list=True, limit=0, only="keywords,language,weight", max_keywords=20, weight_max=1000, model="", root=str(self.root),
                    report=str(self.tmp / "r.md"), backup=str(self.tmp / "b"), cache=str(self.tmp / "c.json"), toolkit="")
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_list_with_an_explicit_root(self):
        """Checks: --root skips the toolkit and --list exits 0."""
        self.assertEqual(M.cmd_fix_front_matter(self.args(), self.config), 0)

    def test_a_bad_only_exits_2(self):
        """Checks: an unknown field in --only is refused."""
        self.assertEqual(M.cmd_fix_front_matter(self.args(only="title"), self.config), 2)

    def test_the_model_is_the_text_model_and_no_picture_is_sent(self):
        """Checks: the question goes to Ollama with ollama.model (or --model) and without images."""
        seen = []
        original = M.myassistant.quiet_generate
        M.myassistant.quiet_generate = lambda config, body, *a: seen.append(body) or '{"language": "en", "keywords": ["a"]}'
        try:
            self.assertEqual(M.cmd_fix_front_matter(self.args(list=False, model="gemma"), self.config), 0)
        finally:
            M.myassistant.quiet_generate = original
        self.assertEqual(seen[0]["model"], "gemma")
        self.assertNotIn("images", seen[0])

    def test_missing_toolkit_without_root_exits_2(self):
        """Checks: no --root and no toolkit -> exit 2."""
        self.assertEqual(M.cmd_fix_front_matter(self.args(root=""), self.config), 2)

    def test_launcher_rows(self):
        """Checks: `fix front` / `fix-front-matter` give 3 rows; only the last applies."""
        rows = M.tool_items(self.config, "fix_front", "")
        self.assertEqual(len(rows), 3)
        self.assertNotIn("--apply", rows[0].target + rows[1].target)
        self.assertIn("--apply", rows[2].target)
        self.assertEqual(M.normalize_query("fix front matter").strip(), "fix_front")
        self.assertEqual(M.normalize_query("fix-front").strip(), "fix_front")


if __name__ == "__main__":
    unittest.main()
