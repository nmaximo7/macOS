"""Step 20.69: `ml fix-alt` (cli/myfixalt.py). Fake pages and a fake Ollama in temporary folders only.

Run alone:  cd tests && python3 -m unittest test_fixalt
"""

import dataclasses
import tempfile
import types
import unittest
from pathlib import Path

import support
import mylauncher as M
import myassistant
import myconfig
import myfixalt as F

PAGE = """---
title: "Oral hygiene"
---
Intro ![](/img/a.jpg) and ![Los5B2C4.jpg](/img/b.jpg) and ![A good sentence](/img/c.jpg).
<img src="/img/d.jpg">
<img src="/img/e.jpg" alt="photo 2">
{{< figure src="/img/f.jpg" >}}
```
![](/img/code.jpg)
```
Inline `![](/img/inline.jpg)` stays.
![remote](https://example.org/x.png)
"""


class Scanning(unittest.TestCase):
    """Finding the pictures that need an alt text."""

    def test_weak_reasons(self):
        """Checks: missing, file name (with/without extension, other separators), generic word, and a good alt."""
        self.assertEqual(F.weak_reason("", "a.jpg"), "missing")
        self.assertEqual(F.weak_reason("los5b2c4", "/x/Los5B2C4.jpg"), "same as the file name")
        self.assertEqual(F.weak_reason("The_Hymn_1", "/x/other.jpg"), "looks like a file name")
        self.assertEqual(F.weak_reason("Cauchy Integral Formula", "/x/CauchyIntegralFormula.jpg"), "")
        self.assertEqual(F.weak_reason("Treblo", "https://treblo.com/"), "")
        self.assertEqual(F.weak_reason("something.png", "/x/y.jpg"), "looks like a file name")
        self.assertEqual(F.weak_reason("Photo 12", "/x/y.jpg"), "generic word")
        self.assertEqual(F.weak_reason("A fox in the snow", "/x/fox.jpg"), "")

    def test_scan_text_finds_the_three_kinds_and_skips_code(self):
        """Checks: markdown, html and figure are found; good alt, code block, inline code are not; lines are right."""
        items = F.scan_text(PAGE)
        sources = [i["src"] for i in items]
        self.assertEqual(sources[:5], ["/img/a.jpg", "/img/b.jpg", "/img/d.jpg", "/img/e.jpg", "/img/f.jpg"])
        self.assertNotIn("/img/c.jpg", sources)
        self.assertNotIn("/img/code.jpg", sources)
        self.assertNotIn("/img/inline.jpg", sources)
        self.assertEqual(items[0]["line"], 4)

    def test_masking_keeps_the_length(self):
        """Checks: positions found in the masked text are valid in the real text."""
        self.assertEqual(len(F.mask_code(PAGE)), len(PAGE))

    def test_front_value(self):
        """Checks: title and lang are read without quotes; absent = ''."""
        self.assertEqual(F.front_value(PAGE, "title"), "Oral hygiene")
        self.assertEqual(F.front_value(PAGE, "lang"), "")

    def test_language_choice(self):
        """Checks: --language wins, then lang:, then .es.md, else English."""
        self.assertEqual(F.language_of("content/a.md", PAGE, "es"), "Spanish")
        self.assertEqual(F.language_of("content/a.md", "---\nlang: es\n---\n", "auto"), "Spanish")
        self.assertEqual(F.language_of("content/a.es.md", PAGE, "auto"), "Spanish")
        self.assertEqual(F.language_of("content/a.md", PAGE, "auto"), "English")
        self.assertEqual(F.language_of("content/selfhelpes/a.md", PAGE, "auto", True), "Spanish")


class Answers(unittest.TestCase):
    """Cleaning what the model says and rewriting the pictures."""

    def test_clean_answer(self):
        """Checks: think block, prefix, quotes, brackets and 'Image of' are removed; the text is cut at a word end; empty stays empty."""
        self.assertEqual(F.clean_answer('<think>hm</think>\nAlt text: "An image of a [grey] fox"\nmore'), "A grey fox")
        self.assertEqual(F.clean_answer("word " * 60, 20), "Word word word word")
        self.assertEqual(F.clean_answer("   "), "")

    def test_clean_answer_never_ends_on_a_dangling_word(self):
        """Checks: a cut like '... depicting a glowing celestial with a' loses its dangling words."""
        self.assertEqual(F.clean_answer("A man standing in a field of corn with the", 200), "A man standing in a field of corn")

    def test_apply_alt_for_each_kind(self):
        """Checks: markdown alt replaced (title kept); html alt replaced or added; figure alt added."""
        self.assertEqual(F.apply_alt('![x.jpg](/a.jpg "T")', "markdown", "A fox"), '![A fox](/a.jpg "T")')
        self.assertEqual(F.apply_alt('<img src="/a.jpg" alt="photo 2">', "html", "A fox"), '<img src="/a.jpg" alt="A fox">')
        self.assertEqual(F.apply_alt('<img src="/a.jpg">', "html", "A fox"), '<img alt="A fox" src="/a.jpg">')
        self.assertEqual(F.apply_alt('{{< figure src="/a.jpg" >}}', "figure", "A fox"), '{{< figure alt="A fox" src="/a.jpg" >}}')

    def test_new_text_rewrites_only_the_items_with_a_new_alt(self):
        """Checks: items with `new` are rewritten, the rest (and the code block) stays byte for byte."""
        items = F.scan_text(PAGE)
        for item in items:
            item["new"] = "NEW" if item["src"] in ("/img/a.jpg", "/img/d.jpg") else ""
        text = F.new_text(PAGE, items)
        self.assertIn("![NEW](/img/a.jpg)", text)
        self.assertIn('<img alt="NEW" src="/img/d.jpg">', text)
        self.assertIn("![Los5B2C4.jpg](/img/b.jpg)", text)
        self.assertIn("```\n![](/img/code.jpg)\n```", text)


class Site(unittest.TestCase):
    """A fake site folder with pages and pictures."""

    def setUp(self):
        """root/content/selfhelp/oral.md with pictures in root/static/img."""
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "site"
        (self.root / "content" / "selfhelp").mkdir(parents=True)
        (self.root / "static" / "img").mkdir(parents=True)
        for name in "abdef":
            (self.root / "static" / "img" / f"{name}.jpg").write_bytes(b"jpg-" + name.encode())
        self.page = self.root / "content" / "selfhelp" / "oral.md"
        self.page.write_text(PAGE, encoding="utf-8")
        self.calls = []

    def ask(self, image, prompt):
        """A fake Ollama: the answer depends on the picture name; records the calls."""
        self.calls.append((Path(image).name, prompt))
        return f'"Description of {Path(image).stem}"'

    def options(self, **kw):
        """The options of myfixalt.run."""
        base = dict(paths=[], apply=False, list_only=False, limit=0, max_chars=125, language="auto", model="m", report=str(self.tmp / "report.md"),
                    backup=str(self.tmp / "backup"), cache=str(self.tmp / "cache.json"))
        base.update(kw)
        return base

    def run_it(self, **kw):
        """Run myfixalt.run and return (exit code, printed lines)."""
        lines = []
        code = F.run(None, self.root, self.options(**kw), self.ask, out=lines.append)
        return code, "\n".join(lines)

    def test_resolve_image(self):
        """Checks: found in static/, remote and missing pictures explained."""
        self.assertEqual(F.resolve_image(self.root, self.page, "/img/a.jpg")[0], self.root / "static" / "img" / "a.jpg")
        self.assertIn("another site", F.resolve_image(self.root, self.page, "https://x.org/a.png")[1])
        self.assertIn("not found", F.resolve_image(self.root, self.page, "/img/nope.jpg")[1])

    def test_list_only_never_asks_the_model(self):
        """Checks: --list prints the pictures and the model is not called."""
        code, text = self.run_it(list_only=True)
        self.assertEqual(code, 0)
        self.assertIn("content/selfhelp/oral.md:4", text)
        self.assertEqual(self.calls, [])

    def test_preview_writes_nothing_but_the_report_and_the_cache(self):
        """Checks: before/after shown, the page is untouched, the report and the cache exist."""
        code, text = self.run_it()
        self.assertEqual(code, 0)
        self.assertIn("after:  Description of a", text)
        self.assertEqual(self.page.read_text(encoding="utf-8"), PAGE)
        self.assertIn("Description of a", (self.tmp / "report.md").read_text(encoding="utf-8"))
        self.assertTrue((self.tmp / "cache.json").is_file())

    def test_spanish_twin_folders(self):
        """Checks: `selfhelpes` next to `selfhelp` is Spanish; a folder without an English twin is not."""
        (self.root / "content" / "selfhelpes").mkdir()
        (self.root / "content" / "yes").mkdir()
        self.assertEqual(F.spanish_folders(self.root), {"selfhelpes"})

    def test_a_limited_run_shows_only_what_it_described(self):
        """Checks: with --limit 1 the pictures still waiting are counted, not printed."""
        code, text = self.run_it(limit=1)
        self.assertIn("waiting for a later run", text)
        self.assertEqual(text.count("before:"), 1 + text.count("not described:"))

    def test_the_cache_ignores_answers_of_an_older_prompt(self):
        """Checks: the cache key carries the prompt version."""
        image = self.root / "static" / "img" / "a.jpg"
        self.assertTrue(F.cache_key(image, "m", "English", 125).endswith(f"|p{F.PROMPT_VERSION}"))

    def test_limit_and_the_cache(self):
        """Checks: --limit 2 asks twice; the next run asks only for the rest; apply after a full preview asks nothing."""
        self.run_it(limit=2)
        self.assertEqual(len(self.calls), 2)
        self.run_it()
        self.assertEqual(len(self.calls), 5)
        self.run_it(apply=True)
        self.assertEqual(len(self.calls), 5)

    def test_apply_rewrites_and_backs_up(self):
        """Checks: --apply rewrites the page, the original is in the backup folder, the picture list is complete."""
        code, text = self.run_it(apply=True)
        self.assertEqual(code, 0)
        written = self.page.read_text(encoding="utf-8")
        self.assertIn("![Description of a](/img/a.jpg)", written)
        self.assertIn('alt="Description of f"', written)
        self.assertIn("![remote](https://example.org/x.png)", written)
        self.assertEqual((self.tmp / "backup" / "content" / "selfhelp" / "oral.md").read_text(encoding="utf-8"), PAGE)
        self.assertEqual([i["src"] for i in F.scan_text(written)], [])

    def test_a_page_changed_after_the_scan_is_not_written(self):
        """Checks: if the page differs from what was scanned, nothing is written."""
        pages = F.scan(self.root)
        self.page.write_text(PAGE + "\nedited\n", encoding="utf-8")
        for item in pages[0]["items"]:
            item["new"] = "X"
        self.assertIn("changed since", F.apply_page(pages[0], self.root, self.tmp / "backup"))
        self.assertTrue(self.page.read_text(encoding="utf-8").endswith("edited\n"))

    def test_three_failures_in_a_row_stop_the_run(self):
        """Checks: a model that always fails is asked 3 times, not once per picture."""
        def broken(image, prompt):
            """A model that fails."""
            self.calls.append(image)
            raise myassistant.AssistantError("no vision")

        lines = []
        code = F.run(None, self.root, self.options(), broken, out=lines.append)
        self.assertEqual(code, 1)
        self.assertEqual(len(self.calls), 3)
        self.assertIn("stopping", "\n".join(lines))

    def test_only_chooses_the_kinds_of_problem(self):
        """Checks: --only missing keeps the pictures with no alt (3 here: a, d, f); remote pictures are never listed."""
        code, text = self.run_it(list_only=True, only=["missing"])
        self.assertIn("3 picture(s)", text)
        self.assertNotIn("example.org", text)

    def test_only_short_replaces_every_alt_of_three_words_or_fewer(self):
        """Checks: --only short also lists the good-looking short alts; an alt of 4+ words is kept."""
        (self.root / "content" / "two.md").write_text("![Cauchy Integral Formula](/img/a.jpg)\n![A long enough sentence here](/img/b.jpg)\n", encoding="utf-8")
        code, text = self.run_it(list_only=True, only=["short"])
        self.assertIn("content/two.md:1", text)
        self.assertNotIn("content/two.md:2", text)
        self.assertIn("short alt text", text)

    def test_a_stopped_run_keeps_what_it_already_described(self):
        """Checks: Ctrl+C on the 3rd picture saves the first two; the next run asks only for the rest."""
        count = []

        def interrupted(image, prompt):
            """A model that answers twice, then the user presses Ctrl+C."""
            count.append(image)
            if len(count) == 3:
                raise KeyboardInterrupt
            return "A picture"

        lines = []
        self.assertEqual(F.run(None, self.root, self.options(), interrupted, out=lines.append), 1)
        self.assertEqual(len(F.load_cache(self.tmp / "cache.json")), 2)
        self.assertIn("continues from there", "\n".join(lines))
        self.run_it()
        self.assertEqual(len(self.calls), 3)

    def test_filter_words_select_pages(self):
        """Checks: a word that matches no page path finds nothing."""
        code, text = self.run_it(paths=["nothing-here"])
        self.assertIn("Nothing to do", text)

    def test_find_root(self):
        """Checks: the toolkit's answer is read; a failure is explained."""
        good = lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="/x/site\n", stderr="")  # noqa: E731
        bad = lambda *a, **k: types.SimpleNamespace(returncode=1, stdout="", stderr="ImportError: nope")  # noqa: E731
        self.assertEqual(F.find_root(self.tmp, self.tmp / "py", good), (Path("/x/site"), ""))
        self.assertIn("ImportError", F.find_root(self.tmp, self.tmp / "py", bad)[1])


class Command(Site):
    """`ml fix-alt` through cmd_fix_alt and the launcher rows."""

    def setUp(self):
        """The site plus a configuration."""
        super().setUp()
        base = myconfig.parse_config(support.good_config(), Path("x"))
        self.config = dataclasses.replace(base, paths={"macos": str(self.tmp), "mypython": str(self.tmp / "none")})

    def args(self, **kw):
        """The parsed arguments of `ml fix-alt`."""
        base = dict(paths=[], apply=False, list=True, limit=0, only="", short_words=3, max_chars=125, language="auto", model="", root=str(self.root), report=str(self.tmp / "r.md"),
                    backup=str(self.tmp / "b"), cache=str(self.tmp / "c.json"), toolkit="")
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_the_command_lists_with_an_explicit_root(self):
        """Checks: --root skips the toolkit; --list exits 0."""
        self.assertEqual(M.cmd_fix_alt(self.args(), self.config), 0)

    def test_the_model_is_asked_through_ollama(self):
        """Checks: the picture goes to Ollama's generate with the vision model name (no real network)."""
        seen = []
        original = M.myassistant.quiet_generate
        M.myassistant.quiet_generate = lambda config, body, *a: seen.append(body) or "A fox"
        try:
            self.assertEqual(M.cmd_fix_alt(self.args(list=False, model="llava"), self.config), 0)
        finally:
            M.myassistant.quiet_generate = original
        self.assertEqual(seen[0]["model"], "llava")
        self.assertTrue(seen[0]["images"])

    def test_missing_toolkit_without_root_exits_2(self):
        """Checks: no --root and no toolkit -> exit 2."""
        self.assertEqual(M.cmd_fix_alt(self.args(root=""), self.config), 2)

    def test_the_launcher_has_three_rows(self):
        """Checks: `fix alt` gives try / all / apply rows; only the last has --apply; `fix-alt` is normalised."""
        rows = M.tool_items(self.config, "fix_alt", "")
        self.assertEqual(len(rows), 3)
        self.assertNotIn("--apply", rows[0].target + rows[1].target)
        self.assertIn("--apply", rows[2].target)
        self.assertEqual(M.normalize_query("fix-alt").strip(), "fix_alt")


if __name__ == "__main__":
    unittest.main()
