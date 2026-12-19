# app-options.md — every option of the portable app: build, zip, install, refresh (Step 20.60)

Written for a novice. Version of this text: mylauncher 0.19.63 (Step 20.60). This is the **reference** (every switch, every command). The story and the
reasons are in `app.md`; moving the whole Mac (Homebrew, stow, dotfiles) is `migration.md`. Nothing here was invented for the installer: it is what
`appbuild/build_app.py` and `appbuild/payload/bin/mlbox` really accept (`bash appbuild/build_app.sh --help`, `bin/mlbox help`).

## 0. Which file answers which question

| I want to... | Read |
|---|---|
| understand what the app is and why it is built this way | `app.md` |
| **create** the installer, make a **zip**, **install** it on another Mac, **refresh** it after I changed my dotfiles | **this file**, sections 1 to 5 |
| know every option and command | this file, sections 6 and 7 |
| move a whole Mac (Homebrew, stow, apps, secrets) | `migration.md` (the app only carries the `~/macOS` snapshot, `mlbox kit`) |
| just move my launcher settings (no app) | `portability.md` (`ml export` / `ml import`) |
| something breaks | `app.md` section 10, then `05-troubleshooting.md` |

## 1. Create the installer (on the Mac where you work)

**What:** build the folder `MyLauncher`. **Why:** it holds Python, libraries, the whole project, your settings, the docs and a copy of `~/macOS`, so the other Mac needs nothing else.

```bash
cd ~/macOS/mylauncher
bash appbuild/build_app.sh --dry-run     # 1. says what it would do; changes nothing
bash appbuild/build_app.sh               # 2. the real build (a few minutes; the copy of ~/macOS is the slow part)
```

**Check:** the last lines say `DONE.` and the check says `OK: no problem found.` The folder is `~/MyLauncher-build/MyLauncher` (3 to 4 GB with the copy of `~/macOS`).
**If it goes wrong:** it prints `STOP:` (reason, nothing changed) or `BUILD FAILED:` (pip's or uv's words; the half-built folder is left so you can look).
**Undo:** delete `~/MyLauncher-build`. Never build inside `~/macOS`.

## 2. Make a zip (one file to carry)

```bash
bash appbuild/build_app.sh --zip         # builds AND makes ~/MyLauncher-build/MyLauncher.zip (uses macOS `ditto`, which keeps the two links)
```
Or zip a folder you already built: `cd ~/MyLauncher-build && ditto -c -k --keepParent MyLauncher MyLauncher.zip`.
Use `ditto` or Finder's *Compress*, **not** plain `zip` (it can lose the two links; `mlbox repair` would rebuild them, but why risk it).
Smaller zip: `--no-kit` (no `~/macOS` copy) or `--kit-without-git` (no `.git` history).

## 3. Install it on another Mac

1. Copy the folder (or the zip, then double-click it) to the other Mac: AirDrop, an external disk, `rsync -a`. Put it where it can stay (for example `~/MyLauncher`): the permission macOS asks for is tied to this **path**.
2. Open Terminal there: `cd ~/MyLauncher && bin/mlbox install`. Or double-click `MyLauncher.app` and choose **Install on this Mac**.
   If macOS says "unidentified developer": right-click the app, *Open*, *Open*, once.
3. Do what it prints: in *System Settings → Privacy & Security → Accessibility* (and *Input Monitoring*) allow the one path it copied to your clipboard.
4. `bin/mlbox restart`, then `bin/mlbox check`: it must end with `OK: no problem found.`
5. Secrets do not travel (Keychain, on purpose): `ml secret-set NAME` for each one (`secrets.md`).
6. Optional, your repository: `bin/mlbox kit` restores the copy of `~/macOS` (only into a missing or empty folder). Then follow `migration.md`.

Never run `mlbox install` on the Mac where you work normally unless you want the folder's private Python to replace your normal start-at-login (both use the name `com.mylauncher.app`).

## 4. I changed my dotfiles (or mylauncher): refresh the installer

The folder is a **photograph** of `~/macOS` and of `mylauncher` on the day you built it. Changes after that day are not in it. Two ways:

**A. Build a new folder (always works; recommended).** The builder never overwrites, so move the old one first:
```bash
mv ~/MyLauncher-build ~/MyLauncher-build.old
cd ~/macOS/mylauncher && bash appbuild/build_app.sh --zip
```
Faster (no download): reuse the old Python and libraries:
```bash
bash appbuild/build_app.sh --python-dir ~/MyLauncher-build.old/MyLauncher/python --wheels-dir ~/MyLauncher-build.old/MyLauncher/wheels
```
Then on the other Mac, either copy the new folder over the old one's place, or from the old folder run `bin/mlbox update /path/of/the/new/MyLauncher` (section 5).

**B. Only the program changed, not the dotfiles.** On the other Mac: `bin/mlbox update NEWFOLDER` (section 5). The copy of `~/macOS` (`kit/`) is **not** touched by `update` (it is big): copy it yourself if you want the new one.

After any change, a quick habit: on the working Mac `bash appbuild/build_app.sh --dry-run` still passes (free space, uv present) and `cli/ml doctor` is green.

## 5. Update a Mac that already has the app

```bash
cd ~/MyLauncher && bin/mlbox update /path/to/the/new/MyLauncher
```
It makes a backup of `data/`, stops the launcher, replaces `python/ wheels/ MyLauncher.app/ mylauncher/ bin/` (each part is copied next to the old one and then swapped, so a failed copy leaves the old part working), merges new settings (`merge_conf.py`: your values are never overwritten), repairs, starts again. `data/` (your settings, backups, logs) is never replaced.

## 6. Every option of the builder (`bash appbuild/build_app.sh ...`)

| Option | Default | What it does and when to use it |
|---|---|---|
| `--out DIR` | `~/MyLauncher-build` | where the folder `MyLauncher` is made. It must not contain a `MyLauncher` yet |
| `--kit-from DIR` | `~/macOS` | the repository to copy into `kit/macOS` |
| `--no-kit` | off | do not copy the repository: much smaller (only the launcher travels) |
| `--kit-without-git` | off | copy the repository without `.git` (smaller, no history) |
| `--python-version X` | `3.13` | the Python to bundle (asked from `uv`) |
| `--python-dir DIR` | (ask uv) | use this ready Python folder instead of asking uv (offline, or reuse an old build's `python/`) |
| `--wheels-dir DIR` | (download) | use the libraries already in this folder instead of downloading (offline, reuse) |
| `--zip` | off | also make `MyLauncher.zip` next to the folder (`ditto` on a Mac) |
| `--no-sign` | off | do not ad-hoc sign the `.app` |
| `--allow-other-platform` | off | build on something that is not an Apple-silicon Mac (only for tests) |
| `--dry-run` | off | only say what would be done and check space, uv and folders |

**What is left out of the copy of `~/macOS`:** the file `appbuild/kit-exclude.txt` (edit it freely; one pattern per line, a name matches at any depth like `.gitignore`, a pattern with a slash matches from the top of `~/macOS`). Shipped: `.venv`, `node_modules`, caches, `Backups.backupdb`, and `*.kdbx` (your password database: it must not travel in a folder; remove that line only if you really want it, and then guard the folder like a password). The build prints how many files it left out on purpose and lists any it could not copy.

## 7. Every command of `mlbox` (`bin/mlbox ...`, or the menu of `MyLauncher.app`)

| Command | What it does | Changes anything? |
|---|---|---|
| `check [--quick]` | folder complete, both links, Python and libraries import, checksums (not with `--quick`), quarantine mark, start-at-login, `ml doctor` (not with `--quick`), the copy of `~/macOS`, disk space | **no** |
| `repair` | permissions, the two links, the "downloaded" mark, reinstall the libraries from `wheels/` (no internet) | yes, safely (a real `conf/` folder in the way is **moved** to `data/conf`, never deleted) |
| `install` | first time on a Mac, or after moving the folder: repair + the shortcuts `ml` and `mlbox` in `~/.local/bin` + start at login + the one path to allow | yes |
| `start` / `stop` / `restart` | the launcher | the running program |
| `backup` | one `data/backups/data-DATE.tar.gz` of your settings | writes one file |
| `kit [--to DIR]` | restore the copy of `~/macOS` (default `~/macOS`), never over a non-empty folder | only into an empty place |
| `update NEWFOLDER` | section 5 | yes, safely |
| `where` / `docs` / `version` / `help` | say where things are, where the documentation is, the version | no |

Every command writes to `data/logs/mlbox.log`; the menu keeps the last output of each action in `data/logs/last-*.txt` (for example `last-check.txt`).
For tests only, `MLBOX_OS`, `MLBOX_ARCH`, `MLBOX_HOME` and `MLBOX_DRY` pretend another system (see `tests/test_appbuild.py`).

## 8. What is NOT inside (do it by hand)

Keychain secrets · the start-at-login agent and the privacy permissions (made by `mlbox install`, per Mac and per path) · programs of `/Applications` and Homebrew packages (`migration.md`, the `Brewfile` inside the copy of `~/macOS`) · `~/.config/mylauncher` (history, timers, the YouTube profile). The folder is for **Apple-silicon Macs**; for an Intel Mac build on an Intel Mac. The `mflux` environment (`myPython/.venv`) is left out of the copy on purpose; rebuild it on the new Mac (`migration.md`).
