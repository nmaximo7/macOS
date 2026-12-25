"""
mymanual_website.py - manuals of the Hugo website commands: check-website and check-links. See myclihelp.py.
"""

from myclihelp import register

TOOLKIT_ARG = "The folder of your myPython toolkit (the one with .venv, content_links.py, myconfig.py and the .env that names HUGO_ROOT and HUGO_SERVER). Default: paths.mypython, else paths.macos/myPython."

register(
    "check-website",
    summary="ALL links, images, front matter, duplicates and the Hugo build of your site",
    what="""
    The "can I upload my site?" check. It asks YOUR Hugo server (HUGO_SERVER of the toolkit's .env, for example 192.168.1.46:1313), reads the pages in HUGO_ROOT/content
    and, for every page, runs your toolkit's check_links and check_images (the theme's menu, logo, footer and icons included). Because everything is on your own
    network there are no pauses between pages. It also checks, in the same run:

    * the FRONT MATTER of every article: keywords, language (en or es), title, author, date (YYYY-MM-DD), categories (a list), featured_image, weight (a whole
      number) and description must be present and well written; firstarticle is optional;
    * DUPLICATED pages: two files served at the same address, names that differ only in capitals, the same title or description twice;
    * the HUGO BUILD: `hugo` builds the whole site into a temporary folder (deleted afterwards) and must exit with success;
    * the LIVE site (one request to https://justtothepoint.com, plus its sitemap.xml and robots.txt);
    * optionally the squirrelscan audit (SEO, security, performance), saved as a separate Markdown file.

    The result is printed in the terminal AND written to a Markdown report (default Temporal/check-website.md) that says READY to upload or NOT READY, groups the problems
    by target (one broken footer link = one row, not 500) and tells you what to do. Nothing on your site is changed: it only reads files and asks servers.
    A partial run (--section, --limit) never says READY, and never runs the build.

    Reading the symbols: ✓ works   ✗ broken (blocks the upload)   ! cannot be verified or only a warning (does not block)   – skipped.
    """,
    args={
        "--section": "Only the pages under content/SECTION (a folder such as `calculus` or `calculus/vectors`, or one page). A partial check: the report says so and never says READY.",
        "--limit": "Only the first N pages (a quick trial: try `--limit 10` before the whole site). A partial check.",
        "--show-ok": "Also print the links and images that WORK (by default only problems are printed under each page).",
        "--include-drafts": "Also check pages with `draft: true`. By default they are skipped and listed, because Hugo does not serve them and they do not go online.",
        "--no-online": "Do not check the live site (its home page, sitemap.xml and robots.txt). Use it when you are offline or have not uploaded anything yet.",
        "--online-url": "The live site to check, instead of https://justtothepoint.com. It is OK when the answer is 2xx, an HTML page of a real size, with a real <title> (not an nginx or 502 page).",
        "--report": "Where to write the Markdown report (default: the setting check_website.report, docs/Temporal/check-website.md in your macOS folder). The squirrel report, if asked for, is written next to it as NAME-squirrel.md.",
        "--no-frontmatter": "Skip the front matter and the duplicated-page checks (they are quick; skip them only to focus on links).",
        "--no-build": "Do not run the Hugo build. Without this option the build runs in whole-site runs only; if `hugo` is not installed on this computer the report says NOT CHECKED (it does not block).",
        "--hugo": "The hugo program to use, when it is not in your PATH (for example /opt/homebrew/bin/hugo).",
        "--squirrel": "Also run squirrelscan on your Hugo server and save its Markdown report as Temporal/check-website-squirrel.md. It can take several minutes and never changes READY / NOT READY: it is information (SEO, security headers, image weights).",
        "--squirrel-pages": "How many pages squirrel may crawl (default 100). Raise it for a bigger audit.",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"--section": "type `check website calculus`.", "--limit": "none (use it in a terminal for a quick trial).", "--show-ok": "none.", "--include-drafts": "none.", "--no-online": "none.", "--online-url": "none.",
         "--report": "none (setting check_website.report; open it with `obsidian website`).", "--no-frontmatter": "none.", "--no-build": "none.", "--hugo": "none.", "--squirrel": "none.", "--squirrel-pages": "none.", "--toolkit": "setting paths.mypython."},
    gui_note="Type `check website` for the whole site, or `check website calculus` for one folder. A terminal opens, shows the progress and writes docs/Temporal/check-website.md (open it with `obsidian website`).",
    examples=[
        ("ml check-website --limit 10 --no-build", "a quick read-only trial on the first 10 pages: no waiting for Hugo."),
        ("ml check-website", "the whole site: links, images, front matter, duplicates, Hugo build, live site. READY or NOT READY."),
        ("ml check-website --section abide --show-ok", "one folder, and also list what works."),
        ("ml check-website --no-online --report ~/Desktop/site.md", "offline, report on the Desktop."),
        ("ml check-website --squirrel --squirrel-pages 300", "also the squirrelscan audit of up to 300 pages."),
        ("ml check-website --hugo /opt/homebrew/bin/hugo", "when hugo is not in the PATH."),
    ],
    exits="0 READY to upload (or no problem found in a partial run); 1 NOT READY (something broken, a front matter error, a duplicate address, a failed build, a live site problem, or a check could not run); 2 cannot start (toolkit missing, settings unreadable, no content folder, no page found); 130 you pressed Ctrl+C (a partial report is still written).",
    touches="Reads HUGO_ROOT/content and the toolkit; asks your Hugo server and (for external links) the internet; asks the live site; runs `hugo` into a temporary folder it deletes; with --squirrel runs `squirrel audit`; WRITES only the report file(s).",
    needs="The Hugo server running at HUGO_SERVER; the toolkit with .venv, content_links.py, content_images.py, myconfig.py and its .env (HUGO_ROOT, HUGO_SERVER); `hugo` installed for the build check (`brew install hugo`); squirrel only for --squirrel.",
    see="docs/check-website.md, docs/check-links.md.",
)

register(
    "check-links",
    summary="do all the links of one page of your website work?",
    what="""
    Checks every link of ONE page of your Hugo site, using your myPython toolkit (content_creation.py --only links): links written in the Markdown and the
    ones the theme adds (menu, footer). With no page it takes the page you edited LAST. It changes nothing. For the whole site use `ml check-website`.
    """,
    args={
        "page": "The .md page: the full path, or relative to the Hugo site, with or without `content/` in front. No page = the one you edited last.",
        "--hide-ok": "Print only the problems, not the links that work.",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"page": "type `check links calculus/lineintegralspace.md` (no page = the one edited last).", "--hide-ok": "none.", "--toolkit": "setting paths.mypython."},
    gui_note="`check links` (or `check links PAGE`) opens a terminal with the report: works / broken / cannot verify.",
    examples=[("ml check-links", "the page you edited last."), ("ml check-links calculus/x.md --hide-ok", "only the problems of that page.")],
    exits="The exit code of your toolkit's content_creation.py (normally 0 when nothing is broken, non-zero otherwise); 2 the toolkit was not found (the message says what is missing).",
    touches="Runs the toolkit's Python in the toolkit folder; reads the page; asks your Hugo server and the internet. Writes nothing.",
    needs="The toolkit with .venv and its .env (HUGO_ROOT, HUGO_SERVER); the Hugo server running.",
    see="docs/check-links.md.",
)
