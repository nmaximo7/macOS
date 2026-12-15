"""Step 20.49: `ml myollama TRIGGER`: cli/myprompt.py and cmd_myollama (no network: a fake Ollama)."""

import dataclasses
import io
import json
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myprompt as P

PROMPT = '''matches:
  - trigger: ";pmath"
    replace: "Explain the maths."
  - trigger: ";pglm"
    replace: "Summarize $|$ please."
  - trigger: ";pvar"
    replace: "Use {{clipboard}} here."
    vars:
      - name: clipboard
        type: clipboard
'''
PROMPT2 = '''matches:
  - trigger: ";pmath"
    replace: "SECOND FILE"
  - trigger: ";pcode"
    replace: "Review the code."
'''


class FakeResponse:
    def __init__(self, lines):
        self.lines = [json.dumps(x).encode() + b"\n" for x in lines]

    def __iter__(self):
        return iter(self.lines)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return b"".join(self.lines)


class Base(unittest.TestCase):
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        match = self.root / "espanso" / "match"
        match.mkdir(parents=True)
        (match / "prompt.yml").write_text(PROMPT, encoding="utf-8")
        (match / "prompt2.yml").write_text(PROMPT2, encoding="utf-8")
        (match / "other.yml").write_text('matches:\n  - trigger: ";zzz"\n    replace: "no"\n', encoding="utf-8")
        self.doc = self.root / "document.txt"
        self.doc.write_text("My text.\n", encoding="utf-8")
        self.cfg = dataclasses.replace(M.load_config(support.REAL_CONFIG), expander_folder=self.root, myollama_document=self.doc, myollama_response=self.root / "out" / "resp.txt")

    def run_cmd(self, **kw):
        args = types.SimpleNamespace(**{"trigger": "", "file": "", "model": "", "list": False, "show": False, **kw})
        out, err = io.StringIO(), io.StringIO()
        with redirect_stderr(err):
            code = M.cmd_myollama(args, self.cfg, out=out, spawn=lambda *a, **k: None, sleep=lambda s: None,
                                  opener=lambda *a, **k: FakeResponse([{"response": "AN", "done": False}, {"response": "SWER", "done": True}]))
        return code, out.getvalue(), err.getvalue()


class Helpers(Base):
    """Tests of "helpers" (test_myollama.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: normalize; scan reads only the named files first wins; scan errors; find exact and suggestions."""
    def test_normalize(self):
        """Checks: Normalize."""
        self.assertEqual(P.normalize("pmath"), ";pmath")
        self.assertEqual(P.normalize(" ;PMATH "), ";pmath")
        self.assertEqual(P.normalize(""), "")

    def test_scan_reads_only_the_named_files_first_wins(self):
        """Checks: Scan reads only the named files first wins."""
        prompts, notes, problems = P.scan(self.root, ("prompt.yml", "prompt2.yml"))
        triggers = [p.trigger for p in prompts]
        self.assertIn(";pcode", triggers)
        self.assertNotIn(";zzz", triggers)
        self.assertEqual([p.text for p in prompts if p.trigger == ";pmath"], ["Explain the maths."])
        self.assertTrue(any(";pvar" in n for n in notes))
        self.assertEqual(problems, [])

    def test_scan_errors(self):
        """Checks: Scan errors."""
        with self.assertRaises(P.MyollamaError):
            P.scan(self.root / "nope", ("prompt.yml",))
        with self.assertRaises(P.MyollamaError):
            P.scan(self.root, ("missing.yml",))
        with self.assertRaises(P.MyollamaError):
            P.scan(self.root, ("prompt.yml",), loader=None)

    def test_find_exact_and_suggestions(self):
        """Checks: Find exact and suggestions."""
        prompts, _n, _p = P.scan(self.root, ("prompt.yml", "prompt2.yml"))
        self.assertEqual(P.find(prompts, "PMATH")[0].trigger, ";pmath")
        none, suggestions = P.find(prompts, "pm")
        self.assertIsNone(none)
        self.assertEqual([s.trigger for s in suggestions], [";pmath"])

    def test_compose_and_document(self):
        """Checks: Compose and document."""
        self.assertEqual(P.compose(" A ", " B \n"), "A\n\nB\n")
        self.assertEqual(P.read_document(self.doc), "My text.\n")
        with self.assertRaises(P.MyollamaError):
            P.read_document(self.root / "none.txt")
        empty = self.root / "e.txt"
        empty.write_text("  \n")
        with self.assertRaises(P.MyollamaError):
            P.read_document(empty)
        binary = self.root / "b.txt"
        binary.write_bytes(b"\xff\xfe\x00\x80")
        with self.assertRaises(P.MyollamaError):
            P.read_document(binary)

    def test_body_num_ctx(self):
        """Checks: Body num ctx."""
        self.assertNotIn("num_ctx", json.dumps(P.body(self.cfg, "x")))
        cfg = dataclasses.replace(self.cfg, myollama_num_ctx=16384)
        self.assertEqual(P.body(cfg, "x")["options"]["num_ctx"], 16384)


class Command(Base):
    """Tests of "command" (test_myollama.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: list; show sends nothing; run streams the answer; save response never raises."""
    def test_list(self):
        """Checks: List."""
        code, out, _ = self.run_cmd(list=True)
        self.assertEqual(code, 0)
        self.assertIn(";pglm", out)
        self.assertIn("not usable", out)
        self.assertNotIn("$|$", out)

    def test_show_sends_nothing(self):
        """Checks: Show sends nothing."""
        code, out, _ = self.run_cmd(trigger="pmath", show=True)
        self.assertEqual((code, out), (0, "Explain the maths.\n\nMy text.\n"))

    def test_run_streams_the_answer(self):
        """Checks: Run streams the answer."""
        code, out, _ = self.run_cmd(trigger=";pcode")
        self.assertEqual(code, 0)
        self.assertIn("ANSWER", out)
        self.assertEqual(self.cfg.myollama_response.read_text(), "ANSWER\n")
        self.assertIn("answer saved in", out)

    def test_save_response_never_raises(self):
        """Checks: Save response never raises."""
        self.assertIn("no answer", P.save_response(self.root / "a.txt", "  "))
        self.assertIn("could not save", P.save_response(self.root / "document.txt" / "x.txt", "hi"))

    def test_not_found_unusable_and_missing_document(self):
        """Checks: Not found unusable and missing document."""
        code, _o, err = self.run_cmd(trigger="pm")
        self.assertEqual(code, 1)
        self.assertIn("Did you mean: ;pmath", err)
        code, _o, err = self.run_cmd(trigger="pvar")
        self.assertEqual(code, 1)
        self.assertIn("cannot be used", err)
        code, _o, err = self.run_cmd(trigger="pmath", file=str(self.root / "x.txt"))
        self.assertEqual(code, 1)
        self.assertIn("not found", err)

    def test_launcher_rows(self):
        """Checks: Launcher rows."""
        items = M.myollama_items(self.cfg, "pm")
        self.assertEqual([i.id for i in items], ["ai:myollama:;pmath"])
        self.assertEqual(items[0].action, "execute_terminal")
        self.assertIn("myollama", items[0].target)
        self.assertEqual(M.myollama_items(self.cfg, "zzzq")[0].id, "info:myollama")

    def test_config_validation(self):
        """Checks: Config validation."""
        self.assertEqual(self.cfg.myollama_files, ("prompt.yml", "prompt2.yml"))
        self.assertEqual(self.cfg.myollama_num_ctx, 0)


if __name__ == "__main__":
    unittest.main()
