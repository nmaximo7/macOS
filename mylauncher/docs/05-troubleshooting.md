# 5. Troubleshooting: rebuild everything, and report a problem well

Follow the steps **in order** and stop when it works. If it still fails, do section 1 (the report) and send me that, together with what you did and what you saw.

Names used below: `ml` = `bash ~/macOS/mylauncher/cli/ml`, `mlapp` = `bash ~/macOS/mylauncher/app/mylauncher-app`, `mlauto` = `bash ~/macOS/mylauncher/app/mylauncher-autostart` (aliases of the installation guide, section 2).

## 0. Quick table

| Symptom | Most likely cause | Go to |
|---------|-------------------|-------|
| The hotkey does nothing | permissions, or the Python file changed after a `brew upgrade` | 4, then 6 |
| `ml doctor` says "PyYAML is not installed" but pip says it is | the `.venv` points to another Python than the one pip used | 2 |
| `;` shows "Snippets are off" or "No snippets found" | PyYAML missing, or `expander.folder` is wrong | 2, 7 |
| `help aliases` is empty or slow | `zsh -ic alias` fails or prints extra text | 7 |
| It worked yesterday, not today | Homebrew upgraded Python | 2, 3, 4 |
| Command+D opens a tab / splits in Ghostty | the key is not swallowed | 7 |
| The window is tiled next to Ghostty | AeroSpace rule missing | 7 |
| Searches open a new Zen window | `browser.command` | 7 |
| `edit x` opens nothing / the wrong app | `edit.editor` | 7 |
| `execute x` does nothing visible | terminal command, or the log of a background command | 7 |
| Nothing at login | the launch agent is not installed | 3 |

## 0. "Python quit unexpectedly" (the most important one)
Step 11 removes the most likely cause: pynput's keyboard listener decodes every key with a macOS text-input call that must run on the main thread, and on recent macOS it kills Python (pynput issues #424 and #510). The launcher now has its own Quartz event tap (`QuartzTap` in `app/myhotkey.py`), asking only for key down/up, and the Command+V paste uses Quartz too. This is a hypothesis, **not confirmed** on your Mac. If the window appears again:
```bash
ml crash
```
prints the newest Python crash report of macOS (exception, crashed thread and its frames) plus the end of the launcher log: paste it in the chat. You can also click **Report...** in the dialog and copy the text under "Problem Details" / the crashed thread.

## 1. Before you report: collect the facts (2 minutes)

```bash
ml report > ~/Desktop/mylauncher-report.txt
ml doctor
mlauto status
mlauto logs
```

`ml report` prints, in one go: the Python in use (and its **real file**, the one macOS permissions need), the versions of pynput / PyObjC / PyYAML, the doctor, the state of the launch agent, and the last lines of the log. Send me that file plus:

1. What you did, step by step, and what you expected.
2. What happened instead (exact text of any error; the **bottom line of the launcher window** is also an error line).
3. Whether `mlapp --hotkey-test` prints `swallowing: yes` and a line when you press the hotkey.
4. What changed since it last worked (Homebrew upgrade? macOS update? new files?).

## 2. Rebuild the Python environment (the `.venv`)

The `.venv` is a local folder, **not** part of the git repository, and it is safe to delete and recreate. Do this after a Homebrew Python upgrade, when `ml doctor` shows another Python than expected, or when a package seems "not installed" although you installed it.

```bash
cd ~/macOS/mylauncher
ls -l .venv/bin/python*                      # where does it point? (look at the version)
rm -rf .venv
/opt/homebrew/bin/python3.13 -m venv .venv
.venv/bin/pip install -r app/requirements.txt
.venv/bin/python --version                   # must say 3.13.x
.venv/bin/python -c "import pynput, yaml, AppKit, Quartz; print('all imports ok')"
```

If `/opt/homebrew/bin/python3.13` does not exist: `brew install python@3.13 python-tk@3.13` (tkinter comes from `python-tk`). Check tkinter: `.venv/bin/python -c "import tkinter; print(tkinter.TkVersion)"`.

Why this works: a virtual environment is a folder with a *link* to one specific Python plus the packages for that Python (`lib/python3.13/site-packages`). If the link now points to a different Python (3.15 after an upgrade), that Python cannot see the packages of the folder for 3.13, and pip (which still belongs to the old one) installs into the wrong place.

Then: section 3 (reinstall the agent) and section 4 (check the permissions for the new Python file).

## 3. Reinstall the launch agent (start at login)

```bash
mlauto install      # writes ~/Library/LaunchAgents/com.mylauncher.app.plist and starts it
mlauto status       # loaded? running? which Python?
mlauto restart      # == launchctl kickstart -k gui/501/com.mylauncher.app
mlauto logs         # last lines of ~/Library/Logs/mylauncher/mylauncher.log
mlauto uninstall    # removes the agent (does not delete your files)
```

`install` prints the **Python file macOS will check for permissions**. Write it down: it is the one you add in section 4. Run `mlauto install` again whenever the `.venv` is rebuilt, because the agent stores the path to its Python.

If the agent seems stuck: `launchctl print gui/$(id -u)/com.mylauncher.app | head -30` (state, last exit code, program).

## 4. Permissions: System Settings → Privacy & Security

The global hotkey needs **both**:

* **Accessibility** (device control)
* **Input Monitoring**

For each: open the pane, click **+**, press **Cmd+Shift+G** in the file chooser, paste the path, press Enter, select the file, **Open**, and switch it **on**. The file to add is the REAL Python, not the `.venv/bin/python` link. Find it with:

```bash
ml report | grep "real file"
# or:  python3 -c "import os,sys; print(os.path.realpath('$HOME/macOS/mylauncher/.venv/bin/python'))"
```

It looks like this (the version in the path changes with every Homebrew upgrade!):

```
/opt/homebrew/Cellar/python@3.13/3.13.18/Frameworks/Python.framework/Versions/3.13/bin/python3.13
```

Also add your terminal (Ghostty) to both panes if you start `mlapp` by hand from it.

Tips:
* After a `brew upgrade python@3.13` the path changes: add the new one, and delete the old entry with **−**.
* An entry that is on but still does not work: switch it off and on, or remove and add it again, then `mlauto restart`.
* Notifications (snippets copied): System Settings → Notifications → **Script Editor** must be allowed.
* The first `kill <app>` asks "Python wants to control <app>": answer OK (Privacy & Security → Automation).

## 5. Where the logs are

| What | Where / how |
|------|-------------|
| The window app at login | `~/Library/Logs/mylauncher/mylauncher.log` (`mlauto logs`, or `tail -f` it while you press the hotkey) |
| Everything in one go | `ml report` |
| The hotkey, live | `mlapp --hotkey-test` (prints `hotkey command+d pressed` and `swallowing: yes/NO`) |
| Which keys macOS delivers | `mlapp --keys` |
| Launch agent state | `mlauto status`, `launchctl print gui/$(id -u)/com.mylauncher.app` |
| macOS' view | Console.app → search for `python` or `mylauncher` |
| Errors drawing the window | the bottom line of the launcher window, and the log |
| Usage counts / help memory | `~/Library/Application Support/mylauncher/usage.json`, `help-cache.json` |

Useful live view: `tail -f ~/Library/Logs/mylauncher/mylauncher.log`, then press the hotkey and type.

## 6. Test the pieces one at a time (find which layer fails)

1. **The engine alone** (no window, no permissions): `ml doctor`, `ml search obs`, `ml search ";" --json`, `ml help aliases`. If this is wrong, the problem is the configuration or the Python environment (sections 2, 7).
2. **The hotkey alone**: `mlapp --hotkey-test`. Silence = permissions (section 4).
3. **The window alone**: `mlapp --show` (no hotkey needed). A broken window with a working engine = AppKit/tkinter (check `python-tk@3.13`).
4. **All together**: `mlauto restart`, then the hotkey.

## 7. Specific problems

* **`edit` opens nothing**: the row says *Missing* if the path does not exist (`ml doctor` lists them). Test the editor by hand: `open -a "Visual Studio Code" ~/.zshrc`. A wrong application name falls back to `open -t`; set `edit.editor` to the exact name in /Applications (no `.app`).
* **`execute` shows nothing**: `terminal: true` rows open a Ghostty window with `open -na Ghostty --args -e /bin/zsh -lc "..."`. Test it: `open -na Ghostty --args -e /bin/zsh -lc "echo hi; read"`. If that does not work, change `execute.terminal_command` (it must contain `{command}`); until then the launcher runs the command in the background. A background command writes `~/Library/Logs/mylauncher/execute/<name>.log` (the last run only) and shows a notification when it ends: `cat` that log first. See what would run: `ml run execute <name> --dry-run`.
* **`execute`: command not found**: the command runs in `zsh -lc` (login shell, **no aliases**). A function must be in a file listed in `execute.source` (default `~/.zsh_functions`); check with `zsh -lc 'source ~/.zsh_functions; type my_function'`.
* **Snippets / PyYAML**: `.venv/bin/python -c "import yaml"` must print nothing. If it fails, section 2. `expander.folder` must be a folder with `.yml` files; `ml doctor` prints how many triggers it found.
* **`help aliases` empty**: run `zsh -ic alias | head`. Anything printed by your `.zshrc` while it starts (banners, prompts) can confuse it; the launcher ignores lines that are not `name=value`. Slow answers are remembered for `help.cache_seconds` (10 minutes): `ml help aliases --refresh` forces a new one.
* **`help functions` empty**: `help.functions_file` points to `~/.zsh_functions`; functions must start at the left margin as `name() {` (names starting with `_` are hidden on purpose).
* **Command+D still reaches Ghostty**: `mlapp --hotkey-test` must say `swallowing: yes`. If it says `NO`: `.venv/bin/pip install -U pynput`. If it says yes but Ghostty still reacts, tell me; the fallback is another hotkey (`"modifiers": ["command", "shift"]`).
* **Window tiled beside Ghostty** (AeroSpace): add to `~/.config/aerospace/aerospace.toml` and `aerospace reload-config`:
  ```
  [[on-window-detected]]
  if.app-name-regex-substring = 'python'
  run = 'layout floating'
  ```
* **A new Zen window instead of a tab**: try `/Applications/Zen.app/Contents/MacOS/zen -new-tab https://example.com` in Terminal. If that opens a window, set `"command": []` in `browser` to use plain `open`, and tell me what you saw.
* **The window has the title-bar buttons again**: PyObjC is missing (`.venv/bin/python -c "import AppKit"`), see section 2.

### Restart / shutdown still blocked
`cat ~/Library/Logs/mylauncher/execute/power.log` (output of the sequence); `pgrep -fl mylauncher_app.py` must show ONE line. The message "already requested" means a marker younger than 2 minutes: `rm ~/Library/Application\ Support/mylauncher/power.lock` or wait. A program that cannot be force quit (a root process) still blocks: it shows in the macOS dialog.
### Python "multiplies" when I shut down my own way, and only Force Quit works
**Symptom.** You shut the Mac down with your own shell function that ends with `pkill -9 -ix python` and then `osascript … shut down`. The shutdown stops, and in the Apple menu → Force Quit there is a `Python` (sometimes several). After you force quit them, the Mac shuts down.

**The cause (how it works, step by step).**
1. The launcher is started by **launchd** (macOS's own program supervisor) from the agent file `~/Library/LaunchAgents/com.mylauncher.app.plist`.
2. That file has `KeepAlive: {SuccessfulExit: false}`, which means *"if this program ends with an error, start it again"*. We want that when the launcher crashes.
3. `pkill -9` sends signal 9 (KILL). A program killed by a signal did **not** exit successfully, so for launchd it **crashed**: it starts a **new** launcher within a second.
4. Your function then asks macOS to shut down. macOS asks every application to quit. The new launcher **ignores quit requests on purpose** (since step 9j, so that nothing ends it by accident), and it only accepts one when macOS announces the power-off. So macOS waits for it: *"Python failed to quit"*.
5. "Multiplies": each `pkill -9` kills and launchd replaces it; a copy you started by hand (`mlapp`) plus the agent's copy, plus `ml` helper processes, are all named `Python` in Force Quit.
The same mechanism explains why `ml run shutdown` does not have the problem: it never uses `kill -9` on the launcher (see `use_gui.md`, 4.14).

**How to confirm it (safe, takes 10 seconds).**
```bash
pgrep -ilx python            # note the process number(s)
pkill -9 -ix python          # kill them (the launcher goes away)
sleep 3; pgrep -ilx python   # a DIFFERENT number appears: launchd started it again
app/mylauncher-autostart status   # "runs N": N grew by one
```
If you do **not** see a new process, tell me what `app/mylauncher-autostart status` and `~/Library/Logs/mylauncher/mylauncher.log` say, because then my explanation is wrong.

**The fix.** Unload the agent **before** anything is killed, so launchd has nothing to restart. `launchctl bootout` sends a polite SIGTERM; the launcher exits with code 0 (clean); the agent file stays, so the launcher is back at the next login.
```zsh
shutdownmac() {
  # 1. Ask FIRST. (In your old version the two other computers were already switched off when you could still answer "N".)
  if [[ "$1" != "--now" ]]; then
    printf 'Shut down this Mac and the two other computers now? [y/N] '
    read -r reply
    [[ "$reply" =~ ^[Yy]$ ]] || { echo "Cancelled."; return 1; }
  fi

  # 2. The other computers. A failure here must not stop the rest (no `set -e`; every ssh has its own line).
  ssh -t server 'sudo shutdown -h now'
  ssh nmaxi@192.168.1.12 "shutdown /s /t 0"

  # 3. This Mac, in the background (nohup: it keeps running even when Ghostty is closed).
  nohup sh -c '
      # Unload the launcher agent: nothing will restart it. SIGTERM -> it leaves cleanly.
      launchctl bootout "gui/$(id -u)/com.mylauncher.app" >/dev/null 2>&1

      # Ask Ghostty to quit normally first; force it after 2 seconds.
      osascript -e "tell application \"Ghostty\" to quit" >/dev/null 2>&1
      sleep 2
      pkill -9 -ix ghostty 2>/dev/null

      # Anything of the launcher that is still there (started by hand, not by launchd): its command line says mylauncher_app.py.
      pkill -9 -f mylauncher_app.py 2>/dev/null

      sleep 1
      osascript -e "tell application \"System Events\" to shut down"
    ' >/dev/null 2>&1 &
}
```
What changed, line by line: the question comes first; `launchctl bootout` replaces `pkill -9 python`; the remaining kill is limited to `mylauncher_app.py` (`-f` looks at the whole command line) instead of **every** program called Python (which also hits other tools of yours); the two `pgrep … python`/`python3` tests are gone because `pkill` already does nothing when nothing matches. If you changed `autostart.label` in `myconfiguration.json`, replace `com.mylauncher.app` with your label (`app/mylauncher-autostart show` prints it). The same step by hand: `app/mylauncher-autostart stop`.
*Not tested on a Mac: I cannot run launchd here. The unit tests check that `stop` runs `launchctl bootout gui/<uid>/<label>` and keeps the file; the cause is deduced from the agent file and from how launchd treats a killed program, and the 10-second check above proves it on your machine.*

### `mlapp` says "already running"
That is the one-copy lock working: use `mlauto restart` to restart the running one.
### `run code` opens Code but does not change workspace
1. `ml doctor | grep -i aerospace`: the program must be found and rules counted. `aerospace.enabled` must be `true`.
2. `ml run "run code" --dry-run` must print `aerospace workspace C`. Nothing printed = no rule for that app: check `if.app-id` (`osascript -e 'id of app "Visual Studio Code"'` prints the id) or add `"aerospace": {"workspaces": {"Visual Studio Code": "C"}}`.
3. The message after the run says `could not switch to workspace C: ...` when AeroSpace itself refused (is it running? `aerospace list-workspaces --all`).
### A screenshot shows only the wallpaper / nothing is saved
System Settings > Privacy & Security > Screen & System Audio Recording: add the python path printed by `setup.sh`, then `mlauto restart`. Log of the last capture: `~/Library/Logs/mylauncher/execute/screenshot.log`.
### The hotkey works once, then stops: is the program still running?
(In zsh `ls` may be an alias of another tool: use `command ls -t ~/Library/Logs/DiagnosticReports | head -5`.)
Since step 9j the program ignores a CLOSE or QUIT request (it logs `[app] a request to CLOSE/QUIT ... was ignored`); only the menu bar icon > Quit ends it.
`pgrep -f mylauncher_app.py` printing NOTHING means the program has **exited**, not frozen (this was the case at step 9h: `ps -p` got an empty pid). Then:
```
tail -40 ~/Library/Logs/mylauncher/mylauncher.log      # last lines: [app] the main loop ended / the program is exiting / Fatal Python error / Thread ... (a signal)
launchctl print gui/$(id -u)/com.mylauncher.app | egrep -i "state|runs|last exit|pid"
ls -t ~/Library/Logs/DiagnosticReports | head -5         # a crash report of Python?
```
### The hotkey works once, then stops, and the log is silent (a frozen program)
Silence after `[run] window hidden`, with no `[guard]` line either, means the whole program is stuck (even the guard thread cannot run). Right after it happens:
```
pid=$(pgrep -f mylauncher_app.py | head -1); echo $pid
ps -o pid,state,%cpu,etime -p $pid          # state T = stopped by macOS, R/S = running or sleeping
kill -USR1 $pid; sleep 1; tail -40 ~/Library/Logs/mylauncher/mylauncher.log     # Python stacks of every thread
sample $pid 3 -file /tmp/ml-sample.txt; head -80 /tmp/ml-sample.txt                # native stacks (macOS tool)
```
Also, after 8 s of a stuck event loop the program prints the stacks by itself (`Thread 0x... most recent call first`). Send me those lines.
### The hotkey works once, then stops (the diagnosis)
Since step 9g a guard thread repairs a silently dead keyboard listener within ~2 s and logs `[guard] the keyboard listener is dead ...`. Press Command+D again after a few seconds.
1. `tail -30 ~/Library/Logs/mylauncher/*.log` right after it stopped. Press Command+D once more first.
2. If a new line `toggle received: window shown` appears but nothing is visible: the window failed (look for `[window] toggle failed:` and its traceback).
3. If NO line appears: the keyboard listener is dead (look for `[hotkey] … restarting`).
4. Send me `ml report` (it includes these logs).
### Command+D stops working after a snippet
Almost certainly Espanso expanding the trigger inside the launcher. `ml espanso-config --install`, then `ml doctor | grep -i espanso`. The log (`~/Library/Logs/mylauncher/`) shows `[hotkey] … restarting` when the watchdog repaired the hotkey.
### `launchctl bootstrap … Input/output error`
The service is already loaded. Use `mlauto restart` (it does bootout + bootstrap); never bootstrap by hand.
### `python3 cli/mylauncher.py doctor` says PyYAML is missing
That used the system Python, not the venv. Use `ml doctor` (or `.venv/bin/python cli/mylauncher.py doctor`).
### A long snippet does not copy
1. `tail -5 ~/Library/Logs/mylauncher/copy.log` (verified / DIFFERENT, milliseconds).
2. `ml doctor | grep -i snippet` (skipped ones: `{{...}}`, vars, form are not copied by the launcher).
3. `ml run --id 'snip:;yourtrigger' --yes` in a terminal shows the real error.
### Keychain secret shows "not in the Keychain" or asks for permission
`ml secret-set NAME`; when macOS asks whether `security` may use the item choose Always Allow.
### The toast does not appear
Cause found in step 9b: the launcher hides its window right before the toast, and on macOS a Tk window of a hidden window stays hidden. The toast is now a Cocoa panel (needs PyObjC). Run `mlapp --toast-test`; send me its output and `mlauto restart` log lines starting with `[toast]`.
### Notifications do not appear
Setup: see "Notifications" in `docs/use_gui.md`.
Run `ml notify-test`. `osascript` notifications are attributed to "Script Editor" and often hidden (Focus modes, banner style "None"). Fix: `brew install terminal-notifier`, run the test again and allow "terminal-notifier" in System Settings → Notifications. The toast inside the launcher works without any permission.
### Docker Desktop crashes ("the virtualization process exited without being asked to")
**What it says:** *"Docker Desktop encountered an unexpected error ... the Docker Desktop VM stopped unexpectedly: the virtualization process exited without being asked to"*, usually when `mysearx.py` / `searx.sh` start Docker, and often the search works a minute later anyway.
**Most likely cause (not proven, I cannot reproduce it on your Mac):** Docker Desktop runs a virtual machine. When a start is slow, the old script **force-killed** Docker (`pkill -9`) and launched it again while the VM was still alive or booting. A killed VM is exactly what that message describes. Other known causes: too little memory, an old Docker Desktop version, a corrupt VM disk.
**What changed (Step 20.20, `scripts/searx.sh`):** quitting is gentle and patient: `docker desktop stop` (if your Docker has it), the normal *Quit*, wait until **every** Docker process is gone (up to `DOCKER_QUIT_WAIT`, 90 s), then SIGTERM, and only as the very last resort SIGKILL, with a warning. New: `searx.sh stop --all` (stop every container and quit Docker Desktop) and `searx.sh quit`; the launcher words `docker searx stop` and `docker quit` use them.
**More:** `docker.md` (the whole Docker/SearXNG story). **Install it:** `cp ~/macOS/mylauncher/scripts/searx.sh ~/macOS/scripts/searx.sh` and `cp ~/macOS/mylauncher/extras/mysearx.py <where your mysearx.py lives>`.
**If it still happens:** Docker Desktop > Settings > Resources: give it 2 GB of memory and 1-2 CPUs (SearXNG needs little); turn on *Resource Saver*; update Docker Desktop (`brew upgrade --cask docker`); if the dialog appears, press *Restart*; last resort: Troubleshoot (bug icon) > *Reset to factory defaults*. Quit Docker when you do not need it: `docker quit`.

### The research returns few results ("too many requests", CAPTCHA, "no readable text")
**Cause:** SearXNG asks Google, Brave and DuckDuckGo for you, from **your** IP address. Six searches with two pages each, one second apart, look like a robot, so the engines answer *too many requests* or a CAPTCHA. The three YouTube links also had **no text to download** (a video page is not an article), yet they used up the three download places.
**Fixed in `extras/mysearx.py`:** the default pause between searches is 2.5 s (was 1), the default is one result page per query (was 2), the pause **doubles by itself** (up to 20 s) as soon as an engine says *too many requests*, and video/social links (YouTube, Vimeo, TikTok, Facebook...) never take a download place; a page that fails is replaced by the next candidate. Tune it with `SEARX_DELAY`, `SEARX_PAGES`, `SEARX_QUERIES` in `.env`. **Step 20.21:** a refusal now waits 30/60/120 s and stops after 4 (`SEARX_DENIAL_WAIT`, `SEARX_MAX_DENIALS`); *"No results ... Suspended: too many requests"* means SearXNG itself switched the engine off for an hour: `docker searx restart` (details and the `reconfigure` command in `docker.md` 5). Fewer, slower searches beat many fast ones.

### `secret` shows nothing / warns
`ml doctor` shows the secret file, entry count and permission problems. Fix permissions with `chmod 600 ~/.config/mylauncher/secrets.env`, or run `keep_secret`.
### "Last login: ..." in the terminal of `execute`
`touch ~/.hushlogin`.
### `Unknown section` from help.sh
`execute.json` passes arguments to your script; run `sh ~/macOS/scripts/help.sh` to see valid sections.

## 8. After a `brew upgrade` (the 4-line checklist)

```bash
cd ~/macOS/mylauncher && rm -rf .venv && /opt/homebrew/bin/python3.13 -m venv .venv && .venv/bin/pip install -r app/requirements.txt
mlauto install            # prints the Python file
# System Settings → Privacy & Security → Accessibility AND Input Monitoring: add the new file, delete the old one
mlauto restart && ml doctor
```

## 9. Starting from zero (last resort)

```bash
mlauto uninstall
cd ~/macOS/mylauncher && rm -rf .venv
rm -rf "$HOME/Library/Application Support/mylauncher"     # forgets usage counts and the help memory
git status                                                # your settings in conf/ are in git: nothing is lost
```

then follow `01-installation.md` from section 3.
