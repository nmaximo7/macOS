# mylauncher

A small launcher for macOS in the spirit of Raycast or Alfred, built **slowly, in Python, for learning**.
Press a hotkey (default **Command+D**), type, see suggestions, press Enter.

> Install: `bash setup.sh` (one command). Status: **Step 20.59 (version 0.19.62)**: where the project is and where it goes next: `docs/roadmap.md`; every step, newest last: `docs/04-journal.md`; tests: `docs/testing.md`; settings and `.env`: `docs/environment.md`. Earlier steps, in short: Step 19.4: docs split into use_gui.md / use_cli.md / settings.md with an index (docs/README.md); `help` shows GUI, CLI and an example for every command. Step 19.3: `emoji` (categories, search, favorites; docs/emoji.md). Step 19.2: every secret lives in the Keychain (`secret`, `secret-set`, `keep_secret`; docs/secrets.md). Step 19.1: Hugo shortcodes work as snippets, `news technology`, docs/post.md is the full routine. Step 18: `daily_gospel_facebook` puts the prayer in the clipboard and, with Playwright, in a Facebook post with the three pictures (you press Post; docs/facebook.md); the Hugo post is `content/prayer/DATE.md`; new source Vatican News. Step 17: `daily_gospel_post` writes a Hugo post of today's prayer and sends pictures and post to your server (docs/post.md). Step 16: `daily_gospel` opens today's finished prayer (with pictures) in the browser, made only once a day, with the date, the saint of the day and the Lord's Prayer. Step 15 (0.15.1): `daily_gospel` is a guided prayer (see `docs/prayer.md`), pictures named after the theme (see `docs/images.md`); the newest launcher stops old copies, image descriptions live in a README.md of the scanned folder, 1920x1080 pictures (FLUX.2 Klein via mflux), `daily_gospel` and `daily_gospel_image`, `merge_conf.py` to update your conf/. Step 14: `create image` (local Ollama image model or OpenRouter), `news latest` shows the headlines in the same window; `help launcher` documents every command with its `ml` twin (`help timer`, `help news`...), the timer shows a big clock in its last 30 s and confetti at the end, louder sound + spoken message, and the new `news` command (RSS/Atom feeds in `conf/feeds.json`). Step 13: live countdown for `timer` (window rows + menu bar), `weather` shown in the window, `copy-image-topic`, `daily-briefing` (gog + qmd + local model). Step 12: `about` (version + fingerprint of the files you really run), `timer`, `explain` / `deep_study` / `describe_image` (local Ollama model, prompts in `conf/prompts.json`). Step 11: own Quartz hotkey listener (no more "Python quit unexpectedly"), `ml crash`, secrets with `private_notes`, `weather`. Step 10: apps open on their AeroSpace workspace, `reboot`, `screenshot full_screen|region` + `help screenshot`. Step 9: `secret` / `keep_secret` (your secret file), reliable notifications (`ml notify-test`) and an on-screen toast. Step 8: `edit` (open your config files in your editor) and `execute` (run your own commands). Step 7: `help` (aliases, functions, AeroSpace keys, scripts...), `ml report`, troubleshooting guide. Step 6: Raycast-like window, `run`/`;` lists, hotkey swallowed, searches in a new Zen tab. Engine, command line, tkinter window, Command+D hotkey, start at login, most-used-first, quicklinks, `kill`, the menu bar icon and Espanso snippets are built; see `docs/04-journal.md`.

## Layout

| Folder  | What lives there |
|---------|------------------|
| `conf/` | `myconfiguration.json`: the settings (hotkey, folders with apps, commands, search options, kill, usage, menu bar, Espanso folder) and `quicklinks.json`: your web searches, `edit.json`: files to edit, `execute.json`: commands to run |
| `cli/`  | The engine, as command-line scripts. Everything the launcher does can be done here |
| `app/`  | The tkinter window and the global hotkey. It only *calls* `cli/` |
| `docs/` | `README.md` (index), `01-installation.md`, `use_gui.md`, `use_cli.md`, `settings.md`, `03-implementation.md`, `04-journal.md`, `05-troubleshooting.md`, `roadmap.md`, `testing.md`, `environment.md`, `docstrings.md`, and the guides `quotes.md`, `myollama.md`, `shortcuts.md`, `prayer.md` (also `secrets.md`), `app.md` (the portable folder), `emoji.md`, `prayer.md`, `images.md`, `post.md`, `facebook.md` |
| `tests/`| Automated tests (`python3 -m unittest discover -s tests`) |

## Try it in 30 seconds

```bash
cd ~/macOS/mylauncher
cli/ml doctor            # checks configuration, folders, tools
cli/ml search obs        # -> Run Obsidian
cli/ml run obs --dry-run # shows what it WOULD do, does nothing
cli/ml run obs           # opens Obsidian
cli/ml search yt lofi    # a quicklink: keyword, space, query
cli/ml run edit aero --dry-run   # which file/editor `edit aero` would open
cli/ml run execute help --dry-run  # what `execute help` would run
cli/ml help aliases      # your aliases (also: functions, aerospace, scripts...)
cli/ml report            # everything to paste in a problem report
cli/ml run kill textedit --dry-run   # what closing TextEdit would do
```

Window: `app/mylauncher-app --hotkey-test`, then `app/mylauncher-app --show`, then Command+D (needs the permissions in `docs/01-installation.md`).

## If something breaks

**Restart the app (do this first):**

```bash
app/mylauncher-autostart restart
```

It runs `launchctl kickstart -k gui/501/com.mylauncher.app` (501 = your user id): macOS stops the launcher and starts it again. The rest of the toolbox:

| Problem | Command |
|---------|---------|
| Hotkey or window does not react | `app/mylauncher-autostart restart` |
| What is it doing? Is it running? | `app/mylauncher-autostart status` and `app/mylauncher-autostart logs` |
| After editing `conf/myconfiguration.json` or `quicklinks.json` | `app/mylauncher-autostart restart` |
| Something looks wrong with the installation | `cli/ml doctor` (✔ fine, ! look at it, ✘ broken) |
| Permissions (hotkey does nothing) | `app/mylauncher-app --hotkey-test`, then `--keys`; see `docs/01-installation.md`, section 4 |
| Stop starting at login | `app/mylauncher-autostart uninstall` |

**`Permission denied` when running a script** (it happens when files are copied and pasted: the "executable" flag is lost):

```bash
cd ~/macOS/mylauncher
chmod a+x cli/ml cli/mylauncher.py app/mylauncher-app app/mylauncher_app.py app/mylauncher-autostart app/myautostart.py
```

or run it through bash, which needs no flag: `bash app/mylauncher-autostart restart`. `cli/ml doctor` tells you which ones are missing the flag.
Git remembers the flag: after the `chmod`, `git add` and commit and it will stay.

Design rule: **readability and flexibility over speed**. Read `docs/03-implementation.md` to understand every file.
