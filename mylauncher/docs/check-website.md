# check-website.md — are ALL links and images of my site working, before I upload? (Step 20.62)

Written for a novice. Version: mylauncher 0.19.65 (Step 20.62). Code: `extras/check_website.py` and `cmd_check_website` in `cli/mylauncher.py`.

## What it does
**What:** checks every page of your Hugo site on your local server (the `HUGO_SERVER` of your toolkit `.env`, e.g. 192.168.1.46:1313): all links and all images, using your own `content_links.py` and `content_images.py`. Then it makes ONE request to https://justtothepoint.com (is the live home page up?).
**Why:** so you know it is safe to upload. Everything is local, so there are no pauses between pages.
**Changes nothing** on your site. It writes only the report.

## 1. Quick trial (10 pages)
**Do:** `ml check-website --limit 10`
**Check:** one line per page (✓ or ✗) and a summary. A partial run says "NOT the whole site" and is never called READY.
**If it goes wrong:** "does not answer" = start `hugo server` (it must listen on the address in your toolkit `.env`); "cannot load your toolkit" = check `paths.mypython` (default `~/macOS/myPython`) and that it has `.venv`, `content_links.py`, `content_images.py`.

## 2. The whole site
**Do:** `ml check-website` (or the launcher: `check website`). One folder only: `ml check-website --section calculus`.
**Check:** the end says **READY to upload** (exit 0) or **NOT READY** (exit 1). The report is `~/check-website.md`.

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

## The report
Verdict, summary table, broken links and images (the same broken target on many pages = one row with all places; a broken menu/footer link is one fix), links that cannot be verified (other sites that refuse robots: they do not block the upload), image remarks (no alt text, large file), checks that could not run, drafts, what to do next.

## Honest limits
* Never run against your real toolkit: I have not seen `content_urls.py`. The report reads your toolkit's printed lines by pattern; if a count cannot be read, the report says so.
* Links to other websites still go to the internet, once per page, so a few `!` (403/429) are normal.
* Exit codes: 0 ready, 1 not ready, 2 wrong use, 130 Ctrl+C (the partial report is still written).
**Undo:** nothing to undo; delete `~/check-website.md` if you wish.
