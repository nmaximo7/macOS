# portability.md — can I copy mylauncher to another Mac? (self-contained audit)

Written for a novice. Version of this text: mylauncher 0.19.48 (Step 20.45). Your wish (Step 20.22): *"a package fully contained (source, conf, docs...) that I can transfer between systems; whenever possible everything lives inside the mylauncher folder; if something cannot, tell me."* This page is that audit. **Rule from now on:** new work goes inside the folder; whatever cannot is listed here.

> **Step 20.59:** for a ready-to-move package (private Python, all docs, your settings and a snapshot of `~/macOS`, one command to install) see **`app.md`**. This page stays the audit of what can and cannot travel.

## 1. What is already self-contained (everything in the folder)
Source (`cli/`, `app/`, `tools/`), settings (`conf/`, `defaults/`), docs (`docs/`), tests (`tests/`), the Tor compose file (`docker/tor/compose.yaml`), the fixed copies of your scripts (`extras/`), `setup.sh`, `merge_conf.py`. Zip the folder (without `.venv/` and `__pycache__/`) and it is complete.

**New in Step 20.22: `{mylauncher}`.** A command in `docker.json`, `favorites.json` or `execute.json` may contain `{mylauncher}`; it is replaced by the real folder when the row is built (`myexecute.expand_placeholder`). So `bash {mylauncher}/cli/ml tor start` works wherever the folder lives. Every **new** shipped entry uses it. The Tor compose file is found through `mytor.INSTALL_DIR` (the folder of the code), also location-independent.

## 2. What is NOT self-contained, and why (the honest list)
| Thing | Where it is | Why | What to do on a new system |
|---|---|---|---|
| **Secrets** (`keypasswd`, `basic`, `bankinterUsername`, ...) | macOS Keychain | by design: a secret inside a zip is a leak | `ml secret-set NAME` for each (list: `ml secret`) |
| **Chrome profile** of the YouTube tool | `~/.config/mylauncher/chrome-youtube-profile` | holds Google session cookies | sign in again |
| `secrets.env` view | `~/.config/mylauncher/` | a view of the Keychain names | recreated by `ml` |
| **Python environment** `.venv` | inside the folder but **not transferable** | compiled for one machine (PyObjC, paths) | `bash setup.sh` rebuilds it |
| **Login agent** (launchd) | `~/Library/LaunchAgents` | it is the OS's, one per user | `mlauto install` |
| **Privacy permissions** (Accessibility, Input Monitoring...) | System Settings | per Mac | grant again |
| **Your scripts outside the folder:** `~/macOS/scripts/searx.sh`, `help.sh`, `maintain-mac.sh`, your `mysearx.py`/`myPython` project | `~/macOS/...` | they were yours before mylauncher | copy them too, or move them in (see 3) |
| **Hardcoded absolute paths in `conf/`:** the KeePassXC database `/Users/nmaximo7/macOS/KeePassXC/...`, `~/macOS/Espanso/...`, `~/macOS/claude/skills`, `~/macOS/scripts`, `~/macOS/myPython/.venv/bin/mflux-...` | `conf/myconfiguration.json`, `edit.json`, `execute.json`, shipped lists written before Step 20.22 | these point at *your data*, which is outside the folder | edit them once per Mac (`~` already adapts to the user name) |
| **Programs** (Zen, Ghostty, AeroSpace, KeePassXC, Docker Desktop, Google Chrome) | `/Applications` | the OS installs them | `brew install --cask ...` |
| Docker image `dockurr/tor`, SearXNG image | Docker's storage | downloaded on first use | automatic |

## 3. The four proposals — DONE in Step 20.23 (v0.19.26)
1. **Scripts inside the folder.** `scripts/searx.sh` ships in the package. Your own `help.sh`, `maintain-mac.sh` (and `searx.conf`) are COPIED in by `ml adopt-scripts [--from FOLDER] [--force]` (default source: `paths.macos`/scripts). It never deletes your originals, never overwrites a file already inside unless `--force`, then sets `paths.scripts` to `{mylauncher}/scripts`. Until you run it, `merge_conf.py` keeps `paths.scripts` pointing at the old folder, so nothing breaks. Caveat: a script that calls another by an absolute path (`~/macOS/scripts/...`) must be edited to use its own folder.
2. **Old entries rewritten.** `~/macOS/mylauncher/cli/ml ...` becomes `{mylauncher}/cli/ml ...` (and every other `~/macOS/...` becomes `{paths.NAME}`); `merge_conf.py` does it for all JSON files, idempotently, with a `.bak` and `--dry-run`.
3. **`ml export [FILE] [--without-conf]` / `ml import FILE [--to DIR] [--force]`.** One zip, one top folder, no `.venv`/caches/`.git`/`*.bak`, plus `PORTABLE-CHECKLIST.md` listing the Keychain secret NAMES (never values), the `paths` block, programs and permissions. Import refuses unsafe paths (zip-slip), several top folders, and an existing folder without `--force`; it never touches `.venv`. On a brand-new Mac there is no `ml` yet: use plain `unzip` + `bash setup.sh`.
4. **The `paths` section** of `myconfiguration.json` (table in `settings.md`): `macos`, `scripts`, `espanso`, `skills`, `prayer_assets`, `keepassxc_database`, `mflux`. Other files write `{paths.NAME}`; `{mylauncher}` needs no setting. `ml doctor` checks each path exists.

**Update (Step 20.24):** if you keep a dotfiles repository (yours: `~/macOS`), the repository is the single source of truth for the scripts, so do NOT run `ml adopt-scripts` (it would create a second copy). Keep `paths.scripts` = `{paths.macos}/scripts`. The whole-Mac plan is in **`migration.md`**.

## 4. How to move it today
1. On the old Mac: `cd ~/macOS && zip -qr mylauncher.zip mylauncher -x '*/.venv/*' '*/__pycache__/*'` (also copy `~/macOS/scripts` if you use it).
2. New Mac: unzip, `bash mylauncher/setup.sh`, `ml secret-set` for each secret, edit the paths of section 2, `ml doctor` (it checks the paths and says what is missing).
