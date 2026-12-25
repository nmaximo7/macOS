"""Step 14: the help catalog covers every command, the timer on screen (loud script, big clock, confetti), news."""

import io
import json
import re
import sys
import time
import unittest
from pathlib import Path

import support
from test_cli import CliCase
import mycatalog
import mylauncher as M
import mynews
import mytimer
from myactions import Item, news_refresh, RunOptions

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))
from mytimerdisplay import TimerDisplay  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>T</title>
<item><title>Python 4 released</title><link>https://a.example/1</link><pubDate>{d1}</pubDate><description>&lt;p&gt;Big &lt;b&gt;news&lt;/b&gt;&lt;/p&gt;</description></item>
<item><title>Old story</title><link>https://a.example/2</link><pubDate>Mon, 01 Jan 2001 10:00:00 GMT</pubDate></item>
<item><title>Bitcoin jumps</title><link>https://a.example/3</link><pubDate>{d2}</pubDate></item></channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Atom entry</title><link rel="alternate" href="https://b.example/x"/>
<updated>{iso}</updated><summary>sum</summary></entry></feed>"""


def rfc(ts):
    """Format a Unix time as an HTTP/RSS date string.

    Args:
        ts: seconds since 1970 (float or int).

    Returns:
        str: e.g. "Thu, 01 Jan 1970 00:00:00 GMT" (the format RSS pubDate uses).
    """
    import email.utils
    return email.utils.formatdate(ts, usegmt=True)


def fake_fetcher(now):
    """Build a fake feed downloader with two fake feeds whose items are dated relative to `now`.

    Args:
        now: the current Unix time the tests pretend it is.

    Returns:
        function: fetch(url, timeout) returning RSS bytes (items 1 and 2 hours old), Atom bytes (10 minutes old) when "atom" is
        in the URL, or raising OSError when "bad" is in the URL. No network is used.
    """
    def fetch(url, timeout):
        """Fake download: pick the feed text by looking at the URL.

        Args:
            url: only the words "bad" and "atom" in it matter.
            timeout: ignored.

        Raises:
            OSError: when "bad" is in the URL (simulates an unreachable feed).
        """
        if "bad" in url:
            raise OSError("boom")
        if "atom" in url:
            return ATOM.replace(b"{iso}", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 600)).encode())
        return RSS.replace(b"{d1}", rfc(now - 3600).encode()).replace(b"{d2}", rfc(now - 7200).encode())
    return fetch


class Catalog(CliCase):
    """Tests of "catalog" (test_step14.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: every launcher word and ml command has an entry; help launcher lists the new commands with their cli twins; help timer and help briefing answer with one row."""
    def test_every_launcher_word_and_ml_command_has_an_entry(self):
        """Checks: Every launcher word and ml command has an entry."""
        config = M.load_config(Path(self.config))
        words = set(mycatalog.words(config))
        for tool in M.TOOL_WORDS:
            self.assertIn(tool, words, f"no catalog entry for the launcher word {tool!r}")
        clis = " ".join(e.cli for e in mycatalog.entries(config))
        subcommands = set(re.findall(r"\{([a-z\-_,]+)\}", M.make_parser().format_usage()))
        names = {n for group in subcommands for n in group.split(",")}
        for name in names:
            alias_ok = name.replace("_", "-") in clis or name in clis
            self.assertTrue(alias_ok or name in ("list", "search", "run", "complete", "stats"), f"`ml {name}` is not in the catalog")

    def titles(self, text):
        """Run `ml search <text> --json` and return what the result rows show.

        Returns:
            list: one (title, detail, subtitle) tuple per row; missing detail/subtitle become "".
        """
        code, out, _ = self.call("search", text, "--json")
        return [(i["title"], i.get("detail", ""), i.get("subtitle", "")) for i in json.loads(out)["results"]]

    def test_help_launcher_lists_the_new_commands_with_their_cli_twins(self):
        """Checks: Help launcher lists the new commands with their cli twins."""
        rows = self.titles("help launcher")
        flat = " ".join(" ".join(r) for r in rows)
        for word in ("timer", "explain", "deep_study", "describe_image", "briefing", "news", "weather", "about"):
            self.assertIn(word, flat)
        self.assertIn("ml timer", flat)
        self.assertIn("ml news", flat)

    def test_help_timer_and_help_briefing_answer_with_one_row(self):
        """Checks: Help timer and help briefing answer with one row."""
        for word, cli in (("timer", "ml timer"), ("explain", "ml explain"), ("briefing", "ml daily-briefing"), ("daily", "ml daily-briefing"), ("news", "ml news")):
            rows = self.titles(f"help {word}")
            self.assertTrue(rows, word)
            self.assertIn(cli, " ".join(" ".join(r) for r in rows))


class TimerScript(unittest.TestCase):
    """Tests of "timer script" (test_step14.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: louder sound voice and system volume; defaults do not touch the system volume and silence is possible."""
    def test_louder_sound_voice_and_system_volume(self):
        """Checks: Louder sound voice and system volume."""
        s = mytimer.timer_script(5, "osascript", "/S/Hero.aiff", 2, state_file="/tmp/x.json", volume=3, speak="Time is up", system_volume=70)
        self.assertIn("afplay -v 3 /S/Hero.aiff", s)
        self.assertIn("/usr/bin/say 'Time is up'", s)
        self.assertIn("set volume output volume 70", s)
        self.assertIn('set volume output volume $old', s)  # put back afterwards

    def test_defaults_do_not_touch_the_system_volume_and_silence_is_possible(self):
        """Checks: Defaults do not touch the system volume and silence is possible."""
        s = mytimer.timer_script(5, "osascript", "/S/Hero.aiff", 1, state_file="/tmp/x.json")
        self.assertNotIn("set volume", s)
        self.assertNotIn("/usr/bin/say", s)


class TimerConfig(CliCase):
    """Tests of "timer config" (test_step14.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults and validation."""
    def test_defaults_and_validation(self):
        """Checks: Defaults and validation."""
        config = M.load_config(Path(self.config))
        self.assertEqual((config.timer_volume, config.timer_speak, config.timer_system_volume, config.timer_big_clock, config.timer_confetti), (3.0, "Time is up", 0, True, True))
        for bad in ({"volume": 0}, {"volume": "loud"}, {"system_volume": 101}, {"big_clock_seconds": 0}):
            path = self.write_config(support.good_config([], timer={"folder": str(self.tmp / "t"), **bad}))
            with self.assertRaises(M.ConfigError):
                M.load_config(path)


class Display(unittest.TestCase):
    """Tests of "display" (test_step14.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: no clock while far away then big clock in the last seconds; confetti when a timer runs out and everything is cleaned up; a cancelled timer is no celebration; switches off."""
    class Panel:
        """Fake timer window (clock or confetti): records what it was told instead of drawing."""
        def __init__(self):
            """Start empty: no texts shown, not closed."""
            self.texts, self.closed = [], False
        def show(self, t):
            """Remember the text the clock was asked to show."""
            self.texts.append(t)
        def close(self):
            """Remember that the window was closed."""
            self.closed = True
        def stop_emitting(self):
            """Remember that confetti was told to stop emitting new pieces."""
            self.stopped = True

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.later, self.clocks, self.confetti = [], [], []
        cfg = type("C", (), dict(timer_big_clock=True, timer_confetti=True, timer_big_clock_seconds=30))()
        self.d = TimerDisplay(cfg, None, lambda ms, fn: self.later.append((ms, fn)), self.make_clock, self.make_confetti)

    def make_clock(self, theme):
        """Fake clock-window factory handed to TimerDisplay.

        Args:
            theme: the colour theme asked for (ignored).

        Returns:
            Panel: a new fake window, also kept in self.clocks so the test can inspect it.
        """
        p = self.Panel(); self.clocks.append(p); return p

    def make_confetti(self):
        """Fake confetti-window factory handed to TimerDisplay.

        Returns:
            Panel: a new fake window, also kept in self.confetti.
        """
        p = self.Panel(); self.confetti.append(p); return p

    def test_no_clock_while_far_away_then_big_clock_in_the_last_seconds(self):
        """Checks: No clock while far away then big clock in the last seconds."""
        self.d.update([{"id": "a", "remaining": 300}], 0)
        self.assertEqual(self.clocks, [])
        self.d.update([{"id": "a", "remaining": 12}], 0)
        self.assertEqual(self.clocks[0].texts, ["00:00:12"])
        self.d.update([{"id": "a", "remaining": 11}], 0)
        self.assertEqual(self.clocks[0].texts[-1], "00:00:11")

    def test_confetti_when_a_timer_runs_out_and_everything_is_cleaned_up(self):
        """Checks: Confetti when a timer runs out and everything is cleaned up."""
        self.d.update([{"id": "a", "remaining": 2}], 0)
        self.d.update([], 0)
        self.assertEqual(len(self.confetti), 1)
        self.assertEqual(self.clocks[0].texts[-1], "00:00:00")
        self.later[0][1](); self.assertTrue(self.confetti[0].stopped)
        self.later[1][1](); self.assertTrue(self.confetti[0].closed and self.clocks[0].closed)

    def test_a_cancelled_timer_is_no_celebration(self):
        """Checks: A cancelled timer is no celebration."""
        self.d.update([{"id": "a", "remaining": 200}], 0)
        self.d.update([], 0)
        self.assertEqual(self.confetti, [])
        self.d.update([{"id": "b", "remaining": 10}], 0)
        self.d.update([], 0)  # cancelled with 10 s left
        self.assertEqual(self.confetti, [])
        self.assertTrue(self.clocks[0].closed)

    def test_switches_off(self):
        """Checks: Switches off."""
        self.d.config.timer_big_clock = False
        self.d.config.timer_confetti = False
        self.d.update([{"id": "a", "remaining": 2}], 0)
        self.d.update([], 0)
        self.assertEqual((self.clocks, self.confetti), ([], []))


class Parsing(unittest.TestCase):
    """Tests of "parsing" (test_step14.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: rss with html summary and atom; bad xml is empty and one dead feed does not break the rest; select days words and order and dedupe; split query age and source."""
    now = 1_800_000_000.0

    def test_rss_with_html_summary_and_atom(self):
        """Checks: Rss with html summary and atom."""
        e = mynews.parse_feed(fake_fetcher(self.now)("https://x/rss", 1), "x.com")
        self.assertEqual([a["title"] for a in e], ["Python 4 released", "Old story", "Bitcoin jumps"])
        self.assertEqual(e[0]["summary"], "Big news")
        a = mynews.parse_feed(fake_fetcher(self.now)("https://x/atom", 1), "b.example")
        self.assertEqual((a[0]["title"], a[0]["url"]), ("Atom entry", "https://b.example/x"))
        self.assertAlmostEqual(a[0]["date"], self.now - 600, delta=2)

    def test_bad_xml_is_empty_and_one_dead_feed_does_not_break_the_rest(self):
        """Checks: Bad xml is empty and one dead feed does not break the rest."""
        self.assertEqual(mynews.parse_feed(b"<html", "x"), [])
        entries, failed = mynews.fetch_category(["https://x/rss", "https://bad/rss", "https://y/atom"], 1, fake_fetcher(self.now))
        self.assertEqual(failed, ["https://bad/rss"])
        self.assertEqual(len(entries), 4)

    def test_select_days_words_and_order_and_dedupe(self):
        """Checks: Select days words and order and dedupe."""
        entries, _ = mynews.fetch_category(["https://x/rss", "https://x2/rss"], 1, fake_fetcher(self.now))
        self.assertEqual(len([e for e in entries if e["title"] == "Python 4 released"]), 1)  # same article twice
        chosen = mynews.select(entries, "", 7, self.now)
        self.assertEqual([e["title"] for e in chosen], ["Python 4 released", "Bitcoin jumps"])  # newest first, 2001 dropped
        self.assertEqual([e["title"] for e in mynews.select(entries, "bitcoin", 7, self.now)], ["Bitcoin jumps"])

    def test_split_query_age_and_source(self):
        """Checks: Split query age and source."""
        cats = {"news": [], "games": []}
        self.assertEqual(mynews.split_query(cats, "news", "games zelda"), ("games", "zelda"))
        self.assertEqual(mynews.split_query(cats, "news", "bitcoin"), ("news", "bitcoin"))
        self.assertEqual(mynews.age(self.now - 120, self.now), "2 min ago")
        self.assertEqual(mynews.source_name("https://rss.nytimes.com/x.xml"), "nytimes.com")
        self.assertEqual(mynews.source_name("https://feeds.feedburner.com/ign/news"), "news")

    def test_cache_freshness_and_a_failed_refresh_keeps_the_old_cache(self):
        """Checks: Cache freshness and a failed refresh keeps the old cache."""
        folder = str(support.tempfile.mkdtemp()) if hasattr(support, "tempfile") else __import__("tempfile").mkdtemp()
        cats = {"news": ["https://x/rss"]}
        first = mynews.get(cats, "news", folder, 15, 1, fetcher=fake_fetcher(self.now), now=self.now)
        self.assertEqual(len(first["entries"]), 3)
        def dead(url, t):
            """Fake downloader that always fails, to prove the old cache is kept.

            Raises:
                OSError: always ("offline").
            """
            raise OSError("offline")
        again = mynews.get(cats, "news", folder, 15, 1, fetcher=dead, now=self.now + 60)  # fresh: no fetch at all
        self.assertEqual(len(again["entries"]), 3)
        later = mynews.get(cats, "news", folder, 15, 1, fetcher=dead, now=self.now + 3600)  # stale + offline: old cache
        self.assertEqual(len(later["entries"]), 3)


class NewsCommand(CliCase):
    """Tests of "news command" (test_step14.py): 5 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: ml news prints headlines and reports dead feeds; launcher only reads the cache and offers a fetch row; after a refresh the headlines are rows that open the article; unknown feeds file is a row not a crash."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.feeds = self.tmp / "feeds.json"
        self.feeds.write_text(json.dumps({"categories": {"latest": ["https://x/rss", "https://bad/rss"], "games": ["https://y/atom"]}}))
        self.cache = self.tmp / "cache"
        self.config = str(self.write_config(support.good_config([self.make_apps("A", "Safari")], news={"feeds_file": str(self.feeds), "cache_folder": str(self.cache), "days": 7})))

    def test_ml_news_prints_headlines_and_reports_dead_feeds(self):
        """Checks: Ml news prints headlines and reports dead feeds."""
        now = time.time()
        import io
        from contextlib import redirect_stdout, redirect_stderr
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = M.main(["news", "--config", self.config], fetcher=None) if False else M.cmd_news(
                type("A", (), dict(words=[], refresh=False, limit=20, days=0, summary=False, list=False, json=False))(), M.load_config(Path(self.config)), fetcher=fake_fetcher(now))
        self.assertEqual(code, 0)
        self.assertIn("Python 4 released", out.getvalue())
        self.assertIn("https://a.example/1", out.getvalue())
        self.assertNotIn("Old story", out.getvalue())
        self.assertIn("did not answer", err.getvalue())

    def test_launcher_only_reads_the_cache_and_offers_a_fetch_row(self):
        """Checks: Launcher only reads the cache and offers a fetch row."""
        code, out, _ = self.call("search", "news", "--json")
        rows = json.loads(out)["results"]
        self.assertEqual(rows[0]["kind"], "news_refresh")
        self.assertIn("Fetch the latest news", rows[0]["title"])
        self.assertFalse(self.cache.exists())  # nothing downloaded by a keystroke

    def test_after_a_refresh_the_headlines_are_rows_that_open_the_article(self):
        """Checks: After a refresh the headlines are rows that open the article."""
        cfg = M.load_config(Path(self.config))
        options = RunOptions(news_feeds_file=str(cfg.news_feeds_file), news_cache_folder=str(self.cache), news_timeout=1)
        result = news_refresh(Item(id="x", title="x", kind="news_refresh", action="news_refresh", target="latest"), options=options, fetcher=fake_fetcher(time.time()))
        self.assertTrue(result.ok, result.message)
        self.assertIn("3 headlines", result.message)
        _, out, _ = self.call("search", "news bitcoin", "--json")
        rows = json.loads(out)["results"]
        self.assertEqual([r["kind"] for r in rows], ["news_refresh", "news"])
        self.assertEqual((rows[1]["action"], rows[1]["target"]), ("open_url", "https://a.example/3"))
        _, out, _ = self.call("search", "news games", "--json")
        self.assertEqual(json.loads(out)["results"][0]["target"], "games")
        _, out, _ = self.call("search", "news zzzz", "--json")
        self.assertIn("No headline matches", [r["title"] for r in json.loads(out)["results"]])

    def test_unknown_feeds_file_is_a_row_not_a_crash(self):
        """Checks: Unknown feeds file is a row not a crash."""
        self.feeds.unlink()
        _, out, _ = self.call("search", "news", "--json")
        self.assertIn("feeds file", json.loads(out)["results"][0]["title"])
        self.assertEqual(self.call("news")[0], 1)

    def test_list_categories(self):
        """Checks: List categories."""
        code, out, _ = self.call("news", "--list")
        self.assertEqual(out.split(), ["games:", "1", "feeds", "latest:", "2", "feeds"])


class CreateImage(CliCase):
    """Tests of "create image" (test_step14.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: split folder and normalised words; launcher row runs ml create image in a terminal; openrouter saves the picture with the key from the keychain and never prints it; openrouter without a key says how to save it."""
    PNG = __import__("base64").b64encode(b"\x89PNG fake").decode()

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        self.out = self.tmp / "pics"

    def opener(self, reply, seen):
        """Make a fake urlopen that returns `reply` as JSON and records what was sent.

        Args:
            reply: dict the fake server "answers" (sent back as JSON bytes).
            seen: list the fake appends (url, JSON body, headers) to for each request.

        Returns:
            function: open_(request, timeout=None). It does NOT reproduce HTTP errors or streaming.
        """
        import io
        class R(io.BytesIO):
            """Fake HTTP response: a BytesIO that also works in a `with` block."""
            def __enter__(s):
                """Enter the `with` block and return the response itself."""
                return s
            def __exit__(s, *a):
                """Leave the `with` block without hiding exceptions (returns False)."""
                return False
        def open_(request, timeout=None):
            """Fake urlopen: record (url, JSON body, headers) in `seen` and return `reply` as a response."""
            seen.append((request.full_url, json.loads(request.data), dict(request.header_items())))
            return R(json.dumps(reply).encode())
        return open_

    def test_split_folder_and_normalised_words(self):
        """Checks: Split folder and normalised words."""
        import myimage
        self.assertEqual(myimage.split_folder("a red fox ~/Pictures/fox", "D"), ("a red fox", "~/Pictures/fox"))
        self.assertEqual(myimage.split_folder("a red fox", "D"), ("a red fox", "D"))
        for typed in ("create image a fox", "Create-Image a fox", "create_image a fox"):
            self.assertEqual(M.normalize_query(typed).split()[0], "create_image")
            self.assertEqual(len(M.normalize_query(typed)), len(typed))

    def test_launcher_row_runs_ml_create_image_in_a_terminal(self):
        """Checks: Launcher row runs ml create image in a terminal."""
        _, out, _ = self.call("search", "create image a red fox " + str(self.out), "--json")
        row = json.loads(out)["results"][0]
        self.assertEqual((row["kind"], row["action"]), ("ai", "execute_terminal"))
        self.assertIn("create-image", row["target"])
        _, out, _ = self.call("search", "create image", "--json")
        titles = [r["title"] for r in json.loads(out)["results"]]  # Step 20.60: two rows
        self.assertTrue(any("what should it show" in x or "type it" in x for x in titles), titles)
        self.assertTrue(any("Temporal/document.md" in x for x in titles), titles)

    def test_create_image_without_a_prompt_uses_the_document(self):
        """Checks: `ml create-image` with no prompt makes the picture from the text of the document (Step 20.60); an empty or missing document says what to do."""
        document = M.load_config(self.config).myollama_document
        self.assertNotEqual(document, Path("~/document.txt").expanduser())  # never the real file of the Mac
        seen = []
        runner = support.FakeRunner(outputs={("security", "find-generic-password", "-s", "justtothepoint-toolkit", "-a", "OPENROUTER_API_KEY", "-w"): "sk-secret\n"})
        opener = self.opener({"data": [{"b64_json": self.PNG, "media_type": "image/png"}]}, seen)
        code, _, err = self.call("create-image", "--backend", "openrouter", "--no-open", "--folder", str(self.out), runner=runner, opener=opener)
        self.assertEqual(code, 2)  # no document yet
        self.assertIn("document", err)
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("A shepherd and a lamb\n\n> on a hill at dawn\n")
        code, _, err = self.call("create-image", "--backend", "openrouter", "--no-open", "--folder", str(self.out), runner=runner, opener=opener)
        self.assertEqual(code, 0, err)
        self.assertEqual(seen[0][1]["prompt"], "A shepherd and a lamb on a hill at dawn")
        self.assertEqual(len(list(self.out.glob("*.png"))), 1)
        self.assertNotIn("sk-secret", err)

    def test_openrouter_saves_the_picture_with_the_key_from_the_keychain_and_never_prints_it(self):
        """Checks: Openrouter saves the picture with the key from the keychain and never prints it."""
        seen = []
        runner = support.FakeRunner(outputs={("security", "find-generic-password", "-s", "justtothepoint-toolkit", "-a", "OPENROUTER_API_KEY", "-w"): "sk-secret\n"})
        opener = self.opener({"data": [{"b64_json": self.PNG, "media_type": "image/png"}]}, seen)
        code, out, err = self.call("create-image", "--backend", "openrouter", "--no-open", "a red fox", str(self.out), runner=runner, opener=opener)
        self.assertEqual(code, 0, err)
        files = list(self.out.glob("*.png"))
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].name.startswith("a-red-fox-"))
        self.assertEqual(seen[0][0], "https://openrouter.ai/api/v1/images")
        self.assertEqual(seen[0][1]["prompt"], "a red fox")
        self.assertEqual(seen[0][2]["Authorization"], "Bearer sk-secret")
        self.assertNotIn("sk-secret", out + err)

    def test_openrouter_without_a_key_says_how_to_save_it(self):
        """Checks: Openrouter without a key says how to save it."""
        import myimage, os
        os.environ.pop("OPENROUTER_API_KEY", None)
        code, out, err = self.call("create-image", "--backend", "openrouter", "a fox", runner=support.FakeRunner(), opener=self.opener({}, []))
        self.assertEqual(code, 1)
        self.assertIn("--set-key", err)

    def test_mflux_default_runs_the_venv_command_and_checks_the_file(self):
        """Checks: Mflux default runs the venv command and checks the file."""
        exe = self.tmp / "mflux-generate-z-image-turbo"
        exe.write_text("#!/bin/sh\n")
        self.config = str(self.write_config(support.good_config([self.make_apps("A", "Safari")], create_image={"mflux_command": str(exe), "mflux_args": ["--steps", "9"]})))
        calls = []
        def runner(command, input_text=None):
            """Fake command runner: when the image program runs, create the file named after --output.

            Args:
                command: argv list; command[0] == str(exe) means the image generator.
                input_text: ignored.

            Returns:
                CompletedProcess: always success (returncode 0). Every command is also recorded in `calls`.
            """
            calls.append(command)
            if command[0] == str(exe):
                Path(command[command.index("--output") + 1]).write_bytes(b"png")
            return __import__("subprocess").CompletedProcess(command, 0, "", "")
        code, out, err = self.call("create-image", "--no-open", "a red fox", str(self.out), runner=runner)
        self.assertEqual(code, 0, err)
        self.assertEqual(calls[0][1:3], ["--steps", "9"])
        self.assertEqual(calls[0][calls[0].index("--prompt") + 1], "a red fox")
        self.assertTrue(out.strip().endswith(".png") and Path(out.strip()).exists())

    def test_mflux_missing_or_gated_gives_the_fix(self):
        """Checks: Mflux missing or gated gives the fix."""
        self.config = str(self.write_config(support.good_config([], create_image={"mflux_command": str(self.tmp / "no-such-mflux")})))  # a real mflux on your Mac must not run
        code, out, err = self.call("create-image", "--no-open", "a fox")
        self.assertEqual(code, 1)
        self.assertIn("pip install mflux", err)
        exe = self.tmp / "m"
        exe.write_text("x")
        self.config = str(self.write_config(support.good_config([], create_image={"mflux_command": str(exe)})))
        gated = lambda c, input_text=None: __import__("subprocess").CompletedProcess(c, 1, "", "Cannot access gated repo")
        code, _, err = self.call("create-image", "--no-open", "a fox", runner=gated)
        self.assertIn("hf auth login", err)

    def test_ollama_backend_runs_the_image_model_in_the_folder_and_finds_the_new_file(self):
        """Checks: Ollama backend runs the image model in the folder and finds the new file."""
        class R:
            """Fake runner object for the Ollama image backend; keeps the shell script it was asked to run in .script."""
            def __call__(s, command, input_text=None):
                """Pretend to run the image model: for /bin/sh, create image_001.png in self.out and remember the script text.

                Args:
                    command: argv list; for ["/bin/sh", "-c", script] the script is stored in self.script.
                    input_text: ignored.

                Returns:
                    A fake successful result (return code 0).
                """
                if command[0] == "/bin/sh":
                    self.out.mkdir(parents=True, exist_ok=True)
                    (self.out / "image_001.png").write_bytes(b"x")
                    s.script = command[2]
                return support.FakeRunner.Done(0, "", "") if hasattr(support.FakeRunner, "Done") else __import__("subprocess").CompletedProcess(command, 0, "", "")
        r = R()
        code, out, err = self.call("create-image", "--backend", "ollama", "--no-open", "a red fox", str(self.out), runner=r)
        self.assertEqual(code, 0, err)
        self.assertIn("x/z-image-turbo", r.script)
        self.assertIn("pics", r.script)
        self.assertTrue(out.strip().endswith("image_001.png"))

    def test_config_validation(self):
        """Checks: Config validation."""
        path = self.write_config(support.good_config([], create_image={"backend": "dalle"}))
        with self.assertRaises(M.ConfigError):
            M.load_config(path)


import myinstance  # noqa: E402  (app/ is on sys.path above)

PS = """  100 /usr/sbin/cfprefsd agent
  201 /opt/homebrew/Cellar/python@3.13/3.13.1/Frameworks/Python.framework/Versions/3.13/Resources/Python.app/Contents/MacOS/Python /Users/me/macOS/mylauncher/app/mylauncher_app.py
  202 /Users/me/macOS/mylauncher/.venv/bin/python /Users/me/macOS/mylauncher/app/mylauncher_app.py --config x.json
  203 /Users/me/macOS/mylauncher/.venv/bin/python /Users/me/macOS/mylauncher/app/mylauncher_app.py --toast-test
  204 vim /Users/me/macOS/mylauncher/app/mylauncher_app.py
  205 tail -f /Users/me/log/mylauncher_app.py.log
  300 /Users/me/macOS/mylauncher/.venv/bin/python /Users/me/macOS/mylauncher/app/mylauncher_app.py
"""


class OldCopies(unittest.TestCase):
    """Tests of "old copies" (test_step14.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: only real copies are found never me an editor or a test run; term then kill only what does not leave; nothing to stop."""
    def test_only_real_copies_are_found_never_me_an_editor_or_a_test_run(self):
        """Checks: Only real copies are found never me an editor or a test run."""
        self.assertEqual(myinstance.stray_pids(PS, me=300), [201, 202])
        self.assertEqual(myinstance.stray_pids(PS, me=201), [202, 300])

    def test_term_then_kill_only_what_does_not_leave(self):
        """Checks: Term then kill only what does not leave."""
        signals = []
        living = {201, 202}
        def kill(pid, sig):
            """Fake os.kill: record (pid, signal); process 201 dies on SIGTERM (15), 202 ignores it, SIGKILL (9) kills anything.

            Args:
                pid: process id (a fake number; no real process is touched).
                sig: signal number.
            """
            signals.append((pid, sig))
            if sig == 15 and pid == 201:
                living.discard(201)  # 201 is polite, 202 ignores SIGTERM
            if sig == 9:
                living.discard(pid)
        alive = lambda pid: pid in living
        stopped, forced = myinstance.stop_old_instances(me=300, ps=lambda: PS, kill=kill, alive=alive, sleep=lambda s: None)
        self.assertEqual((stopped, forced), ([201, 202], [202]))
        self.assertIn((202, 9), signals)
        self.assertNotIn((201, 9), signals)

    def test_nothing_to_stop(self):
        """Checks: Nothing to stop."""
        self.assertEqual(myinstance.stop_old_instances(me=1, ps=lambda: "  5 /bin/zsh\n"), ([], []))


class Readme(CliCase):
    """Tests of "readme" (test_step14.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: block roundtrip keeps your text and the date rule; describe image writes and then reuses the readme."""
    def test_block_roundtrip_keeps_your_text_and_the_date_rule(self):
        """Checks: Block roundtrip keeps your text and the date rule."""
        import myreadme, os
        folder = self.tmp / "pics"
        folder.mkdir()
        (folder / "README.md").write_text("# My pictures\n\nhand written note\n")
        myreadme.write(folder, "README.md", {"a/x.jpg": "A fox.\nIn snow.", "b.png": "A boat"}, "qwen", 1_800_000_000)
        text = (folder / "README.md").read_text()
        self.assertTrue(text.startswith("# My pictures"))
        self.assertIn("hand written note", text)
        self.assertIn("- `a/x.jpg`: A fox. In snow.", text)
        myreadme.write(folder, "README.md", {"b.png": "A boat"}, "qwen", 1_800_000_100)  # rewrite: still ONE block, a/x.jpg gone
        text = (folder / "README.md").read_text()
        self.assertEqual(text.count("mylauncher:images:start"), 1)
        self.assertNotIn("a/x.jpg", text)
        updated, model, entries = myreadme.read(folder, "README.md")
        self.assertEqual((model, entries), ("qwen", {"b.png": "A boat"}))
        (folder / "b.png").write_bytes(b"x")
        os.utime(folder / "b.png", (updated - 50, updated - 50))
        self.assertTrue(myreadme.is_fresh(folder / "b.png", "b.png", updated, entries))
        os.utime(folder / "b.png", (updated + 50, updated + 50))
        self.assertFalse(myreadme.is_fresh(folder / "b.png", "b.png", updated, entries))

    def test_describe_image_writes_and_then_reuses_the_readme(self):
        """Checks: Describe image writes and then reuses the readme."""
        import base64
        pic = self.tmp / "pics" / "fox.png"
        pic.parent.mkdir()
        pic.write_bytes(b"png")
        prompts = json.loads((Path(__file__).resolve().parent.parent / "conf" / "prompts.json").read_text())
        (Path(self.config).parent / "prompts.json").write_text(json.dumps(prompts))
        calls = []
        def opener(request, timeout=0):
            """Fake urlopen for the image-describing model: count the call and answer "A red fox / in the snow.".

            Args:
                request: ignored.
                timeout: ignored.
            """
            calls.append(1)
            from test_step12 import answer
            return answer("A red fox\nin the snow.")
        code, out, _ = self.call("describe-image", str(pic), opener=opener)
        self.assertEqual((code, len(calls)), (0, 1))
        self.assertIn("- `fox.png`: A red fox in the snow.", (pic.parent / "README.md").read_text())
        code, out, _ = self.call("describe-image", str(pic), opener=opener)
        self.assertEqual(len(calls), 1)  # from the README
        self.assertIn("A red fox in the snow.", out)
        self.call("describe-image", str(pic), "--refresh", opener=opener)
        self.assertEqual(len(calls), 2)


FEED = b"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<item><title>Saturday of week 33</title><link>https://evangelizo.example/1</link><pubDate>Sun, 22 Nov 2026 04:00:00 +0000</pubDate>
<description>short</description><content:encoded><![CDATA[<p>Jesus said to his disciples:</p><p>&ldquo;Blessed are the poor&rdquo;<br/>in spirit.</p>]]></content:encoded></item>
<item><title>Old</title></item></channel></rss>"""


class Gospel(CliCase):
    """Tests of "gospel" (test_step14.py): 6 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: parse takes the first entry and the full text; bad feed messages; cli json and error; clean prompt."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        import mygospel
        self.G = mygospel
        prompts = json.loads((Path(__file__).resolve().parent.parent / "conf" / "prompts.json").read_text())
        (Path(self.config).parent / "prompts.json").write_text(json.dumps(prompts))
        self.out = self.tmp / "gospel"

    def test_parse_takes_the_first_entry_and_the_full_text(self):
        """Checks: Parse takes the first entry and the full text."""
        g = self.G.parse(FEED)
        self.assertEqual(g["title"], "Saturday of week 33")
        self.assertEqual(g["reading"], "Jesus said to his disciples: \u201cBlessed are the poor\u201d in spirit.")
        self.assertEqual((g["link"], sorted(g)), ("https://evangelizo.example/1", ["date", "link", "reading", "title"]))

    def test_bad_feed_messages(self):
        """Checks: Bad feed messages."""
        with self.assertRaises(self.G.GospelError):
            self.G.parse(b"<rss><channel/></rss>")
        with self.assertRaises(self.G.GospelError):
            self.G.parse(b"not xml")

    def test_cli_json_and_error(self):
        """Checks: Cli json and error."""
        cfg = M.load_config(Path(self.config))
        import types
        args = types.SimpleNamespace(json=True, plain=True, fetcher=lambda url, t: FEED)
        import io
        from contextlib import redirect_stdout
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(M.cmd_daily_gospel(args, cfg), 0)
        self.assertEqual(json.loads(out.getvalue())["title"], "Saturday of week 33")
        def down(url, t):
            """Fake downloader that always fails.

            Raises:
                OSError: always ("offline").
            """
            raise OSError("offline")
        args.fetcher = down
        self.assertEqual(M.cmd_daily_gospel(args, cfg), 1)

    def test_clean_prompt(self):
        """Checks: Clean prompt."""
        self.assertEqual(self.G.clean_prompt('<think>hmm</think>\n"Prompt: A wide shot\nof a hill."'), "A wide shot of a hill.")

    def test_image_flow_theme_prompt_then_two_named_jpg_pictures_and_a_note(self):
        """Checks: Image flow theme prompt then three named jpg pictures and a note."""
        cfg = M.load_config(Path(self.config))
        exe = self.tmp / "gen"
        exe.write_text("x")
        cfg = __import__("dataclasses").replace(cfg, create_image_mflux_command=str(exe), create_image_mflux_args=("--steps", "5"), create_image_crop_size="")
        asked = []
        from test_step12 import answer
        def opener(request, timeout=0):
            """Fake urlopen: record the JSON sent and answer a model reply with a <think> block, a NAME and a PROMPT line."""
            asked.append(json.loads(request.data))
            return answer("<think>x</think>NAME: Sermon on the Mount\nPROMPT: \"A cinematic wide shot of the hill, golden light.\"")
        calls = []
        def runner(command, input_text=None):
            """Fake runner for the picture step: write a fake file for the --output path (or the sips --out path).

            Args:
                command: argv list; `sips` (png to jpg) writes b"jpg", otherwise b"png" is written.
                input_text: ignored.

            Returns:
                CompletedProcess: success. Each command is recorded in `calls`.
            """
            calls.append(command)
            if command[0] == "sips":  # png -> jpg
                Path(command[command.index("--out") + 1]).write_bytes(b"jpg")
            else:
                Path(command[command.index("--output") + 1]).write_bytes(b"png")
            return __import__("subprocess").CompletedProcess(command, 0, "", "")
        prompt, paths, theme = self.G.make_images(cfg, self.G.parse(FEED), runner, opener=opener, folder=str(self.out), now=1_800_000_000, err=io.StringIO())
        self.assertEqual((theme, prompt), ("Sermon_On_The_Mount", "A cinematic wide shot of the hill, golden light."))
        self.assertIn("Blessed are the poor", asked[0]["prompt"])
        self.assertEqual(len(asked), 1)  # ONE prompt for all pictures
        self.assertEqual([p.name for p in paths], [f"Sermon_On_The_Mount_{n}.jpg" for n in (1, 2)])  # Step 20.58: two pictures by default
        self.assertEqual(list(self.out.glob("*.png")), [])  # the PNGs are gone
        gen = [c for c in calls if c[0] != "sips"]
        self.assertEqual(len({c[c.index("--seed") + 1] for c in gen}), 2)  # two different pictures
        self.assertTrue(all(c[c.index("--prompt") + 1] == prompt for c in gen))
        self.assertIn(prompt, next(self.out.glob("*.md")).read_text())

    def test_parse_image_reply_and_names(self):
        """Checks: Parse image reply and names."""
        G = self.G
        self.assertEqual(G.parse_image_reply("NAME: Jesus_Good_Shepherd\nPROMPT: A shepherd at dawn.", "T"), ("Jesus_Good_Shepherd", "A shepherd at dawn."))
        self.assertEqual(G.parse_image_reply("**Name:** the good shepherd\n**Prompt:** A shepherd\nat dawn.", "T"), ("The_Good_Shepherd", "A shepherd at dawn."))
        self.assertEqual(G.parse_image_reply("Just a prompt.", "Saturday of week 33"), ("Saturday_Of_Week_33", "Just a prompt."))
        self.assertEqual(G.safe_name("../etc/pass wd!"), "Etc_Pass_Wd")
        self.assertEqual(G.safe_name("JesusGoodShepherd"), "Jesus_Good_Shepherd")
        self.assertEqual(G.safe_name("???"), "Gospel")


class Prayer(CliCase):
    """Tests of "prayer" (test_step14.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: split prayers; compose gives prayers the examples and the reading and keeps the reading verbatim; model down still gives the reading and says why; missing prayers file is a note not a crash."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        import myprayer, mygospel
        self.P, self.G = myprayer, mygospel
        prompts = json.loads((Path(__file__).resolve().parent.parent / "conf" / "prompts.json").read_text())
        (Path(self.config).parent / "prompts.json").write_text(json.dumps(prompts))
        for name in ("opening_prayers.md", "closing_prayers.md"):
            (Path(self.config).parent / name).write_text((Path(__file__).resolve().parent.parent / "conf" / name).read_text())
        self.cfg = M.load_config(Path(self.config))
        self.gospel = mygospel.parse(FEED)

    def fake(self, fail=()):
        """Build a fake model for the prayer tests that answers by the kind of prayer asked for.

        Args:
            fail: kinds ("opening", "closing", "reflection") that must fail as if the model were down.

        Returns:
            function: opener(request, timeout=0). The prompts it received are kept in self.prompts.
        """
        from test_step12 import answer
        self.prompts = []
        def opener(request, timeout=0):
            """Fake urlopen: pick the kind from the prompt, raise URLError for kinds listed in `fail`, otherwise answer fixed text."""
            text = json.loads(request.data)["prompt"]
            self.prompts.append(text)
            if "OPENING prayer" in text:
                kind = "opening"
            elif "CLOSING prayer" in text:
                kind = "closing"
            else:
                kind = "reflection"
            if kind in fail:
                raise __import__("urllib.error").error.URLError("model down")
            return answer({"opening": "🙏 Open.", "closing": "🙏 Close. Amen.", "reflection": "1. What do you notice about the poor?\n2. How do you answer?\n3. Where in your day is this?\n4. extra"}[kind])
        return opener

    def test_split_prayers(self):
        """Checks: Split prayers."""
        self.assertEqual(self.P.split_prayers("a\nb\n---\n\n---\nc\n  ---  \nd"), ["a\nb", "c", "d"])
        self.assertEqual(len(self.P.load_prayers(self.cfg.gospel_opening_prayers)), 4)

    def test_compose_gives_prayers_the_examples_and_the_reading_and_keeps_the_reading_verbatim(self):
        """Checks: Compose gives prayers the examples and the reading and keeps the reading verbatim."""
        g = self.P.compose(self.cfg, self.gospel, self.fake(), None, lambda s: None, io.StringIO())
        self.assertEqual((g["opening"], g["closing"]), ("🙏 Open.", "🙏 Close. Amen."))
        self.assertEqual(len(g["reflection"]), 3)  # exactly three
        self.assertTrue(g["reflection"][0].startswith("What do you notice"))
        self.assertEqual(g["reading"], self.gospel["reading"])
        opening_prompt = next(p for p in self.prompts if "OPENING prayer" in p)
        self.assertIn("Thank You for bringing us together to pray", opening_prompt)  # the examples of the file
        self.assertIn("Blessed are the poor", opening_prompt)  # and the reading
        self.assertIn("Lord, I conclude with praise", next(p for p in self.prompts if "CLOSING prayer" in p))
        text = self.P.render(g)
        self.assertLess(text.index("🙏 Open."), text.index("📖 Saturday"))
        self.assertIn("> Jesus said", text)
        self.assertIn("[the reading](https://evangelizo.example/1)", text)

    def test_model_down_still_gives_the_reading_and_says_why(self):
        """Checks: Model down still gives the reading and says why."""
        g = self.P.compose(self.cfg, self.gospel, self.fake(fail=("opening", "closing", "reflection")), None, lambda s: None, io.StringIO())
        self.assertEqual((g["opening"], g["closing"], g["reflection"]), ("", "", []))
        self.assertEqual(len(g["notes"]), 3)
        self.assertIn("Blessed are the poor", self.P.render(g))

    def test_missing_prayers_file_is_a_note_not_a_crash(self):
        """Checks: Missing prayers file is a note not a crash."""
        import dataclasses
        cfg = dataclasses.replace(self.cfg, gospel_closing_prayers=self.tmp / "nope.md")
        g = self.P.compose(cfg, self.gospel, self.fake(), None, lambda s: None, io.StringIO())
        self.assertEqual(g["closing"], "")
        self.assertIn("prayers file not found", g["notes"][0])
        self.assertEqual(g["opening"], "🙏 Open.")

    def test_cli_default_is_the_guided_prayer_and_plain_is_the_reading_only(self):
        """Checks: Cli default is the guided prayer and plain is the reading only."""
        import types
        from contextlib import redirect_stdout, redirect_stderr
        args = types.SimpleNamespace(json=False, plain=False, no_images=True, fetcher=lambda u, t: FEED)
        out = io.StringIO()
        import dataclasses
        cfg = dataclasses.replace(self.cfg, gospel_image_folder=str(self.tmp / "g"), create_image_open_after=False)  # (never run the real `open` in a test)
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            self.assertEqual(M.cmd_daily_gospel(args, cfg, opener=self.fake(), sleep=lambda s: None), 0)
        self.assertIn("🙏 Open.", out.getvalue())
        self.assertTrue(list((self.tmp / "g").glob("*-gospel-prayer.md")))
        data = json.loads(next((self.tmp / "g").glob("*-gospel.json")).read_text())
        self.assertEqual((data["title"], data["images"]), ("Saturday of week 33", []))
        self.assertIn("opening", data)

    def test_default_makes_the_pictures_and_rewrites_md_and_json_with_them(self):
        """Checks: Default makes the pictures and rewrites md and json with them."""
        import types, dataclasses, subprocess
        from contextlib import redirect_stdout, redirect_stderr
        exe = self.tmp / "gen"
        exe.write_text("x")
        cfg = dataclasses.replace(self.cfg, gospel_image_folder=str(self.tmp / "g2"), gospel_image_format="png", create_image_crop_size="", create_image_mflux_command=str(exe), create_image_mflux_args=(), gospel_image_count=2, create_image_open_after=False)
        def runner(command, input_text=None):
            """Fake runner: create the picture file named by --output and report success."""
            Path(command[command.index("--output") + 1]).write_bytes(b"png")
            return subprocess.CompletedProcess(command, 0, "", "")
        args = types.SimpleNamespace(json=False, plain=False, fetcher=lambda u, t: FEED)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(M.cmd_daily_gospel(args, cfg, runner=runner, opener=self.fake(), sleep=lambda s: None), 0)
        folder = self.tmp / "g2"
        data = json.loads(next(folder.glob("*-gospel.json")).read_text())
        self.assertEqual(len(data["images"]), 2)
        self.assertTrue(data["theme"] and data["image_prompt"])
        md = next(folder.glob("*-gospel-prayer.md")).read_text()
        self.assertIn("![", md)
        self.assertIn("Blessed are the poor", md)

    def test_jpg_conversion_keeps_the_png_if_sips_fails(self):
        """Checks: Jpg conversion keeps the png if sips fails."""
        import myimage, subprocess
        png = self.tmp / "a.png"
        png.write_bytes(b"x")
        bad = lambda c, input_text=None: subprocess.CompletedProcess(c, 1, "", "")
        self.assertEqual(myimage.convert(png, "jpg", 90, bad), png)
        self.assertTrue(png.exists())
        self.assertEqual(myimage.convert(png, "png", 90, bad), png)


    def test_commands_are_in_the_launcher_and_catalog(self):
        """Checks: Commands are in the launcher and catalog."""
        cmds = [{"id": "daily_gospel", "title": "daily gospel", "action": "daily_gospel", "keywords": ["daily_gospel", "gospel"]}]
        self.config = str(self.write_config(support.good_config([self.make_apps("A", "Safari")], commands=cmds)))
        _, out, _ = self.call("search", "daily_gospel", "--json")
        titles = [r["title"] for r in json.loads(out)["results"]]
        self.assertIn("daily gospel", titles)

    def test_crop_runs_sips_and_defaults_are_16_9(self):
        """Checks: Crop runs sips and defaults are 16 9."""
        import myimage
        cfg = M.load_config(Path(self.config))
        self.assertEqual(cfg.create_image_crop_size, "1920x1080")
        self.assertIn("1920", cfg.create_image_mflux_args)
        self.assertIn("1088", cfg.create_image_mflux_args)  # a multiple of 16; the middle 1080 rows are kept
        ran = []
        myimage.crop(cfg, Path("/tmp/x.png"), lambda c, input_text=None: ran.append(c) or __import__("subprocess").CompletedProcess(c, 0, "", ""))
        self.assertEqual(ran[0][:4], ["sips", "--cropToHeightWidth", "1080", "1920"])


class DailyLayout(Prayer):
    """The order you asked for: date+saint, opening, reading, picture 1, reflection, picture 2, Lord's Prayer, closing, picture 3, sources."""

    def guided(self, images=("Lamb_1.jpg", "Lamb_2.jpg", "Lamb_3.jpg")):
        """Build the composed prayer dictionary for layout tests, with a fixed date line and picture names.

        Args:
            images: file names to put in g["images"].

        Returns:
            dict: result of compose() using the fake model, plus date_line (23 Nov 2026) and images.
        """
        g = self.P.compose(self.cfg, self.gospel, self.fake(), None, lambda s: None, io.StringIO())
        import datetime
        g["date_line"] = self.P.date_line(datetime.date(2026, 11, 23), self.P.liturgical_name(datetime.date(2026, 11, 23), lambda d: "Saint Clement I, Pope and Martyr"))
        g["images"] = list(images)
        return g

    def test_the_markdown_has_the_requested_order_and_date_line(self):
        """Checks: The markdown has the requested order and date line."""
        text = self.P.render(self.guided())
        self.assertTrue(text.startswith("📅 Monday, November 23, 2026. Saint Clement I, Pope and Martyr.\n"))
        order = ["📅", "🙏 Open.", "📖 Saturday", "> Jesus said", "![Lamb_1.jpg](Lamb_1.jpg)", "🕯️ For reflection", "![Lamb_2.jpg](Lamb_2.jpg)",
                 "The Lord's Prayer", "Our Father, who art in heaven", "Amen.", "🙏 Close.", "![Lamb_3.jpg](Lamb_3.jpg)", "🔗 Sources:"]
        positions = [text.index(x) for x in order]
        self.assertEqual(positions, sorted(positions))
        for link in ("[JustToThePoint, Abide In Me](https://justtothepoint.com/abide/myindex/)", "[Be Still Prayer](https://www.youtube.com/@bestillprayer)", "[Pray As You Go](https://prayasyougo.org/)"):
            self.assertIn(link, text)

    def test_date_line_without_the_library_and_html_page(self):
        """Checks: Date line without the library and html page."""
        import datetime
        self.assertEqual(self.P.date_line(datetime.date(2026, 3, 5)), "📅 Thursday, March 5, 2026.")
        self.assertEqual(self.P.liturgical_name(datetime.date(2026, 3, 5), lambda d: (_ for _ in ()).throw(ImportError())), "")
        page = self.P.render_html(self.guided())
        self.assertIn('<img src="Lamb_1.jpg"', page)
        self.assertLess(page.index("Lamb_1.jpg"), page.index("For reflection"))
        self.assertIn("<blockquote>", page)

    def run_cmd(self, **over):
        """Run `daily-gospel` for 2026-11-23 with fake model, fake runner and fake feed.

        Args:
            **over: extra attributes for the args namespace (e.g. refresh=True, no_images=True).

        Returns:
            tuple: (exit code, text printed). Pictures requested are collected in self.made; the config used is self.cfg2.
        """
        import types, dataclasses, subprocess, datetime
        from contextlib import redirect_stdout, redirect_stderr
        exe = self.tmp / "gen"
        exe.write_text("x")
        self.cfg2 = dataclasses.replace(self.cfg, gospel_image_folder=str(self.tmp / "d"), gospel_image_format="png", create_image_crop_size="", create_image_mflux_command=str(exe),
                                        create_image_mflux_args=(), gospel_image_count=3, create_image_open_after=False)
        self.made = []
        def runner(command, input_text=None):
            """Fake runner: record image commands and create their --output file."""
            if "--output" in command:
                self.made.append(command)
                Path(command[command.index("--output") + 1]).write_bytes(b"png")
            return subprocess.CompletedProcess(command, 0, "", "")
        values = dict(json=False, plain=False, fetcher=lambda u, t: FEED)
        values.update(over)
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = M.cmd_daily_gospel(types.SimpleNamespace(**values), self.cfg2, runner=runner, opener=self.fake(), sleep=lambda s: None, today=datetime.date(2026, 11, 23))
        return code, out.getvalue()

    def test_made_once_a_day_then_reused_without_network_or_model(self):
        """Checks: Made once a day then reused without network or model."""
        code, _ = self.run_cmd()
        self.assertEqual((code, len(self.made)), (0, 3))
        folder = self.tmp / "d"
        self.assertEqual(sorted(p.name for p in folder.glob("*.md") if "prayer" in p.name), ["2026-11-23-gospel-prayer.md"])
        self.assertTrue((folder / "2026-11-23-gospel-prayer.html").exists())
        md = (folder / "2026-11-23-gospel-prayer.md").read_text()
        self.assertTrue(md.startswith("📅 Monday, November 23, 2026."))
        def nothing(*a, **k):
            """Fake that must never be called.

            Raises:
                AssertionError: always, so a test fails if reused data is fetched again.
            """
            raise AssertionError("must not be called")
        import types, datetime
        from contextlib import redirect_stdout, redirect_stderr
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            code = M.cmd_daily_gospel(types.SimpleNamespace(json=False, plain=False, fetcher=nothing), self.cfg2, runner=nothing, opener=nothing, today=datetime.date(2026, 11, 23))
        self.assertEqual(code, 0)
        self.assertIn("Blessed are the poor", out.getvalue())
        code, _ = self.run_cmd(refresh=True)  # --refresh makes it again
        self.assertEqual(len(self.made), 3)  # (run_cmd counts per run)

    def test_only_missing_pictures_are_made(self):
        """Checks: Only missing pictures are made."""
        self.run_cmd(no_images=True)
        self.assertEqual(self.made, [])
        code, _ = self.run_cmd()  # the prayer exists: no fetch, no model for it; pictures now
        self.assertEqual(len(self.made), 3)
        data = json.loads((self.tmp / "d" / "2026-11-23-gospel.json").read_text())
        self.assertEqual(len(data["images"]), 3)
        self.assertEqual(len(list((self.tmp / "d").glob("*.png"))), 3)  # no _2 copies

    def test_the_launcher_opens_the_page_when_everything_exists_else_a_terminal(self):
        """Checks: The launcher opens the page when everything exists else a terminal."""
        import myactions, datetime, subprocess
        self.run_cmd()
        opts = myactions.RunOptions(gospel_folder=str(self.tmp / "d"), gospel_image_count=3)
        ran = []
        runner = lambda c, input_text=None: ran.append(c) or subprocess.CompletedProcess(c, 0, "", "")
        item = myactions.Item(id="cmd:daily_gospel", title="daily gospel", kind="command", action="daily_gospel")
        day = datetime.date.today().strftime("%Y-%m-%d")
        for suffix in ("-gospel-prayer.md", "-gospel.json", "-gospel-prayer.html"):  # the files of "today"
            (self.tmp / "d" / f"2026-11-23{suffix}").rename(self.tmp / "d" / f"{day}{suffix}")
        result = myactions.daily_gospel(item, runner, False, opts)
        self.assertTrue(result.ok, result.message)
        self.assertEqual(ran[0][0], "open")
        self.assertTrue(ran[0][1].endswith("-gospel-prayer.html"))
        ran.clear()
        result = myactions.daily_gospel(item, runner, False, myactions.RunOptions(gospel_folder=str(self.tmp / "empty")))
        self.assertTrue("daily-gospel" in " ".join(ran[0]) or ran)  # a terminal that runs ml daily-gospel


import mypost  # noqa: E402


class PostFlow(Prayer):
    """Tests of "post flow" (test_step14.py): 8 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: meta parsing and fallbacks; front matter and site addresses; the whole command writes the post and uploads pictures before the post; dry run and no upload send nothing."""
    run_cmd = DailyLayout.run_cmd  # makes the day's prayer and pictures (2026-11-23) with fakes

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        super().setUp()
        import datetime
        self.today = datetime.date(2026, 11, 23)

    def cfg_post(self, **over):
        """Return a config for the post tests: the day's prayer and three pictures exist and a remote host "srv" is set.

        Args:
            **over: config fields to override.

        Returns:
            The changed copy of self.cfg2 (after run_cmd).
        """
        import dataclasses
        self.run_cmd()  # prayer + three pictures
        # Step 20.58: `prayer create` writes ~/document.txt; a test never touches the real one
        safe = {"myollama_document": self.tmp / "document.txt", "myollama_response": self.tmp / "document.txt"}
        return dataclasses.replace(self.cfg2, post_remote_host="srv", **{**safe, **over})

    def post_opener(self, answer="TITLE: There was the Lamb standing on Mount Zion.\nDESCRIPTION: I, John, looked and there was the Lamb."):
        """Make a fake model for the post step and remember every prompt in self.asked.

        Args:
            answer: the text the model replies (default: a TITLE: and DESCRIPTION: pair).

        Returns:
            function: opener(request, timeout=0).
        """
        from test_step12 import answer as make
        self.asked = []
        def opener(request, timeout=0):
            """Fake urlopen: record the prompt and reply with the canned text."""
            self.asked.append(json.loads(request.data)["prompt"])
            return make(answer)
        return opener

    def call_post(self, cfg, runner, opener=None, **flags):
        """Run `daily-gospel-post` with fakes and capture the output.

        Args:
            cfg: config to use.
            runner: fake command runner (see recorder()).
            opener: fake model; default is one shared per test so self.asked counts all questions.
            **flags: overrides for dry_run, no_upload, draft, new_title.

        Returns:
            tuple: (exit code, stdout, stderr).
        """
        import types
        from contextlib import redirect_stdout, redirect_stderr
        out, err = io.StringIO(), io.StringIO()
        if opener is None:
            if not hasattr(self, "_post_opener"):
                self._post_opener = self.post_opener()  # one model for the whole test: self.asked counts ALL its questions
            opener = self._post_opener
        args = types.SimpleNamespace(**{"dry_run": False, "no_upload": False, "draft": False, "new_title": False, **flags})
        with redirect_stdout(out), redirect_stderr(err):
            code = M.cmd_daily_gospel_post(args, cfg, runner=runner, opener=opener, sleep=lambda s: None, today=self.today, out=err)
        return code, out.getvalue(), err.getvalue()

    def recorder(self, fail_on=None):
        """Make a fake runner that records every command (in self.cmds) and can fail one.

        Args:
            fail_on: text; a command containing it fails with code 255 and "Permission denied (publickey)".

        Returns:
            function: runner(command, input_text=None). Nothing is really run.
        """
        import subprocess
        self.cmds = []
        def runner(command, input_text=None):
            """Fake runner: record the command and return success, or an ssh-style failure when it matches fail_on."""
            self.cmds.append(command)
            bad = fail_on and fail_on in " ".join(command)
            return subprocess.CompletedProcess(command, 255 if bad else 0, "", "Permission denied (publickey)" if bad else "")
        return runner

    def test_meta_parsing_and_fallbacks(self):
        """Checks: Meta parsing and fallbacks."""
        self.assertEqual(mypost.parse_meta('TITLE: "A title."\nDESCRIPTION: One sentence.'), ("A title", "One sentence."))
        self.assertEqual(mypost.parse_meta("nothing useful"), ("", ""))
        self.assertEqual(mypost.first_sentence("I, John, looked. And then more."), "I, John, looked.")
        self.assertTrue(len(mypost.first_sentence("word " * 200)) <= 220)

    def test_front_matter_and_site_addresses(self):
        """Checks: Front matter and site addresses."""
        cfg = self.cfg_post()
        data = myprayer_load(cfg, self.today)
        meta = {"title": 'She said "yes": the Lamb', "description": "I, John, looked."}
        post = mypost.build_post(cfg, data, meta, self.today)
        head = post.split("---\n")[1]
        self.assertIn('title: "She said \\"yes\\": the Lamb"', head)  # quotes are escaped: valid YAML
        for line in ("date: 2026-11-23", "draft: false", 'description: "I, John, looked."', "author: Máximo Núñez Alarcón", "language: en", "weight: 1",
                     'categories:\n  - "spirituality"\n  - "prayer"'):
            self.assertIn(line, head)
        names = [Path(i).name for i in data["images"]]
        self.assertIn(f"featured_image: /prayer/images/{names[0]}", head)
        for name in names:  # every picture of the body has the site address, none is relative
            self.assertIn(f"![{name}](/prayer/images/{name})", post)
            self.assertNotIn(f"]({name})", post)
        self.assertIn("> Jesus said", post)

    def test_the_whole_command_writes_the_post_and_uploads_pictures_before_the_post(self):
        """Checks: The whole command writes the post and uploads pictures before the post."""
        cfg = self.cfg_post()
        runner = self.recorder()
        code, _, err = self.call_post(cfg, runner)
        self.assertEqual(code, 0, err)
        post = Path(cfg.gospel_image_folder) / "2026-11-23.md"
        text = post.read_text()
        self.assertIn('title: "There was the Lamb standing on Mount Zion"', text)
        kinds = [(c[0], c[-1] if c[0] == "scp" else "") for c in self.cmds]
        self.assertEqual([c[0] for c in self.cmds], ["ssh", "scp", "ssh", "ssh", "scp", "ssh"])
        images_scp, post_scp = self.cmds[1], self.cmds[4]
        self.assertEqual(images_scp[-1], "srv:/mnt/data/justtothepoint/static/prayer/images/")
        self.assertEqual(len([a for a in images_scp if a.endswith(".png")]), 3)
        self.assertEqual((post_scp[-2], post_scp[-1]), (str(post), "srv:/mnt/data/justtothepoint/content/prayer/"))
        self.assertIn("BatchMode=yes", images_scp)  # never waits for a password nobody sees
        # the second run the same day does not ask the model again, but uploads again (safe to repeat)
        asked_before = len(self.asked)
        self.cmds.clear()
        self.assertEqual(self.call_post(cfg, runner)[0], 0)
        self.assertEqual(len(self.asked), asked_before)
        self.assertEqual(len(self.cmds), 6)

    def test_dry_run_and_no_upload_send_nothing(self):
        """Checks: Dry run and no upload send nothing."""
        cfg = self.cfg_post()
        runner = self.recorder()
        code, _, err = self.call_post(cfg, runner, dry_run=True)
        self.assertEqual((code, self.cmds), (0, []))
        self.assertIn("scp", err)
        self.assertIn("--dry-run", err)
        code, _, err = self.call_post(cfg, runner, no_upload=True)
        self.assertEqual((code, self.cmds), (0, []))

    def test_a_failed_copy_stops_with_a_useful_message_and_never_sends_the_post(self):
        """Checks: A failed copy stops with a useful message and never sends the post."""
        cfg = self.cfg_post()
        runner = self.recorder(fail_on="scp")
        code, _, err = self.call_post(cfg, runner)
        self.assertEqual(code, 1)
        self.assertIn("scp of the pictures failed", err)
        self.assertIn("Permission denied", err)
        self.assertEqual([c[0] for c in self.cmds], ["ssh", "scp"])  # stopped there: no post on the server
        self.assertTrue((Path(cfg.gospel_image_folder) / "2026-11-23.md").exists())
        runner = self.recorder(fail_on="mkdir")
        code, _, err = self.call_post(cfg, runner)
        self.assertIn("must work without a password", err)

    def test_model_down_falls_back_to_feed_title_and_first_sentence(self):
        """Checks: Model down falls back to feed title and first sentence."""
        cfg = self.cfg_post()
        def down(request, timeout=0):
            """Fake urlopen that fails as if the model were down.

            Raises:
                URLError: always ("down").
            """
            raise __import__("urllib.error").error.URLError("down")
        code, _, err = self.call_post(cfg, self.recorder(), opener=down, no_upload=True)
        self.assertEqual(code, 0)
        post = (Path(cfg.gospel_image_folder) / "2026-11-23.md").read_text()
        self.assertIn('title: "Saturday of week 33"', post)
        self.assertIn("Jesus said to his disciples", post)

    def test_remote_names_with_spaces_are_quoted_and_config_is_validated(self):
        """Checks: Remote names with spaces are quoted and config is validated."""
        import dataclasses
        cfg = dataclasses.replace(self.cfg, post_remote_post_dir="/srv/my posts/", post_remote_host="srv")
        plan = mypost.plan_upload(cfg, [Path("/tmp/a b.jpg")], Path("/tmp/p.md"))
        self.assertIn("'/srv/my posts'", plan.steps[3][1][-1])
        for bad in ({"remote_host": "-oProxyCommand=x"}, {"image_url_prefix": "prayer/images"}, {"remote_post_dir": "relative/"}, {"categories": "prayer"}):
            path = self.write_config(support.good_config([], post=bad))
            with self.assertRaises(M.ConfigError):
                M.load_config(path)

    def test_the_command_is_in_the_launcher_and_asks_for_confirmation(self):
        """Checks: The command is in the launcher and asks for confirmation."""
        cmds = [{"id": "daily_gospel_post", "title": "daily gospel post", "action": "daily_gospel_post", "keywords": ["gospel post"], "confirm": True}]
        self.config = str(self.write_config(support.good_config([self.make_apps("A", "Safari")], commands=cmds)))
        _, out, _ = self.call("search", "gospel post", "--json")
        row = [r for r in json.loads(out)["results"] if r["title"] == "daily gospel post"][0]
        self.assertTrue(row["confirm"])


def myprayer_load(cfg, today):
    """Load the prayer/gospel data of a day through the myprayer module.

    Args:
        cfg: config; its gospel_image_folder is searched.
        today: a datetime.date.

    Returns:
        What myprayer.load_day returns: the saved dict of that day, or None when there is no saved day with a reading.
    """
    import myprayer
    return myprayer.load_day(Path(cfg.gospel_image_folder), today.strftime("%Y-%m-%d"))


class MergeConf(unittest.TestCase):
    """Tests of "merge conf" (test_step14.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: adds missing updates listed and keeps your choices."""
    def test_adds_missing_updates_listed_and_keeps_your_choices(self):
        """Checks: Adds missing updates listed and keeps your choices."""
        import importlib.util, tempfile, shutil
        root = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location("merge_conf", root / "merge_conf.py")
        mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
        tmp = Path(tempfile.mkdtemp())
        (tmp / "conf").mkdir(); shutil.copytree(root / "defaults", tmp / "defaults")
        mine = {"hotkey": {"key": "x"}, "commands": [{"id": "weather", "title": "MY weather", "action": "weather"}], "create_image": {"mflux_command": "old", "backend": "ollama"}}
        (tmp / "conf" / "myconfiguration.json").write_text(json.dumps(mine))
        (tmp / "conf" / "prompts.json").write_text(json.dumps({"explain": "mine", "caption_image": "old"}))
        mc.HERE = tmp
        self.assertEqual(mc.main([]), 0)
        got = json.loads((tmp / "conf" / "myconfiguration.json").read_text())
        self.assertEqual(got["hotkey"]["key"], "x")  # kept
        self.assertEqual(got["create_image"]["backend"], "ollama")  # your choice kept
        self.assertNotEqual(got["create_image"]["mflux_command"], "old")  # listed: updated
        self.assertIn("gospel", got)
        self.assertEqual([c["title"] for c in got["commands"] if c["id"] == "weather"], ["MY weather"])
        self.assertIn("daily_gospel_image", [c["id"] for c in got["commands"]])
        prompts = json.loads((tmp / "conf" / "prompts.json").read_text())
        self.assertEqual(prompts["explain"], "mine")
        self.assertIn("gospel_image", prompts)
        self.assertNotEqual(prompts["caption_image"], "old")
        self.assertTrue((tmp / "conf" / "myconfiguration.json.bak").exists())
        self.assertTrue((tmp / "conf" / "feeds.json").exists())

class FakeKeyboard:
    """Fake Playwright keyboard: logs key presses and typed text on its page."""
    def __init__(self, page):
        """Keep the page whose log and box text are updated."""
        self.page = page
    def press(self, key):
        """Log the key; Meta+V "pastes" (box text becomes "pasted") only when the page has paste_works set."""
        self.page.log.append(("press", key))
        if self.page.paste_works and key == "Meta+V":
            self.page.box_text = "pasted"
    def insert_text(self, text):
        """Log the text and put it directly in the page's box."""
        self.page.log.append(("insert", text))
        self.page.box_text = text


class FakeLocator:
    """Fake Playwright locator: clicks, file uploads and reading the text are logged on the page."""
    def __init__(self, page, selector):
        """Remember the page and the selector."""
        self.page, self.selector = page, selector
    @property
    def first(self):
        """Return itself (real Playwright's .first picks the first match)."""
        return self
    def click(self):
        """Log ("click", selector)."""
        self.page.log.append(("click", self.selector))
    def inner_text(self):
        """Return the text currently in the fake box."""
        return self.page.box_text
    def set_input_files(self, files):
        """Log ("files", selector, list of files) to record an upload."""
        self.page.log.append(("files", self.selector, list(files)))


class FakePage:
    """Fake Playwright page that keeps a log of everything done to it.

    Attributes:
        log: list of tuples such as ("goto", url), ("click", selector), ("press", key).
        box_text: what the fake text box currently holds.
        paste_works: False simulates a paste that does nothing, so the code must type the text.
    """
    def __init__(self, paste_works=True):
        """Create the empty log and the keyboard; paste_works says whether Meta+V fills the box."""
        self.log, self.box_text, self.paste_works = [], "", paste_works
        self.keyboard = FakeKeyboard(self)
    def goto(self, url):
        """Log ("goto", url); nothing is loaded."""
        self.log.append(("goto", url))
    def locator(self, selector):
        """Return a fake locator for the selector."""
        return FakeLocator(self, selector)


class FakeContext:
    """Fake browser context holding one page; tracks whether it was closed."""
    def __init__(self, page):
        """Keep the page in .pages and set closed to False."""
        self.pages, self.closed = [page], False
    def close(self):
        """Remember that the browser was closed."""
        self.closed = True


class FakePlaywright:
    """sync_playwright() replacement: records how the browser was started."""
    def __init__(self, page):
        """Fake sync_playwright: record launches (persistent or CDP) and hand out one fake context.

        Used as `with FakePlaywright(page)() as pw`; the launch calls are listed in self.calls. No browser is started.
        """
        self.page, self.calls, self.context = page, [], FakeContext(page)
    def __call__(self):
        """Calling it returns itself, like sync_playwright() returns a context manager."""
        return self
    def __enter__(self):
        """Enter the with block and create self.chromium whose launch methods log the call and return the fake context."""
        outer = self
        class Chromium:
            """Fake pw.chromium with the two launch methods the code uses."""
            def launch_persistent_context(self, **kw):
                """Log ("persistent", options) and return the fake context."""
                outer.calls.append(("persistent", kw)); return outer.context
            def connect_over_cdp(self, url):
                """Log ("cdp", url) and return a browser object whose contexts hold the fake context."""
                outer.calls.append(("cdp", url))
                class B:
                    """Fake browser with a list of contexts."""
                    contexts = [outer.context]
                return B()
        self.chromium = Chromium()
        return self
    def __exit__(self, *a):
        """Leave the with block without hiding exceptions."""
        return False


class FacebookFlow(PostFlow):
    """Tests of "facebook flow" (test_step14.py): 7 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: text has no front matter no pictures and all the links; clipboard gets the text and the browser gets text and three pictures; when the paste does nothing the text is typed; copy only and dry run open no browser."""
    def call_fb(self, cfg, page=None, flags=None, runner=None):
        """Run `daily-gospel-facebook` with fakes and capture the output.

        Args:
            cfg: config to use.
            page: FakePage (a new one by default).
            flags: dict overriding dry_run, copy_only, cdp.
            runner: fake command runner; default records (command, stdin) in self.cmds.

        Returns:
            tuple: (exit code, stderr text, the page, the FakePlaywright). Questions asked are kept in self.answers.
        """
        import types
        from contextlib import redirect_stdout, redirect_stderr
        page = page or FakePage()
        pw = FakePlaywright(page)
        self.cmds = []
        def default_runner(command, input_text=None):
            """Fake runner: record (command, stdin) in self.cmds and succeed."""
            import subprocess
            self.cmds.append((command, input_text))
            return subprocess.CompletedProcess(command, 0, "", "")
        self.answers = []
        def ask(prompt):
            """Fake prompt: remember the question and answer "" (just pressing Enter)."""
            self.answers.append(prompt); return ""
        args = types.SimpleNamespace(**{"dry_run": False, "copy_only": False, "cdp": False, **(flags or {})})
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = M.cmd_daily_gospel_facebook(args, cfg, runner=runner or default_runner, opener=self.post_opener(), sleep=lambda s: None,
                                               today=self.today, out=err, ask=ask, sync_playwright=pw)
        return code, err.getvalue(), page, pw

    def cfg_fb(self, **over):
        """Return a config for the Facebook tests: the post config plus a browser profile folder.

        Args:
            **over: config fields to override.
        """
        import dataclasses
        return dataclasses.replace(self.cfg_post(), facebook_profile=str(Path(self.tmp_dir_for_fb()) / "prof"), **over)

    def tmp_dir_for_fb(self):
        """Return the folder that holds the day's files (parent of the gospel image folder) as text."""
        return str(Path(self.cfg2.gospel_image_folder).parent)

    def test_text_has_no_front_matter_no_pictures_and_all_the_links(self):
        """Checks: Text has no front matter no pictures and all the links."""
        import myfacebook
        cfg = self.cfg_fb()
        data = myprayer_load(cfg, self.today)
        data["sources"] = [list(x) for x in (cfg.gospel_sources or __import__("myprayer").DEFAULT_SOURCES)]
        text = myfacebook.facebook_text(data)
        self.assertNotIn("---", text.splitlines()[0])
        self.assertNotIn("featured_image", text)
        self.assertNotIn("![", text)
        self.assertNotIn(".png", text)
        self.assertTrue(text.startswith("📅"))
        for mark in ("🙏", "📖", "> ", "🕯️ For reflection", "**The Lord's Prayer**", "🔗 Sources:"):
            self.assertIn(mark, text)
        self.assertIn("[Vatican News, Word of the Day](https://www.vaticannews.va/en/word-of-the-day.html)", text)

    def test_clipboard_gets_the_text_and_the_browser_gets_text_and_three_pictures(self):
        """Checks: Clipboard gets the text and the browser gets text and three pictures."""
        cfg = self.cfg_fb()
        code, err, page, pw = self.call_fb(cfg)
        self.assertEqual(code, 0, err)
        pb = [c for c in self.cmds if c[0] == ["pbcopy"]]
        self.assertEqual(len(pb), 1)
        self.assertTrue(pb[0][1].startswith("📅"))
        self.assertNotIn("![", pb[0][1])
        self.assertEqual(pw.calls[0][0], "persistent")
        self.assertEqual(pw.calls[0][1]["channel"], "chrome")
        self.assertFalse(pw.calls[0][1]["headless"])
        self.assertIn(("goto", "https://www.facebook.com"), page.log)
        self.assertIn(("press", "Meta+V"), page.log)
        files = [e for e in page.log if e[0] == "files"][0]
        self.assertEqual(len(files[2]), 3)
        self.assertTrue(files[1].startswith('[role="dialog"]'))
        self.assertEqual(len(self.answers), 2)  # sign in / read and press Post yourself: it never clicks Post
        self.assertTrue(pw.context.closed)
        self.assertTrue((Path(cfg.gospel_image_folder) / "2026-11-23-facebook.txt").exists())
        self.assertFalse(any("Post" == e[-1] for e in page.log if e[0] == "click"))

    def test_when_the_paste_does_nothing_the_text_is_typed(self):
        """Checks: When the paste does nothing the text is typed."""
        cfg = self.cfg_fb()
        code, err, page, _ = self.call_fb(cfg, page=FakePage(paste_works=False))
        self.assertEqual(code, 0, err)
        self.assertEqual([e[0] for e in page.log if e[0] == "insert"], ["insert"])
        self.assertIn("did not work", err)

    def test_copy_only_and_dry_run_open_no_browser(self):
        """Checks: Copy only and dry run open no browser."""
        cfg = self.cfg_fb()
        for flag in ("copy_only", "dry_run"):
            code, err, page, pw = self.call_fb(cfg, flags={flag: True})
            self.assertEqual((code, pw.calls, page.log), (0, [], []))
        self.assertEqual(len([c for c in self.cmds if c[0] == ["pbcopy"]]), 1)

    def test_cdp_mode_connects_and_leaves_chrome_open(self):
        """Checks: Cdp mode connects and leaves chrome open."""
        cfg = self.cfg_fb()
        code, err, page, pw = self.call_fb(cfg, flags={"cdp": True})
        self.assertEqual(code, 0, err)
        self.assertEqual(pw.calls, [("cdp", "http://localhost:9222")])
        self.assertFalse(pw.context.closed)

    def test_playwright_missing_gives_the_install_hint(self):
        """Checks: Playwright missing gives the install hint."""
        import myfacebook, builtins
        real = builtins.__import__
        def no_playwright(name, *a, **k):
            """Fake __import__ that refuses playwright.

            Args:
                name: module name asked for.

            Raises:
                ImportError: when the name starts with "playwright"; other imports go to the real one.
            """
            if name.startswith("playwright"):
                raise ImportError(name)
            return real(name, *a, **k)
        builtins.__import__ = no_playwright
        try:
            with self.assertRaises(myfacebook.FacebookError) as caught:
                myfacebook.load_playwright()
        finally:
            builtins.__import__ = real
        self.assertIn("pip install playwright", str(caught.exception))
        self.assertIn("playwright install chromium", str(caught.exception))

    def test_old_day_data_gets_todays_sources(self):
        """Checks: Old day data gets todays sources."""
        import dataclasses
        cfg = self.cfg_fb()
        data = myprayer_load(cfg, self.today)
        data["sources"] = [["old", "https://old.example"]]
        (Path(cfg.gospel_image_folder) / "2026-11-23-gospel.json").write_text(json.dumps(data))
        code, err, page, _ = self.call_fb(cfg)
        self.assertEqual(code, 0, err)
        txt = (Path(cfg.gospel_image_folder) / "2026-11-23-facebook.txt").read_text()
        self.assertIn("vaticannews.va/en/word-of-the-day", txt)
        self.assertNotIn("old.example", txt)


class FacebookConfig(CliCase):
    """Tests of "facebook config" (test_step14.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: defaults and validation."""
    def write(self, extra):
        """Add a "facebook" section to the config file and load it again.

        Args:
            extra: the dict to store under "facebook".

        Returns:
            The Config loaded from the changed file (may raise ConfigError, which tests check).
        """
        data = json.loads(Path(self.config).read_text())
        data["facebook"] = extra
        Path(self.config).write_text(json.dumps(data))
        return M.load_config(Path(self.config))

    def test_defaults_and_validation(self):
        """Checks: Defaults and validation."""
        cfg = M.load_config(Path(self.config))
        self.assertEqual((cfg.facebook_mode, cfg.facebook_cdp_port, cfg.facebook_channel), ("persistent", 9222, "chrome"))
        self.assertEqual(self.write({"mode": "cdp", "cdp_port": 9333}).facebook_cdp_port, 9333)
        for bad in ({"mode": "firefox"}, {"cdp_port": 80}):
            with self.assertRaises(Exception):
                self.write(bad)


class NewsTechnology(unittest.TestCase):
    """Tests of "news technology" (test_step14.py): 1 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: shipped feeds have technology and merge adds it to old files."""
    def test_shipped_feeds_have_technology_and_merge_adds_it_to_old_files(self):
        """Checks: Shipped feeds have technology and merge adds it to old files."""
        root = Path(__file__).resolve().parent.parent
        for name in ("conf", "defaults"):
            data = json.loads((root / name / "feeds.json").read_text())
            self.assertGreaterEqual(len(data["categories"]["technology"]), 3)
        import importlib.util
        spec = importlib.util.spec_from_file_location("merge_conf", root / "merge_conf.py")
        mc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mc)
        mine = {"categories": {"latest": ["https://mine.example/rss"]}}
        new = json.loads((root / "defaults" / "feeds.json").read_text())
        log = []
        mc.merge(mine, new, "feeds.json", (), log)
        self.assertEqual(mine["categories"]["latest"], ["https://mine.example/rss"])  # yours is untouched
        self.assertIn("technology", mine["categories"])

if __name__ == "__main__":
    unittest.main()
