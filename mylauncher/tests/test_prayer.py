"""Step 20.46: `ml prayer create | image | website | facebook` (myrevise.py and cmd_prayer): review and change the prayer before it is posted."""

import datetime
import io
import json
import subprocess
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import support  # noqa: F401
import mylauncher as M
import myrevise as R
import test_step14 as T14

FEED = T14.FEED


class Pure(unittest.TestCase):
    """Tests of "pure" (test_prayer.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: image names in order once; plain text has no picture lines and no triple blank lines; site markdown only changes local names; one prompt and the next number."""
    MD = "text\n\n![A_1.jpg](A_1.jpg)\n\nmore\n\n![B](/prayer/images/A_2.jpg)\n\n![x](https://e.org/z.png)\n"

    def test_image_names_in_order_once(self):
        """Checks: Image names in order once."""
        self.assertEqual(R.image_names(self.MD + "![again](A_1.jpg)"), ["A_1.jpg", "A_2.jpg", "z.png"])

    def test_plain_text_has_no_picture_lines_and_no_triple_blank_lines(self):
        """Checks: Plain text has no picture lines and no triple blank lines."""
        self.assertEqual(R.plain_text(self.MD), "text\n\nmore\n")

    def test_site_markdown_only_changes_local_names(self):
        """Checks: Site markdown only changes local names."""
        site = R.site_markdown(self.MD, "/prayer/images")
        self.assertIn("![A_1.jpg](/prayer/images/A_1.jpg)", site)
        self.assertIn("![B](/prayer/images/A_2.jpg)", site)
        self.assertIn("![x](https://e.org/z.png)", site)

    def test_one_prompt_and_the_next_number(self):
        """Checks: One prompt and the next number."""
        self.assertEqual(R.one_prompt(["a lamb on", "a hill"]), "a lamb on a hill")
        self.assertEqual(R.one_prompt(["  a fox  "]), "a fox")
        with self.assertRaises(ValueError):
            R.one_prompt([])
        with self.assertRaises(ValueError):
            R.one_prompt(["  "])
        self.assertEqual([R.next_number({}), R.next_number({"image_versions": ["a"]}), R.next_number({"image_versions": ["a", "b"]})], [1, 2, 3])

    def test_the_prompt_made_of_the_document_is_clean_and_cut(self):
        """Checks: The prompt made of the document is clean and cut (Step 20.58)."""
        text = "🕯️ For reflection:\n\n1. Is light **here**?\n\n![A](A_1.jpg)\n\n> At that time,\n> John summoned two.\n\n🔗 Sources: [x](http://x)\n"
        self.assertEqual(R.prompt_from_document(text), "🕯️ For reflection: 1. Is light here? At that time, John summoned two.")
        cut = R.prompt_from_document("word " * 1000, limit=50)
        self.assertLessEqual(len(cut), 54)
        self.assertTrue(cut.endswith(" ..."))
        with self.assertRaises(ValueError):
            R.prompt_from_document("  \n ![A](A_1.jpg)\n")

    def test_save_response_keeps_one_step_back(self):
        """Checks: Save response keeps one step back (Step 20.58)."""
        import tempfile
        import myprompt
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "document.txt"
            self.assertNotIn("kept in", myprompt.save_response(path, "first", label="prayer"))  # nothing to keep the first time
            self.assertFalse(myprompt.previous_path(path).exists())
            line = myprompt.save_response(path, "second")
            self.assertIn("document.previous.txt", line)
            self.assertEqual(path.read_text(), "second\n")
            self.assertEqual(myprompt.previous_path(path).read_text(), "first\n")
            self.assertEqual(myprompt.previous_path(Path("~/document.txt")).name, "document.previous.txt")

    def test_the_shipped_defaults_for_step_20_58(self):
        """Checks: The shipped defaults for step 20 58: two pictures, the answer in document.txt, and the merge takes them over."""
        import merge_conf
        for where in ("defaults",):
            data = json.loads((Path(M.__file__).resolve().parent.parent / where / "myconfiguration.json").read_text())
            self.assertEqual(data["gospel"]["image_count"], 2)
            self.assertEqual(data["myollama"]["response"], "{paths.macos}/docs/Temporal/document.md")  # Step 20.65: Obsidian opens .md, not .txt
        self.assertIn(("myconfiguration.json", ("gospel", "image_count")), merge_conf.UPDATE)
        self.assertIn(("myconfiguration.json", ("myollama", "response")), merge_conf.UPDATE)
        self.assertEqual(M.Config.__dataclass_fields__["gospel_image_count"].default, 2)

    def test_the_test_configuration_never_points_at_the_real_document(self):
        """Checks: The test configuration never points at the real document (~/document.txt)."""
        from myconfig import parse_config
        cfg = parse_config(support.good_config(), Path("x"))
        self.assertNotEqual(cfg.myollama_document, Path("~/document.txt").expanduser())
        self.assertNotEqual(cfg.myollama_response, Path("~/documentResponse.txt").expanduser())

    def test_the_launcher_rows(self):
        """Checks: The launcher rows."""
        cfg = M.load_config(support.REAL_CONFIG)
        rows = {i.id: i for i in M.tool_items(cfg, "prayer", "")}
        self.assertEqual(sorted(rows), ["ai:prayer_create", "ai:prayer_facebook", "ai:prayer_website"])  # Step 20.60: no image row
        self.assertTrue(rows["ai:prayer_website"].confirm)
        self.assertFalse(rows["ai:prayer_facebook"].confirm)
        self.assertEqual(M.tool_items(cfg, "prayer", "image a lamb"), [])
        two = M.tool_items(cfg, "create_image", "")  # Step 20.60: create image has TWO rows
        self.assertEqual([i.id for i in two], ["ai:create_image_document", "info:create_image"])
        self.assertTrue(two[0].target.endswith("create-image"), two[0].target)
        self.assertEqual([i.id for i in M.tool_items(cfg, "prayer", "web")], ["ai:prayer_website"])


class Flow(T14.PostFlow):
    """Tests of "flow" (test_prayer.py): 10 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: create makes the document once copies the text and opens the editor; create never overwrites your edits; create no edit does not start the editor; refresh moves everything and deletes nothing."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.cfg = self.cfg_post()  # prayer + three pictures made (2026-11-23)
        self.folder = Path(self.cfg.gospel_image_folder)
        self.log = []

    def fakerun(self, fail_on=None):
        """Build a fake command runner that records every command it receives.

        Args:
            fail_on: text; a command containing it fails (exit 255, "denied").
                Default None = nothing fails.

        Returns:
            the function `run`; it is passed as `runner=`.
        """
        def run(command, input_text=None):
            """Record the command, create the screenshot file if asked, return a result.

            Args:
                command: program and arguments (the screenshot goes to the --output file).
                input_text: standard input text (recorded with the command).

            Returns:
                subprocess.CompletedProcess with exit 0 or 255 (see fail_on).
            """
            self.log.append((command, input_text))
            if "--output" in command:
                Path(command[command.index("--output") + 1]).write_bytes(b"png")
            bad = fail_on and fail_on in " ".join(command)
            return subprocess.CompletedProcess(command, 255 if bad else 0, "", "denied" if bad else "")
        return run

    def prayer(self, action, *prompts, cfg=None, runner=None, **flags):
        """Run `ml prayer ACTION` with fakes and return what it did.

        Args:
            action: the sub-command (create, ...).
            *prompts: extra text arguments.
            cfg: configuration to use; default self.cfg.
            runner: command runner; default self.fakerun().
            **flags: command-line flags replacing the defaults.

        Returns:
            (exit code, stdout, stderr). No waiting, no browser, and the web feed is
            the FEED test text.
        """
        values = dict(action=action, prompts=list(prompts), refresh=False, no_edit=False, no_open=True, backend="", dry_run=False, no_upload=False, draft=False,
                      new_title=False, copy_only=False, cdp=False, fetcher=lambda u, t: FEED)
        values.update(flags)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = M.cmd_prayer(types.SimpleNamespace(**values), cfg or self.cfg, runner=runner or self.fakerun(), opener=self._post_opener if hasattr(self, "_post_opener") else self.fake(),
                                sleep=lambda s: None, today=self.today, out=out)
        return code, out.getvalue(), err.getvalue()

    def doc(self):
        """Return the path of the document the tests expect to be created."""
        return self.folder / "2026-11-23-prayer-revised.md"

    def test_create_makes_the_document_once_copies_the_text_and_opens_the_editor(self):
        """Checks: Create makes the document once copies the text and opens the editor."""
        code, out, err = self.prayer("create")
        self.assertEqual(code, 0, err)
        self.assertTrue(self.doc().exists())
        clip = [i for c, i in self.log if c == ["pbcopy"]]
        self.assertEqual(len(clip), 1)
        self.assertIn("Blessed are the poor", clip[0])
        self.assertNotIn("![", clip[0])  # the clipboard has no picture lines
        edits = [c for c, _ in self.log if c[:3] == ["open", "-a", "Visual Studio Code"]]
        self.assertEqual(edits[0][3], str(self.doc()))
        self.assertIn("The prompt that made the pictures", out)
        self.assertIn("create image", out)
        self.assertNotIn("ml prayer image", out)
        self.assertIn("(Saturday_Of_Week_33_1.png)   →   ![Saturday_Of_Week_33_1NewVersion.png]", out)
        self.assertIn("✔ USED", out)

    def test_create_never_overwrites_your_edits(self):
        """Checks: Create never overwrites your edits."""
        self.prayer("create")
        self.doc().write_text("MY OWN TEXT\n\n![x](Lamb_1.jpg)\n")
        code, out, _ = self.prayer("create")
        self.assertEqual(code, 0)
        self.assertEqual(self.doc().read_text(), "MY OWN TEXT\n\n![x](Lamb_1.jpg)\n")
        self.assertIn("ALREADY THERE", out)
        self.assertIn("MY OWN TEXT", [i for c, i in self.log if c == ["pbcopy"]][-1])

    def test_create_no_edit_does_not_start_the_editor(self):
        """Checks: Create no edit does not start the editor."""
        self.prayer("create", no_edit=True)
        self.assertFalse([c for c, _ in self.log if c[:2] == ["open", "-a"]])

    def test_refresh_moves_everything_and_deletes_nothing(self):
        """Checks: Refresh moves everything and deletes nothing."""
        self.prayer("create")
        old = sorted(p.name for p in self.folder.iterdir() if p.is_file())
        code, _, err = self.prayer("create", refresh=True)
        self.assertEqual(code, 0, err)
        moved = [p.name for d in (self.folder / "old").iterdir() for p in d.iterdir()]
        for name in ("2026-11-23-prayer-revised.md", "2026-11-23-gospel.json"):
            self.assertIn(name, moved)
        self.assertTrue(all(n in moved or (self.folder / n).exists() for n in old))

    def test_image_makes_one_new_version_per_command_and_keeps_the_old_ones(self):
        """Checks: Image makes one new version per command and keeps the old ones."""
        self.prayer("create")
        before = sorted(p.name for p in self.folder.glob("*.png"))
        names = []
        for number, prompt in enumerate(["a fox", "a lamb", "a dove", "a star"], 1):
            code, out, err = self.prayer("image", prompt)
            self.assertEqual(code, 0, err)
            now = sorted(p.name for p in self.folder.glob("*.png"))
            made = [n for n in now if n not in before and n not in names]
            self.assertEqual(len(made), 1, made)  # ONE picture per command
            self.assertRegex(made[0], rf"_{number}NewVersion\.png$")  # 1, 2, 3, 4 ... one more each time
            names.append(made[0])
        self.assertTrue(set(before) <= set(p.name for p in self.folder.glob("*.png")))  # nothing old is gone
        data = json.loads((self.folder / "2026-11-23-gospel.json").read_text())
        self.assertEqual([n["prompt"] for n in data["image_version_prompts"]], ["a fox", "a lamb", "a dove", "a star"])
        self.assertIn("NEW VERSIONS", out)
        self.assertIn('← "a star"', out)  # the report says which prompt made which picture
        self.assertEqual(out.count("✔ USED  "), 3)  # still the three ORIGINAL ones: you decide
        self.assertEqual(self.prayer("image", "words", "without", "quotes")[0], 0)
        self.assertIn("words without quotes", json.loads((self.folder / "2026-11-23-gospel.json").read_text())["image_version_prompts"][-1]["prompt"])

    def test_create_writes_the_whole_prayer_to_the_document_and_keeps_the_old_text(self):
        """Checks: Create writes the whole prayer to the document and keeps the old text (Step 20.58)."""
        document = self.cfg.myollama_document
        self.assertFalse(document.exists())
        code, out, err = self.prayer("create")
        self.assertEqual(code, 0, err)
        text = document.read_text()
        self.assertIn("Blessed are the poor", text)  # the gospel of the day
        self.assertIn("For reflection", text)
        self.assertNotIn("![", text)  # no picture lines
        self.assertIn(str(document), out)
        document.write_text("MY ITERATION\n")
        self.prayer("create")  # the revised document is yours; the document.txt is filled again, and the old one is kept
        self.assertEqual(M.myprompt.previous_path(document).read_text(), "MY ITERATION\n")

    def test_image_without_a_prompt_uses_the_document(self):
        """Checks: Image without a prompt uses the document (Step 20.58)."""
        self.prayer("create")
        self.cfg.myollama_document.write_text("A shepherd and a lamb\n\n> on a hill at dawn\n")
        code, out, err = self.prayer("image")
        self.assertEqual(code, 0, err)
        self.assertIn("no prompt typed", err)
        data = json.loads((self.folder / "2026-11-23-gospel.json").read_text())
        self.assertEqual(data["image_version_prompts"][-1]["prompt"], "A shepherd and a lamb on a hill at dawn")
        code, _, err = self.prayer("image", "a typed prompt wins")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads((self.folder / "2026-11-23-gospel.json").read_text())["image_version_prompts"][-1]["prompt"], "a typed prompt wins")

    def test_image_without_a_prompt_and_without_a_document_says_what_to_do(self):
        """Checks: Image without a prompt and without a document says what to do (Step 20.58)."""
        self.prayer("create")
        self.cfg.myollama_document.unlink()
        code, _, err = self.prayer("image")
        self.assertEqual(code, 2)
        self.assertIn("document", err)

    def test_image_errors(self):
        """Checks: Image errors."""
        self.assertEqual(self.prayer("image")[0], 2)
        self.assertEqual(self.prayer("website", "x")[0], 2)
        empty = self.tmp / "nothing"
        import dataclasses
        code, _, err = self.prayer("image", "a", cfg=dataclasses.replace(self.cfg, gospel_image_folder=str(empty)))
        self.assertEqual(code, 1)
        self.assertIn("ml prayer create", err)

    def test_the_document_decides_what_website_posts(self):
        """Checks: The document decides what website posts."""
        self.prayer("create")
        names = [p.name for p in sorted(self.folder.glob("Lamb*_1.png"))] or [Path(i).name for i in json.loads((self.folder / "2026-11-23-gospel.json").read_text())["images"]]
        first = names[0]
        self.prayer("image", "a fox")
        newest = sorted(p.name for p in self.folder.glob("*_1NewVersion*.png"))[0]
        text = self.doc().read_text().replace(f"({first})", f"({newest})").replace("Blessed are the poor", "MY BETTER SENTENCE")
        self.doc().write_text(text)
        code, _, err = self.prayer("website", runner=self.recorder())
        self.assertEqual(code, 0, err)
        post = (self.folder / "2026-11-23.md").read_text()
        self.assertIn("MY BETTER SENTENCE", post)
        self.assertIn(f"/prayer/images/{newest}", post)
        self.assertIn(f"featured_image: /prayer/images/{newest}", post)
        uploaded = " ".join(" ".join(c) for c in self.cmds)
        self.assertIn(newest, uploaded)
        self.assertNotIn(f"/{first} ", uploaded + " ")

    def test_website_dry_run_and_missing_picture(self):
        """Checks: Website dry run and missing picture."""
        self.prayer("create")
        code, _, err = self.prayer("website", dry_run=True, runner=self.recorder())
        self.assertEqual((code, self.cmds), (0, []))
        self.doc().write_text(self.doc().read_text() + "\n![x](Nope_9.jpg)\n")
        code, _, err = self.prayer("website", runner=self.recorder())
        self.assertEqual(code, 1)
        self.assertIn("Nope_9.jpg", err)

    def test_facebook_uses_the_revised_text_without_pictures(self):
        """Checks: Facebook uses the revised text without pictures."""
        self.prayer("create")
        self.doc().write_text(self.doc().read_text().replace("Blessed are the poor", "MY BETTER SENTENCE"))
        self.log.clear()
        code, _, err = self.prayer("facebook", copy_only=True)
        self.assertEqual(code, 0, err)
        text = (self.folder / "2026-11-23-facebook.txt").read_text()
        self.assertIn("MY BETTER SENTENCE", text)
        self.assertNotIn("![", text)
        self.assertIn("MY BETTER SENTENCE", [i for c, i in self.log if c == ["pbcopy"]][0])

    def test_website_and_facebook_never_make_anything(self):
        """Checks: Website and facebook never make anything (Step 20.60): no document, no prayer, no pictures: they say to run `prayer create`."""
        import dataclasses
        before = sorted(p.name for p in self.folder.rglob("*"))
        for action in ("website", "facebook"):
            code, _, err = self.prayer(action, runner=self.recorder())  # prayer and pictures exist, the revised document does not
            self.assertEqual(code, 1, action)
            self.assertIn("revised document", err)
            self.assertIn("ml prayer create", err)
        empty = dataclasses.replace(self.cfg, gospel_image_folder=str(self.tmp / "nothing-here"))
        for action in ("website", "facebook"):
            code, _, err = self.prayer(action, cfg=empty, runner=self.recorder())
            self.assertEqual(code, 1)
            self.assertIn("never makes anything", err)
        self.assertEqual(before, sorted(p.name for p in self.folder.rglob("*")))  # nothing was written
        self.assertFalse((self.tmp / "nothing-here").exists())
        self.assertEqual(self.cmds, [])  # nothing was uploaded, no model asked

    def test_website_does_not_make_the_pictures_again(self):
        """Checks: Website with a missing picture stops instead of making the pictures again (Step 20.60)."""
        self.prayer("create")
        for picture in self.folder.glob("*_1.png"):
            picture.unlink()
        code, _, err = self.prayer("website", runner=self.recorder())
        self.assertEqual(code, 1)
        self.assertIn("pictures", err)
        self.assertFalse(list(self.folder.glob("*_1.png")))  # still gone: nothing was made


class Merge(unittest.TestCase):
    """Tests of "merge" (test_prayer.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: the old favorites are retired only when untouched; the shipped favorites no longer have them."""
    def test_the_old_favorites_are_retired_only_when_untouched(self):
        """Checks: The old favorites are retired only when untouched."""
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import merge_conf
        mine = [{"description": "prayer_website, x", "command": "bash ~/macOS/mylauncher/cli/ml daily-gospel-post"},
                {"description": "prayer_facebook, mine", "command": "my own thing"}, {"description": "keep, me", "command": "true"}]
        log = []
        self.assertTrue(merge_conf.merge_favorites(mine, [], log))
        self.assertEqual([e["description"].split(",")[0] for e in mine], ["prayer_facebook", "keep"])
        self.assertTrue(any("prayer_website" in l for l in log))

    def test_the_shipped_favorites_no_longer_have_them(self):
        """Checks: The shipped favorites no longer have them."""
        root = Path(__file__).resolve().parent.parent
        for where in ("conf", "defaults"):
            self.assertNotIn("prayer_", (root / where / "favorites.json").read_text())


class Direct(unittest.TestCase):
    """Step 20.47: favorites marked "direct": true are words of their own."""

    def test_direct_favorites_are_rows_of_the_normal_search(self):
        """Checks: Direct favorites are rows of the normal search."""
        cfg = M.load_config(support.REAL_CONFIG)
        rows = {i.id: i for i in M.build_items(cfg) if i.id.startswith("favorites:")}
        self.assertEqual(sorted(rows), ["favorites:antigravity", "favorites:bankinter", "favorites:facebook", "favorites:gmail", "favorites:openclaw", "favorites:shortcuts"])
        self.assertEqual(rows["favorites:facebook"].complete, "facebook")  # Tab writes the word, not `favorites facebook`
        self.assertIn("https://www.facebook.com/", rows["favorites:facebook"].target)
        self.assertIn("'https://mail.google.com/mail/u/0/#inbox'", rows["favorites:gmail"].target)
        self.assertIn("open -a Gemini", rows["favorites:antigravity"].target)
        self.assertIn("open -a OpenClaw", rows["favorites:openclaw"].target)
        self.assertEqual([m.item.id for m in M._search(cfg, "gmail")][:1], ["favorites:gmail"])

    def test_only_direct_ones_are_in_the_normal_search(self):
        """Checks: Only direct ones are in the normal search."""
        cfg = M.load_config(support.REAL_CONFIG)
        self.assertNotIn("favorites:gemini", {i.id for i in M.build_items(cfg)})  # still `favorites gemini`

    def test_direct_must_be_true_or_false(self):
        """Checks: Direct must be true or false."""
        import myexecute, myconfig
        with self.assertRaises(myconfig.ConfigError):
            myexecute.parse_execute([{"description": "x, y", "command": "true", "direct": "yes"}])

    def test_merge_marks_your_row_direct_only_when_it_has_no_direct_key(self):
        """Checks: Merge marks your row direct only when it has no direct key."""
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import merge_conf
        new = [{"description": "gmail, g", "command": "new", "direct": True}, {"description": "bankinter, b", "command": "new", "direct": True}]
        mine = [{"description": "bankinter, mine", "command": "mine"}, {"description": "gmail, mine", "command": "mine", "direct": False}]
        log = []
        self.assertTrue(merge_conf.merge_favorites(mine, new, log))
        self.assertTrue(mine[0]["direct"])
        self.assertFalse(mine[1]["direct"])  # your explicit choice stays
        self.assertEqual(mine[0]["command"], "mine")  # nothing else changed

    def test_merge_corrects_the_antigravity_command_only_when_untouched(self):
        """Checks: Merge corrects the antigravity command only when untouched."""
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import merge_conf
        mine = [{"description": "antigravity, a", "command": "open -a Antigravity"}, {"description": "antigravity, b", "command": "open -a Mine"}]
        self.assertTrue(merge_conf.merge_favorites(mine, [], []))
        self.assertEqual([e["command"] for e in mine], ["open -a Gemini", "open -a Mine"])

    def test_copy_secrets_lengths_never_print_the_secret(self):
        """Checks: Copy secrets lengths never print the secret."""
        import contextlib
        cfg = M.load_config(support.REAL_CONFIG)
        values = {"u": "alice", "p": "s3cr3t;pass"}
        def runner(command, input_text=None):
            """Fake runner for the Keychain: `security -a NAME` returns that secret.

            Args:
                command: program and arguments.
                input_text: unused.

            Returns:
                CompletedProcess with the secret and a newline for security commands,
                empty output otherwise.
            """
            return subprocess.CompletedProcess(command, 0, values[command[command.index("-a") + 1]] + "\n", "") if command[0] == "security" else subprocess.CompletedProcess(command, 0, "", "")
        err = io.StringIO()
        args = types.SimpleNamespace(names=["u", "p"], sep=";", clear_after=0, lengths=True, json=False)
        import myunlock
        original = myunlock.copy_secrets
        myunlock.copy_secrets = lambda *a, **k: (True, "copied")
        try:
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(M.cmd_copy_secrets(args, cfg, runner=runner), 0)
        finally:
            myunlock.copy_secrets = original
        self.assertIn("u: 5 characters", err.getvalue())
        self.assertIn("p: 11 characters", err.getvalue())
        self.assertIn("clipboard text: 17 characters", err.getvalue())
        self.assertNotIn("s3cr3t", err.getvalue())


if __name__ == "__main__":
    unittest.main()
