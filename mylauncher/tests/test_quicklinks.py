"""myquicklinks.py and split_prefix: the web searches."""

import unittest

import support
from myquicklinks import Quicklink, build_url, load_quicklinks, parse_quicklinks, site_name
from mysearch import split_prefix
from mytypes import ConfigError


class Building(unittest.TestCase):
    """Tests of "building" (test_quicklinks.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: placeholder is replaced; without placeholder the query goes at the end; special characters are encoded; empty query."""
    def test_placeholder_is_replaced(self):
        """Checks: Placeholder is replaced."""
        link = Quicklink("g", "https://www.google.com/search?q={query}&hl=en", "google.com")
        self.assertEqual(build_url(link, "hello"), "https://www.google.com/search?q=hello&hl=en")

    def test_without_placeholder_the_query_goes_at_the_end(self):
        """Checks: Without placeholder the query goes at the end."""
        link = Quicklink("jttp", "https://justtothepoint.com/search/?query=", "x")
        self.assertEqual(build_url(link, "python tips"), "https://justtothepoint.com/search/?query=python+tips")

    def test_special_characters_are_encoded(self):
        """Checks: Special characters are encoded."""
        link = Quicklink("g", "https://x.test/?q={query}", "x")
        self.assertEqual(build_url(link, "c++ & más"), "https://x.test/?q=c%2B%2B+%26+m%C3%A1s")

    def test_empty_query(self):
        """Checks: Empty query."""
        link = Quicklink("g", "https://x.test/?q={query}", "x")
        self.assertEqual(build_url(link, "   "), "https://x.test/?q=")

    def test_site_name(self):
        """Checks: Site name."""
        self.assertEqual(site_name("https://www.youtube.com/results?x=1"), "youtube.com")
        self.assertEqual(site_name("http://localhost:8000/a"), "localhost")


class Parsing(unittest.TestCase):
    """Tests of "parsing" (test_quicklinks.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: valid; errors name the entry; duplicates and reserved."""
    def bad(self, data, *words):
        """Assert that parse_quicklinks rejects `data` and the message has all `words`.

        Args:
            data: the quicklinks list.
            *words: texts that must appear in the ConfigError message.
        """
        with self.assertRaises(ConfigError) as ctx:
            parse_quicklinks(data, "q.json", reserved=("kill",))
        for word in words:
            self.assertIn(word, str(ctx.exception))

    def test_valid(self):
        """Checks: Valid."""
        links = parse_quicklinks([{"keyword": "YT", "url": "https://www.youtube.com/r?q={query}"}, {"keyword": "a", "url": "http://a.test/", "title": " A "}])
        self.assertEqual([(l.keyword, l.title) for l in links], [("yt", "youtube.com"), ("a", "A")])

    def test_errors_name_the_entry(self):
        """Checks: Errors name the entry."""
        self.bad({}, "must be a list")
        self.bad(["x"], "q.json[0]")
        self.bad([{"url": "https://a.test"}], "q.json[0].keyword")
        self.bad([{"keyword": "two words", "url": "https://a.test"}], "ONE word")
        self.bad([{"keyword": "", "url": "https://a.test"}], "keyword")
        self.bad([{"keyword": "a"}], "q.json[0].url")
        self.bad([{"keyword": "a", "url": "ftp://a.test"}], "http")
        self.bad([{"keyword": "a", "url": "javascript:alert(1)"}], "http")
        self.bad([{"keyword": "a", "url": "https://a.test", "title": 3}], "title")

    def test_duplicates_and_reserved(self):
        """Checks: Duplicates and reserved."""
        url = "https://a.test"
        self.bad([{"keyword": "a", "url": url}, {"keyword": "A", "url": url}], "twice")
        self.bad([{"keyword": "kill", "url": url}], "reserved")


class Loading(support.TempDirCase):
    """Tests of "loading" (test_quicklinks.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: missing file means no quicklinks; invalid json says where; the shipped file has the three examples."""
    def test_missing_file_means_no_quicklinks(self):
        """Checks: Missing file means no quicklinks."""
        self.assertEqual(load_quicklinks(self.tmp / "nope.json"), ())

    def test_invalid_json_says_where(self):
        """Checks: Invalid json says where."""
        path = self.tmp / "q.json"
        path.write_text("[\n {,\n]")
        with self.assertRaises(ConfigError) as ctx:
            load_quicklinks(path)
        self.assertIn("line 2", str(ctx.exception))

    def test_the_shipped_file_has_the_three_examples(self):
        """Checks: The shipped file has the three examples."""
        links = load_quicklinks(support.ROOT / "conf" / "quicklinks.json", reserved=("kill",))
        self.assertEqual({l.keyword: l.url for l in links}, {
            "jttp": "https://justtothepoint.com/search/?query=",
            "google": "https://www.google.com/search?q={query}",
            "yt": "https://www.youtube.com/results?search_query={query}",
        })


class SplitPrefix(unittest.TestCase):
    """Tests of "split prefix" (test_quicklinks.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: cases."""
    def test_cases(self):
        """Checks: Cases."""
        self.assertEqual(split_prefix("yt lofi beats"), ("yt", "lofi beats"))
        self.assertEqual(split_prefix("YT  lofi  "), ("yt", "lofi"))
        self.assertEqual(split_prefix("yt "), ("yt", ""))
        self.assertEqual(split_prefix("  yt x"), ("yt", "x"))
        self.assertIsNone(split_prefix("yt"))
        self.assertIsNone(split_prefix(""))
        self.assertIsNone(split_prefix("   "))


if __name__ == "__main__":
    unittest.main()
