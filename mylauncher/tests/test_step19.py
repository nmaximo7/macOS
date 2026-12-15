"""Step 19.2: every secret lives in the Keychain; keep_secret shows name=value, the next read moves changes into the Keychain."""

import json
import os
import unittest

import support
from test_cli import CliCase
import mysecret as S
from myactions import RunOptions, edit_secret
from mytypes import Item

NOTES = 'google.private_notes="""\nrecovery=1234\n"""\n'


class SyncFile(unittest.TestCase):
    """Tests of "sync file" (test_step19.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: a typed value goes to the keychain and is erased from the file; export shows values and import takes them back; lines inside private notes are never read as secrets; when the keychain refuses the value stays in the file."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.file = os.path.join(self.dir, "secrets.env")
        self.kc = support.FakeKeychain({"fb": "fbpass"})

    def write(self, text):
        """Write `text` into the temporary secrets file and make it private (mode 0600).

        Args:
            text: the whole new file content (utf-8). Used to set up the file the tests then change or read back.
        """
        with open(self.file, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(self.file, 0o600)

    def read(self):
        """Return the whole temporary secrets file as text (to check what the code wrote)."""
        with open(self.file, encoding="utf-8") as f:
            return f.read()

    def test_a_typed_value_goes_to_the_keychain_and_is_erased_from_the_file(self):
        """Checks: A typed value goes to the keychain and is erased from the file."""
        self.write("# Google\ngoogle=pw1\nfb=\n" + NOTES)
        S.sync_file(self.file, self.kc, "svc")
        self.assertEqual(self.kc.store["google"], "pw1")
        self.assertEqual(self.read(), "# Google\ngoogle=\nfb=\n" + NOTES)  # comment and private_notes untouched

    def test_export_shows_values_and_import_takes_them_back(self):
        """Checks: Export shows values and import takes them back."""
        self.write("google=pw1\nfb=\nnew=\n")
        S.sync_file(self.file, self.kc, "svc", export=True)
        self.assertEqual(self.read(), "google=pw1\nfb=fbpass\nnew=\n")  # new has no value anywhere: stays empty
        self.write(self.read().replace("fbpass", "changed").replace("new=", 'new="a #b" ').rstrip() + '\n')
        S.sync_file(self.file, self.kc, "svc")
        self.assertEqual((self.kc.store["fb"], self.kc.store["new"]), ("changed", "a #b"))
        self.assertEqual(self.read(), "google=\nfb=\nnew=\n")

    def test_lines_inside_private_notes_are_never_read_as_secrets(self):
        """Checks: Lines inside private notes are never read as secrets."""
        self.write("google=\n" + NOTES)
        S.sync_file(self.file, self.kc, "svc", export=True)
        self.assertNotIn("recovery", self.kc.store)
        self.assertIn("recovery=1234", self.read())

    def test_when_the_keychain_refuses_the_value_stays_in_the_file(self):
        """Checks: When the keychain refuses the value stays in the file."""
        self.write("google=pw1\n")
        broken = support.FakeRunner(error=FileNotFoundError("security"))
        notes = S.sync_file(self.file, broken, "svc")
        self.assertEqual(self.read(), "google=pw1\n")
        self.assertTrue(any("NOT saved" in n for n in notes))
        secrets, _ = S.read_secrets(self.file, broken, "svc")
        self.assertEqual(secrets[0].value, "pw1")  # still shown from the file: nothing is lost

    def test_an_unchanged_value_does_not_rewrite_the_line(self):
        """Checks: An unchanged value does not rewrite the line."""
        self.write("fb=fbpass   # my comment\n")
        S.sync_file(self.file, self.kc, "svc", export=True)
        self.assertEqual(self.read(), "fb=fbpass   # my comment\n")

    def test_value_with_a_line_break_is_not_exported(self):
        """Checks: Value with a line break is not exported."""
        self.assertIsNone(S.format_value("a\nb"))
        self.assertEqual(S.format_value(" a"), '" a"')
        self.assertEqual(S.parse_value(S.format_value('say "hi" #1')), 'say "hi" #1')

    def test_file_permissions_stay_private(self):
        """Checks: File permissions stay private."""
        self.write("google=pw1\n")
        os.chmod(self.file, 0o644)
        S.sync_file(self.file, self.kc, "svc")
        self.assertEqual(os.stat(self.file).st_mode & 0o777, 0o600)

    def test_old_keychain_word_still_means_keychain(self):
        """Checks: Old keychain word still means keychain."""
        self.write("fb=keychain\n")
        secrets, _ = S.read_secrets(self.file, self.kc, "svc")
        self.assertEqual((secrets[0].value, secrets[0].source), ("fbpass", "keychain"))


class SecretCommands(CliCase):
    """Tests of "secret commands" (test_step19.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: ml secret name prints only the value; ml secret without a name prints every pair; a name only in the keychain is found and a missing one says how to add it; search shows the value as is and enter copies it."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.runner = support.FakeKeychain({"google": "password_of_google", "wifi": "my home password"})
        self.secret = self.tmp / "s" / "secrets.env"
        self.secret.parent.mkdir()
        self.secret.write_text("# Google\ngoogle=\nwifi=\n", encoding="utf-8")
        os.chmod(self.secret, 0o600)
        self.config = str(self.write_config(support.good_config([self.tmp / "Applications"], secret={"file": str(self.secret)})))

    def test_ml_secret_name_prints_only_the_value(self):
        """Checks: Ml secret name prints only the value."""
        code, out, _ = self.call("secret", "google")
        self.assertEqual((code, out), (0, "password_of_google\n"))

    def test_ml_secret_without_a_name_prints_every_pair(self):
        """Checks: Ml secret without a name prints every pair."""
        code, out, _ = self.call("secret")
        self.assertEqual(code, 0)
        self.assertIn("google", out)
        self.assertIn("password_of_google", out)
        self.assertIn("my home password", out)

    def test_a_name_only_in_the_keychain_is_found_and_a_missing_one_says_how_to_add_it(self):
        """Checks: A name only in the keychain is found and a missing one says how to add it."""
        self.runner.store["other"] = "xyz"
        self.assertEqual(self.call("secret", "other")[1], "xyz\n")
        code, _, err = self.call("secret", "nothere")
        self.assertEqual(code, 1)
        self.assertIn("ml secret-set nothere", err)

    def test_search_shows_the_value_as_is_and_enter_copies_it(self):
        """Checks: Search shows the value as is and enter copies it."""
        rows = {r["title"]: r for r in json.loads(self.call("search", "secret", "--json")[1])["results"]}
        self.assertIn("password_of_google", rows["google"]["subtitle"])
        code, out, _ = self.call("run", "secret google", "--yes", "--json")
        self.assertEqual(self.runner.inputs[0], "password_of_google")
        self.assertNotIn("password_of_google", out)  # the answer for the window stays clean

    def test_launcher_secret_set_row_and_enter_write_the_keychain(self):
        """Checks: Launcher secret set row and enter write the keychain."""
        for query in ("secret-set wifi my new password", "secret set wifi my new password"):
            data = json.loads(self.call("search", query, "--json")[1])
            self.assertEqual(data["mode"], "secret_set")
            row = data["results"][0]
            self.assertEqual((row["action"], row["title"]), ("secret_set", "Save wifi in the Keychain"))
        code, out, _ = self.call("run", "secret-set wifi my new password", "--yes", "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.runner.store["wifi"], "my new password")
        self.assertNotIn("my new password", out)

    def test_launcher_secret_set_hints_when_something_is_missing(self):
        """Checks: Launcher secret set hints when something is missing."""
        for query, word in (("secret-set", "secret-set NAME VALUE"), ("secret-set wifi", "value of wifi"), ("secret-set a/b x", "not a good name")):
            row = json.loads(self.call("search", query, "--json")[1])["results"][0]
            self.assertEqual(row["kind"], "prefix")
            self.assertIn(word, row["subtitle"])

    def test_cli_secret_set_takes_several_words_and_cleans_an_old_plain_value(self):
        """Checks: Cli secret set takes several words and cleans an old plain value."""
        self.secret.write_text("wifi=old plain value\n", encoding="utf-8")
        import subprocess
        from unittest import mock
        with mock.patch.object(subprocess, "run", lambda c, check=False: type("R", (), {"returncode": 0})()):
            code, _, _ = self.call("secret-set", "wifi", "my", "new", "password")
        self.assertEqual(code, 0)
        self.assertEqual(self.secret.read_text(), "wifi=\n")  # the old value would otherwise overwrite the new one at the next read

    def test_keep_secret_shows_the_values_before_opening_the_editor(self):
        """Checks: Keep secret shows the values before opening the editor."""
        item = Item("cmd:keep_secret", "keep_secret", "command", "edit_secret", target=str(self.secret))
        opts = RunOptions(secret_file=str(self.secret), secret_service="justtothepoint-toolkit", editor_command=("editor", "{path}"))
        result = edit_secret(item, runner=self.runner, options=opts)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(self.secret.read_text(), '# Google\ngoogle=password_of_google\nwifi=my home password\n')
        self.assertEqual(self.runner.calls[-1], ["editor", str(self.secret)])  # the editor was started AFTER the file was filled

    def test_the_word_is_in_the_help_with_gui_and_cli_examples(self):
        """Checks: The word is in the help with gui and cli examples."""
        import mycatalog
        from myconfig import load_config
        config = load_config(__import__("pathlib").Path(self.config))
        text = "\n".join(f"{e.launcher}\n{e.cli}" for e in mycatalog.entries(config) if e.word in ("secret", "secret-set", "keep_secret"))
        for needle in ("GUI:", "CLI:", "ml secret google", "ml secret-set google"):
            self.assertIn(needle, text)



class EmojiData(unittest.TestCase):
    """Tests of "emoji data" (test_step19.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: data has every category and good names; categories and words; favorites file defaults add remove and broken file."""
    def test_data_has_every_category_and_good_names(self):
        """Checks: Data has every category and good names."""
        import myemoji
        entries = myemoji.load_all()
        self.assertGreater(len(entries), 1500)
        self.assertEqual({e.category for e in entries}, set(myemoji.CATEGORIES) - {"my_favorites"})
        brain = myemoji.lookup("🧠")
        self.assertEqual((brain.name, brain.category), ("brain", "people"))
        self.assertEqual(myemoji.lookup("❤").char, "❤️")  # with or without the invisible VS16
        self.assertEqual(myemoji.search(myemoji.load_all(), "spain")[0].char, "🇪🇸")
        self.assertEqual(myemoji.search(myemoji.load_all(), "pray")[0].char, "🙏")  # an extra word, not in the official name

    def test_categories_and_words(self):
        """Checks: Categories and words."""
        import myemoji
        self.assertEqual(myemoji.split_query("smiley happy"), ("smileys", "happy"))
        self.assertEqual(myemoji.split_query("fav"), (myemoji.FAVORITES, ""))
        self.assertEqual(myemoji.split_query("brain"), ("", "brain"))
        self.assertEqual(myemoji.match_category("sym"), "symbols")
        self.assertEqual(myemoji.match_category("xyz"), "")

    def test_favorites_file_defaults_add_remove_and_broken_file(self):
        """Checks: Favorites file defaults add remove and broken file."""
        import myemoji, tempfile
        path = os.path.join(tempfile.mkdtemp(), "sub", "fav.json")
        self.assertEqual(myemoji.read_favorites(path), myemoji.DEFAULT_FAVORITES)  # no file: the defaults
        self.assertTrue(myemoji.add_favorite(path, "🧠") is False)  # already a default
        self.assertTrue(myemoji.add_favorite(path, "🌍"))
        self.assertFalse(myemoji.add_favorite(path, "🌍"))
        self.assertIn("🌍", myemoji.read_favorites(path))
        self.assertTrue(myemoji.remove_favorite(path, "🌍"))
        self.assertFalse(myemoji.remove_favorite(path, "🌍"))
        with open(path, "w") as f:
            f.write("{broken")
        favorites, problem = myemoji.read_favorites_checked(path)
        self.assertEqual(favorites, myemoji.DEFAULT_FAVORITES)
        self.assertIn("could not be read", problem)


class EmojiCommands(CliCase):
    """Tests of "emoji commands" (test_step19.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: emoji alone lists the categories and enter opens one; a category a search and both; enter copies the emoji; emoji add in the launcher by name and by character."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.fav = self.tmp / "fav.json"
        self.config = str(self.write_config(support.good_config([self.tmp / "Applications"], emoji={"favorites_file": str(self.fav)})))

    def rows(self, query):
        """Run `ml search <query> --json` and return the parsed answer.

        Args:
            query: the text typed in the launcher, e.g. "emoji".

        Returns:
            tuple: (whole parsed JSON dict, its list of result rows).
        """
        data = json.loads(self.call("search", query, "--json")[1])
        return data, data["results"]

    def test_emoji_alone_lists_the_categories_and_enter_opens_one(self):
        """Checks: Emoji alone lists the categories and enter opens one."""
        data, rows = self.rows("emoji")
        self.assertEqual(data["mode"], "emoji")
        self.assertEqual([r["title"] for r in rows][:3], ["My favorites", "Smileys & Emotion", "People & Body"])
        self.assertEqual(rows[1]["complete"], "emoji smileys ")
        self.assertEqual(rows[1]["kind"], "prefix")

    def test_a_category_a_search_and_both(self):
        """Checks: A category a search and both."""
        _, rows = self.rows("emoji smileys")
        self.assertTrue(rows[0]["title"].startswith("☠️") or rows[0]["kind"] == "emoji")
        self.assertTrue(all(r["kind"] == "emoji" for r in rows))
        _, rows = self.rows("emoji brain")
        self.assertEqual((rows[0]["title"], rows[0]["action"], rows[0]["target"]), ("🧠  brain", "copy_emoji", "🧠"))
        self.assertIn("⭐", rows[0]["subtitle"])  # a default favorite is marked
        _, rows = self.rows("emoji smileys sleep")
        self.assertTrue(rows and all("sleep" in (r["title"] + r["subtitle"]).lower() for r in rows))
        _, rows = self.rows("emoji my_favorites")
        self.assertEqual([r["target"] for r in rows][:3], ["🙏", "❤️", "😀"])

    def test_enter_copies_the_emoji(self):
        """Checks: Enter copies the emoji."""
        runner = support.FakeRunner()
        code, out, _ = self.call("run", "emoji brain", "--yes", "--json", runner=runner)
        self.assertEqual((code, runner.inputs[0]), (0, "🧠"))

    def test_emoji_add_in_the_launcher_by_name_and_by_character(self):
        """Checks: Emoji add in the launcher by name and by character."""
        for query in ("emoji-add brain", "emoji add brain", "emoji-add 🧠"):
            data, rows = self.rows(query)
            self.assertEqual(data["mode"], "emoji_add")
            self.assertEqual((rows[0]["action"], rows[0]["target"]), ("emoji_favorite", "🧠"))
            self.assertIn("brain", rows[0]["title"])  # the caption: you see WHAT you add
        code, out, _ = self.call("run", "emoji-add earth globe europe", "--yes", "--json")
        self.assertEqual(code, 0, out)
        self.assertIn("🌍", json.loads(self.fav.read_text())["favorites"])
        _, rows = self.rows("emoji-remove earth")
        self.assertEqual(rows[0]["title"][:6], "Remove")
        self.assertEqual(self.call("run", "emoji-remove earth", "--yes", "--json")[0], 0)
        self.assertNotIn("🌍", json.loads(self.fav.read_text())["favorites"])

    def test_hints_when_nothing_is_typed_or_found(self):
        """Checks: Hints when nothing is typed or found."""
        self.assertIn("emoji-add 🧠", self.rows("emoji-add")[1][0]["subtitle"])
        self.assertEqual(self.rows("emoji-add qqqqzzzz")[1][0]["kind"], "prefix")
        self.assertEqual(self.rows("emoji smileys qqqqzzzz")[1][0]["kind"], "prefix")

    def test_cli_lists_searches_and_copies(self):
        """Checks: Cli lists searches and copies."""
        code, out, _ = self.call("emoji")
        self.assertIn("smileys", out)
        self.assertIn("my_favorites", out)
        code, out, _ = self.call("emoji", "brain")
        self.assertIn("🧠  brain", out)
        runner = support.FakeRunner()
        code, out, _ = self.call("emoji", "flags", "spain", "--copy", runner=runner)
        self.assertEqual(runner.inputs, ["🇪🇸"])
        self.assertEqual(self.call("emoji", "qqqqzzzz")[0], 1)

    def test_cli_emoji_add_and_remove(self):
        """Checks: Cli emoji add and remove."""
        code, out, _ = self.call("emoji-add", "🌍")
        self.assertIn("added to my_favorites", out)
        self.assertIn("already", self.call("emoji-add", "🌍")[1])
        code, out, _ = self.call("emoji-add", "earth", answers=["1"])  # several globes: asks which
        self.assertEqual(code, 0)
        self.assertEqual(self.call("emoji-add", "qqqqzzzz")[0], 1)
        self.assertEqual(self.call("emoji-add")[0], 2)
        self.assertEqual(self.call("emoji-add", "globe", answers=[""])[0], 1)  # cancelled
        code, out, _ = self.call("emoji-remove", "🌍")
        self.assertIn("removed", out)
        self.assertEqual(self.call("emoji-remove", "qqqqzzzz")[0], 1)

    def test_the_word_is_reserved_and_documented(self):
        """Checks: The word is reserved and documented."""
        import mycatalog
        from myconfig import load_config
        config = load_config(__import__("pathlib").Path(self.config))
        words = {e.word for e in mycatalog.entries(config)}
        self.assertTrue({"emoji", "emoji-add", "emoji-remove"} <= words)
        self.assertEqual(config.emoji_favorites_file, self.fav)
        self.assertTrue(config.emoji_paste)





class DocsStayComplete(unittest.TestCase):
    """The documentation cannot silently fall behind: a new command, `ml` subcommand or setting fails these tests until it is written down."""

    ROOT = __import__("pathlib").Path(__file__).resolve().parent.parent

    def doc(self, name):
        """Read one documentation file of the project.

        Args:
            name: file name inside docs/, e.g. "README.md".

        Returns:
            str: its utf-8 text, which the tests search for the names of commands and settings.
        """
        return (self.ROOT / "docs" / name).read_text(encoding="utf-8")

    def test_every_settings_section_and_key_is_in_settings_md(self):
        """Checks: Every settings section and key is in settings md."""
        text = self.doc("settings.md")
        data = json.loads((self.ROOT / "conf" / "myconfiguration.json").read_text(encoding="utf-8"))
        missing = []
        for section, value in data.items():
            if section == "commands":
                continue
            if section not in text and f"{section}." not in text:
                missing.append(section)
            if isinstance(value, dict):
                missing += [f"{section}.{key}" for key in value if key not in text]
        self.assertEqual(missing, [], "settings.md does not mention: " + ", ".join(missing))

    def test_every_ml_subcommand_is_in_use_cli_md(self):
        """Checks: Every ml subcommand is in use cli md."""
        import argparse
        text = self.doc("use_cli.md")
        import mylauncher as M
        parser = M.make_parser()
        sub = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)][0]
        missing = [name for name in sub.choices if "_" not in name and name not in text]
        self.assertEqual(missing, [], "use_cli.md does not mention: " + ", ".join(missing))

    def test_every_launcher_word_is_in_use_gui_md(self):
        """Checks: Every launcher word is in use gui md."""
        import mycatalog
        from myconfig import load_config
        text = self.doc("use_gui.md")
        config = load_config(self.ROOT / "conf" / "myconfiguration.json")
        missing = [e.word for e in mycatalog.entries(config) if e.word and e.word not in ("links",) and e.word.replace("_", " ") not in text and e.word not in text]
        self.assertEqual(missing, [], "use_gui.md does not mention: " + ", ".join(missing))

    def test_every_command_has_gui_cli_and_an_example_in_its_help(self):
        """Checks: Every command has gui cli and an example in its help."""
        import mycatalog, myhelp
        from myconfig import load_config
        config = load_config(self.ROOT / "conf" / "myconfiguration.json")
        rows, _ = myhelp.launcher_rows(config, None)
        for row in rows:
            if not row.uid.startswith("cmd:"):
                continue
            for needle in ("In the launcher window (GUI):", "In a terminal (CLI,", "Example:"):
                self.assertIn(needle, row.detail, f"help {row.uid} lacks {needle!r}")

    def test_docs_index_lists_every_doc_file(self):
        """Checks: Docs index lists every doc file."""
        index = self.doc("README.md")
        for path in sorted((self.ROOT / "docs").glob("*.md")):
            if path.name != "README.md":
                self.assertIn(path.name, index, f"docs/README.md does not list {path.name}")



if __name__ == "__main__":
    unittest.main()
