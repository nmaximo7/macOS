# daily-gospel-facebook: today's prayer on Facebook

> **Step 20.46:** `ml prayer facebook` does the same with YOUR revised text and pictures (`prayer.md` section 0).

```
ml daily-gospel-facebook               clipboard + browser: text and 3 pictures into a new post; YOU press Post
ml daily-gospel-facebook --copy-only   only the clipboard (and DATE-facebook.txt); no browser
ml daily-gospel-facebook --dry-run     same, plus nothing else happens (for testing)
ml daily-gospel-facebook --cdp         connect to a Chrome you started yourself (see 3)
```
In the launcher: `daily_gospel_facebook`. If today's prayer or pictures do not exist yet, it makes them first (`ml daily-gospel`).

## 1. Install (once)
```
~/macOS/mylauncher/.venv/bin/pip install playwright
~/macOS/mylauncher/.venv/bin/playwright install chromium
```
(`channel: chrome` uses your installed Google Chrome; chromium is the fallback if you set `"channel": "chromium"`.)

## 2. What happens (mode `persistent`, the default)
1. The text is copied with `pbcopy` and saved as `~/Pictures/daily-gospel/DATE-facebook.txt`. It is the Markdown of the prayer **without** Hugo front matter and **without** pictures: 📅 date and saint, 🙏 opening, 📖 reading (`> `), 🕯️ reflection 1-3, **The Lord's Prayer**, 🙏 closing, 🔗 sources (four links, including Vatican News, Word of the Day).
2. Chrome opens with its own profile `~/playwright-fb-profile` and goes to facebook.com. Sign in if needed (the profile remembers you next time).
3. You open **Create post → Photo/video** and press Enter in the terminal.
4. The script clicks the text box of the dialog, pastes (Cmd+V); if nothing arrived it types the text instead; then attaches the three pictures.
5. You read it and press **Post** yourself, then Enter in the terminal. Nothing is ever published automatically.

## 3. Mode `cdp` (Chrome started by you)
Start Chrome from a terminal with a dedicated profile:
```
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-fb-profile"
```
then `ml daily-gospel-facebook --cdp` (or `"mode": "cdp"` in the `facebook` section). Chrome stays open afterwards. Advantage: it is a normal Chrome, not "controlled by automation" (Facebook is less suspicious).

## 4. Settings (`conf/myconfiguration.json`, section `facebook`)
| key | default | meaning |
|---|---|---|
| `mode` | `persistent` | `persistent` or `cdp` |
| `profile_dir` | `~/playwright-fb-profile` | profile of the Playwright Chrome |
| `channel` | `chrome` | installed browser to use |
| `cdp_port` | `9222` | port for `cdp` mode |
| `url` | `https://www.facebook.com` | start page |

## 5. When something fails
- "Playwright is not installed": do step 1.
- Text did not arrive: it is still in the clipboard, press Cmd+V in the post box.
- Pictures did not arrive: drag them from `~/Pictures/daily-gospel`. Facebook changes its page: the two selectors (`DIALOG_TEXTBOX`, `DIALOG_FILE_INPUT`) are constants at the top of `cli/myfacebook.py`.
- Facebook may show a security check on an automated browser; use `--cdp` mode.

## 6. Suggestions
Facebook may flatten Markdown (`**`, `>`, `[text](url)` appear literally). Later we can make a Facebook-specific plain layout (bare URLs, no `>`), or a Page post through the Graph API (needs an app and a token; more robust than a browser).
