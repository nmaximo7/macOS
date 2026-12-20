# check-links.md — do all the links of a page of my website work? (Step 20.61)

Written for a novice. Version of this text: mylauncher 0.19.64 (Step 20.61). Code: `check_links_command` and `cmd_check_links` in `cli/mylauncher.py`; the real work is done by **your** Hugo toolkit (`~/macOS/myPython`: `content_links.py`, `content_urls.py`, `content_creation.py`), which mylauncher only starts.

## 1. What it is, in two lines
`ml check-links [PAGE]` (launcher: `check links [PAGE]`) opens your toolkit's link check for ONE page and shows its report: one line per link, ✓ works, ✗ broken, ! cannot be verified (the site refuses robots), – skipped. It **changes nothing**: it only reads the page and asks servers (your own Hugo server for your own pages, the internet for the others).

## 2. Use it
| You type | What happens |
|---|---|
| launcher: `check links` | two rows: **the page you edited last** (the toolkit finds the newest `.md` under `HUGO_ROOT/content`) and a hint to type a page |
| launcher: `check links calculus/lineintegralspace.md` | one row for that page |
| terminal: `ml check-links` | the page you edited last |
| terminal: `ml check-links calculus/lineintegralspace.md` | that page (full path, or relative to the Hugo site, with or without `content/`) |
| `ml check-links PAGE --hide-ok` | only the problems |
| `ml check-links PAGE --toolkit ~/other/myPython` | another toolkit folder |

The exit code is the toolkit's: **0** nothing to fix, **1** broken links (or the check could not run), **2** wrong use (no page found, file not found). mylauncher itself also returns 2 when it cannot find the toolkit.

## 3. What you need (it checks and tells you)
1. The toolkit folder, by default `paths.mypython` = `{paths.macos}/myPython` (`~/macOS/myPython`). If it is elsewhere, change `paths.mypython` in `myconfiguration.json` (or use `--toolkit`).
2. Inside it: `content_creation.py` and the virtualenv `.venv/bin/python`. If the venv is missing: `cd ~/macOS/myPython && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
3. The toolkit's own `.env` (`HUGO_ROOT`, `HUGO_SERVER`): **the toolkit reads it, mylauncher does not** (see `environment.md`). Your Hugo server must be running for your own pages and for `#anchors` (`hugo server`); otherwise the toolkit says it cannot reach it and returns 1.

## 4. Why `content_creation.py --only links` and not `content_links.py` directly
`content_creation.py` already knows how to find the page (no page = the last one edited; relative paths; with or without `content/`), prints the same report and the same exit codes. mylauncher runs, inside the toolkit folder (so its imports work):

```
~/macOS/myPython/.venv/bin/python content_creation.py --only links [--hide-ok] [PAGE]
```

## 5. If something goes wrong
| You see | Why | Do |
|---|---|---|
| `…/content_creation.py not found` | `paths.mypython` is wrong | fix it, or `--toolkit FOLDER` |
| `…/.venv/bin/python not found` | the toolkit has no environment on this Mac | the command in section 3, point 2 |
| the toolkit says it cannot reach the Hugo server | `hugo server` is not running, or `HUGO_SERVER` is wrong | start it; check the toolkit's `.env` |
| ✗ 404 on your own link | the target is a draft, or not synced yet | the report says so |
| `!` 403 / 999 on LinkedIn, X... | those sites refuse robots | open the link by hand |

## 6. Honest limits
* **One page at a time** (that is how `check_links(page)` works). A loop over the whole site is possible but would ask thousands of servers and take long; ask for it if you want it, and I would add `--all` with a polite pause between sites.
* **Not tested against your real toolkit**: the tests use a fake one (empty files) and check the command, the refusals, the exit code and the launcher rows. The first real run on your Mac is the real test (and nothing is changed by it).
