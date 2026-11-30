# youtube.md — your YouTube Studio numbers in the terminal

Written for a novice. Version of this text: mylauncher 0.19.27 (Step 20.24). Code: `tools/youtube_stats.py` (read its header: it explains the same). Launcher word: `favorites youtube`. Related: `docs/portability.md` (why the browser profile lives outside the project folder).

## 1. What you get
```
╭──────────────────────────────────────────────────────────────────────────╮
│ YouTube Studio                                                           │
│ 2026-11-29 16:00                                                         │
╰──────────────────────────────────────────────────────────────────────────╯

  👁  Views, last 28 days      602
  👥  Current subscribers      12

  💬  Latest comments
      1. @anna  · 2 weeks ago
         Great video, thanks for the clear explanation!
```
Views of the last 28 days, current subscribers, and the latest visible comments (5 by default, `--comments 8` for more). Colours appear in a terminal and are left out in a pipe.

## 2. Setup (once) — the only extra install of the whole project
```
cd ~/macOS/mylauncher
.venv/bin/pip install playwright        # or: .venv/bin/pip install -r tools/requirements-youtube.txt
```
**Do not run `playwright install`.** That command downloads Playwright's own browsers, and we do not use them: the tool drives **your own Google Chrome** (it must be in `/Applications`). So the install is one small Python package.

## 3. Using it
* Launcher: type `favorites youtube` (a terminal window opens, so you can see and answer).
* Terminal: `.venv/bin/python tools/youtube_stats.py` (options: `--comments N`, `--keep-open`, `--yes`, `--json`, `--profile FOLDER`).
* **First time:** a Chrome window opens on YouTube Studio. **You** sign in, in Google's own page (including the Google Authenticator code if you have it). When the dashboard has loaded, press Enter in the terminal. From then on the profile remembers you and no question is asked.
* `--yes` never asks anything: if you are not signed in it stops with a message (useful for scripts). `--json` prints the numbers as JSON.

## 4. Why Google Chrome itself, and nothing else
This is a decision, not a preference, so here are the reasons:
1. **Google refuses to let you sign in with a browser it recognises as automated or embedded.** You see *"This browser or app may not be secure"*. Playwright's own Chromium, Firefox and WebKit builds are recognised (different build, automation flags, no Google components).
2. **Real Chrome is the browser Google expects.** In the code: `channel="chrome"` means *use the Chrome that is installed*, not a downloaded one.
3. **A persistent profile** (`launch_persistent_context(user_data_dir=...)`) is simply a folder where Chrome keeps its cookies, like your normal profile. You sign in by hand once; later runs are already signed in. Nobody types your password: **this script never sees it**.
4. `--disable-blink-features=AutomationControlled` removes the flag `navigator.webdriver = true`, the way a page learns "a program is driving this browser".
5. `headless=False`: a visible window. An invisible browser is exactly what Google treats as a bot.

## 5. Why no API (your decision) and what that costs
The YouTube Data/Analytics API needs a Google Cloud project, an OAuth consent screen and tokens. You decided not to. So the tool **reads what you would see**: `page.locator("body").inner_text()` gives the visible text of the dashboard and three regular expressions (`VIEWS_RE`, `SUBSCRIBERS_RE`, `COMMENT_RE`, at the top of the file) pull the numbers out. Consequences, honestly:
* **It only works while Studio is in English** (it searches for the words *Views* and *Current subscribers*). Change the language in Studio > Settings, or edit the three patterns.
* **It can break when Google changes the dashboard.** When something is not found, the tool prints `not found` and a warning; it never invents a number.
* **Automated access is not covered by any Google API terms.** The tool opens your own dashboard, once, with you present. Do not put it in a loop or a scheduled job.
* The text may show "1.2K": the patterns accept a K/M suffix, and the numbers stay text (never converted), so you see exactly what Studio showed.

## 6. How the code works (guided)
`parse_stats(text)` (a **pure function**: text in, `Stats` out, which is why it is easy to test) → `render(stats)` (the box and the colours; the padding is applied to the plain text *before* painting, because colour codes are invisible but count as characters) → `fetch_stats(page)` (waits for `networkidle`, reads the text) → `run(profile)` (opens Chrome, asks you to sign in when the page is not the dashboard, up to three times, and **always** closes Chrome in a `finally`, otherwise a Chrome process stays alive and locks the profile) → `main` (arguments, exit code 0 when at least one number was found).
Everything that touches the world — Playwright, `input`, printing — is a parameter with the real thing as the default, so `tests/test_step20.py` runs the whole flow with fake pages and no browser.

## 7. Where the profile lives, and why it is outside the project
`~/.config/mylauncher/chrome-youtube-profile`. It holds your **Google session cookies, the keys to your account**. The mylauncher folder is zipped, copied between Macs and may be committed to git; a profile inside it could leak by accident. So it lives outside, next to `secrets.env`. On a new Mac you sign in once again (that is the point). To "log out": delete that folder.

## 8. Troubleshooting
| Message | Meaning / fix |
|---|---|
| `Playwright is not installed` | `.venv/bin/pip install playwright` |
| `could not start Google Chrome` | Chrome is not in `/Applications`, or **another Chrome is using the same profile folder** (close it) |
| Google says "This browser or app may not be secure" | do not use another browser; make sure Chrome is the installed one and update it; sign in in the window that this tool opened |
| `! a value was not found` | Studio is not in English, still loading, or Google changed it: look at the patterns |
| `not signed in` with `--yes` | run once without `--yes` and sign in |

**Not tested on a real Mac:** Chrome, Playwright and the live dashboard (only fakes ran, and the parser on the text format you showed me).
