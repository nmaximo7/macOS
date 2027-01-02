"""Step 20.62: `extras/check_website.py` (all links and images of the site + the live home page) and `ml check-website`.

Nothing real is asked: the toolkit is a fake folder (myconfig.py, content_links.py, content_images.py that print the same kind of lines as yours), the
servers are fake functions, and one test talks to a tiny web server on 127.0.0.1.

Run alone:  cd tests && python3 -m unittest test_checkwebsite
"""

import dataclasses
import http.server
import io
import os
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path

import support
import mylauncher as M
import myconfig

EXTRAS = str(Path(__file__).resolve().parent.parent / "extras")
if EXTRAS not in sys.path:
    sys.path.insert(0, EXTRAS)
import check_website as C  # noqa: E402

FAKE_CONFIG = '''"""Fake myconfig of the toolkit."""
import os
import types
from pathlib import Path


def get_settings():
    """Settings from environment variables set by the test."""
    if os.environ.get("FAKE_SETTINGS_FAIL"):
        raise RuntimeError("bad .env")
    return types.SimpleNamespace(hugo_root=Path(os.environ["FAKE_ROOT"]), hugo_server=os.environ.get("FAKE_SERVER", "192.168.1.46:1313"))
'''

FAKE_CHECK = '''"""Fake {name}: prints the kind of lines the real one prints, driven by words inside the page."""
from pathlib import Path

CALLS = []


def {func}(page, show_ok=True, include_theme=True):
    """Print one line per thing found; return the number of broken ones."""
    text = Path(page).read_text()
    CALLS.append(str(page))
    broken = 0
    if "CRASH" in text:
        raise RuntimeError("boom")
    if "INTERRUPT" in text:
        raise KeyboardInterrupt
    print("      1  ✓ 200  /fine/  [fine]")
    if "BROKEN{up}" in text:
        print("      3  ✗ 404  /missing-{kind}/  [oops]  HTTP 404 Not Found")
        broken += 1
    if "THEME{up}" in text:
        print("    nav  ✗ 404  /footer-{kind}/  [footer]  HTTP 404 Not Found")
        broken += 1
    if "ALARM{up}" in text:
        print("      4  ✗ 404  R−1  [(i−1)−(i−1)z]  HTTP 404 Not Found (is the target a draft, or not synced yet?)")
        print("      6  ✗ ERR  http://localhost:3000  connection refused (nothing listens there)")
        broken += 2
    if "UNSURE{up}" in text:
        print("      5  ! 403  https://blocked.example/{kind}  [x]  HTTP 403 Forbidden - the site may block automatic checks")
    if "NOALT" in text and "{kind}" == "image":
        print("      7  ✓ 200  /img/a.png  []  image/png, 4 KB  no alt text")
    return broken
'''


VALID_FRONT = """---
keywords: one, two, three, four
language: en
title: "{title}"
author: Test Author
date: "2020-01-02"
categories:
- "maths"
featured_image: /images/a.jpg
weight: 100
description: {description}
---
"""


def ok_fetch(url, *_a, **_k):
    """A fake fetcher: every url answers 200 with a real-looking home page."""
    return {"status": 200, "final_url": url, "content_type": "text/html; charset=utf-8", "body": b"<html><head><title>Just to the point</title></head><body>" + b"x" * 900 + b"</body></html>",
            "seconds": 0.01, "error": ""}


class Base(unittest.TestCase):
    """A fake site + a fake toolkit in temporary folders, and everything put back afterwards."""

    def setUp(self):
        """Make the folders, write the fake modules, and remember what to restore (cwd, sys.path, environment, imported modules)."""
        self.tmp = Path(tempfile.mkdtemp())
        self.toolkit = self.tmp / "myPython"
        self.root = self.tmp / "site"
        (self.root / "content").mkdir(parents=True)
        self.toolkit.mkdir()
        (self.toolkit / "myconfig.py").write_text(FAKE_CONFIG)
        (self.toolkit / "content_links.py").write_text(FAKE_CHECK.format(name="content_links", func="check_links", up="LINK", kind="link"))
        (self.toolkit / "content_images.py").write_text(FAKE_CHECK.format(name="content_images", func="check_images", up="IMG", kind="image"))
        self.cwd, self.path = os.getcwd(), list(sys.path)
        self.environ = dict(os.environ)
        os.environ["FAKE_ROOT"] = str(self.root)
        os.environ.pop("FAKE_SETTINGS_FAIL", None)
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "*"
        for name in ("myconfig", "content_links", "content_images"):
            sys.modules.pop(name, None)

    def tearDown(self):
        """Put cwd, sys.path, the environment and the module cache back."""
        os.chdir(self.cwd)
        sys.path[:] = self.path
        os.environ.clear()
        os.environ.update(self.environ)
        for name in ("myconfig", "content_links", "content_images"):
            sys.modules.pop(name, None)

    def page(self, rel, text="plain page"):
        """Write a page of the fake site and return its path."""
        path = self.root / "content" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not text.startswith("---"):
            text = VALID_FRONT.format(title=f"Title of {rel}", description=f"A long enough description of the page {rel}, written for the tests only.") + text
        path.write_text(text)
        return path

    def run_main(self, *argv, fetcher=ok_fetch, runner=None, which=None):
        """Run the script's main() with the fake toolkit; returns (exit code, terminal text, report text or ''). Hugo and squirrel are never really started."""
        out = io.StringIO()
        report = self.tmp / "report.md"
        code = C.main(["--toolkit", str(self.toolkit), "--report", str(report), *argv], screen=C.Screen(out), fetcher=fetcher, runner=runner, which=which or (lambda name: None))
        return code, out.getvalue(), report.read_text() if report.exists() else ""


class Pure(unittest.TestCase):
    """Tests of the helpers that need no folder and no network."""

    def test_normalize_server_and_cell(self):
        """Checks: a server without a scheme gets http://, a trailing slash goes, empty stays empty; table cells escape the pipe."""
        self.assertEqual(C.normalize_server("192.168.1.46:1313"), "http://192.168.1.46:1313")
        self.assertEqual(C.normalize_server("https://x.org/"), "https://x.org")
        self.assertEqual(C.normalize_server(""), "")
        self.assertEqual(C.cell("a|b\nc"), "a\\|b c")

    def test_parse_and_summarize_a_report(self):
        """Checks: the lines of the checks are read (line numbers and theme places), broken / unsure / notes are separated, a wrapped ✗ line is kept."""
        text = ("\x1b[32m      1  ✓ 200  /fine/  [fine]\x1b[0m\n      3  ✗ 404  /x/  [oops]  HTTP 404 Not Found\n    nav  ! 403  https://b.example  [x]  HTTP 403\n"
                "      7  ✓ 200  /a.png  []  image/png, 4 KB  no alt text\nsomething else\n   continued ✗ wrapped line\n")
        items = C.parse_report(text)
        summary = C.summarize_items(items)
        self.assertEqual(summary["ok"], 2)
        self.assertEqual([i["status"] for i in summary["broken"]], ["404", "?"])
        self.assertEqual(summary["unsure"][0]["where"], "nav")
        self.assertEqual(len(summary["notes"]), 1)

    def test_draft_detection(self):
        """Checks: draft: true (yaml) and draft = true (toml) are drafts; draft: false, no front matter and 'draft' in the body are not."""
        tmp = Path(tempfile.mkdtemp())
        cases = {"a.md": ("---\ntitle: x\ndraft: true\n---\nbody", True), "b.md": ('+++\ndraft = true\n+++\nbody', True), "c.md": ("---\ndraft: false\n---\n", False),
                 "d.md": ("no front matter\ndraft: true", False), "e.md": ("---\ntitle: x\n---\ndraft: true in the body", False)}
        for name, (text, expected) in cases.items():
            (tmp / name).write_text(text)
            self.assertEqual(C.is_draft(tmp / name), expected, name)

    def test_find_pages(self):
        """Checks: .md and .markdown pages and _index.md are found, hidden folders/files and editor leftovers are not, drafts are listed apart, the section is exact."""
        tmp = Path(tempfile.mkdtemp())
        for rel, text in {"calculus/a.md": "x", "calculus/_index.md": "x", "calculus2/b.md": "x", "x.markdown": "x", ".git/h.md": "x", "calculus/.hidden.md": "x", "calculus/a.md~": "x",
                          "calculus/draft.md": "---\ndraft: true\n---\n", "notes.txt": "x"}.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(text)
        pages, drafts = C.find_pages(tmp)
        self.assertEqual([p.relative_to(tmp).as_posix() for p in pages], ["calculus/_index.md", "calculus/a.md", "calculus2/b.md", "x.markdown"])
        self.assertEqual([p.name for p in drafts], ["draft.md"])
        pages, _ = C.find_pages(tmp, "calculus")
        self.assertEqual([p.relative_to(tmp).as_posix() for p in pages], ["calculus/_index.md", "calculus/a.md"])
        pages, drafts = C.find_pages(tmp, "", include_drafts=True)
        self.assertEqual((len(pages), len(drafts)), (5, 0))

    def test_where_text_and_grouping(self):
        """Checks: the same broken target on two pages is ONE group with two places; line numbers and theme places are written differently."""
        item = {"where": "nav", "sym": "✗", "status": "404", "rest": "/footer/"}
        pages = [{"rel": "a.md", "links": {"summary": {"broken": [item], "unsure": []}}}, {"rel": "b.md", "links": {"summary": {"broken": [dict(item, where="3")], "unsure": []}}}]
        groups = C.group_problems(pages, "links", "✗")
        self.assertEqual(len(groups), 1)
        self.assertEqual([C.where_text(r, w) for r, w in groups[0][1]], ["a.md (theme: nav)", "b.md:3"])


class FalseAlarms(unittest.TestCase):
    """false_alarm_reason: what is NOT a broken link."""

    def reason(self, status, rest, sym="✗"):
        """The reason for one toolkit line."""
        return C.false_alarm_reason({"sym": sym, "status": status, "rest": rest})

    def test_math_and_placeholders_are_recognised(self):
        """Checks: formulas read as links and tutorial addresses are false alarms."""
        for rest in ("R−1  [(i−1)z]  HTTP 404 Not Found", "35  [x]  HTTP 404 Not Found", "a  [h]  HTTP 404 Not Found", "x^2  [2, 5]  HTTP 404 Not Found",
                     "z_{i+1}−z_i  [f]  HTTP 404 Not Found", "\\begin{smallmatrix}c_1\\\\ c_2\\end{smallmatrix}  [v]  HTTP 404 Not Found"):
            self.assertEqual(self.reason("404", rest), "math formula", rest)
        for rest in ("http://192.168.1.43/admin  [Errno 64] Host is down", "https://10.0.0.5:8006  x", "http://172.20.1.1/  x", "http://localhost:9091-  nonnumeric port",
                     "http://Raspberry  unknown host (DNS)", "https://$IPADDRESS:8443/  x", "https://mywebsite.com{query}  x", "https://www.azquotes.com/author/{id}-{slug}  HTTP 404",
                     "https://your-domain/your-file.ext  x", "http://your-server-ip:9000  x", "http://mypihole.lan/  x", "http://127.0.0.1:52640/chat/main  x"):
            self.assertEqual(self.reason("ERR", rest), "tutorial placeholder", rest)

    def test_real_problems_stay(self):
        """Checks: a missing page, a missing anchor, a dead external site and a relative link with an underscore are still problems."""
        self.assertEqual(self.reason("404", "/algebra/dihedral/  [Dihedral group]  HTTP 404 Not Found"), "")
        self.assertEqual(self.reason("200", "/social/#War%20and%20Terrorism/  [T]  the page exists but has no anchor"), "")
        self.assertEqual(self.reason("404", "https://github.com/JPaulMora/Pyrit.git  HTTP 404 Not Found"), "")
        self.assertEqual(self.reason("ERR", "https://infografix.app/  [Infografix]  connection reset by the server"), "")
        self.assertEqual(self.reason("404", "my_page  [x]  HTTP 404 Not Found"), "")
        self.assertEqual(self.reason("404", "http://172.15.1.1/x  HTTP 404 Not Found"), "")  # 172.15 is not a private range
        self.assertEqual(self.reason("!", "http://localhost:3000  x", sym="!"), "")


class FrontMatter(unittest.TestCase):
    """Step 20.63: the front matter rules of site_content.py."""

    TODAY = __import__("datetime").date(2026, 12, 21)

    def problems(self, text):
        """The (severity, field) pairs found in a page text."""
        import site_content as SC
        return [(s, f) for s, f, _ in SC.check_frontmatter(text, self.TODAY)]

    def good(self, **changes):
        """A valid page text; `changes` replace whole lines: field=None removes the field, field='text' replaces its line."""
        lines = VALID_FRONT.format(title="T", description="d" * 120).splitlines()
        out = []
        for line in lines:
            key = line.split(":")[0]
            if key in changes:
                if changes[key] is not None:
                    out.append(f"{key}: {changes[key]}")
            else:
                out.append(line)
        return "\n".join(out) + "\nbody\n"

    def test_a_complete_page_has_no_problem_and_firstarticle_is_optional(self):
        """Checks: all required fields present = nothing reported; adding the optional firstarticle changes nothing."""
        self.assertEqual(self.problems(self.good()), [])
        self.assertEqual(self.problems(self.good().replace("weight: 100", "weight: 100\nfirstarticle: true")), [])

    def test_every_required_field_is_reported_when_missing_or_empty(self):
        """Checks: removing each of the nine required fields, one at a time, gives exactly one error for it; an empty value too."""
        import site_content as SC
        for field in SC.REQUIRED_FIELDS:
            self.assertIn(("error", field), self.problems(self.good(**{field: None})), field)
        self.assertIn(("error", "author"), self.problems(self.good(author='""')))
        self.assertIn(("error", "title"), self.problems(self.good(title="")))

    def test_values_are_judged(self):
        """Checks: language other than en/es, a bad or impossible date, a weight that is not a number, a tiny description are reported; es is fine."""
        self.assertEqual(self.problems(self.good(language="es")), [])
        self.assertIn(("error", "language"), self.problems(self.good(language="fr")))
        self.assertIn(("error", "date"), self.problems(self.good(date="21/12/2026")))
        self.assertIn(("error", "date"), self.problems(self.good(date='"2026-02-30"')))
        self.assertIn(("error", "weight"), self.problems(self.good(weight="heavy")))
        self.assertIn(("warning", "description"), self.problems(self.good(description="short")))
        self.assertIn(("warning", "title"), self.problems(self.good(title="x" * 90)))
        self.assertIn(("warning", "keywords"), self.problems(self.good(keywords="only, two")))

    def test_future_date_is_a_warning(self):
        """Checks: a date after today is a warning (Hugo will not build it), not an error."""
        self.assertEqual([p for p in self.problems(self.good(date='"2030-01-01"')) if p[1] == "date"], [("warning", "date")])

    def test_yaml_mistakes(self):
        """Checks: no front matter, never closed, TOML, a repeated key, an unclosed quote and a tab each give an error."""
        self.assertEqual(self.problems("just text"), [("error", "front matter")])
        self.assertEqual(self.problems("---\ntitle: x\nbody"), [("error", "front matter")])
        self.assertEqual(self.problems('+++\ntitle = "x"\n+++\n'), [("error", "front matter")])
        self.assertIn(("error", "title"), self.problems(self.good().replace("language: en", 'title: "again"')))
        self.assertIn(("error", "title"), self.problems(self.good(title='"never closed')))
        self.assertIn(("error", "yaml"), self.problems(self.good().replace("keywords:", "\tkeywords:")))
        self.assertIn(("error", "yaml"), self.problems(self.good().replace("language: en", "language en")))

    def test_categories_as_a_flow_list_and_multiline_description(self):
        """Checks: categories: [a, b] works as a list; a description written with > over several lines counts as present."""
        self.assertEqual(self.problems(self.good().replace('categories:\n- "maths"', 'categories: ["a", "b"]')), [])
        folded = self.good(description=">").replace("description: >", "description: >\n  " + "word " * 20 + "\n  " + "more " * 5)
        self.assertEqual([p for p in self.problems(folded) if p[1] == "description"], [])


class Duplicates(unittest.TestCase):
    """Step 20.63: duplicated pages."""

    def test_url_path_rules(self):
        """Checks: _index and index lose their name, slug replaces the last part, url: wins, spaces and capitals are normalised."""
        import site_content as SC
        self.assertEqual(SC.url_path("calculus/x.md", {}), "/calculus/x/")
        self.assertEqual(SC.url_path("calculus/_index.md", {}), "/calculus/")
        self.assertEqual(SC.url_path("_index.md", {}), "/")
        self.assertEqual(SC.url_path("a/B C.md", {}), "/a/b-c/")
        self.assertEqual(SC.url_path("a/x.md", {"slug": "other"}), "/a/other/")
        self.assertEqual(SC.url_path("a/x.md", {"url": "/fixed/"}), "/fixed/")

    def test_duplicates_are_found(self):
        """Checks: same address = error, same title/description = warning, names that differ only in case = error; different pages = nothing."""
        import site_content as SC
        pages = [{"rel": "a/x.md", "url": "/a/x/", "title": "Same", "description": "d1"}, {"rel": "b/y.md", "url": "/a/x/", "title": "same", "description": "d1"},
                 {"rel": "c/z.md", "url": "/c/z/", "title": "Other", "description": "d2"}, {"rel": "c/Z.md", "url": "/c/z2/", "title": "Third", "description": "d3"}]
        found = [(s, k) for s, k, _, _ in SC.find_duplicates(pages)]
        self.assertEqual(sorted(found), [("error", "address"), ("error", "file"), ("warning", "description"), ("warning", "title")])
        self.assertEqual(SC.find_duplicates(pages[2:3]), [])

    def test_two_files_with_one_address_block_the_upload(self):
        """Checks: a run where `a.md` has slug: b and `b.md` exists = duplicated address, NOT READY, listed in the report."""
        base = Base("setUp")
        base.setUp()
        try:
            base.page("b.md")
            base.page("a.md", VALID_FRONT.format(title="Other", description="A different but long enough description for the page, written for the tests only.").replace("---\n", "---\nslug: b\n", 1))
            code, out, report = base.run_main()
            self.assertEqual(code, 1, out)
            self.assertIn("## Duplicated pages (1)", report)
            self.assertIn("address", report)
        finally:
            base.tearDown()


class Extras(Base):
    """Step 20.63: the content checks inside a whole run, with fake hugo / squirrel."""

    def hugo_runner(self, exit_code=0, stdout="", write=True, calls=None):
        """A fake subprocess.run: `hugo version` answers a line, the build writes index.html/sitemap.xml/404.html into --destination when `write`."""
        def run(command, **kwargs):
            """Pretend to be hugo (or squirrel)."""
            if calls is not None:
                calls.append(command)
            if command[1:2] == ["version"]:
                return types.SimpleNamespace(returncode=0, stdout="hugo v0.172.2 fake\n", stderr="")
            if "--destination" in command and write:
                public = Path(command[command.index("--destination") + 1])
                public.mkdir(parents=True)
                for name in ("index.html", "sitemap.xml", "404.html", "a/index.html"):
                    (public / name).parent.mkdir(parents=True, exist_ok=True)
                    (public / name).write_text("x")
            if command[1:2] == ["audit"]:
                Path(command[command.index("--output") + 1]).write_text("# squirrel")
            return types.SimpleNamespace(returncode=exit_code, stdout=stdout, stderr="")
        return run

    def test_front_matter_errors_block_and_are_grouped(self):
        """Checks: the same missing field on two pages is ONE row listing both; exit 1; the terminal shows it."""
        self.page("a.md", "---\ntitle: A\n---\nbody")
        self.page("b.md", "---\ntitle: B\n---\nbody")
        code, out, report = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("front matter error(s)", out)
        row = [line for line in report.splitlines() if "'keywords' is missing" in line][0]
        self.assertIn("| 2: a.md<br>b.md |", row)
        code, out, report = self.run_main("--no-frontmatter")
        self.assertEqual(code, 0, out)
        self.assertIn("skipped (--no-frontmatter)", report)

    def test_a_good_hugo_build_is_reported_and_cleaned_up(self):
        """Checks: exit 0 + files built = ✓ in the report, hugo got --source and a temporary --destination that is deleted, and READY."""
        self.page("a.md")
        calls = []
        code, out, report = self.run_main(runner=self.hugo_runner(calls=calls), which=lambda name: "/usr/bin/hugo")
        self.assertEqual(code, 0, out)
        self.assertIn("✓ exit 0: 2 pages", report)
        build = [c for c in calls if "--destination" in c][0]
        self.assertEqual(build[build.index("--source") + 1], str(self.root))
        self.assertFalse(Path(build[build.index("--destination") + 1]).exists())
        self.assertIn("hugo v0.172.2", report)

    def test_a_failed_hugo_build_blocks_the_upload(self):
        """Checks: exit 1 with an ERROR line = NOT READY, the error text is in the report."""
        self.page("a.md")
        code, out, report = self.run_main(runner=self.hugo_runner(exit_code=1, stdout="ERROR render of page failed: template x\nWARN deprecated y\n", write=False), which=lambda name: "/usr/bin/hugo")
        self.assertEqual(code, 1)
        self.assertIn("✗ FAILED", report)
        self.assertIn("render of page failed", report)
        self.assertIn("deprecated y", report)

    def test_no_hugo_installed_is_said_not_hidden(self):
        """Checks: hugo missing = the report says NOT CHECKED (and does not block); --no-build says 'not run'; a partial run does not build."""
        self.page("a.md")
        self.page("b.md")
        code, out, report = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("NOT CHECKED", report)
        self.assertIn("brew install hugo", report)
        _, _, report = self.run_main("--no-build")
        self.assertIn("not run (partial run or --no-build)", report)
        _, out, _ = self.run_main("--limit", "1", runner=self.hugo_runner(), which=lambda name: "/usr/bin/hugo")
        self.assertIn("skipped in a partial run", out)

    def test_live_sitemap_and_robots(self):
        """Checks: a missing sitemap on the live site is a warning (exit 0) and is shown; present ones show ✓."""
        self.page("a.md")

        def fetch(url, *a, **k):
            """sitemap.xml answers 404, robots.txt answers a real file, the rest are pages."""
            if url.endswith("/sitemap.xml"):
                return dict(ok_fetch(url), status=404, body=b"", error="HTTP 404")
            if url.endswith("/robots.txt"):
                return dict(ok_fetch(url), body=b"User-agent: *\nAllow: /\n", content_type="text/plain")
            return ok_fetch(url)

        code, out, report = self.run_main(fetcher=fetch)
        self.assertEqual(code, 0, out)
        self.assertIn("! /sitemap.xml (HTTP 404)", report)
        self.assertIn("✓ /robots.txt", report)

    def test_squirrel_only_runs_when_asked(self):
        """Checks: without --squirrel nothing is started; with it the audit command targets the Hugo server and the report file is named next to ours; missing squirrel is said."""
        self.page("a.md")
        calls = []
        self.run_main("--no-build", runner=self.hugo_runner(calls=calls), which=lambda name: "/usr/bin/" + name)
        self.assertEqual([c for c in calls if c[1:2] == ["audit"]], [])
        code, out, report = self.run_main("--no-build", "--squirrel", "--squirrel-pages", "7", runner=self.hugo_runner(calls=calls), which=lambda name: "/usr/bin/" + name)
        audit = [c for c in calls if c[1:2] == ["audit"]][0]
        self.assertEqual(audit[2], "http://192.168.1.46:1313")
        self.assertEqual(audit[audit.index("--max-pages") + 1], "7")
        self.assertIn("report-squirrel.md", report)
        self.assertEqual(code, 0)
        _, _, report = self.run_main("--no-build", "--squirrel")
        self.assertIn("squirrel is not installed", report)


class Online(unittest.TestCase):
    """The one check of the live site."""

    def fetcher(self, **changes):
        """A fetcher answering like ok_fetch with some fields changed."""
        return lambda url, *a, **k: dict(ok_fetch(url), **changes)

    def test_up(self):
        """Checks: 200, HTML, a real title and a real size = ok."""
        result = C.check_online("https://x.org", ok_fetch)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["title"], "Just to the point")

    def test_each_kind_of_problem(self):
        """Checks: connection error, 404, JSON, a tiny page, no title and a server title (nginx welcome, 502) are all reported."""
        cases = [({"status": 0, "error": "URLError: refused", "body": b""}, "refused"), ({"status": 404, "error": "HTTP 404 Not Found"}, "404"),
                 ({"content_type": "application/json"}, "not an HTML"), ({"body": b"<html><title>x</title></html>"}, "tiny"),
                 ({"body": b"<html>" + b"x" * 900}, "no <title>"), ({"body": b"<title>Welcome to nginx!</title>" + b"x" * 900}, "server message"),
                 ({"body": b"<title>502 Bad Gateway</title>" + b"x" * 900}, "server message")]
        for changes, word in cases:
            result = C.check_online("https://x.org", self.fetcher(**changes))
            self.assertFalse(result["ok"], changes)
            self.assertIn(word, "; ".join(result["problems"]), changes)

    def test_fetch_against_a_real_local_server(self):
        """Checks: fetch() works over HTTP against a tiny server on 127.0.0.1 (ok page, 404, refused connection) and never raises."""
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "*"

        class Handler(http.server.BaseHTTPRequestHandler):
            """Answer / with a page and anything else with 404."""

            def do_GET(self):
                """GET."""
                body = b"<html><head><title>Hi</title></head><body>" + b"x" * 700 + b"</body></html>" if self.path == "/" else b"nope"
                self.send_response(200 if self.path == "/" else 404)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                """Silent."""

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            self.assertTrue(C.check_online(base + "/")["ok"])
            self.assertEqual(C.fetch(base + "/missing")["status"], 404)
        finally:
            server.shutdown()
            server.server_close()
        refused = C.fetch(base + "/", timeout=2)
        self.assertEqual(refused["status"], 0)
        self.assertTrue(refused["error"])


class Run(Base):
    """The whole run on a fake site."""

    def test_a_clean_site_is_ready(self):
        """Checks: no problem anywhere = exit 0, READY in the terminal and in the report, the report file is written."""
        self.page("a.md")
        self.page("sec/_index.md")
        code, out, report = self.run_main()
        self.assertEqual(code, 0, out)
        self.assertIn("READY to upload.", out)
        self.assertIn("**READY to upload**", report)
        self.assertIn("✓ yes", report)
        self.assertIn("Just to the point", report)

    def test_problems_are_found_grouped_and_block_the_upload(self):
        """Checks: broken link/image/theme link, an unverifiable link, a draft and a remark: exit 1, NOT READY, the theme link counted ONCE for 2 pages, the draft listed."""
        self.page("a.md", "BROKENLINK THEMELINK")
        self.page("b.md", "BROKENIMG THEMELINK UNSURELINK NOALT")
        self.page("c.md", "fine")
        self.page("d.md", "---\ndraft: true\n---\nBROKENLINK")
        code, out, report = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("NOT READY to upload", out)
        self.assertIn("✗ a.md", out)
        self.assertIn("✓ c.md", out)
        self.assertIn("/missing-link/", out)
        self.assertIn("## Broken links (2 different)", report)  # /missing-link/ and /footer-link/
        self.assertIn("/footer-link/", report)
        footer_row = [line for line in report.splitlines() if "/footer-link/" in line][0]
        self.assertTrue(footer_row.rstrip().endswith("| 2 |"), footer_row)  # two pages, one row
        self.assertIn("## Broken images (1 different)", report)
        self.assertIn("blocked.example", report)
        self.assertIn("no alt text", report)
        self.assertIn("## Drafts not checked (1)", report)
        self.assertIn("d.md", report)
        self.assertIn("**NOT READY to upload**", report)
        self.assertNotIn("report\n\n**READY", report)

    def test_a_section_or_limit_is_a_partial_check(self):
        """Checks: --section and --limit never say plain READY: the headline and the terminal say it is partial; exit code 0 when nothing is broken."""
        self.page("one/a.md")
        self.page("two/b.md", "BROKENLINK")
        code, out, report = self.run_main("--section", "one")
        self.assertEqual(code, 0, out)
        self.assertIn("PARTIAL", report)
        self.assertIn("NOT the whole site", out)
        code, out, report = self.run_main("--limit", "1")
        self.assertEqual(code, 0)
        self.assertIn("first 1 pages", report)

    def test_the_hugo_server_down_stops_before_any_page(self):
        """Checks: a server that does not answer = exit 1, no page checked (the fake checks were never called), the report says to start Hugo."""
        self.page("a.md")

        def down(url, *a, **k):
            """Everything refuses, except that the live-site check is not asked here."""
            return {"status": 0, "final_url": url, "content_type": "", "body": b"", "seconds": 0.0, "error": "URLError: Connection refused"}

        code, out, report = self.run_main("--no-online", fetcher=down)
        self.assertEqual(code, 1)
        self.assertIn("does not answer", out)
        self.assertIn("## The Hugo server does not answer", report)
        self.assertIn("http://192.168.1.46:1313", report)
        import content_links
        self.assertEqual(content_links.CALLS, [])

    def test_the_live_site_down_blocks_the_upload_and_no_online_skips_it(self):
        """Checks: a live site that answers 502 = NOT READY even if every page is fine; --no-online skips the check and says so."""
        self.page("a.md")

        def fetch(url, *a, **k):
            """The Hugo server is fine, the live site answers 502."""
            return ok_fetch(url) if url.startswith("http://") else {"status": 502, "final_url": url, "content_type": "text/html", "body": b"bad", "seconds": 0.1, "error": "HTTP 502 Bad Gateway"}

        code, out, report = self.run_main(fetcher=fetch)
        self.assertEqual(code, 1)
        self.assertIn("## The live site has a problem", report)
        code, out, report = self.run_main("--no-online", fetcher=fetch)
        self.assertEqual(code, 0, out)
        self.assertIn("skipped (--no-online)", report)

    def test_a_crashing_check_is_recorded_and_the_others_still_run(self):
        """Checks: one page whose check raises = recorded under 'could not run', the next pages are still checked, exit 1."""
        self.page("a.md", "CRASH")
        self.page("b.md")
        code, out, report = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("could not run", out)
        self.assertIn("## Checks that could not run", report)
        self.assertIn("RuntimeError: boom", report)
        self.assertIn("✓ b.md", out)

    def test_ctrl_c_writes_a_partial_report(self):
        """Checks: Ctrl+C during a page = exit 130, the report says it was interrupted and keeps the pages already done."""
        self.page("a.md")
        self.page("b.md", "INTERRUPT")
        self.page("c.md")
        code, out, report = self.run_main()
        self.assertEqual(code, 130)
        self.assertIn("interrupted", report)
        self.assertIn("1 of 3", report)

    def test_cannot_start_cases_exit_2(self):
        """Checks: unreadable settings, a missing content folder, no HUGO_SERVER, a missing toolkit and no page all exit 2 with a sentence."""
        out = io.StringIO()
        os.environ["FAKE_SETTINGS_FAIL"] = "1"
        self.assertEqual(C.main(["--toolkit", str(self.toolkit)], screen=C.Screen(out), fetcher=ok_fetch), 2)
        self.assertIn("cannot read the settings", out.getvalue())
        os.environ.pop("FAKE_SETTINGS_FAIL")
        out = io.StringIO()
        self.assertEqual(C.main(["--toolkit", str(self.toolkit), "--root", str(self.tmp / "nope")], screen=C.Screen(out), fetcher=ok_fetch), 2)
        self.assertIn("does not exist", out.getvalue())
        out = io.StringIO()
        os.environ["FAKE_SERVER"] = ""
        self.assertEqual(C.main(["--toolkit", str(self.toolkit)], screen=C.Screen(out), fetcher=ok_fetch), 2)
        self.assertIn("HUGO_SERVER", out.getvalue())
        out = io.StringIO()
        os.environ["FAKE_SERVER"] = "h:1"
        self.assertEqual(C.main(["--toolkit", str(self.toolkit)], screen=C.Screen(out), fetcher=ok_fetch), 2)  # no pages in the fake site
        self.assertIn("no page found", out.getvalue())
        out = io.StringIO()
        self.assertEqual(C.main(["--toolkit", str(self.tmp / "missing")], screen=C.Screen(out), fetcher=ok_fetch), 2)
        self.assertIn("cannot load your toolkit", out.getvalue())

    def test_show_ok_prints_what_works(self):
        """Checks: without --show-ok only problems are printed under a page; with it the working links are printed too."""
        self.page("a.md", "BROKENLINK")
        _, out, _ = self.run_main()
        self.assertNotIn("/fine/", out)
        _, out, _ = self.run_main("--show-ok")
        self.assertIn("/fine/", out)


    def test_false_alarms_are_listed_apart_and_not_counted(self):
        """Checks: a formula read as a link and a localhost link do not block the upload; they are listed in their own section; --show-false-alarms counts them again."""
        self.page("a.md", "ALARMLINK BROKENLINK")
        self.page("b.md", "ALARMLINK")
        code, out, report = self.run_main()
        self.assertIn("## Broken links (1 different)", report)  # only /missing-link/
        self.assertIn("## False alarms left out (4 links, 2 different)", report)
        self.assertIn("| math formula | R−1 | 2: a.md, b.md |", report)
        self.assertIn("| tutorial placeholder | http://localhost:3000 | 2: a.md, b.md |", report)
        self.assertIn("4 false alarms left out", out)
        self.assertEqual(code, 1)  # /missing-link/ is real
        os.remove(self.root / "content" / "a.md")
        code, out, report = self.run_main()
        self.assertEqual(code, 0, out)  # only b.md (false alarms) is left: READY
        self.assertIn("READY to upload", report)
        code, out, report = self.run_main("--show-false-alarms")
        self.assertEqual(code, 1)
        self.assertIn("## Broken links (2 different)", report)
        self.assertNotIn("## False alarms left out", report)


class Command(unittest.TestCase):
    """`ml check-website` (cli/mylauncher.py): it only builds the command and runs it in the toolkit folder."""

    def setUp(self):
        """A fake toolkit with the three files and a configuration whose paths.mypython points to it."""
        self.tmp = Path(tempfile.mkdtemp())
        self.toolkit = self.tmp / "myPython"
        (self.toolkit / ".venv" / "bin").mkdir(parents=True)
        for name in (".venv/bin/python", "content_links.py", "content_images.py"):
            (self.toolkit / name).write_text("")
        base = myconfig.parse_config(support.good_config(), Path("x"))
        self.config = dataclasses.replace(base, paths={"macos": str(self.tmp), "mypython": str(self.toolkit)})

    def args(self, **changes):
        """The parsed arguments of `ml check-website` (all defaults unless changed)."""
        values = dict(section="", limit=0, show_ok=False, include_drafts=False, no_online=False, online_url="", report="", toolkit="")
        values.update(changes)
        return types.SimpleNamespace(**values)

    def test_the_command_passes_every_option_and_runs_in_the_toolkit(self):
        """Checks: the toolkit's python runs extras/check_website.py with --toolkit and only the options that were given; the cwd is the toolkit; the exit code comes back."""
        seen = []

        def runner(command, cwd):
            """Record the call; answer exit code 1."""
            seen.append((command, cwd))
            return types.SimpleNamespace(returncode=1)

        self.assertEqual(M.cmd_check_website(self.args(), self.config, runner=runner), 1)
        command, cwd = seen[0]
        self.assertEqual(command[0], str(self.toolkit / ".venv" / "bin" / "python"))
        self.assertTrue(command[1].endswith("extras/check_website.py"))
        self.assertEqual(command[2:], ["--toolkit", str(self.toolkit), "--report", self.config.check_website_report])  # Step 20.65: the report goes where the setting says
        self.assertEqual(cwd, str(self.toolkit))
        M.cmd_check_website(self.args(no_frontmatter=True, no_build=True, hugo="/opt/hugo", squirrel=True, squirrel_pages=9), self.config, runner=runner)
        self.assertEqual(seen[-1][0][6:], ["--no-frontmatter", "--no-build", "--squirrel", "--hugo", "/opt/hugo", "--squirrel-pages", "9"])
        seen.pop()
        M.cmd_check_website(self.args(section="calculus", limit=5, show_ok=True, include_drafts=True, no_online=True, report="/r.md", online_url="https://x.org"), self.config, runner=runner)
        options = seen[1][0][4:]
        self.assertEqual(options, ["--section", "calculus", "--report", "/r.md", "--online-url", "https://x.org", "--limit", "5", "--show-ok", "--include-drafts", "--no-online"])

    def test_missing_pieces_are_explained_and_nothing_runs(self):
        """Checks: no toolkit, no venv or no content_images.py = exit 2 with a sentence, and the runner is never called."""
        calls = []
        for missing, word in (("content_images.py", "content_images.py"), (".venv/bin/python", "venv"), ("content_links.py", "content_links.py")):
            (self.toolkit / missing).unlink()
            err = io.StringIO()
            from contextlib import redirect_stderr
            with redirect_stderr(err):
                self.assertEqual(M.cmd_check_website(self.args(), self.config, runner=lambda c, d: calls.append(c)), 2)
            self.assertIn(word, err.getvalue())
        self.assertEqual(calls, [])

    def test_launcher_rows(self):
        """Checks: `check website` alone = the whole site row + a hint; with a section = one row with --section; 'check-website' is the same word."""
        rows = M.tool_items(self.config, "check_website", "")
        self.assertEqual([r.id for r in rows], ["ai:check_website", "info:check_website"])
        self.assertTrue(rows[0].target.endswith("check-website"), rows[0].target)
        row = M.tool_items(self.config, "check_website", "calculus")[0]
        self.assertTrue(row.target.endswith("check-website --section calculus"), row.target)
        self.assertEqual(M.normalize_query("Check-Website calculus"), "check_website calculus")


if __name__ == "__main__":
    unittest.main()
