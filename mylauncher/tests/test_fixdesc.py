"""Step 20.77: `ml fix-description` (cli/myfixdesc.py). Fake pages and a fake Ollama in temporary folders only.

Run alone:  cd tests && python3 -m unittest test_fixdesc
"""

import json
import tempfile
import types
import unittest
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myassistant
import myfixalt
import myfixdesc as D

GOOD = "A clear walk-through of Windows keyboard shortcuts that saves time every day, with a table of the twenty most useful ones to learn first."


def page(title, description=None, body="Some text about windows and how to use it.\n", language="en"):
    """The text of a page with the given front matter."""
    lines = ["---", f'title: "{title}"', f"language: {language}", "weight: 5"]
    if description is not None:
        lines.append(f'description: "{description}"')
    lines += ["author: Me", "---", body]
    return "\n".join(lines)


class Pieces(unittest.TestCase):
    """Cleaning and reading the model's answer."""

    def test_clean_description_cuts_at_a_sentence_or_a_word(self):
        """Checks: more than 160 characters is cut at a sentence end, else at a word without a dangling word, and ends with a full stop."""
        first = "First sentence that says what the page teaches in a clear way for readers, with the topic and one concrete result to remember."
        two = first + " Second sentence is much longer and goes past the limit of one hundred and sixty characters for sure, no doubt."
        self.assertEqual(D.clean_description(two), first)
        words = " ".join(["learn"] * 20 + ["the"] * 1 + ["of"] + ["word"] * 30)
        cut = D.clean_description(words)
        self.assertLessEqual(len(cut), 160)
        self.assertTrue(cut.endswith("."))
        self.assertNotIn(" of.", cut)

    def test_clean_description_removes_decoration(self):
        """Checks: a 'Description:' prefix, quotes, markdown signs and line breaks disappear."""
        self.assertEqual(D.clean_description('Description: "**Bold** text\nand `code`"'), "Bold text and code")

    def test_parse_answer(self):
        """Checks: JSON, JSON in a think block, plain text; too short or empty raises ValueError."""
        self.assertEqual(D.parse_answer(json.dumps({"description": GOOD})), GOOD)
        self.assertEqual(D.parse_answer("<think>x</think>" + json.dumps({"description": GOOD})), GOOD)
        self.assertEqual(D.parse_answer(GOOD), GOOD)
        with self.assertRaises(ValueError):
            D.parse_answer(json.dumps({"description": "too short"}))
        with self.assertRaises(ValueError):
            D.parse_answer(json.dumps({"description": ""}))
        with self.assertRaises(ValueError):
            D.parse_answer("{ not json }")


class Site(unittest.TestCase):
    """A fake site and a fake Ollama."""

    def setUp(self):
        """root/content with a page lacking a description, two pages sharing one, a good page, a short one, a long one and a Spanish page."""
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "site"
        folder = self.root / "content" / "calculus"
        (self.root / "content" / "complex").mkdir(parents=True)
        folder.mkdir(parents=True)
        shared = "Cauchy's theorem walk-through with a full proof and worked examples for beginners in complex analysis."
        self.files = {
            "none": folder / "none.md", "a": folder / "a.md", "b": self.root / "content" / "complex" / "b.md",
            "good": folder / "good.md", "short": folder / "short.md", "long": folder / "long.md", "es": folder / "es.md"}
        self.files["none"].write_text(page("None page"), encoding="utf-8")
        self.files["a"].write_text(page("A page", shared), encoding="utf-8")
        self.files["b"].write_text(page("B page", shared), encoding="utf-8")
        self.files["good"].write_text(page("Good page", GOOD), encoding="utf-8")
        self.files["short"].write_text(page("Short page", "Too short"), encoding="utf-8")
        self.files["long"].write_text(page("Long page", "x" * 200), encoding="utf-8")
        self.files["es"].write_text(page("Hola", None, "El perro de la casa.\n", "es"), encoding="utf-8")
        self.prompts = []

    def ask(self, prompt):
        """A fake model: a different description per call, in Spanish when the prompt asks for Spanish."""
        self.prompts.append(prompt)
        n = len(self.prompts)
        text = (f"Una descripcion clara y concreta numero {n} de esta pagina de ejemplo, con el tema y un resultado que el lector puede aprender aqui." if "in Spanish" in prompt
                else f"A clear and concrete description number {n} of this sample page, naming the topic and one result that the reader can learn here.")
        return json.dumps({"description": text})

    def options(self, **kw):
        """Options of myfixdesc.run."""
        base = dict(paths=[], apply=False, list_only=False, limit=0, only=(), model="m", report=str(self.tmp / "report.md"),
                    backup=str(self.tmp / "backup"), cache=str(self.tmp / "cache.json"))
        base.update(kw)
        return base

    def run_it(self, **kw):
        """Run and return (exit code, printed text)."""
        lines = []
        return D.run(None, self.root, self.options(**kw), self.ask, out=lines.append), "\n".join(lines)

    def test_which_pages_are_chosen(self):
        """Checks: missing and duplicate by default (the first of a duplicate pair keeps its text); short and long only when asked."""
        pages, _ = D.myfixfm.scan(self.root)
        D.find_reasons(pages, D.DEFAULT_KINDS)
        reasons = {p["rel"].split("/")[-1]: p["reason"] for p in pages}
        self.assertEqual(reasons, {"none.md": "missing", "a.md": "", "b.md": "duplicate", "good.md": "", "short.md": "", "long.md": "", "es.md": "missing"})
        D.find_reasons(pages, D.KINDS)
        reasons = {p["rel"].split("/")[-1]: p["reason"] for p in pages}
        self.assertEqual((reasons["short.md"], reasons["long.md"]), ("short", "long"))

    def test_list_only_never_asks_the_model(self):
        """Checks: --list prints the pages and asks nothing."""
        code, text = self.run_it(list_only=True)
        self.assertEqual(code, 0)
        self.assertIn("none.md: missing", text)
        self.assertIn("b.md: duplicate", text)
        self.assertEqual(self.prompts, [])

    def test_preview_writes_only_the_report_and_cache(self):
        """Checks: the pages stay as they were; the report and the cache exist; Spanish page gets a Spanish question."""
        before = {k: f.read_text(encoding="utf-8") for k, f in self.files.items()}
        code, text = self.run_it()
        self.assertEqual(code, 0)
        self.assertEqual(before, {k: f.read_text(encoding="utf-8") for k, f in self.files.items()})
        self.assertTrue((self.tmp / "report.md").exists())
        self.assertTrue((self.tmp / "cache.json").exists())
        self.assertEqual(sum("in Spanish" in p for p in self.prompts), 1)
        self.assertIn("3 page(s) change", text)

    def test_duplicate_question_names_the_text_already_used(self):
        """Checks: the question for the repeated description carries the old text and its folder."""
        self.run_it()
        dup = [p for p in self.prompts if "ALREADY USED BY ANOTHER PAGE" in p]
        self.assertEqual(len(dup), 1)
        self.assertIn("Cauchy's theorem walk-through", dup[0])
        self.assertIn("SECTION FOLDER: content/complex", dup[0])

    def test_apply_changes_only_the_description_line_and_backs_up(self):
        """Checks: --apply rewrites 3 pages, keeps everything else, saves originals, and a second run has nothing to do."""
        original = self.files["none"].read_text(encoding="utf-8")
        code, text = self.run_it(apply=True)
        self.assertEqual(code, 0)
        self.assertIn("3 page(s) rewritten, 0 not written", text)
        new = self.files["none"].read_text(encoding="utf-8")
        self.assertIn('description: "A clear and concrete description', new)
        self.assertEqual([l for l in new.split("\n") if not l.startswith("description:")], [l for l in original.split("\n")])
        self.assertEqual(self.files["good"].read_text(encoding="utf-8"), page("Good page", GOOD))
        self.assertTrue((self.tmp / "backup" / "content" / "calculus" / "none.md").exists())
        self.prompts.clear()
        code, text = self.run_it()
        self.assertIn("Nothing to do", text)
        self.assertEqual(self.prompts, [])

    def test_apply_after_a_preview_does_not_ask_again(self):
        """Checks: the answers of the preview are reused by --apply (the model is asked 3 times in total)."""
        self.run_it()
        self.run_it(apply=True)
        self.assertEqual(len(self.prompts), 3)

    def test_a_new_description_equal_to_another_page_is_refused(self):
        """Checks: a model that always gives the same text only fills the first page; the others fail with a clear reason."""
        same = lambda prompt: json.dumps({"description": GOOD.replace("Windows", "Linux")})  # noqa: E731
        lines = []
        code = D.run(None, self.root, self.options(), same, out=lines.append)
        self.assertEqual(code, 1)
        self.assertIn("is the same as the one of", "\n".join(lines))
        self.assertIn("1 page(s) change, 2 failed", "\n".join(lines))

    def test_limit_and_three_failures(self):
        """Checks: --limit 1 asks once and leaves the rest for later; three failures in a row stop the run."""
        code, text = self.run_it(limit=1)
        self.assertIn("1 page(s) change, 0 failed, 2 left for a later run", text)
        calls = []

        def broken(prompt):
            """Always fails."""
            calls.append(prompt)
            raise myassistant.AssistantError("no answer")
        lines = []
        self.assertEqual(D.run(None, self.root, self.options(cache=str(self.tmp / "other.json")), broken, out=lines.append), 1)
        self.assertEqual(len(calls), 3)

    def test_a_page_edited_after_the_scan_is_not_written(self):
        """Checks: safe_write refuses when the page differs from what was read."""
        pages, _ = D.myfixfm.scan(self.root)
        D.find_reasons(pages, D.DEFAULT_KINDS)
        target = [p for p in pages if p["rel"].endswith("none.md")][0]
        target["new"] = GOOD
        self.files["none"].write_text(page("None page") + "edited\n", encoding="utf-8")
        self.assertIn("changed since", myfixalt.safe_write(target["page"], target["text"], D.new_text(target), self.root, self.tmp / "b"))

    def test_new_description_is_inserted_after_weight_when_missing_and_quoted(self):
        """Checks: a page without the field gets it after `weight`, double-quoted with colons and quotes safe."""
        pages, _ = D.myfixfm.scan(self.root)
        D.find_reasons(pages, D.DEFAULT_KINDS)
        target = [p for p in pages if p["rel"].endswith("none.md")][0]
        target["new"] = 'Learn: a "quoted" idea.'
        lines = D.new_text(target).split("\n")
        self.assertEqual(lines[lines.index("weight: 5") + 1], 'description: "Learn: a \\"quoted\\" idea."')


class Command(Site):
    """cmd_fix_description and the launcher rows."""

    def setUp(self):
        """The site plus a configuration."""
        super().setUp()
        import dataclasses
        import myconfig
        base = myconfig.parse_config(support.good_config(), Path("x"))
        self.config = dataclasses.replace(base, paths={"macos": str(self.tmp), "mypython": str(self.tmp / "none")})

    def args(self, **kw):
        """Parsed arguments of `ml fix-description`."""
        base = dict(paths=[], apply=False, list=True, limit=0, only="missing,duplicate", model="", root=str(self.root),
                    report=str(self.tmp / "r.md"), backup=str(self.tmp / "b"), cache=str(self.tmp / "c.json"), toolkit="")
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_list_with_an_explicit_root(self):
        """Checks: --root skips the toolkit and --list exits 0."""
        self.assertEqual(M.cmd_fix_description(self.args(), self.config), 0)

    def test_a_bad_only_exits_2(self):
        """Checks: an unknown kind in --only is refused."""
        self.assertEqual(M.cmd_fix_description(self.args(only="title"), self.config), 2)

    def test_the_model_is_the_text_model_and_no_picture_is_sent(self):
        """Checks: the question goes to Ollama with --model and without images."""
        seen = []
        original = M.myassistant.quiet_generate
        M.myassistant.quiet_generate = lambda config, body, *a: seen.append(body) or json.dumps({"description": GOOD})
        try:
            M.cmd_fix_description(self.args(list=False, model="gemma", limit=1), self.config)
        finally:
            M.myassistant.quiet_generate = original
        self.assertEqual(seen[0]["model"], "gemma")
        self.assertNotIn("images", seen[0])

    def test_missing_toolkit_without_root_exits_2(self):
        """Checks: no --root and no toolkit -> exit 2."""
        self.assertEqual(M.cmd_fix_description(self.args(root=""), self.config), 2)

    def test_launcher_rows(self):
        """Checks: `fix description` / `fix-desc` give 3 rows; only the last applies."""
        rows = M.tool_items(self.config, "fix_description", "")
        self.assertEqual(len(rows), 3)
        self.assertNotIn("--apply", rows[0].target + rows[1].target)
        self.assertIn("--apply", rows[2].target)
        self.assertTrue(M.normalize_query("fix description").startswith("fix_description"))
        self.assertTrue(M.normalize_query("fix-desc").startswith("fix_description"))
