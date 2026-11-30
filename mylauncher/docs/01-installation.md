# 1. Installation

## The short way: one command
```bash
brew install python@3.13 python-tk@3.13      # once
bash ~/macOS/mylauncher/setup.sh
```
`setup.sh` does everything below in order and prints each step: finds Python 3.13, **deletes and recreates `.venv`**, installs `app/requirements.txt`, `chmod a+x`, installs the start-at-login agent, copies to your clipboard **the one program path** you must add to *Privacy & Security → Accessibility* and *Input Monitoring* (and opens those two panes), and runs `ml doctor`. It is safe to run again whenever anything is wrong. After adding the path: `bash ~/macOS/mylauncher/app/mylauncher-autostart restart`.
The rest of this page explains what each step does (you do not need it to install).

mylauncher has two parts, and you can install them in two stages:

* **The engine (`cli/`)**: standard library only. Nothing to install except Python 3.11+.
* **The window (`app/`)**: needs `tkinter` (the window toolkit) and `pynput` (the global hotkey), **and two macOS permissions**.

## 1. Requirements
The window needs Python **3.13 with tkinter**, from Homebrew (this is the combination that is known to work with the hotkey library):
```bash
brew install python@3.13 python-tk@3.13
python3.13 --version
python3.13 -c "import tkinter; print('tkinter OK')"
```
The engine alone runs with any Python 3.11+ (`python3 --version`).

## 2. The engine
```bash
cd ~/macOS/mylauncher
python3 cli/mylauncher.py doctor          # every line should start with ✔
python3 -m unittest discover -s tests     # optional, under a second
```
### Make the scripts executable (after copying files)
Copying and pasting files loses the "executable" flag, and you get `permission denied`. Give it back (once; git remembers it):
```bash
cd ~/macOS/mylauncher
chmod a+x cli/ml cli/mylauncher.py app/mylauncher-app app/mylauncher_app.py app/mylauncher-autostart app/myautostart.py
```
`ml doctor` warns when one of the wrappers has lost it. The aliases below start with `bash` on purpose: they work even without the flag.

Handy aliases for `~/.zsh_aliases`:
```bash
alias ml="bash $HOME/macOS/mylauncher/cli/ml"
alias mlapp="bash $HOME/macOS/mylauncher/app/mylauncher-app"
alias mlauto="bash $HOME/macOS/mylauncher/app/mylauncher-autostart"
```
(Careful: in zsh a `;` ends a command, so quote snippet triggers: `ml search ";bsite"`.)

## 3. The window: pynput and PyObjC in a virtual environment
Homebrew's Python refuses `pip install` outside a virtual environment, so we make one inside the project
(it is in `.gitignore`: it is never committed). **Create it with `python3.13`** (the one that has tkinter):
```bash
cd ~/macOS/mylauncher
python3.13 -m venv .venv
.venv/bin/pip install -r app/requirements.txt
```
`app/requirements.txt` has three libraries: `pynput` (the global hotkey), `pyobjc-framework-Cocoa` (talks to macOS: the menu bar icon) and `PyYAML` (reads your Espanso files). `cli/ml` uses this venv automatically, so `ml` can read snippets too.
`app/mylauncher-app` uses `.venv/bin/python` automatically when it exists.
If you recreate the venv, or Homebrew upgrades Python 3.13 to a new minor version, run `app/mylauncher-autostart install` again so the agent points to the new files, and re-check the permissions of section 6.

## 4. Permissions (do this once)  ⚠️
A hotkey that works in *any* application means listening to the keyboard, and macOS protects that.
Without these permissions **nothing happens when you press the hotkey, and there is no error message**.

1. **System Settings → Privacy & Security → Accessibility** (in recent macOS versions the pane may be called **Device Control** / **Data Access**; look for the one that lists apps allowed to control the computer) → press **+** → add **the terminal application you start mylauncher from** (Terminal, iTerm, Ghostty…) → switch **on**.
2. **Privacy & Security → Input Monitoring** → do the same.
3. **Quit the terminal application completely (Cmd+Q) and open it again.** Permissions are read when a program starts.

Notes:
* The permission is given to the *terminal application*, not to mylauncher. It is asked once per application: if you later start mylauncher from another terminal, give that one the permission too.
* If it still does not work, also add the Python program itself (`Cmd+Shift+G` in the file picker, then paste the REAL path, because `.venv/bin/python` is only a link: `.venv/bin/python -c "import os,sys; print(os.path.realpath(sys.executable))"`).
* Step 3 of the project will start mylauncher automatically at login; then macOS will ask again, for whatever program launches it.
* I could not test this part on a real Mac while writing it (the development machine is Linux), so treat the line above as the likely fix, not a guarantee.

### Check the permission without opening any window
Both commands below begin by asking macOS about the two permissions and print `✔` or `✘` for each: read those lines first. `✘` means that the program that is running (the terminal app, or the Python, see the notes above) does not have it.
```bash
app/mylauncher-app --hotkey-test
```
Press the hotkey (Command+D) in any other application. Each press must print `hotkey command+d pressed`. Ctrl+C to stop.
If it prints nothing, go one level down, to see whether macOS delivers ANY key to us:
```bash
app/mylauncher-app --keys
```
Type in another application (Safari, Notes). Every key must appear in the terminal as `pressed ...`.
* **Keys appear, the hotkey does not:** permissions are fine; the combination is the problem (try another one in the JSON).
* **`No module named 'Quartz'` / `'AppKit'` ("no hotkey", "no menu bar icon", "big clock failed"):** you started the launcher with a Python that has no PyObjC, typically Homebrew's own `python3` (the first line of the log, `python: /opt/homebrew/.../python3.15`, tells you which). The launcher must run with the project's virtual environment: start it with **`mlapp`** (or `bash ~/macOS/mylauncher/app/mylauncher-app`, or `~/macOS/mylauncher/.venv/bin/python app/mylauncher_app.py`). If there is no `.venv`, or it was made with a too-new Python, run `bash ~/macOS/mylauncher/setup.sh` (it recreates it with Python 3.13). Since Step 20.15 the launcher says this itself, once, instead of retrying every 2 seconds.
* **Nothing appears:** macOS is not delivering keys. Checklist: (a) both permissions on for the terminal app, then Cmd+Q and reopen it; (b) the terminal's **Secure Keyboard Entry** is OFF (Ghostty and Terminal have this option in their menu; while it is on, other programs cannot see the keys typed *in that terminal*; some apps with a password field also switch it on system-wide); (c) press the keys in ANOTHER application, not in the terminal that runs the test; (d) make sure `.venv` was created with `python3.13` (section 3): pynput depends on PyObjC, which can lag behind a brand-new Python release.

## 5. First run
```bash
app/mylauncher-app --show      # starts and shows the window immediately (works even before the permissions)
app/mylauncher-app             # starts hidden; press Command+D
```
Leave that Terminal window open (or minimised): closing it stops the launcher. Ctrl+C quits it.

## 6. Start at login
Until now you started the launcher by hand. macOS can start it for you at every login with a **launch agent** (`launchd`).
```bash
app/mylauncher-autostart show          # read-only: prints the file and the commands that will be used
app/mylauncher-autostart install --dry-run
app/mylauncher-autostart install
```
`install` writes `~/Library/LaunchAgents/com.mylauncher.app.plist`, loads it and starts it right away.

⚠️ **New permissions.** Started from Ghostty, the permissions belong to Ghostty. Started by `launchd` there is no terminal, so macOS checks **the Python program itself**.
`install` prints the exact file to add (the REAL Python, not the `.venv/bin/python` link). Add it to **both** Accessibility (device control) and Input Monitoring,
then `app/mylauncher-autostart restart`. In the file picker use Cmd+Shift+G to paste the path. Python from Homebrew lives inside a `Python.app` folder; add exactly the path that was printed.

Check it:
```bash
app/mylauncher-autostart status        # loaded, state running, pid
app/mylauncher-autostart logs          # the app writes here: python path, permission ✔/✘ lines, "hotkey received"
```
Log file: `~/Library/Logs/mylauncher/mylauncher.log`. The first lines of every start show the two permission checks: `✘` means that permission is still missing.

Rules to remember:
* **One copy only.** Stop the copy you started by hand in Ghostty (Ctrl+C) before using the agent; two copies would both react to the hotkey.
* After editing `conf/myconfiguration.json` (hotkey, window…): `app/mylauncher-autostart restart`.
* If you move or recreate `.venv`, or change the label: run `install` again (it replaces the old agent).
* To stop starting at login: `app/mylauncher-autostart uninstall` (it also deletes the file).
* **To stop it for now (before a shutdown, for example): `app/mylauncher-autostart stop`.** It unloads the agent but keeps the file, so it comes back at the next login. **Never use `kill -9` / `pkill -9 python` for this**: see the next point and `05-troubleshooting.md` ("Python multiplies when I shut down").
* The agent is restarted by macOS if it **crashes**, but not if it exits cleanly (`autostart.keep_alive` in the JSON). Being **killed by a signal counts as a crash**: after `pkill -9` macOS starts a new copy at once.

## 7. What else may macOS ask?
* **`kill`** asks the app to quit with an Apple event (like Cmd+Q). The first time for each app, macOS shows *"Python wants to control Obsidian"*: click **OK**. If you click Don't Allow, `kill` still works: it falls back to a plain `kill -TERM`.
* **The menu bar icon** needs no permission.
* **Snippet notifications** are shown through `osascript`, so macOS may list them under **Script Editor**. If you copy a snippet and see no notification, open System Settings → Notifications → **Script Editor** and allow notifications. The text is copied in any case.
* The usage history is saved in `~/Library/Application Support/mylauncher/usage.json` (outside the git repository on purpose).

## 7b. Zen: open searches as a new tab
`conf/myconfiguration.json` has `browser.command` = `/Applications/Zen.app/Contents/MacOS/zen -new-tab {url}`. Zen is built on Firefox, which hands that command to the instance that is already running (a new tab) instead of starting another one. Test it in Terminal:
```
/Applications/Zen.app/Contents/MacOS/zen -new-tab https://example.com
```
If it opens a new window instead, or a profile chooser, tell me what you see; the launcher falls back to the normal `open` if the command does not exist or fails. Set `"command": []` to always use `open`.

## 7c. AeroSpace: keep the launcher floating
If the launcher window opens tiled beside Ghostty, add to `~/.aerospace.toml` (the launcher is a Python window):
```
[[on-window-detected]]
if.app-name-regex-substring = 'python'
run = 'layout floating'
```
then `aerospace reload-config`. (Find the exact app id with `aerospace list-windows --all` while the launcher is visible.)

## 8. Your Espanso snippets (optional)
Needs PyYAML in the virtual environment: `.venv/bin/pip install pyyaml` (`ml doctor` says "PyYAML is not installed" if it is missing, and typing `;` shows the same warning in the window).
In `conf/myconfiguration.json`:
```json
"expander": {
  "enabled": true,
  "folder": "~/macOS/Espanso/Library/Application Support",
  "strip_cursor_marker": true,
  "notification": true
}
```
`folder` is where your Espanso files live (a path like `/Users/nmaximo7/macOS/Espanso/Library/Application Support` works too). Every `.yml`/`.yaml` file in it and its subfolders is read. Leave `folder` empty to switch the feature off.
Check: `ml doctor` prints `snippets: N trigger(s) from M file(s)`. If it says PyYAML is missing: `.venv/bin/pip install -r app/requirements.txt`.
Then `mlauto restart`.

## 9. Commit with the rest of your dotfiles
```bash
cd ~/macOS && git add mylauncher && git commit -m "mylauncher: step 5, Espanso snippets, README restart note, chmod docs"
```

## Using another configuration file
`--config FILE`, or the environment variable `MYLAUNCHER_CONF`, or the default `conf/myconfiguration.json`.

## If something goes wrong
See `05-troubleshooting.md`: rebuilding the `.venv`, reinstalling the login agent, the Accessibility and Input Monitoring entries, the logs, and `ml report`.

## Uninstall
Delete the folder, the aliases, and the two entries in Privacy & Security.
