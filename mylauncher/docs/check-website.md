# check-website.md — are ALL links and images of my site working, before I upload? (Step 20.62)

Written for a novice. Version: mylauncher 0.19.66 (Step 20.63). Code: `extras/check_website.py`, `extras/site_content.py` and `cmd_check_website` in `cli/mylauncher.py`.

## Squirrel findings that are left out (Step 20.74)

**False alarms in the link list (Step 20.78).** Your toolkit judges every `[text](target)` it finds, so a LaTeX formula such as `[a](b)` or `[x](y^2)` is read as a link to a page called `b`, and tutorial addresses (`localhost`, `192.168.x.x`, `.lan`/`.local` hosts, a host without a dot like `Raspberry`, `your-server-ip`, `$IPADDRESS`, `{id}-{slug}`) cannot exist for your readers. They are no longer counted as broken: the report lists them apart in "False alarms left out" (why, address, pages) and the summary says how many. Real problems stay: a missing page such as `/algebra/dihedral/`, a missing `#anchor`, a dead external site. `--show-false-alarms` counts them again.

The squirrel report (`check-website-squirrel.md`) no longer lists the rules you do not act on: `image-file-size-warn`, `placeholder-content`, `unrendered-markup`, `keyword-stuffing`, `terminology-consistency`, `url-length`, `slug-convention`, `image-optimization-needed`, `markdown-response`, `answer-blocks`, `figure-sources`, `word-count`, `dom-total-nodes`, `internal-links-too-many`, `token-weight-ratio`, `token-weight-budget`, `enterkeyhint`, `csp-missing`, `x-frame-options-missing` (the list is `IGNORED_SQUIRREL_RULES` in `extras/site_content.py`; on your report of 600 pages it removed 2147 of 7185 lines). Squirrel's score at the top is its own and does not change. `ml check-website --squirrel --squirrel-show-all` keeps everything. To ignore one more rule, add its name to that list; to stop ignoring one, delete it.

## What it does
**What:** checks every page of your Hugo site on your local server (the `HUGO_SERVER` of your toolkit `.env`, e.g. 192.168.1.46:1313): all links and all images, using your own `content_links.py` and `content_images.py`. Then it makes ONE request to https://justtothepoint.com (is the live home page up?).
**Why:** so you know it is safe to upload. Everything is local, so there are no pauses between pages.
**Changes nothing** on your site. It writes only the report.

## What is checked (Step 20.63)
| Check | Blocks the upload? |
|---|---|
| every link and image of every page (your toolkit) | yes, if broken |
| front matter of every article: keywords, language (en/es), title, author, date (YYYY-MM-DD), categories (list), featured_image, weight (number), description present and well written; firstarticle optional | yes, if missing/empty/badly written |
| two files at the same address (or names differing only in case) | yes |
| same title / same description on two pages; long title; short or long description; future date (Hugo will not build it) | no (warning) |
| `hugo` builds the whole site (temporary folder, deleted afterwards) and exits with 0, no ERROR lines | yes, if it fails. If `hugo` is not installed on this computer the report says NOT CHECKED (`brew install hugo`) |
| live home page, and sitemap.xml and robots.txt of the live site | home page yes; sitemap/robots no |
| image files above 1 MB (`static/`, `assets/`, `content/`) | no (warning; `ml shrink-images` fixes it) |
| `--squirrel`: squirrelscan audit (SEO, security, performance) saved as `Temporal/check-website-squirrel.md` | no (information) |
Partial runs (`--section`, `--limit`) never build and never say READY.

## 1. Quick trial (10 pages)
**Do:** `ml check-website --limit 10`
**Check:** one line per page (✓ or ✗) and a summary. A partial run says "NOT the whole site" and is never called READY.
**If it goes wrong:** "does not answer" = start `hugo server` (it must listen on the address in your toolkit `.env`); "cannot load your toolkit" = check `paths.mypython` (default `~/macOS/myPython`) and that it has `.venv`, `content_links.py`, `content_images.py`.

## 2. The whole site
**Do:** `ml check-website` (or the launcher: `check website`). One folder only: `ml check-website --section calculus`.
**Check:** the end says **READY to upload** (exit 0) or **NOT READY** (exit 1). The report is `Temporal/check-website.md`.

## Options
| Option | Meaning |
|---|---|
| `--section S` | only the pages of folder/page S (partial) |
| `--limit N` | only the first N pages (partial) |
| `--show-ok` | also print the working links |
| `--include-drafts` | also check pages with `draft: true` |
| `--no-online` | skip the live-site check |
| `--online-url URL` | another live address |
| `--report FILE` | another report file |
| `--toolkit FOLDER` | another toolkit folder |
| `--no-frontmatter` | skip the front matter and duplicate checks |
| `--no-build` | do not run the Hugo build |
| `--hugo PATH` | the hugo program, if it is not in the PATH |
| `--image-limit-mb MB` | warn about image files above this size (default 1.0; 0 = off); see shrink-images.md |
| `--squirrel` / `--squirrel-pages N` | also run squirrelscan on the Hugo server (default 100 pages) |

## The report
Verdict, summary table, broken links and images (the same broken target on many pages = one row with all places; a broken menu/footer link is one fix), links that cannot be verified (other sites that refuse robots: they do not block the upload), image remarks (no alt text, large file), checks that could not run, drafts, what to do next.

## squirrelscan: what it is good for
It audits SEO, performance, security headers and accessibility of a site by crawling it. Use it on the LIVE site after uploading (`squirrel audit https://justtothepoint.com --max-pages 1000`), or here with `--squirrel` on your Hugo server. Some of what it finds lives in the nginx configuration, not in Hugo: missing Content-Security-Policy, HSTS and X-Frame-Options headers, no cache headers, `site.webmanifest` served without a Content-Type.

## Honest limits
* Never run against your real site, real hugo or real squirrel; the tests use fakes.
* Never run against your real toolkit: I have not seen `content_urls.py`. The report reads your toolkit's printed lines by pattern; if a count cannot be read, the report says so.
* Links to other websites still go to the internet, once per page, so a few `!` (403/429) are normal.
* Exit codes: 0 ready, 1 not ready, 2 wrong use, 130 Ctrl+C (the partial report is still written).
**Undo:** nothing to undo; delete `Temporal/check-website.md` if you wish.
