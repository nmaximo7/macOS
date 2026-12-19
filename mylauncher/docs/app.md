# app.md — the portable MyLauncher folder (Step 20.59, updated 20.60)

Written for a novice. Version of this text: mylauncher 0.19.63 (Step 20.60). Your wish (2026-12-17): *"a mac app, easy to install and to move between machines, where everything lives inside and is copied to the destination: all documentation, configuration, source code, everything possible. Bulky does not matter; it must be self-documented, easy to install and maintain, and very robust."*

**Status, honestly: tested on Linux (30+ tests with a fake Python) AND built and checked once on your Mac (2026-12-18: build, `mlbox check`, double-click menu all fine).** NOT yet tried: moving it to ANOTHER Mac. Section 9 lists what is still unproven. The step-by-step reference (create, zip, install, refresh, every option) is `app-options.md`. Please run section 3 and send me what it prints.

## 0. In one minute
* You run **one command on the Mac where you work**. It builds a folder called **`MyLauncher`**. That folder holds: a double-click app (`MyLauncher.app`), a **private Python** (with tkinter and all libraries already installed), the **whole project** (source, docs, tests, migration tools), **your settings** (`data/conf`) and a **snapshot of your `~/macOS` repository** (`kit/`).
* You copy that folder to another Mac (AirDrop, Syncthing, a disk). There you run `bin/mlbox install` (or double-click the app and choose *1. Install*). **No Homebrew, no internet, no Python to install.**
* `bin/mlbox check` tells you if something is wrong; `bin/mlbox repair` fixes the usual problems; `bin/mlbox update` replaces the program by a newer one and keeps your settings.

## 1. The decisions (and why)
| Question | Your answer | What I did and why |
|---|---|---|
| What goes inside? | mylauncher **and** your `~/macOS` kit | `kit/macOS` is a copy of the repository (stow packages, Brewfile, scripts, `.git`). It is only **restored on request** and **never over an existing folder**. It leaves out `*.kdbx` (your password database: encrypted, but copying it into a folder that travels is what the Keychain rule avoids), `.venv`, caches and Time Machine data. The list is a plain file you can edit: `appbuild/kit-exclude.txt`. |
| Python? | bundled, no Homebrew | A **standalone Python 3.13** (made by the `uv` tool, which you already have) is copied into `python/`, and the libraries are installed into it **from files** (`wheels/`) so that no internet is needed later. Bonus: this Python's Tk is 8.6, not the Tk 9.1 of Homebrew that crashed your tests. Risk: the window may look slightly different (fonts); see section 9. |
| Where is my data? | next to the app, in one folder | `data/conf` is **your** settings. The project finds it through a link (`mylauncher/conf -> ../data/conf`), so **no code of mylauncher had to change**. Updating the program never touches `data/`. |
| Why a builder and not a ready file? | (my design) | The Python and PyObjC must be the macOS ones and the snapshot must be of YOUR repository *today*. I cannot make those here (my workspace is Linux), your Mac can, in a few minutes, and checks the result itself. |
| Why not one single `.app` file? | (my design) | macOS may refuse to write inside a downloaded app, and replacing the app would overwrite your settings. A folder with the app inside is robust and every file stays visible and editable. |

## 2. What is inside the folder
```
MyLauncher/
  MyLauncher.app/     the double-click menu (a small script; every action is a `mlbox` command)
  bin/mlbox           the maintenance tool (check, repair, install, start, stop, backup, kit, update, where, docs)
  python/             the private Python 3.13 + tkinter + pynput + PyObjC + PyYAML (installed)
  mylauncher/         the whole project: cli/ app/ docs/ tests/ defaults/ migration/ appbuild/ ...
      .venv  -> ../python        (a link: the project asks for ".venv/bin/python" and finds it)
      conf   -> ../data/conf     (a link: the project asks for "conf/" and finds YOUR settings)
  data/conf/          YOUR settings          data/backups/  tarballs of data/          data/logs/  what mlbox did
  kit/macOS/          snapshot of your ~/macOS repository (optional)
  wheels/             the libraries as files: `mlbox repair` reinstalls from them, no internet
  VERSION  MANIFEST.sha256  INSTALL.txt
```
`MANIFEST.sha256` holds the checksum of every program file (not `python/`, `data/`, `kit/`): `mlbox check` uses it to notice a damaged copy.

## 3. Step 1 — build it (on the Mac where you work)
**What:** make the folder. **Why:** everything after this is copying. **Do** (one command at a time):
```bash
cd ~/macOS/mylauncher
bash appbuild/build_app.sh --dry-run        # only says what it would do and checks space, uv, folders
bash appbuild/build_app.sh                  # the real build (a few minutes; the snapshot of ~/macOS is the slow part)
```
It builds into `~/MyLauncher-build/MyLauncher` (change with `--out`). Useful options: `--no-kit` (small, without the `~/macOS` snapshot), `--kit-without-git`, `--zip` (also makes `MyLauncher.zip` with `ditto`), `--python-version 3.13`.
**Check:** the last lines say `DONE.` and the check ends with `OK: no problem found.` (the build runs `mlbox check --quick` on its own result).
**If it goes wrong:** it says `STOP:` with the reason before doing anything (no `uv`: `brew install uv`; not enough space; the output folder exists), or `BUILD FAILED:` with pip's/uv's words and leaves the half-built folder so you can look at it. Remove it (`rm -rf ~/MyLauncher-build/MyLauncher`) and run again. Nothing outside `~/MyLauncher-build` is changed (uv keeps its own cache).
**Undo:** delete `~/MyLauncher-build`.
Do **not** build inside `~/macOS` (git and Syncthing would pick it up).

## 4. Step 2 — try it on the SAME Mac first (recommended)
Open the folder from a different place, so you do not disturb your normal install:
```bash
cd ~/MyLauncher-build/MyLauncher
bin/mlbox check
```
Do **not** run `bin/mlbox install` on this Mac unless you want the portable copy to replace your normal start-at-login: both would use the same launchd name (`com.mylauncher.app`). `mlbox install` here would re-point it to the folder's private Python. (Undo: `mlauto install` from `~/macOS/mylauncher`.)

## 5. Step 3 — move it to the new Mac and install
1. **Copy the whole folder** (AirDrop, Syncthing, `rsync -a`, a disk). If you make a zip use Finder's *Compress* or `ditto -c -k --keepParent MyLauncher MyLauncher.zip` (a plain `zip` can lose the two links; `repair` rebuilds them).
2. `cd MyLauncher && bin/mlbox install`  — it runs `repair`, makes `~/.local/bin/ml` and `~/.local/bin/mlbox` (links into the folder), installs start-at-login, copies to your clipboard the **one path** you must allow in *System Settings → Privacy & Security → Accessibility* and *Input Monitoring*, and opens those two panes.
   (No Terminal? Double-click `MyLauncher.app` → *1. Install on this Mac*. If macOS says "unidentified developer": right-click the app → *Open* → *Open*, once.)
3. `bin/mlbox restart`, then `bin/mlbox check` → `OK: no problem found.`
4. **Secrets** do not travel (Keychain, on purpose): `ml secret-set NAME` for each (`ml secret`, `docs/secrets.md`).
5. **Your repository** (optional): `bin/mlbox kit` restores the snapshot into `~/macOS` — only if that folder does not exist or is empty (otherwise it says so and suggests `--to ~/macOS-from-kit`). Then follow `docs/migration.md` (stow, Homebrew `Brewfile`).
**Moved the folder later?** Run `bin/mlbox install` again: the permission is tied to the **path** of the private Python (inside the folder), so macOS needs the new path once.
**Undo:** `~/macOS/mylauncher/app/mylauncher-autostart uninstall` or from the folder `mylauncher/app/mylauncher-autostart uninstall`, then delete the folder, `~/.local/bin/ml` and `~/.local/bin/mlbox`.

## 6. Keeping it healthy
| Command | What it does | Changes anything? |
|---|---|---|
| `mlbox check [--quick]` | folder complete? both links? Python and libraries import? checksums? quarantine mark? agent loaded? `ml doctor`? snapshot? disk space? | **no** |
| `mlbox repair` | permissions, the two links, the "downloaded" mark, reinstall libraries from `wheels/` | yes, safely: a real `conf/` folder where the link should be is **moved** into `data/conf`, never deleted |
| `mlbox backup` | `data/backups/data-DATE.tar.gz` of `data/` (settings) | writes one file |
| `mlbox update NEWFOLDER` | backup, stop, replace `python/ wheels/ MyLauncher.app/ mylauncher/ bin/` from a newer build (each part copied next to the old one, then swapped), merge new settings (`merge_conf.py`: your values are never overwritten), repair, start | `data/` is kept; `kit/` is not copied (big) |
| `mlbox kit [--to DIR]` | restore the `~/macOS` snapshot | only into an empty place |
| `mlbox where / docs / version` | say where things are | no |
Every command writes to `data/logs/mlbox.log`; the double-click menu keeps the last output of each action in `data/logs/last-*.txt`.

## 7. What cannot travel (and why) — the honest list
The Keychain secrets (by design) · the start-at-login agent (the OS's; `mlbox install`) · the privacy permissions (per Mac and per path) · `~/.config/mylauncher` (history, timers, the YouTube browser profile with Google cookies) · the programs in `/Applications` (Zen, Ghostty, AeroSpace, Docker Desktop...: `Brewfile`) · `myPython/.venv` of your **mflux** environment (heavy ML packages; rebuilt on the new Mac, see `docs/migration.md`) · Docker images · Ollama models. Everything else is in the folder.
Also: the folder is for **Apple-silicon Macs** (the wheels are arm64). For an Intel Mac build the folder on an Intel Mac.

## 8. How it works (for when you want to maintain it)
* **Private Python.** `build_app.py` asks `uv python install 3.13` (into a cache next to the output), copies that folder to `python/`, removes the `EXTERNALLY-MANAGED` marker (so `pip` may install into it), runs `pip download --only-binary=:all:` into `wheels/`, then `pip install --no-index --find-links wheels` (proving that the offline install works) and imports every library.
* **Why links.** The project looks for `.venv/bin/python` and `conf/` next to itself (dozens of places in code, docs, aliases). Two relative links give it both without editing a line of code. Relative links survive a move; a tool that drops links is repaired by `mlbox repair`.
* **The double-click app** is a bash script in `MyLauncher.app/Contents/MacOS/`. It shows a menu with `osascript` (texts are passed as arguments, never pasted into the script) and calls `bin/mlbox`. Without the folder around it, it says so. It is ad-hoc signed by the build (comfort only).
* **Robustness rules:** the builder never overwrites a build and lists every file it could not copy; `mlbox` never deletes `data/`, never overwrites a non-empty `~/macOS`, works with macOS's old bash 3.2, and every step prints ✔ / ! / ✘ with the fix.
* **Where the code is:** `appbuild/build_app.py` (builder), `appbuild/payload/bin/mlbox`, `appbuild/payload/MyLauncher.app/`, `appbuild/payload/INSTALL.txt`, `appbuild/kit-exclude.txt`; tests: `tests/test_appbuild.py`.

## 9. What is verified and what is NOT
**Verified on your Mac (2026-12-18):** 1. the bundled Python has tkinter (it reports Tk 9.0); 2. the arm64 libraries (pynput, AppKit, Quartz) install and import; 4. the double-click menu works and *Check everything* ends with exit code 0; 6. the build with your real `~/macOS` took a few minutes and made about 3.3 GB (3.2 GB of it the copy of `~/macOS`).
**NOT verified (please try, and tell me):**
3. The mylauncher **window and menu bar** with the bundled **Tk 9.0**: look, fonts, focus.
4. Gatekeeper's behaviour on a folder that arrived by AirDrop on ANOTHER Mac.
5. `launchctl`/`mylauncher-autostart install` with the private Python's path, and the Accessibility / Input Monitoring grant for that path.
Tell me the last lines of the build, of `mlbox check`, and what looks different.

## 10. Troubleshooting
| Symptom | Cause | Fix |
|---|---|---|
| `STOP: uv is not installed` | the private Python comes from uv | `brew install uv`, run again |
| `STOP: ... already exists` | I never overwrite a build | `mv ~/MyLauncher-build/MyLauncher ~/MyLauncher-build/MyLauncher.old` |
| `BUILD FAILED: pip could not download` | no internet, or a library has no arm64 wheel | read pip's words; retry with internet |
| macOS: "MyLauncher can't be opened" | quarantine mark (copied from the internet/AirDrop) | `xattr -dr com.apple.quarantine MyLauncher` or `bin/mlbox repair`, or right-click → Open |
| check: `mylauncher/.venv is not the link` | a copy tool dropped the links | `bin/mlbox repair` |
| check: checksums differ | damaged copy, or you edited a file | copy the folder again (edited on purpose: ignore) |
| `import AppKit fails` | wheels not installed | `bin/mlbox repair` (offline) |
| no hotkey / no menu bar icon after moving | the permission is for the old path | `bin/mlbox install`, allow the printed path, `bin/mlbox restart` |
| `kit`: "NOT touching it" | `~/macOS` already exists and is not empty | `bin/mlbox kit --to ~/macOS-from-kit`, compare with `diff -rq` |
