# post.md — the whole process: prayer → website (Hugo) → Facebook

> **Step 20.46:** to correct the text or the pictures first, use `ml prayer create`, `ml prayer image ...`, then `ml prayer website` / `ml prayer facebook` (they post your revised document): see `prayer.md` section 0.

For you (to edit and extend), for me (Claude, in a future session) and for anyone who reads the code later.
Written for a novice programmer: every step says WHAT you type, WHAT happens and HOW to check it.
Companions: `prayer.md` (how the prayer is made), `images.md` (the pictures), `facebook.md` (short reference of the Facebook command).
Version of this text: mylauncher 0.18.0.

## 0. The daily routine (read this first; it is all you need to remember)

There are THREE separate commands. Each one only does its own job, and they must be run in this order:

| # | Command (terminal) | Launcher word | What it does | Where you see the result |
|---|---|---|---|---|
| 1 | `ml daily-gospel` | `daily_gospel` | makes today's prayer + three pictures (about 30 minutes the first time; instant afterwards) | browser page `~/Pictures/daily-gospel/DATE-gospel-prayer.html` |
| 2 | `ml daily-gospel-post` | `daily_gospel_post` | writes the Hugo post `DATE.md` and COPIES post and pictures to your server | `http://192.168.1.46:1313/prayer/DATE/` (for example `.../prayer/2026-11-25/`) |
| 3 | `ml daily-gospel-facebook` | `daily_gospel_facebook` | puts the prayer text in the clipboard and, with Chrome, in a new Facebook post with the three pictures | Facebook; YOU press **Post** |

Important, because it is easy to forget:
* **Step 3 does NOT publish on your website.** If you only run `ml daily-gospel-facebook`, the page `http://192.168.1.46:1313/prayer/DATE/` will not exist. The website only changes when you run step 2.
* Step 2 and step 3 make step 1 first if today's prayer is missing, so you can skip step 1 and just run 2 and then 3.
* Running a command twice is safe: nothing is duplicated (files are overwritten, the title is not asked again).
* The website address works because `hugo server` is running on your server. If the page says "404 page not found" wait a few seconds (Hugo rebuilds when a file changes) and reload; if it still fails see section 8.

A copy-and-paste version of the routine:

```
ml daily-gospel-post          # prayer + pictures + website
ml daily-gospel-facebook      # then Facebook (clipboard + browser)
```
and then open `http://192.168.1.46:1313/prayer/$(date +%Y-%m-%d)/` to check the result (`date +%Y-%m-%d` prints today's date, e.g. 2026-11-25).

Suggestion (not done; tell me if you want it): a single command `ml daily-gospel-all` that runs steps 1, 2 and 3 in a row, so there is nothing to remember.


---
# PART A: the website (Hugo)
Everything from here to section 5 is about `ml daily-gospel-post`.

## 1. What you get (the website)

```
ml daily-gospel-post                 make (if needed) + write the post + send pictures and post to the server
ml daily-gospel-post --dry-run       write the post locally, only PRINT the ssh/scp commands (nothing is sent)
ml daily-gospel-post --no-upload     only write DATE.md (2026-11-24.md)
ml daily-gospel-post --draft         front matter draft: true (the site does not show it yet; change it later on the server)
ml daily-gospel-post --new-title     ask the model for another title and description
```
In the launcher: `daily_gospel_post` (it asks for confirmation, because it publishes). A terminal window shows the steps.

Files (in `gospel.image_folder`, `~/Pictures/daily-gospel`):

| File | Pictures point to | Goes to |
|---|---|---|
| `2026-11-23-gospel-prayer.md` | `![Name_1.jpg](Name_1.jpg)` (same folder; for you) | stays here |
| `2026-11-23.md` | `![Name_1.jpg](/prayer/images/Name_1.jpg)` (address on the site) | `myserver:/mnt/data/justtothepoint/content/prayer/` |
| `Name_1.jpg`, `_2`, `_3` | | `myserver:/mnt/data/justtothepoint/static/prayer/images/` |

The post is the same prayer as the `.md`, with the Hugo front matter on top:

```
---
title: "There was the Lamb standing on Mount Zion"        Ollama, from the reading
date: 2026-11-23                                           today
draft: false
description: "I, John, looked and there was the Lamb ..."  Ollama, one sentence from the reading (<= 220 characters)
author: Máximo Núñez Alarcón
language: en
weight: 1
featured_image: /prayer/images/Name_1.jpg                  picture number post.featured_image_number
categories:
  - "spirituality"
  - "prayer"
---
```

## 2. How one run works

```
cmd_daily_gospel_post                    cli/mylauncher.py
  ├─ myprayer.load_day / prayer_done / images_done     is today's prayer + pictures complete?  no -> cmd_daily_gospel makes them (about 30 min)
  ├─ mypost.make_meta(...)                              ONE question to Ollama (prompt gospel_post_meta): "TITLE: ..." and "DESCRIPTION: ..."
  │                                                     saved in the day's .json (key "post"): the second run today does not ask again
  ├─ mypost.build_post(config, data, meta, today)       front matter + myprayer.render(g, image_prefix="/prayer/images")
  ├─ write DATE.md
  ├─ mypost.plan_upload(...)  ->  mypost.upload(plan, runner, out, dry_run)
  │     1 ssh   mkdir -p  <images dir>
  │     2 scp   the three pictures  -> host:<images dir>/
  │     3 ssh   test -s  every picture              (they are really there)
  │     4 ssh   mkdir -p  <posts dir>
  │     5 scp   the post  -> host:<posts dir>/
  │     6 ssh   test -s  the post
```
Why this order: **pictures first, post last**, so the site never shows a post whose pictures are missing. Why a check after each copy: `scp -q`
can succeed and still leave you wondering; `test -s` says "exists and is not empty". The first failure stops the run with a message that
says what to do and which command failed; the post stays saved locally, and running the same command again is safe (the files are simply
overwritten; the model is not asked again).

Robustness details (all in `cli/mypost.py`):
* `ssh -o BatchMode=yes -o ConnectTimeout=15`: it never waits for a password or a question in a window nobody watches; either the key works or it fails fast.
* Remote paths are quoted with `shlex.quote` (spaces and special characters are safe); the host cannot start with `-` (no option injection).
* The title is written with JSON quoting, which is valid YAML, so a title with `"` or `:` cannot break the front matter.
* If the model is down: the title is the feed's title and the description the first sentence of the reading, and a note says so.
* The reading is never touched by the model; only title and description are written by it.
* The local tilde: your shell script had `LOCAL_DIR="~/Pictures/daily-gospel"`; inside double quotes bash does NOT expand `~`, so `scp` would look for a folder
  called `~`. Python expands it (`Path.expanduser`); if you write bash again use `"$HOME/Pictures/daily-gospel"`.

## 3. Configuration (section `post`)

| Key | Default | Meaning |
|---|---|---|
| `author`, `language`, `weight`, `categories`, `draft` | Máximo Núñez Alarcón, en, 1, [spirituality, prayer], false | front matter |
| `featured_image_number` | 1 | which picture is `featured_image` |
| `image_url_prefix` | `/prayer/images` | address of the pictures on the site (in the post) |
| `remote_host` | `myserver` | the `Host` alias of `~/.ssh/config` |
| `remote_images_dir` | `/mnt/data/justtothepoint/static/prayer/images/` | where the pictures go (Hugo `static/` is served from `/`) |
| `remote_post_dir` | `/mnt/data/justtothepoint/content/prayer/` | where the post goes (Hugo `content/prayer/DATE.md`) |
| `ssh_timeout_seconds` | 15 | connection timeout |

Prompt: `gospel_post_meta` in `conf/prompts.json` (the title and description instructions). Local pictures: `gospel.image_folder`.

## 4. First time: check that ssh works without a password

```
ssh myserver true && echo OK            # must print OK with no question
ssh-add --apple-use-keychain ~/.ssh/id_ed25519     # if your key has a passphrase: the Keychain remembers it
ml daily-gospel-post --dry-run          # look at the post and the commands first
ml daily-gospel-post --draft            # first real run as a draft, if you want to see it on the site before publishing
```
Example of `~/.ssh/config`:
```
Host myserver
    HostName your.server.address
    User yourname
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes
```

## 5. Recipes

* **Another category or author:** edit `post.categories` / `post.author` in `conf/myconfiguration.json`.
* **Different picture on top:** `post.featured_image_number`: 2.
* **Better titles:** improve `gospel_post_meta` (examples of titles of your own posts work very well: add three lines "Example titles: ...").
* **Another folder layout on the site:** change the two remote folders and `image_url_prefix` together; the post is built from them.
* **rsync instead of scp:** replace the two `scp` steps in `plan_upload` by `["rsync", "-t", "-e", "ssh -o BatchMode=yes", ...]`; it skips unchanged pictures (useful if you upload often). The tests of `PostFlow` show the shape of a plan.
* **Hugo front matter keys:** add them in `mypost.frontmatter()` (one line each; use `json.dumps(value, ensure_ascii=False)` for text).
* **Publish on a schedule:** not done yet (it would be a scheduled task that runs `ml daily-gospel-post` after `daily-gospel`).

## 6. Suggestions (not done; tell me which you want)

1. A `--check` that only tests the connection (`ssh host true`, the two remote folders writable) before the 30 minutes of image generation.
2. `ml daily-gospel-post --open-site` to open the page of the post in the browser once uploaded (needs your site address).
3. Run Hugo locally (`hugo server`) to preview the post before publishing: with `--draft` plus `hugo server -D`.
4. Keep the content in a git repository (the site) and let a push publish it, instead of copying files: more history and rollback.
5. A "published" mark in the day's `.json` so the launcher can say "already posted today".
6. Compress the pictures for the web (1920x1080 JPEG at 95 is big): `sips -s formatOptions 85` or `gospel.image_quality`: 85.

## 6.1 Tests

`tests/test_step14.py`, class `PostFlow`: title/description parsing and fallbacks, front matter quoting, site addresses of every picture,
upload order (ssh, scp, ssh, ssh, scp, ssh), `--dry-run` / `--no-upload` send nothing, a failed copy stops before the post and explains,
the model is asked once a day, quoting of paths, configuration validation, the launcher row with confirmation. No test touches a network.


---
# PART B: Facebook (`ml daily-gospel-facebook`)

## 7. What you get

```
ml daily-gospel-facebook               clipboard + browser: text and 3 pictures into a new post; YOU press Post
ml daily-gospel-facebook --copy-only   only the clipboard (and DATE-facebook.txt); the browser is not opened
ml daily-gospel-facebook --dry-run     like --copy-only: prints what it would do, opens nothing
ml daily-gospel-facebook --cdp         use the Chrome that YOU started with --remote-debugging-port (see 7.3)
```
Launcher: type `daily_gospel_facebook`. It never presses the Post button: you read the post and press it.

### 7.1 Install (once)
Playwright is a Python library that remote-controls a browser (it clicks, types, attaches files). It is not part of Python, so install it in the launcher's virtual environment (`.venv`: the private set of Python libraries of the launcher):

```
~/macOS/mylauncher/.venv/bin/pip install playwright
~/macOS/mylauncher/.venv/bin/playwright install chromium
```
The first line installs the library, the second downloads a browser engine that Playwright can control (about 150 MB). We use your installed Google Chrome (`channel="chrome"`); the Chromium download is only the fallback.

### 7.2 Mode `persistent` (the default: Playwright starts Chrome for you)
Step 1 (done by the launcher). The text is prepared: the Markdown of the prayer WITHOUT Hugo front matter (the `---` block) and WITHOUT pictures. It is copied to the clipboard with `pbcopy` and saved in `~/Pictures/daily-gospel/DATE-facebook.txt`. Layout: 📅 date and saint, 🙏 opening prayer, 📖 reading (lines starting with `> `), 🕯️ For reflection (1, 2, 3), **The Lord's Prayer**, 🙏 closing prayer, 🔗 Sources (the reading, JustToThePoint, Be Still Prayer, Pray As You Go, Vatican News Word of the Day).

Step 2 (done by the launcher). Use a Persistent Context with Stealth Flags. Playwright launches the browser for you with `launch_persistent_context`, using your installed Chrome (`channel="chrome"`) and stripping the main automation flag. The profile folder `~/playwright-fb-profile` keeps your cookies, so you only sign in to Facebook once. This is the code the launcher runs (`cli/myfacebook.py`, function `open_browser`), shown here as a small complete example you can run by hand to test your setup:

```python
from pathlib import Path
from playwright.sync_api import sync_playwright

image_path = Path("/path/to/your/image.jpg")
user_data_dir = Path.home() / "playwright-fb-profile"

with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(user_data_dir),
        channel="chrome",
        headless=False,
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
    )
    page = context.pages[0] if context.pages else context.new_page()
    page.goto("https://www.facebook.com")

    input("Sign in if needed, open Create post -> Photo/video, then press Enter here...")

    file_input = page.locator('[role="dialog"] input[type="file"]').first
    file_input.set_input_files(str(image_path))

    input("Press Enter to close...")
    context.close()
```
Line by line: `sync_playwright()` starts Playwright; `launch_persistent_context(user_data_dir=...)` opens a visible (`headless=False`) Chrome that stores everything in that folder; `--disable-blink-features=AutomationControlled` and `ignore_default_args=["--enable-automation"]` remove the signals that say "this browser is controlled by a robot"; `page.goto` opens Facebook; `input(...)` pauses the program until YOU press Enter (so you can sign in and open the dialog by hand); `locator('[role="dialog"] input[type="file"]')` finds the hidden file chooser inside the "Create post" dialog; `set_input_files` attaches the picture without opening the Finder window.

Step 3 (what you do). The terminal prints "Sign in if needed, open Create post -> Photo/video, then press Enter here". In Chrome: sign in if Facebook asks, click "What's on your mind?" (Create post), click **Photo/video**. Go back to the terminal and press Enter.

Step 4 (done by the launcher). It clicks the text box of the dialog and pastes the clipboard with Cmd+V (a real paste keeps the line breaks). If the box is still empty it types the text instead and says so. Then it attaches the three pictures with `set_input_files`.

Step 5 (what you do). Read the post in Chrome. Press **Post** yourself. Go back to the terminal and press Enter: the launcher closes its Chrome.

### 7.3 Mode `cdp` (Chrome started by you)
Step 1. Launch Chrome from your terminal with a dedicated profile (leave that terminal open):

```
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome \
  --remote-debugging-port=9222 \
  --user-data-dir="$HOME/chrome-fb-profile"
```
`--remote-debugging-port=9222` opens a door on your own computer (`localhost` only) through which Playwright can talk to this Chrome; `--user-data-dir` is a dedicated profile folder (Chrome refuses the debugging port on your everyday profile). Sign in to Facebook in this Chrome once; it remembers you.

Step 2. In another terminal: `ml daily-gospel-facebook --cdp` (or set `"mode": "cdp"` in the `facebook` section). Playwright runs `connect_over_cdp("http://localhost:9222")`, takes the first window and does the same steps as in 7.2. Chrome is NOT closed afterwards (it is yours).

When to prefer it: it is a normal Chrome, not one "controlled by automation", so Facebook shows fewer security checks.

### 7.4 Settings (`conf/myconfiguration.json`, section `facebook`)

| Key | Default | Meaning |
|---|---|---|
| `mode` | `persistent` | `persistent` (Playwright starts Chrome) or `cdp` (you start it) |
| `profile_dir` | `~/playwright-fb-profile` | profile folder of the Playwright Chrome (cookies) |
| `channel` | `chrome` | which installed browser: `chrome`, `msedge`, or `chromium` (the downloaded one) |
| `cdp_port` | `9222` | port of `cdp` mode (1024–65535) |
| `url` | `https://www.facebook.com` | page opened first |

### 7.5 When something fails

| What you see | Why | What to do |
|---|---|---|
| "Playwright is not installed" | step 7.1 not done | run the two install lines |
| "cannot reach Chrome on port 9222" | `--cdp` but Chrome was not started like 7.3 | start Chrome with the command of 7.3 first |
| the text does not appear | Facebook changed its page, or the paste did nothing | the text is still in the clipboard: click the box, press Cmd+V |
| the pictures do not appear | the "Photo/video" dialog was not open when you pressed Enter | drag them from `~/Pictures/daily-gospel`; next time open Photo/video BEFORE pressing Enter |
| Facebook asks for a security check | automated browsers look suspicious | use `--cdp` mode |
| text looks ugly (`**`, `>` shown literally) | Facebook does not understand Markdown | see suggestions (section 9) |

Where to repair it: the two selectors that find the box and the file chooser are constants at the top of `cli/myfacebook.py` (`DIALOG_TEXTBOX`, `DIALOG_FILE_INPUT`). In Chrome: right click the box → Inspect, and look for `role="textbox"`.

## 8. If the website does not show the post
1. `ls ~/Pictures/daily-gospel/` : is there a file `DATE.md`? If not, step 2 of the routine was not run.
2. `ssh myserver 'ls -l /mnt/data/justtothepoint/content/prayer/ | tail'` : is `DATE.md` there?
3. `ssh myserver 'ls /mnt/data/justtothepoint/static/prayer/images | tail'` : are the pictures there?
4. Is `hugo server` running on the server? Is `draft: true` in the post? (`ml daily-gospel-post --draft` makes drafts; Hugo hides them unless it runs with `-D`.)
5. Is the date in the future? Hugo hides future-dated posts unless `--buildFuture`.

## 9. Suggestions for Facebook (not done)
1. `ml daily-gospel-all`: the three steps of section 0 in one command.
2. A Facebook-specific text (no `>`, bare URLs, no `**`).
3. Posting to a Facebook Page through the Graph API (an app and a token): more robust than driving a browser, but more to set up.
