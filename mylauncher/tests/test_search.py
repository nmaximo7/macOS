"""mysearch.py: matching, ranking and autocomplete."""

import unittest

import support  # noqa: F401  (puts cli/ on the import path)
from mysearch import (
    SCORE_EXACT,
    SCORE_FUZZY,
    SCORE_INSIDE,
    SCORE_STARTS,
    SCORE_WORD,
    complete,
    normalize,
    rank,
    score_text,
)
from mytypes import Item

SHUTDOWN = Item("cmd:shutdown", "Shutdown", "command", "shutdown", keywords=("shut down", "power off"), confirm=True)


def app(name):
    """Build an "open app" Item called "Run <name>" for /Applications/<name>.app."""
    return Item(f"app:{name}", f"Run {name}", "app", "open_app", target=f"/Applications/{name}.app")


ITEMS = [SHUTDOWN, app("Obsidian"), app("Safari"), app("Visual Studio Code"), app("Café"), app("Zen")]


def titles(matches):
    """Return the titles of the matches, in order."""
    return [m.item.title for m in matches]


class Normalize(unittest.TestCase):
    """Tests of "normalize" (test_search.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: lower case spaces and accents; accents can be kept."""
    def test_lower_case_spaces_and_accents(self):
        """Checks: Lower case spaces and accents."""
        self.assertEqual(normalize("  Café   OBS "), "cafe obs")

    def test_accents_can_be_kept(self):
        """Checks: Accents can be kept."""
        self.assertEqual(normalize("Café", ignore_accents=False), "café")


class Scores(unittest.TestCase):
    """Tests of "scores" (test_search.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: each rule; the rules are in order; fuzzy can be turned off; fuzzy needs the right order."""
    def test_each_rule(self):
        """Checks: Each rule."""
        self.assertEqual(score_text("shutdown", "shutdown"), SCORE_EXACT)
        self.assertEqual(score_text("shut", "shutdown"), SCORE_STARTS)
        self.assertEqual(score_text("obs", "run obsidian"), SCORE_WORD)
        self.assertEqual(score_text("sidi", "run obsidian"), SCORE_INSIDE)
        self.assertEqual(score_text("rsfr", "run safari"), SCORE_FUZZY)
        self.assertEqual(score_text("xyz", "run safari"), 0)

    def test_the_rules_are_in_order(self):
        """Checks: The rules are in order."""
        self.assertGreater(SCORE_EXACT, SCORE_STARTS)
        self.assertGreater(SCORE_STARTS, SCORE_WORD)
        self.assertGreater(SCORE_WORD, SCORE_INSIDE)
        self.assertGreater(SCORE_INSIDE, SCORE_FUZZY)
        self.assertGreater(SCORE_FUZZY, 0)

    def test_fuzzy_can_be_turned_off(self):
        """Checks: Fuzzy can be turned off."""
        self.assertEqual(score_text("sfr", "run safari", fuzzy=False), 0)

    def test_fuzzy_needs_the_right_order(self):
        """Checks: Fuzzy needs the right order."""
        self.assertEqual(score_text("frs", "run safari", fuzzy=True), 0)

    def test_empty_query_matches_everything_a_little(self):
        """Checks: Empty query matches everything a little."""
        self.assertEqual(score_text("", "anything"), 1)


class Ranking(unittest.TestCase):
    """Tests of "ranking" (test_search.py): 10 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: lower and upper case are the same; run prefix finds apps; word in the middle of a title; keywords find the command."""
    def test_lower_and_upper_case_are_the_same(self):
        """Checks: Lower and upper case are the same."""
        self.assertEqual(titles(rank(ITEMS, "OBS")), titles(rank(ITEMS, "obs")))
        self.assertEqual(titles(rank(ITEMS, "obs")), ["Run Obsidian"])

    def test_run_prefix_finds_apps(self):
        """Checks: Run prefix finds apps."""
        self.assertEqual(titles(rank(ITEMS, "run obs")), ["Run Obsidian"])

    def test_word_in_the_middle_of_a_title(self):
        """Checks: Word in the middle of a title."""
        self.assertEqual(titles(rank(ITEMS, "code")), ["Run Visual Studio Code"])
        self.assertIn("Run Visual Studio Code", titles(rank(ITEMS, "studio")))

    def test_keywords_find_the_command(self):
        """Checks: Keywords find the command."""
        self.assertEqual(titles(rank(ITEMS, "power")), ["Shutdown"])
        self.assertEqual(titles(rank(ITEMS, "shut down")), ["Shutdown"])

    def test_accents_are_ignored_by_default(self):
        """Checks: Accents are ignored by default."""
        self.assertEqual(titles(rank(ITEMS, "cafe")), ["Run Café"])
        self.assertEqual(titles(rank(ITEMS, "cafe", ignore_accents=False, fuzzy=False)), [])

    def test_best_score_first(self):
        # "s": Shutdown starts with it (80); apps only have a WORD starting with it (60): Safari, Studio
        """Checks: Best score first."""
        result = rank(ITEMS, "s", fuzzy=False)
        self.assertEqual(result[0].item.title, "Shutdown")
        self.assertEqual(result[0].score, SCORE_STARTS)

    def test_ties_put_commands_first_then_alphabetical(self):
        """Checks: Ties put commands first then alphabetical."""
        everything = rank(ITEMS, "")
        self.assertEqual(everything[0].item.title, "Shutdown")
        self.assertEqual(titles(everything)[1:], sorted(titles(everything)[1:], key=normalize))

    def test_limit(self):
        """Checks: Limit."""
        self.assertEqual(len(rank(ITEMS, "", limit=3)), 3)

    def test_no_match(self):
        """Checks: No match."""
        self.assertEqual(rank(ITEMS, "qqq"), [])

    def test_whitespace_only_query_is_empty(self):
        """Checks: Whitespace only query is empty."""
        self.assertEqual(len(rank(ITEMS, "   ")), len(ITEMS))


class Bonus(unittest.TestCase):
    """Tests of "bonus" (test_search.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: bonus reorders equal matches; empty query puts favourites first; a small bonus never beats a better kind of match; bonus is not given to items that do not match."""
    def test_bonus_reorders_equal_matches(self):
        """Checks: Bonus reorders equal matches."""
        used = {"app:Zen": 7}
        result = rank(ITEMS, "z", fuzzy=False, bonus=lambda i: min(used.get(i.id, 0) * 2, 10))
        self.assertEqual(result[0].item.title, "Run Zen")
        self.assertEqual(result[0].score, SCORE_WORD + 10)

    def test_empty_query_puts_favourites_first(self):
        """Checks: Empty query puts favourites first."""
        used = {"app:Safari": 3, "app:Zen": 5}
        result = rank(ITEMS, "", bonus=lambda i: used.get(i.id, 0))
        self.assertEqual(titles(result)[:3], ["Run Zen", "Run Safari", "Shutdown"])

    def test_a_small_bonus_never_beats_a_better_kind_of_match(self):
        """Checks: A small bonus never beats a better kind of match."""
        items = [app("Obsidian"), app("Zen Obs")]
        # "obs": Obsidian = a word starts with it (60); "Zen Obs" also (60). Make an INSIDE match with the max bonus:
        inside = Item("app:Xobsx", "Run Xobsx", "app", "open_app")
        result = rank([*items, inside], "obs", bonus=lambda i: 10 if i.id == "app:Xobsx" else 0)
        self.assertEqual(result[-1].item.id, "app:Xobsx")  # 40 + 10 = 50 < 60

    def test_bonus_is_not_given_to_items_that_do_not_match(self):
        """Checks: Bonus is not given to items that do not match."""
        self.assertEqual(rank(ITEMS, "qqq", bonus=lambda i: 10), [])


class Complete(unittest.TestCase):
    """Tests of "complete" (test_search.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: item with its own completion wins; completion is the best title in lower case; no match keeps the text."""
    def test_item_with_its_own_completion_wins(self):
        """Checks: Item with its own completion wins."""
        hint = Item("link:yt", "Search youtube.com (yt <text>)", "prefix", "prefix_hint", keywords=("yt",), complete="yt ")
        self.assertEqual(complete("y", rank([hint], "y")), "yt ")


    def test_completion_is_the_best_title_in_lower_case(self):
        """Checks: Completion is the best title in lower case."""
        self.assertEqual(complete("obs", rank(ITEMS, "obs")), "run obsidian")
        self.assertEqual(complete("shu", rank(ITEMS, "shu")), "shutdown")

    def test_no_match_keeps_the_text(self):
        """Checks: No match keeps the text."""
        self.assertEqual(complete("qqq", []), "qqq")


if __name__ == "__main__":
    unittest.main()
