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
    * the WEIGHT of the image files: every image above 1 MB is listed (a warning; `ml shrink-images` can lighten them without visible loss);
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
        "--image-limit-mb": "Warn about image FILES bigger than this many megabytes (default 1.0; 0 = do not check). It looks at static/, assets/ and content/ of HUGO_ROOT, only in whole-site runs. A warning, never a blocker. `ml shrink-images` lightens them.",
        "--hugo": "The hugo program to use, when it is not in your PATH (for example /opt/homebrew/bin/hugo).",
        "--squirrel": "Also run squirrelscan on your Hugo server and save its Markdown report as Temporal/check-website-squirrel.md. It can take several minutes and never changes READY / NOT READY (and the lines about image-file-size-warn, N images exceed 200 KB, are left out of its report on purpose): it is information (SEO, security headers, image weights).",
        "--squirrel-pages": "How many pages squirrel may crawl (default 100). Raise it for a bigger audit.",
        "--squirrel-show-all": "Keep every squirrel finding. By default the rules listed in extras/site_content.py (IGNORED_SQUIRREL_RULES: tutorial examples, local-server headers, advice you do not follow) are left out of the squirrel report.",
        "--show-false-alarms": "Count the broken links that are really not links: a LaTeX formula such as [a](b) read as a link, and tutorial addresses (localhost, 192.168.x.x, .lan, a host without a dot, your-server-ip, {id}). By default they are listed apart in the report and not counted.",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"--section": "type `check website calculus`.", "--limit": "none (use it in a terminal for a quick trial).", "--show-ok": "none.", "--include-drafts": "none.", "--no-online": "none.", "--online-url": "none.",
         "--report": "none (setting check_website.report; open it with `obsidian website`).", "--no-frontmatter": "none.", "--no-build": "none.", "--image-limit-mb": "none.", "--hugo": "none.", "--squirrel": "none.", "--squirrel-pages": "none.", "--show-false-alarms": "none.", "--squirrel-show-all": "none.", "--toolkit": "setting paths.mypython."},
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


register(
    "shrink-images",
    summary="lighten the images of your site above 1 MB without visible loss",
    what="""
    `ml check-website` lists the image files that are too heavy (squirrelscan: "image-file-size ... exceed 1.0 MB"). This command lightens them, on THIS Mac,
    in the folder you synchronise with your Hugo server (HUGO_ROOT of your toolkit, e.g. /Volumes/MacDatosMaster/justtothepoint), using the Pillow of your toolkit.

    Quality comes first. For every file above the limit it tries the BEST quality first and stops at the first attempt that fits: JPEG re-encoded at quality
    95, 92, 90, 88, 85; PNG recompressed losslessly (same pixels, same file name); WebP at 95, 90, 85. An attempt is accepted only if it is under the limit AND
    still looks like the original (PSNR of at least 40 dB, below what the eye notices). Otherwise the file is LEFT ALONE and the line says why. Sizes of
    pictures (width, height) and formats are never changed.

    Without --apply NOTHING is written: you only see what would happen. With --apply the original is first copied to the backup folder (same relative path), then
    replaced safely (the synchronised folder never holds a half-written file). Your sync then carries the lighter file to the Arch server.
    """,
    args={
        "paths": "Files or folders to look at. Default: every image above the limit in static/, assets/ and content/ of HUGO_ROOT.",
        "--limit-mb": "Files above this size are shrunk (default 1.0), and the result must fit under it.",
        "--min-psnr": "The quality guard in dB (default 40). Higher is stricter (fewer files change); 35 would accept slight, hard-to-see changes. Lower it only if you accept that.",
        "--apply": "Really replace the files. Without it nothing is written.",
        "--backup": "Where the originals are copied before replacing (default: setting shrink_images.backup, docs/Temporal/originals in your macOS folder).",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"paths": "none (the launcher rows look at the whole site).", "--limit-mb": "none.", "--min-psnr": "none.",
         "--apply": "type `shrink images`: the first row only shows what could be saved, the second row does it.", "--backup": "setting shrink_images.backup.", "--toolkit": "setting paths.mypython."},
    gui_note="Type `shrink images`: row 1 = look (changes nothing), row 2 = do it (originals backed up first). A terminal shows every file.",
    examples=[
        ("ml shrink-images", "look at every image above 1 MB; nothing is written."),
        ("ml shrink-images --apply", "do it; originals go to the backup folder."),
        ("ml shrink-images /Volumes/MacDatosMaster/justtothepoint/content/calculus --apply", "only the images below one folder."),
        ("ml shrink-images --limit-mb 0.5", "a stricter size limit (look only)."),
        ("ml shrink-images --min-psnr 45", "a stricter quality guard: fewer files qualify."),
    ],
    exits="0 done (or nothing to do); 1 a file could not be written; 2 cannot start (toolkit, Pillow or site folder not found).",
    touches="Reads the images of HUGO_ROOT. With --apply: copies each original to the backup folder, then replaces the file (temporary file + rename). Changes nothing otherwise.",
    needs="Your myPython toolkit with its .venv and Pillow; the synchronised disk mounted. Not needed: the Hugo server.",
    see="docs/shrink-images.md.",
)


register(
    "fix-alt",
    summary="write real alt texts for the pictures of your pages that have none (Ollama vision model)",
    what="""
    An alt text is the short description of a picture: blind visitors hear it, search engines read it, and it shows when the picture does not load.
    squirrelscan reports pictures with NO alt text or with an alt text that is only the file name. This command finds them in the Markdown pages of
    content/ (HUGO_ROOT of your toolkit), asks your Ollama VISION model for one short sentence per picture, and shows BEFORE / AFTER.

    It understands `![alt](src)`, `<img src= alt=>` and the Hugo shortcode `figure`. Code blocks and `inline code` are skipped (the tutorials on your
    site show these tags as examples). Pictures on other sites and pictures whose file cannot be found are listed but not described.

    Without --apply NOTHING is written. The descriptions are kept in a small cache file, so the run with --apply does not ask the model again.
    With --apply each page is first copied to the backup folder (same relative path), then rewritten safely (temporary file + rename).
    The before / after list is also written to docs/Temporal/fix-alt.md, to read in Obsidian.
    """,
    args={
        "paths": "Only pages whose path contains one of these words (e.g. `selfhelp/oral-hygiene`). Default: every page of content/.",
        "--apply": "Really rewrite the pages. Without it nothing is written.",
        "--list": "Only list the pictures that need an alt text; the model is not asked.",
        "--limit": "Describe at most N different pictures this time (the others stay for a later run). Start with --limit 3.",
        "--only": "Only these problems, comma separated: missing (no alt), name (alt = file name), generic (alt = Image, Photo...). short (ANY alt text of 3 words or fewer: the whole site, longer alt texts are kept). Default: missing, name, generic. The launcher rows use short.",
        "--short-words": "With --only short: alt texts of this many words or fewer are replaced (default 3).",
        "--max-chars": "Longest alt text (default 125; the model is asked for at most 15 words).",
        "--language": "auto (default: the page's lang: or a name like page.es.md, else English), en or es.",
        "--model": "The Ollama vision model. Default: setting ollama.vision_model, else ollama.model (which must then understand pictures).",
        "--root": "The Hugo site folder. Default: HUGO_ROOT of your toolkit.",
        "--report": "Where the before / after list is written (default: docs/Temporal/fix-alt.md in your macOS folder).",
        "--backup": "Where pages are copied before they change (default: setting shrink_images.backup).",
        "--cache": "Where the descriptions are remembered (default: ~/Library/Caches/mylauncher/alt-texts.json).",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"paths": "none.", "--apply": "type `fix alt`: row 1 tries 3 pictures, row 2 describes all, row 3 does it.", "--list": "none.", "--limit": "row 1 uses 3.", "--only": "the rows use short.", "--short-words": "none.",
         "--max-chars": "none.", "--language": "none.", "--model": "setting ollama.vision_model.", "--root": "none.", "--report": "none.",
         "--backup": "setting shrink_images.backup.", "--cache": "none.", "--toolkit": "setting paths.mypython."},
    gui_note="Type `fix alt`: row 1 = try 3 pictures (changes nothing), row 2 = all (changes nothing), row 3 = do it (pages backed up first).",
    examples=[
        ("ml fix-alt --list", "only list the pictures that need an alt text."),
        ("ml fix-alt --only short --limit 3", "describe 3 pictures and show before / after (writes nothing)."),
        ("ml fix-alt", "describe every picture and show before / after (writes nothing)."),
        ("ml fix-alt selfhelp/oral-hygiene --apply", "describe and rewrite only the pages whose path contains that text."),
        ("ml fix-alt --language es --limit 3", "alt texts in Spanish."),
    ],
    exits="0 done (or nothing to do); 1 some pictures could not be described or some pages not written; 2 cannot start (toolkit or site folder not found).",
    touches="Reads the pages of content/ and the picture files. Asks Ollama (starts `ollama serve` if it is not running). Writes the cache and the report. With --apply: copies each page to the backup folder, then rewrites it.",
    needs="Ollama with a model that understands pictures (set ollama.vision_model); your myPython toolkit only to find HUGO_ROOT; the synchronised disk mounted.",
    see="docs/fix-alt.md.",
)


register(
    "fix-front-matter",
    summary="keywords and language of every page (Ollama), a random weight when missing",
    what="""
    The front matter is the block between the two `---` lines at the top of a page. `ml check-website` asks for keywords, language (en or es) and weight.
    For EVERY page of content/ this command asks your Ollama model to read the page and answer two things: the language the text is written in (en or es)
    and 12 to 20 keywords in that language. Your old keywords and language are replaced by the model's answer. A missing or empty weight becomes a random
    whole number from 1 to 1000; the number comes from the page's path, so preview and real run agree and a rerun never changes it.
    Title, author, date, categories, featured_image, description, comments and unknown fields are left exactly as they are.

    Without --apply NOTHING is written. The answers are kept in a cache file, so the run with --apply does not ask the model again, and a stopped run
    (Ctrl+C) continues where it stopped. With --apply each page is first copied to the backup folder, then rewritten safely (temporary file + rename).
    Only YAML front matter (`---`) is handled; pages with `+++` or without front matter are listed as skipped.
    """,
    args={
        "paths": "Only pages whose path contains one of these words. Default: every page of content/.",
        "--apply": "Really rewrite the front matter. Without it nothing is written.",
        "--list": "Only list the pages that miss keywords, language or weight; the model is not asked.",
        "--limit": "Ask the model about at most N pages this time. Start with --limit 3.",
        "--only": "Which fields, comma separated: keywords, language, weight (default these three) and featured_image (only when you name it: pages without one get --default-image; no model is asked for it).",
        "--default-image": "With --only featured_image: the picture, as a path under static/, given to pages that have none (default /maths/images/multiverseai.jpg). The file must exist.",
        "--max-keywords": "Most keywords per page (default 20).",
        "--weight-max": "A missing weight becomes a random number from 1 to this (default 1000).",
        "--model": "The Ollama model (default: setting ollama.model).",
        "--root": "The Hugo site folder. Default: HUGO_ROOT of your toolkit.",
        "--report": "Where the before / after list is written (default: docs/Temporal/fix-front-matter.md in your macOS folder).",
        "--backup": "Where pages are copied before they change (default: setting shrink_images.backup).",
        "--cache": "Where the answers are remembered (default: ~/Library/Caches/mylauncher/front-matter.json).",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"paths": "none.", "--apply": "type `fix front`: row 1 tries 3 pages, row 2 asks about all, row 3 does it.", "--list": "none.", "--limit": "row 1 uses 3.",
         "--only": "none.", "--default-image": "none.", "--max-keywords": "none.", "--weight-max": "none.", "--model": "setting ollama.model.", "--root": "none.", "--report": "none.",
         "--backup": "setting shrink_images.backup.", "--cache": "none.", "--toolkit": "setting paths.mypython."},
    gui_note="Type `fix front`: row 1 = try 3 pages (changes nothing), row 2 = all (changes nothing), row 3 = do it (pages backed up first).",
    examples=[
        ("ml fix-front-matter --list", "only list what is missing."),
        ("ml fix-front-matter --limit 3", "ask about 3 pages and show before / after (writes nothing)."),
        ("ml fix-front-matter", "ask about every page (writes nothing; takes a long time)."),
        ("ml fix-front-matter software/windows --apply", "rewrite only the pages whose path contains that text."),
        ("ml fix-front-matter --only weight --apply", "only fill the missing weights (no model needed)."),
        ("ml fix-front-matter --only featured_image --apply", "give the default picture to every page that has no featured_image (no model needed)."),
    ],
    exits="0 done (or nothing to do); 1 some pages failed or were not written; 2 cannot start (toolkit or site folder not found, bad --only).",
    touches="Reads every page of content/. Asks Ollama (starts `ollama serve` if it is not running). Writes the cache and the report. With --apply: copies each changed page to the backup folder, then rewrites its front matter.",
    needs="Ollama with a text model (ollama.model); your myPython toolkit only to find HUGO_ROOT; the synchronised disk mounted.",
    see="docs/fix-front-matter.md.",
)


register(
    "fix-description",
    summary="write the description of pages that have none or a repeated one (Ollama)",
    what="""
    The `description` line of a page is the grey text under the blue link in Google results (Hugo also puts it in the page's meta tag). A good one is unique,
    says what the reader will find, and has 120 to 160 characters. This command asks your Ollama model to write one, in the language of the page, for the
    pages that have none (`missing`) and for the pages whose description is the same as another page's (`duplicate`: the first page in path order keeps it).
    With --only you can add `short` (under 70 characters) and `long` (over 160). A page that already has a good, unique description is never touched.
    A page that only lists other pages (an `_index.md`) is described from the titles of its section. Two pages never get the same new description.

    Without --apply NOTHING is written. The answers are kept in a cache file, so the run with --apply does not ask the model again, and a stopped run
    (Ctrl+C) continues where it stopped. With --apply each page is first copied to the backup folder, then only its `description` line is rewritten.
    Only YAML front matter (`---`) is handled.
    """,
    args={
        "paths": "Only pages whose path contains one of these words. Default: every page of content/.",
        "--apply": "Really rewrite the description line. Without it nothing is written.",
        "--list": "Only list the pages that need a description; the model is not asked.",
        "--limit": "Ask the model about at most N pages this time. Start with --limit 3.",
        "--only": "Which pages, comma separated: missing, duplicate, short, long (default missing,duplicate).",
        "--model": "The Ollama model (default: setting ollama.model).",
        "--root": "The Hugo site folder. Default: HUGO_ROOT of your toolkit.",
        "--report": "Where the before / after list is written (default: docs/Temporal/fix-description.md in your macOS folder).",
        "--backup": "Where pages are copied before they change (default: setting shrink_images.backup).",
        "--cache": "Where the answers are remembered (default: ~/Library/Caches/mylauncher/descriptions.json).",
        "--toolkit": TOOLKIT_ARG,
    },
    gui={"paths": "none.", "--apply": "type `fix description`: row 1 tries 3 pages, row 2 writes all (changes nothing), row 3 does it.", "--list": "none.", "--limit": "row 1 uses 3.",
         "--only": "none.", "--model": "setting ollama.model.", "--root": "none.", "--report": "none.", "--backup": "setting shrink_images.backup.", "--cache": "none.",
         "--toolkit": "setting paths.mypython."},
    gui_note="Type `fix description`: row 1 = try 3 pages (changes nothing), row 2 = all (changes nothing), row 3 = do it (pages backed up first).",
    examples=[
        ("ml fix-description --list", "only list the pages that need a description."),
        ("ml fix-description --limit 3", "write 3 descriptions and show before / after (writes nothing)."),
        ("ml fix-description", "write all of them (writes nothing)."),
        ("ml fix-description --only missing,duplicate,short,long --list", "also list weak descriptions."),
        ("ml fix-description calculus --apply", "rewrite only the pages whose path contains that text."),
    ],
    exits="0 done (or nothing to do); 1 some pages failed or were not written; 2 cannot start (toolkit or site folder not found, bad --only).",
    touches="Reads every page of content/. Asks Ollama (starts `ollama serve` if it is not running). Writes the cache and the report. With --apply: copies each changed page to the backup folder, then rewrites its description line.",
    needs="Ollama with a text model (ollama.model); your myPython toolkit only to find HUGO_ROOT; the synchronised disk mounted.",
    see="docs/fix-description.md.",
)
