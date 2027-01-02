# 4. Journal

## Step 1: engine and CLI (done)
**Your request (summary):** a Raycast/Alfred-like launcher for macOS in `~/macOS/mylauncher` with `docs`, `conf`, `cli`, `app`;
learning-focused, modular, everything configurable in `conf/myconfiguration.json`, CLI separated from GUI, Python, every step documented, very slowly;
opens with Command+Shift+D; first two actions: shutdown and run an app; search field, suggestions, autocomplete, lowercase.

**What was built:** everything except the window and hotkey, deliberately: you can understand and control the brain before adding the face.
Verified with 82 tests; the real macOS parts (`open`, `osascript`) could not be run in the build environment (Linux), so run `ml doctor` and `ml run <app> --dry-run` first, then really open an app.

**Exercises for you (to own the code):**
1. Add `"Calculator"` to `apps.exclude` and watch it vanish from `ml list`.
2. Change a score constant in `mysearch.py` and see which test fails.
3. Add a command `restart` following the pattern in the implementation doc.

## Step 2: window and hotkey (done)
**Your decisions:** tkinter + pynput (accepting the Accessibility permission, documented in `01-installation.md`), hotkey **Command+D** (was Command+Shift+D).

**Built:** `app/` (window, state, engine client, hotkey, entry point), `window` section in the JSON (optional), 31 more tests (one group drives a real tkinter window).
`--hotkey-test` lets you verify the permission before anything else; `--show` lets you try the window without the hotkey.

**Honest limits:** verified on Linux (virtual screen) with a real tkinter, but **not on macOS**: the hotkey/permissions, the "bring to front" trick and how the window looks on macOS are untested. First thing to do on your Mac: `mlapp --hotkey-test`, then `mlapp --show`.
Command+D is *also* received by the active application (pynput only listens). If that annoys you, change the hotkey in the JSON.

**Exercises:** (1) change `window.width` and `font_size`; (2) add `"~/Downloads"` to `apps.folders`; (3) add Escape-on-focus-loss: bind `<FocusOut>` to `hide` in `mywindow._build`.

## Step 3: start at login (done)
**Your request:** make it work at login.
**Built:** `app/myautostart.py` + `mylauncher-autostart` (show, install, status, logs, restart, uninstall), `autostart` section in the JSON, startup lines (python path, permission check) in the log, 32 more tests with a fake `launchctl` and a temporary home folder.
**The one thing to understand:** under `launchd` the permissions are no longer Ghostty's; they belong to the Python binary. That is why `install` ends by printing the real path to add.
**Untested on a Mac** (development machine is Linux): `launchctl` calls and the permission behaviour. Use `show` and `install --dry-run` first; `uninstall` undoes everything.
**Exercises:** (1) read the XML printed by `show` and match every key with `build_plist`; (2) set `keep_alive` to false, install, kill the process from Activity Monitor and see it stay dead; (3) change the label and reinstall: what happens to the old agent? (answer: it stays loaded until you `uninstall` it with the OLD label first).

## Step 4: favourites, quicklinks, kill, menu bar (done)
**Your request:** most-used items first; a menu bar icon; `kill <app>` that closes it and force quits if it does not respond; `conf/quicklinks.json` with `url` and `keyword`, used as keyword + Space/Tab + query; and the install guide must say `brew install python@3.13 python-tk@3.13`.
**Built:** `myhistory.py`, `myquicklinks.py`, `mykill.py`, `app/mymenubar.py`, the three search modes, `Item.complete` and `kind="prefix"` (Enter on a hint completes it), `run --text/--force`, `ml history`, new config sections (`quicklinks`, `usage`, `kill`, `menubar`), Python 3.13 in the installation guide.
**Decisions I took (tell me if you disagree):**
1. `kill` closes the whole **application**, not one window.
2. Force quit **asks first** (`kill.auto_force: false`), because an app waiting on a "Save changes?" dialog looks exactly like a frozen one and `kill -KILL` loses the work. One setting makes it automatic.
3. History counts **items**, not texts, and lives outside the repository (it is personal and the repository is public).
4. Quicklink keywords cannot be `kill`; hints (`yt`, `kill`) are completed, not run, when you press Enter.
**Untested on a Mac:** the real PyObjC menu bar icon, the `osascript ... to quit` / Automation prompt, and `ps` output on macOS (fake versions are tested). Try in this order: `ml doctor`, `ml search yt lofi`, `ml run yt lofi --dry-run`, `ml run kill textedit --dry-run`, then the real thing.
**Exercises:** (1) add `"reddit"` to `quicklinks.json`; (2) add recency to `History` (store the last-use time and prefer recent items); (3) add a `close` word that closes only the front window of an app (hint: `tell application "X" to close front window`).

## Step 5: Espanso snippets, restart note, executable bits (done)
**Your request:** (1) the README must say how to restart the app (`app/mylauncher-autostart restart`, which runs `launchctl kickstart -k gui/501/com.mylauncher.app`); (2) copied scripts lose the executable flag and need `chmod a+x app/mylauncher-autostart`; (3) a "TextExpander feature": a field in the configuration with the location of the Espanso files, read every `.yml`, find the triggers (`;hcode`, `;bsite`) and their `replace` text; put the text in the clipboard, from the launcher itself, with a notification.
**Built:** README section "If something breaks"; `chmod` instructions in the README and the installation guide, `bash`-prefixed aliases, a `doctor` warning with the exact `chmod`; `expander` section in the JSON; `myexpander.py`; `copy_snippet` action; `Item.subtitle`; PyYAML in `app/requirements.txt`; `cli/ml` prefers the venv.
**Decisions I took (tell me if you disagree):**
1. The launcher does not expand text while you type in other apps (that needs a keyboard hook and is exactly what Espanso does). It searches your Espanso triggers, copies the text, and you paste it.
2. Entries with `vars`, `form`, `{{...}}` or regex triggers are skipped and counted by `doctor`: their text is not final without Espanso.
3. `$|$` is removed from the clipboard text (setting `strip_cursor_marker`).
4. YAML needs PyYAML (the first non-standard-library dependency of `cli/`); it is optional.
5. Snippets appear only once you type something.
**Untested on a Mac:** `pbcopy`, the notification (macOS may attribute it to "Script Editor"), and your real Espanso files. Try: `ml doctor` (the `snippets:` line), `ml search ";bsite"`, `ml run ";bsite" --dry-run`, then the real thing and Cmd+V.
**Exercises:** (1) cache the parsed snippets in a file and reload it only when a `.yml` modification time changes; (2) support the `{{clipboard}}` variable; (3) paste the text into the previous app automatically (hint: after copying, hide the window and send Cmd+V with `osascript`; it needs the Accessibility permission).

## Step 6: lists, Raycast look, Zen tabs, hotkey swallowed (done, **untested on a Mac**)
Asked: `;` shows the groups and `;p` its snippets; `run` lists apps; Command+D must not open a tab in Ghostty; window like Raycast (no three buttons, emoji + info per row, coloured command); searches open a new Zen tab.
Decisions: the groups are the first two characters of the trigger (configurable); `run` is a word like `kill`; the hotkey is swallowed with pynput's `darwin_intercept`; the window is a real Cocoa window styled with PyObjC; a configurable `browser.command` with fallback to `open`.
Tested here (Linux): engine, state, config, widgets under Xvfb, fake AppKit/pynput. **Not testable here, please check on the Mac:** (1) `mlapp --hotkey-test` prints `swallowing: yes` and Ghostty gets nothing; (2) the title-bar buttons are gone and the window drags; (3) the zen command opens a tab; (4) emoji render in the rows.
If swallowing does not work, the fallback is changing the hotkey (`["command","shift"]`) or a Carbon hotkey (future step).

## Step 7: help, troubleshooting guide, report (done, window part untested on a Mac)
Asked: a troubleshooting document (rebuild the environment, `mlauto install`, permissions, logs, what to check before reporting) and a `help` command with topics (aliases, functions, aerospace...) plus a GUI window, based on the `mysystem.py` helpers; "extra ideas welcome, I do not have a good memory".
Decisions: the GUI is the launcher itself (`help <topic>` lists, Enter opens the full text in the same window) instead of a second program; the CLI is `ml help ...`; extra topics: `espanso`, `skills`, `keys` (help.sh), `scripts`, `system`, `launcher`; extra tool: `ml report`. Functions are parsed from the file (no shell), aliases come from `zsh -ic alias` (cached 10 minutes).
Verified here (Linux): all topics with fake files, cache, CLI, report, window detail view with the real engine. **Please check on your Mac:** `ml help aliases` (does `zsh -ic alias` print only aliases?), `help functions`, Enter on a row, `ml report`.

## Step 8: `edit` and `execute` (done, untested on a Mac)
Asked: `edit` opens files listed in `edit.json` (description, optional emoji, path) with an editor chosen in `myconfiguration.json`; defaults for zsh aliases/functions, AeroSpace, Espanso files, OpenClaw SKILL.md. `execute` runs commands listed in `execute.json` (description, emoji, command), preferably without aliases.
Decisions: **name from the description** (words before the first comma), because your examples had a name AND a description; an optional `name` field overrides it. **Wildcards in `path`** give one row per file (Espanso and SKILL.md are many files). `execute` runs the command with `zsh -lc` plus your `~/.zsh_functions` (functions yes, aliases no), either in a **Terminal** window (you see the output) or in the **Background** with a notification and a log; the default is per entry (`terminal`), the shipped file uses a terminal for everything but the shutdown. `confirm` for the dangerous ones.
Changed on the way: Tab now keeps the word (`execute help`, `help aliases ll`); before, Tab on `execute` would have replaced it with the first title.
**I changed one of your examples:** "greetings, daily briefing script" had the command `content_creation;` (a copy of the line above), so the shipped file uses `greetings`. Edit `conf/execute.json` if the real command is another.
Verified here (Linux): parsing, globbing, search, Tab, actions with a fake runner/spawn, a real detached child writing its log, doctor, config. **Please check on your Mac:** (1) `edit aero` opens the file in VS Code; (2) `execute help` opens a Ghostty window running the script; if it does not, change `execute.terminal_command`; (3) a background command shows the notification; (4) `shutdown mac --now` asks first.

## Step 9: secrets, notifications, execute fixes (done, untested on a Mac)
Asked: fix `execute help` ("Last login" + "Unknown section: -all"); notifications do not work (Script Editor allowed, still nothing); `secret` (show the secret file in a window, like openrouter.py) and `keep_secret` (edit it in code).
Findings: (1) `Unknown section: -all` comes from `help.sh` itself, which expects section names, not `-all`; the shipped entry now runs `sh ~/macOS/scripts/help.sh` without argument. "Last login:" is printed by macOS login in the new Ghostty window; `touch ~/.hushlogin` removes it. (2) Cause of the missing notifications cannot be seen from here; `osascript` reports success even when macOS hides the banner, so there is now terminal-notifier support, `ml notify-test`, error reporting, a doctor line and a toast inside the launcher that needs no permission.
Decisions: the "GUI window" is the launcher's detail view; file-based secrets (I could not read your openrouter.py, so I did not copy its keychain approach); masked by default; clipboard cleared after 30 s; file mode 600; values never logged.
**Please check on your Mac:** `ml notify-test`; `secret`, Enter, Enter, Cmd+V; `keep_secret` opens VS Code; the toast appears.
Notifications for Espanso triggers: Espanso itself sends the text; the launcher only knows snippets it copies. For notifications when Espanso expands, Espanso has `notify` in its own config (`espanso` match with a `script`/`shell` extension) - proposal for step 10.

### Step 9b: toast fix and notification setup
Report: `ml notify-test` works (terminal-notifier); the toast did not show. Likely cause: the toast was a Tk window whose parent was hidden a moment before; on macOS it then stays hidden. Fix: a native Cocoa panel (PyObjC) with the Tk window only as fallback; new `mlapp --toast-test`. The two setup commands (brew install, permission test) are now in `docs/02-use.md`. **Untested on a Mac** (the Cocoa part); please run `mlapp --toast-test`.

### Step 9c: Keychain, Tab, window, long snippets
Asked: (1) long trigger prompts are unreliable; (2) the window must not be open after a trigger; (3) the secret idea is **openrouter.py's Keychain** (you attached it); (4) `exe` + Tab must complete `execute`.
Done: (3) `NAME=keychain` entries are read from the Keychain (same service/account as `openrouter.py`), `ml secret-set NAME`; (4) command words rank first and Tab completes them (before, `ed`/`sec` completed `keep_secret`); (2) the window hides before the engine works and returns only on error; (1) **cause not known**: copies are now verified by reading the clipboard back, retried once, logged with timings, and skipped snippets are listed by `ml doctor`. **Please send** the last lines of `~/Library/Logs/mylauncher/copy.log` after a failing long snippet, and `ml doctor | grep snippet`.
Candidate causes: the snippet contains `{{...}}` (skipped silently before), or parsing is slow.

### Step 9d: Espanso expands inside the launcher
Report: after copying a trigger (";pmath", 2264 chars) Command+D dies. copy.log shows every copy verified in 7-9 ms, so the copy was fine.
Diagnosis (strong hypothesis, not yet confirmed on the Mac): Espanso is running while you type the trigger in the launcher and expands it THERE. That explains the earlier "long prompts do not copy" (Espanso replaces and restores the clipboard) and the dead hotkey (a flood of key events; macOS disables a slow event tap and pynput never re-enables it).
Fix: `ml espanso-config --install` (per-app Espanso config), doctor check, and a hotkey watchdog that restarts the listener when the tap is disabled or the thread died.
**Please check:** after `--install`, typing `;pmath` in the launcher must NOT expand; Command+D keeps working. Send `ml doctor | grep -i espanso` and the end of the app log if not.

### Step 9e: back to a known-good order, hotkey self-repair, one setup command
Report: Espanso and Raycast removed, still "works once, then Command+D is dead"; the installation is "a complete mess".
Not Espanso, then. The only change between "works all the time" (9b) and "dies after one trigger" (9c) in the window was hiding the window BEFORE running the action: reverted (hide after success; on failure the window stays with the error). Safety nets, because the real cause is not proven: the polling loop can no longer be ended by one exception (it logs the traceback and goes on); the hotkey matcher no longer stays disarmed for ever if a key-up is lost (0.6 s debounce); the watchdog from 9d stays.
Installation: `setup.sh` = the whole procedure in one command (see 01-installation.md).
**Open:** if it still dies, the log lines in 05-troubleshooting ("The hotkey works once...") tell which half is dead.

### Step 9f: the log says where it stops
Log of 12:06-12:08: every process shows ONE `toggle received: window shown`, then a copy (copy.log verified), and then no more toggle lines and no `[hotkey] ... restarting`: so after an action neither the listener nor the poll loop reports anything. The only thing that appeared with "not reliable" (9b) was the native Cocoa toast panel: it is now OFF by default (`notifications.toast: false`; notifications still go through terminal-notifier). New log lines to see exactly where it stops: `[hotkey] pressed`, `[poll] toggle: handling`, `[run] <id> ...`, `[run] ... -> ok`, `[run] window hidden`.
Reading them next time: a press with `[hotkey] pressed` but no `[poll]` line = the Tk loop is stuck; no `[hotkey] pressed` = the listener is dead.

### Step 9g: a guard thread for a silently dead keyboard tap
With the toast off the log still ends at `[run] window hidden`: no `[hotkey] pressed` afterwards, no "tap disabled" event, no watchdog line. So the event tap stops delivering without telling anyone (the cause is still unknown). New: a background thread (independent of Tk) compares the last key press the hardware reported (`CGEventSourceSecondsSinceLastEventType`) with the last one our tap saw; if a key was pressed that our tap never saw, it logs `[guard] the keyboard listener is dead ...` and starts a new listener (at most every 10 s). If that line appears in the log, the self-repair worked and the next Command+D should work; send me the log either way.

### Step 9h: is the whole program frozen?
With the guard thread (9g) the log still ends at `[run] window hidden`, with no `[guard]` line. A guard that cannot speak means no Python thread runs at all: the program is frozen (a thread holds the GIL in a native call, or macOS stopped it). New: `faulthandler` dumps the stacks of all threads (from a C thread that needs no GIL) if the event loop is stuck for 8 s, and on `kill -USR1`. Commands in 05-troubleshooting.

### Step 9i: the program EXITS; paste after copy
`pgrep` printed nothing: after the action the program is not frozen, it is **gone** (exit code 0 is not restarted by launchd with `KeepAlive: SuccessfulExit false`). New log lines say how it ends: `[app] the main loop ended`, `[app] the program is exiting`, and the stacks of all threads when it receives SIGTERM/SIGHUP/SIGQUIT or crashes (Fatal Python error). Cause still unknown: please send the last 40 lines of the log and `launchctl print ...` (05-troubleshooting).
Also: with Espanso removed, a trigger no longer pasted by itself: new `expander.paste` presses Command+V after the copy.

### Step 9j: the program ended with exit code 0 (found), and why it was not restarted
`launchctl print` (14:46): `state = not running`, `last exit code = 0`, `runs = 7` (one run per restart). The log has no crash and no signal. So something made the program END NORMALLY after each action, and launchd (`KeepAlive: SuccessfulExit false`) restarts only after a crash. Tk ends a program by itself when the window gets a "close" request (no WM_DELETE_WINDOW handler was set) or macOS sends a "quit" Apple event. Suspects: those two. Now both are answered with a log line and ignored (`protect_from_closing`), and any `sys.exit()` prints its Python stack (`log_exit_calls`). If it still ends, the last lines tell which: `[app] a request to CLOSE ...`, `[app] a QUIT request ...`, `[app] sys.exit(...) called from`, `[app] the main loop ended`.
Note for later: the notifier (terminal-notifier, installed at step 9) is the other new thing that runs after every snippet: if the log shows a QUIT request right after `[run] ... ok`, the notification is the sender.

## Step 10: AeroSpace workspaces, reboot, screenshots (done, untested on a Mac)
Asked: (1) a setting in the main configuration saying whether AeroSpace is on the system; if so `run code` also goes to its workspace (C); (2) a `reboot` command; (3) `screenshot` with `full_screen` and `region`, whose help shows the system shortcuts.
Decisions: the mapping app → workspace is READ from your `aerospace.toml` rules (no second list to keep in sync), with `aerospace.workspaces` for exceptions; workspace first, then `open`; any AeroSpace problem only adds a note, the app always opens. `reboot` mirrors `shutdown` (asks first). Screenshots use the macOS program `screencapture` in the background; the two options are two commands with the titles you wrote; the shortcuts are a `help screenshot` topic (a fixed list: they are the system's).
Honest limits: not run on a Mac. `screencapture` may need Screen Recording permission for python (without it: wallpaper only, no error); `aerospace workspace X` needs AeroSpace running; apps whose rule uses a `check-further-callbacks` chain are read by their first `move-node-to-workspace` only.
**Please check:** `ml doctor` (aerospace lines), `run code` goes to C, `screenshot full_screen` and `screenshot region` produce a PNG with the window hidden, `help screenshot`, `reboot` asks first.

## Step 10b: restart and shutdown that really work
Report: shutdown/reboot fail: "Ghostty failed to quit" (btop and ssh sessions running) and "Your Mac hasn't restarted because Python failed to quit"; Python sometimes restarts twice; several copies running.
Causes: (1) plain System Events restart waits for every app; (2) **my step 9j made the launcher ignore every quit request**, so it was the "Python" that refused: my bug; (3) two copies of the launcher each reacted to the same request.
Fixes: a background sequence (stop other copies → polite quit → force quit after 8 s → restart); the launcher leaves at power-off and accepts the quit of a restart; one copy only (lock file); a second request within 2 minutes is refused.
Trade-off, said clearly: force quit loses unsaved work in the apps that refuse; `power.force: false` gives the polite behaviour.
Open: the message "item 2" of your note arrived empty ("2."): tell me what it was. Untested on a Mac (the script was syntax-checked and its order tested).

## Step 11: crash fix, secrets with notes, weather
Asked: (1) "Python quit unexpectedly" then Command+D dead; (2) `secret NAME` copy + show in notification, `input_echo` setting for `ml secret-set`, `ml secret-set NAME value`, `private_notes` / "private_vault"; (3) `weather`.
(1) Hypothesis, unconfirmed: pynput's Listener crash on recent macOS (text-input API off the main thread). Replaced by our own Quartz tap (keyDown/keyUp only, re-enabled when macOS disables it); paste uses Quartz CGEventPost; added `ml crash` to read the real crash report. If it still crashes, the report tells the real cause.
(2) The value now appears in the notification (your explicit choice, private Mac; `secret.notify_value: false` turns it off). `secret.input_echo`: visible (shipped as visible) / asterisks / hidden. Notes live as `NAME.private_notes="""..."""` blocks in the same file. The `private_vault` row lists them.
(3) `weather` = curl to wttr.in, configurable place/format, answer in a notification.
Untested on a Mac: the Quartz tap, `read_with_stars` (terminal raw mode), real wttr.in. Tested here with fakes: parsing, commands, notifications, config.
**Please check:** `mlauto restart`, use the launcher for a while (snippet, secret, Command+D often); `ml secret-set test` (visible typing); `ml secret-notes test "a\nb"` then `secret private_vault`; `weather`; if Python crashes: `ml crash`.

## Step 11b: the crash reports arrived (`ml crash` worked)
Report 1 (08:09, OLD version, pynput): `EXC_BREAKPOINT` in `TSMGetInputSourceProperty` -> `dispatch_assert_queue_fail`: **confirmed**, pynput decodes keys off the main queue. That is the "Python quit unexpectedly".
Report 2 (12:28, my new Quartz tap): `SIGSEGV` in `SLEventTapEnable` -> `CFMachPortGetContext` called from MY callback: my `stop()` cleared the tap pointer and a late "tap disabled" event called `CGEventTapEnable(None, True)`. My bug. Fix: the callback uses its own copy of the port, ignores everything once stopped, `stop()` invalidates the port and never raises; a test reproduces the sequence.
Also: a named secret (`secret google`) is now copied with ONE Enter (the notification shows the value); `all` and `private_vault` still open their detail first.
Earlier (11:58) the app did not start because `cli/` was not updated (no `mypower`): the zip must be unpacked completely.

## Step 12: about, timer, explain, deep_study, describe_image
Asked: `about` (version for debugging), `timer`, `explain` / `deep_study` / `describe_image` with Ollama, prompts in `conf/prompts.json`, each with a CLI.
Decisions: Ollama is called through its local HTTP interface (stdlib only, streaming, the image travels as base64 so spaces in the path do not matter); the launcher word opens a terminal that runs `ml explain ...` (the same road as `execute`), so the answer streams and can be copied; `about` is a `help` topic (rows, `all` row to copy) plus a **fingerprint** of the files (it would have shown the half-copied install of step 11). `think` is false by default (qwen3 models otherwise "think" for a long time first). The model name `qwen3.8:27b` is exactly as you wrote it: if `ollama list` shows another spelling, change `ollama.model`.
Untested on a Mac: the real Ollama, the sound (`afplay`), the terminal window. Tested with fakes: parsing, prompts, streaming, errors, autostart, timer script syntax (`sh -n`), launcher rows, CLI.
**Please check:** `about` (send the `all` row if something fails), `timer 10`, `explain photosynthesis`, `deep_study entropy`, `screenshot region` then `describe_image`.

## Step 12b: the launcher could not start `ml`; find-image
Problem: in the window `explain ...` ended with "permission denied: .../cli/ml" (exit 126): the file lost its executable bit when copied. Fix: the terminal now runs `/bin/bash .../cli/ml ...`, no executable bit needed.
New: `ml find-image FOLDER TOPIC` (two stages: one description per picture, cached; then the model picks the numbers that fit the topic; `--names-only`, `--limit`, `--refresh`, `--json`). Not in the launcher window (it needs two arguments); say if you want a `find_image` word there.
Untested on a Mac: real model quality of the matching (try `--limit 10` first), speed on your 27B model.

## Step 13: countdown, weather in the window, copy-image-topic, daily-briefing
Decisions: the countdown lives in the window that already works (rows redrawn each second) and in the menu bar title, NOT in a floating Tk panel (a Tk toast under a withdrawn window never showed on your Mac). The app does not own the timers: each is a script plus a small state file, so timers survive a launcher restart and can be cancelled by deleting the file. The briefing does not parse gog's JSON (I do not know its fields): the model receives it raw, shortened to `briefing.max_chars`. `copy-image-topic` never overwrites.
A bug found by the tests on the way: a loop variable named `key` in the configuration code replaced the hotkey letter. Fixed (and the real configuration test caught it).
Untested on a Mac: the menu bar title change, the window countdown with the real Tk, gog and qmd output, the model's briefing quality.
**Please check:** `timer 20` (rows count down, menu bar shows ⏱, notification and sound at 0), `timer` + Enter on a row, `weather`, `ml copy-image-topic ... --dry-run`, `ml daily-briefing --raw`, then `ml daily-briefing`.

## Step 14: complete help, a timer you cannot miss, `news`
**Help.** `cli/mycatalog.py` is ONE list with every command: its word, what it does, how to use it in the launcher, its `ml` twin and its settings section. `help launcher` (also `help commands`, `help cli`) and `help <word>` read it. `tests/test_step14.py` fails if a launcher word or an `ml` subcommand has no entry, so the help cannot silently fall behind again.
**Timer.** Why it was easy to miss: the clock lived in a small row and the sound was one quiet Glass chime. Now (`timer` section): `volume` (afplay gain, default 3), `repeat` 4, a spoken `speak` sentence, optional `system_volume` (sets the Mac volume for the ring and restores it; 0 = untouched), `big_clock` (a huge click-through panel in the last `big_clock_seconds`, 30) and `confetti` (full-screen panel with a CAEmitterLayer when a timer runs out). `mlapp --timer-test` tries it in 6 seconds. A timer that disappears with <= 3 s left counts as finished; a cancel earlier gives no confetti.
**News.** Your `feeds.py` rebuilt with the standard library only (no feedparser to install): `cli/mynews.py` parses RSS 2.0/Atom, fetches the feeds of a category at the same time, skips dead feeds, and caches the result. The launcher never touches the network while you type: `news` shows the cached headlines and a first row "Refresh news" that downloads (Enter: the window stays open with the count). Enter on a headline opens it in a new Zen tab. Feeds: `conf/feeds.json` (the addresses are examples; edit them).
**Step 14.1 (same day).** `news`: the default category is now `latest` (`news news` was confusing) and after "Refresh" the window shows the headlines by itself. `create image PROMPT [FOLDER]` / `ml create-image`: qwen3.8 cannot draw (a text/vision model), so two image backends in the `create_image` section: `ollama` (`x/z-image-turbo`, `x/flux2-klein`; free, local, experimental, macOS) and `openrouter` (`POST /api/v1/images`, key from the Keychain entry of your `openrouter.py`, never printed). The last word of the prompt is the folder if it starts with `/` or `~`.
**Step 14.2.** Ollama's image models did not work for you, and you do not want to pay: `create_image.backend` is now `mflux` (default): MLX on Apple Silicon, a Python CLI in `~/macOS/myPython/.venv`, no server. Default model Z-Image-Turbo (`mflux-generate-z-image-turbo`, no licence to accept). For FLUX.2 Klein set `mflux_command` to `.../mflux-generate-flux2` and `mflux_args` to `["--model","flux2-klein-base-9b","--quantize","8","--low-ram","--steps","50","--guidance","3.5","--width","1280","--height","720"]` (its repository is gated: accept the licence on huggingface.co, then `hf auth login`).
## Step 15: one copy, README memory, big pictures, daily gospel
**One copy.** Before, a second copy that found the lock taken ended itself, so an old or stuck copy stayed (several "Python" in Force Quit; a shutdown waiting for them). Now the NEWEST copy wins: at start it looks at every process (`ps`), finds those that run `mylauncher_app.py` (not itself, not a test run, not an editor), sends SIGTERM, waits 4 s, SIGKILL if needed, then takes the lock. The app answers SIGTERM by leaving at once with exit code 0 (launchd does not restart a clean exit, so no fight between copies). `--keep-old` gives the old behaviour. Pids written in files are never trusted (they get reused).
**README memory.** `describe_image`, `find-image`, `copy-image-topic` keep what the model saw in `README.md` of the scanned folder (`ollama.readme_file`), inside a marked block (your own text in the README is kept). Header: `Updated:` date and `Model:`; then one line per picture: name and description. A picture is looked at again only if it is not listed or is NEWER than the date; the date moves only after a complete run; another model = look again. `describe_image --refresh` asks again. The old `ollama.cache_file` is no longer used.
**Pictures.** `create_image`: FLUX.2 Klein base 9B (50 steps, guidance 3.5, 8-bit), made 1920x1088 (a multiple of 16) and cut by `sips` to exactly 1920x1080 (`crop_size`). If the model repository is gated: accept the licence on huggingface.co once. Z-Image-Turbo is the fast alternative (see 14.2).
**Gospel.** `daily_gospel` = your `daily_gospel.py` without feedparser (`cli/mygospel.py`). `daily_gospel_image`: gospel -> Ollama writes ONE prompt (`gospel_image` in prompts.json) -> `gospel.image_count` pictures with different seeds in `gospel.image_folder`, plus `DATE-gospel.md` with title, link and prompt.
**Updating conf.** `merge_conf.py` adds what your conf/ lacks (settings, commands, prompts) and updates only the few settings listed in it; backup `.bak`.
## Step 17: `daily_gospel_post`, to your website
**What you asked:** a Hugo post (front matter with title and description from the reading by Ollama, today's date, featured image), pictures with the site prefix `/prayer/images`, and the copy of pictures and post to `myserver`.
**Done:** `ml daily-gospel-post` / launcher `daily_gospel_post` (with confirmation). Pictures go first, the post last, each copy is checked, the first failure stops with a clear message, everything can be repeated; `--dry-run`, `--no-upload`, `--draft`, `--new-title`. Title and description are asked once a day (kept in the day's `.json`); the model never writes the reading. All the details, the configuration (section `post`), the first-time ssh check and suggestions are in `docs/post.md`. Your shell sketch had `LOCAL_DIR="~/..."` in quotes (bash does not expand `~` there); Python expands it.
**Not tested on your Mac:** the real ssh/scp (only the commands and their order are tested), and the quality of the titles from qwen3.8.

## Step 16: the finished page, once a day
**What you asked:** (1) `daily_gospel` shows the end result (prayer with pictures) in the GUI; (2) CLI and GUI notice that today's files exist and do not make them again; (3) a precise Markdown layout, with the date and the saint of the day.
**Done:** the launcher opens `DATE-gospel-prayer.html` (the same prayer as a web page, pictures beside it) in the browser: at once if everything exists, otherwise a terminal makes it and then opens it. Why a browser page and not the launcher window: the window is tkinter, which shows text but not JPEG pictures without extra libraries; a page shows text and pictures well and costs nothing to keep. (If you want it inside the launcher window anyway, that is a possible next step: a native Cocoa panel like the clock.) "Already made" = the day's `.json` has opening, closing, reflection, no failure notes, and the picture files exist; missing pictures are made alone (the old ones of an interrupted run are deleted first, no `_2` copies); `--refresh` makes all again. Markdown order: date+saint (`litcal-roman`, `CalendarConfig.us()`), opening, reading (blockquote), picture 1, reflection, picture 2, Lord's Prayer (fixed text), closing, picture 3, sources (`gospel.sources`, default your three). Layout lives in `myprayer.blocks()`.
**Step 15.2: `ml daily-gospel` does everything.** One command: guided prayer (shown and saved at once), then the pictures, then `DATE-gospel-prayer.md` (prayer + pictures) and `DATE-gospel.json` (all data: opening, reflection, closing, theme, image prompt, image paths) in `gospel.image_folder`; both files are written after the prayer and again after the pictures, so an interrupted run keeps the prayer. `--no-images` for the prayer only; `--save`/`--images` still accepted (no effect). Your run showed FLUX.2 Klein at 1920x1088 takes about 9 minutes and 22 GB per picture: three pictures = about 27 minutes. If that is too slow: `gospel.image_count` 1, or the faster Z-Image-Turbo settings in the 14.2 entry. The "malloc stack logging" lines are macOS noise from an environment variable of your shell; the launcher no longer passes it on to mflux.
**Step 15.1: the guided prayer.** `daily_gospel` is now like your skill: opening prayer, reading (verbatim from the feed), three reflection questions, closing prayer. The model writes only prayers and questions; the prayers learn from `conf/opening_prayers.md` / `closing_prayers.md` (prayers separated by `---`). `daily_gospel_image` asks the model for a theme name AND a prompt (`NAME:`/`PROMPT:`), and names the pictures after the theme (`Jesus_Good_Shepherd_1.jpg`, converted to JPEG with `sips`). Documentation for you and for me: `docs/prayer.md` and `docs/images.md`.
**Not decided yet (proposals):** `edit` for folders · `execute` with arguments · last log of a background command · hide the window when it loses focus · calculator · clipboard history · snippets with variables · automatic paste · `news` summaries by the local model (`news explain 3`) · mark headlines as read.
`edit` for folders (open in Finder / `code folder`) · `execute` with arguments typed after the name (`execute greetings --short`) · show the last log of a background command (`execute log <name>`) · `help` rows that jump to `edit` · hide the window when it loses focus · a calculator · clipboard history · snippets with variables · automatic paste.

## Step 18: Hugo path and name, Facebook
**What you asked:** (1) post to `/mnt/data/justtothepoint/content/prayer`; (2) file named `2026-11-24.md`; (3) the prayer in the clipboard without front matter and pictures; (4) Playwright: sign in, *Create post -> Photo/video*, Enter, text and three pictures; (5) new source Vatican News, Word of the Day.
**Done:** 1, 2, 5 are settings/defaults (`post.remote_post_dir`, `gospel.sources`; `merge_conf.py` updates both in your conf). 3 and 4: `ml daily-gospel-facebook` (docs/facebook.md). It never clicks *Post*. Facebook changes its page often: the selectors are two constants in `cli/myfacebook.py`; if the text or pictures do not arrive, the terminal says what failed and the text is still in the clipboard (Cmd+V).
**Not tested on your Mac:** Playwright with the real Facebook, `Meta+V`, pbcopy (tests use fakes). Old posts named `...-gospel-prayer-post.md` on the server stay as they are; move or delete them by hand.

## Step 19, batch 1: shortcodes in snippets, `news technology`, post.md
**Your list of 2026-11-25 is big, so it is done in small batches.** Batch 1 (this one): item 2 (post.md), 4 (`news technology`), 5 (`;hborder`). Next batches: 6 secrets in the Keychain, 3 `emoji`, then item 1 (split `02-use.md` into `use_cli.md` and `use_gui.md`, help with GUI and CLI examples for every command, more detail in the code comments), a few files at a time.
**`;hborder` cause.** `cli/myexpander.py` skipped every snippet with `{{` in its text, thinking it was an Espanso variable (`{{today}}`). Your text `{{% pborder %}}` is a Hugo shortcode: plain text for Espanso. Now only `{{name}}` (letters, digits, `_`, `.`) counts as a variable. `{{% ... %}}` and `{{< ... >}}` are kept; `$|$` is still removed. After the update: `ml doctor` shows fewer skipped snippets; `;hborder` appears in the launcher.
**`news technology`.** New category in `conf/feeds.json` (TechCrunch, MIT Technology Review, Engadget, ZDNet, Ars Technica, The Verge). `merge_conf.py` adds it to your feeds.json without touching your other categories. Check: `ml news technology --refresh`.
**post.md.** Now starts with the daily routine (`daily-gospel-post` THEN `daily-gospel-facebook`; only the first one changes the website), then part A (Hugo) and part B (Facebook: Chrome with `--remote-debugging-port`, persistent context, the full sample code explained line by line, a table of failures).

## Step 19, batch 2: secrets only in the Keychain
**What you asked:** simplify: every (name, value) in the Keychain; A show (`secret name`, `ml secret name`, value as is), B set (`secret-set name password`, `ml secret-set name password`), C edit the file (`keep_secret`, launcher only) with `google=password_of_google`; private_notes as they are.
**Decision.** The editor cannot be waited for reliably (VS Code returns at once), so the file is a *view*: `keep_secret` fills it from the Keychain, and the next read moves your changes into the Keychain and empties the lines. Alternative rejected: a permanent plain-text file (passwords twice). Removing a line does NOT delete the Keychain item (a typing slip would lose a password); the delete command is in `docs/secrets.md`.
**Migration.** Old lines `NAME=value` are moved into the Keychain the first time; `NAME=keychain` still works. Values are no longer masked in lists (your request); `secret.reveal_chars` stays in the config but is unused.
**Not tested on your Mac:** the real `security` program (tests use a pretend Keychain), the "Always Allow" prompt, the editor round trip. **Please check:** `ml secret-set test1 abc`, `ml secret test1`, `keep_secret` (is `test1=abc` shown?), change it, save, `ml secret test1`, then `keep_secret` again.

## Step 19, batch 3: `emoji`
**What you asked:** a command `emoji` that searches by categories (my_favorites, smiley & people...), and a way to add favorites with a caption (`emoji-add 🧠`, `emoji-add brain`).
**Decisions.** (1) No emoji package could be installed in my workspace, so the list is built from Python's own Unicode names plus Node's emoji properties (`tools/`); it is shipped as `cli/emoji_data.json`, so you install nothing. (2) "smiley & people" became two categories, `smileys` and `people`, as in Unicode; `emoji smiley` and `emoji people` both work. (3) Enter on an emoji copies AND pastes it (like snippets; switch off with `emoji.paste`). (4) The rows of `emoji-add brain` show the emoji and its name (the caption): you see what you add. (5) Favorites: a small JSON file, defaults until you change something. (6) No skin tones or families (several characters glued together): use the macOS picker, then `emoji-add` the pasted one.
**Not tested on your Mac:** the paste into other apps, how the emoji look in the launcher window (fonts), speed with 1,600 rows (the list is limited to `search.max_browse_results`, 100). **Please check:** `emoji`, `emoji smileys`, `emoji pray`, Enter on one (is it pasted?), `emoji-add brain`, `emoji my_favorites`.

## Step 19, batch 4: the docs are split, `help` always shows GUI + CLI + an example
**What you asked (item 1, first part):** `02-use.md` was hard to navigate; split it into CLI and GUI; `help` (window and terminal) with GUI and CLI options and examples; remember the order `daily-gospel-post` then `daily-gospel-facebook`.
**Done.**
- `docs/use_gui.md` (the window: keys, how to read it, a table of every launcher word, then each word with examples), `docs/use_cli.md` (every `ml` command by topic, options, exit codes, quoting), `docs/settings.md` (every setting, key by key), `docs/README.md` (an index: "I want to... -> read"). `02-use.md` is a short signpost so old links work.
- `help <word>` now always shows three parts: *In the launcher window (GUI)*, *In a terminal (CLI)* and *Example* (`EXAMPLES` in `cli/mycatalog.py`).
- **Tests that keep the docs honest** (`DocsStayComplete` in `tests/test_step19.py`): every settings key must appear in `settings.md`, every `ml` subcommand in `use_cli.md`, every launcher word in `use_gui.md`, every command's help must have GUI/CLI/Example, and every file in `docs/` must be listed in `docs/README.md`. A new feature that is not documented fails the tests.
- **A real bug found by writing the CLI doc:** `ml daily-gospel-facebook --dry-run` was documented but the option did not exist (argparse refused it). It exists now.
- Stale text fixed in `help daily_gospel_post` (it still said `DATE-gospel-prayer-post.md`).
**Still to do from your list (item 1, rest):** explain the source code in much more detail (every file in `cli/` and `app/` begins with a plain-language explanation; I will go through them a few at a time, starting with the ones you touch most: `mylauncher.py`, `myactions.py`, `myconfig.py`), and rewrite `03-implementation.md` as a guided tour. Optional: `ml daily-gospel-all`.

## Step 20.1 (0.19.4) — the source-code tour begins

**Asked (2026-11-26):** explain all the source code in as much detail as possible, every file of `cli/` and `app/`, a few files at a time, starting with `mylauncher.py`, `myactions.py`, `myconfig.py`; rewrite `03-implementation.md` as a guided tour; do **not** run `ml daily-gospel-all` (step by step instead).

**Done**
- `cli/myconfig.py`: a tour in the module docstring (four parts, the picture "JSON → dict → Config", the 4-step recipe to add a setting), and comments for the regular expression, frozen dataclasses, the `_check` pattern, required vs optional sections, cross-checks and the final `Config(...)`. Example of `CommandDef` fixed to a real action (`reboot`).
- `cli/myactions.py`: a tour in the module docstring (five layers, the contract every action obeys, the recipe to add an action), section banners, and explanations for `ActionResult`, `RunOptions`, the three doors to the OS, `_power`, screenshots, weather, the gospel family, `open_url` security, clipboard actions, `kill_app`, the `ACTIONS` phone book and `run_item`. The "phone book" comment that had drifted above `copy_secret` is back above `ACTIONS`.
- `cli/mylauncher.py` part A (build + search): module tour (three parts, the life of one keystroke, the injection habit) and explanations for `build_items`, `normalize_query` (regex crib), `detect_mode` (examples), `_bonus`, `_search`.
- `docs/03-implementation.md` rewritten as a guided tour: chapter 0 (map, how to read code, ten Python ideas), 1 `mytypes`, 2 `myconfig`, 3 `myactions`, 4 `mylauncher` part A; each ends with a "you should now be able to answer" question. The old per-step notes are kept in `docs/03b-implementation-notes.md`.

**No behaviour change**: only comments, docstrings and docs (865 tests pass).

**Next (20.2):** `mylauncher.py` part B (`cmd_*`), then part C (parser, `main`), `mysearch.py`, `myapps.py`.

## Step 20.2 (0.19.5) — the tour: `mylauncher.py` parts B and C, `mysearch.py`

**Done (comments, docstrings and docs only; 865 tests pass)**
- `cli/mylauncher.py` part B: a banner explaining the shape of every `cmd_*` (args, config, `**_`, exit codes), and explanations for `cmd_list`, `cmd_search` (the JSON the window reads), `cmd_run` (the four steps, why `--text` with `--id`, why JSON never asks), the `RunOptions` copy, `read_with_stars` (terminal modes), emoji, secrets and the Keychain flags, `cmd_timer`, the AI commands, `cmd_news`, `cmd_create_image`/`_live_runner` (closures), the whole daily-gospel pipeline (with a diagram), the diagnosis commands (`doctor`, `report` with `redirect_stdout`).
- part C: `make_parser` (the argparse vocabulary and a recipe to add a sub-command) and `main` (the six-line logic, why it returns instead of exiting, `__name__ == "__main__"`).
- `cli/mysearch.py`: a tour and comments for the iterator trick and the sort key.
- `docs/03-implementation.md`: chapters 5 (part B) and 6 (part C + `mysearch.py`).

**Next (20.3):** chapter 7: `mytypes.py` line by line, `myapps.py`, `myquicklinks.py`, `myhistory.py`.

## Step 20.3 (0.19.6) — the tour: the four small files

**Done (comments, docstrings and docs only)**: `mytypes.py` (line-by-line guide, an Item and its JSON), `myapps.py` (the shape of the loop), `myquicklinks.py` (quote_plus, enumerate, set, exception ordering), `myhistory.py` (atomic write, the methods). Tour chapter 7 written; chapter 1 now points to it.

**Next (20.4):** chapter 8: `myhelp.py`, `mycatalog.py`, `myreadme.py`, `myversion.py`.

## Step 20.4 (0.19.7) — the tour: help and bookkeeping

**Done (comments, docstrings and docs only)**: `myhelp.py` (tour, loader pattern, regex notes, cache, parse of the query), `mycatalog.py` (data-not-logic), `myreadme.py` (markers, regex piece by piece, atomic write), `myversion.py` (hash/fingerprint). Tour chapter 8.

**Next (20.5):** chapter 9: `mysecret.py`, `myemoji.py` and the emoji data tools.

## Step 20.5 (0.19.8) — the tour: secrets and emoji

**Done (comments, docstrings and docs only)**: `mysecret.py` (map, two-places model, round-trip, permissions, closures), `myemoji.py` (what an emoji is, VS16, scoring, select), `tools/dump_emoji.mjs`, `tools/make_emoji_data.py`. Tour chapter 9.

**Next (20.6):** chapter 10: `myexpander.py`, `myespanso.py`, `myedit.py`, `myexecute.py`.

## Step 20.6 (0.19.9) — the tour: snippets, editing, commands

**Done (comments, docstrings and docs only)**: `myexpander.py` (liberal-in-what-you-read, `Scan`, `field(default_factory)`, steps of `parse_matches`), `myespanso.py`, `myedit.py` (wildcards, shared checks), `myexecute.py` (the script as text, sub-shell, three-state `terminal`). Tour chapter 10.

**Next (20.7):** chapter 11: `mykill.py`, `mynotify.py`, `mypower.py`, `mytimer.py`, `myaerospace.py`.

## Step 20.7 (0.19.10) — the tour: the Mac helpers

**Done (comments, docstrings and docs only)**: `mykill.py` (the lazy regex, checked by running it — my first explanation of the helper-process rule was wrong and was corrected), `mynotify.py`, `mypower.py` (plan vs do, lock file, `kill -0`), `mytimer.py` (parsing, file-as-message, clock-based wait), `myaerospace.py` (login PATH, plist, priority order). Tour chapter 11.

**Next (20.8):** chapter 12: `myassistant.py`, `myimage.py`, `mybriefing.py`, `mynews.py`.

## Step 20.8 (0.19.11) — the tour: AI and content

**Done (comments, docstrings and docs only)**: `myassistant.py` (API request, streaming, start-and-retry, the three phases of `find_images`, validate model output), `myimage.py` (strategy by string, three backends), `mybriefing.py` (gather then ask; failures as text), `mynews.py` (feeds, namespaces, threads, cache never erased). Tour chapter 12.

**Next (20.9):** chapter 13: `myprayer.py`, `mygospel.py`, `mypost.py`, `myfacebook.py`.

## Step 20.9 (0.19.12) — the tour: the daily-gospel files

**Done (comments, docstrings and docs only)**: `mygospel.py`, `myprayer.py`, `mypost.py`, `myfacebook.py`. Tour chapter 13. `ml daily-gospel-all` not run, as requested.

**Next (20.10):** chapter 14: the first files of `app/`.

## Step 20.10 (0.19.13) — the tour: `app/` begins

**Done (comments, docstrings and docs only)**: `mylauncher_app.py`, `myengine.py`, `mystate.py`, `mytheme.py`, `mychrome.py`, `mypoweroff.py`. Tour chapter 14. Examples (`4 2 3`, the 43-character subtitle) were run, not assumed.

**Next (20.11):** chapter 15: `mywindow.py`, `mywidgets.py`, `mytoast.py`.

## Step 20.11 (0.19.14) — the tour: the window

**Done (comments, docstrings and docs only)**: `mywindow.py`, `mywidgets.py`, `mytoast.py`. Tour chapter 15 (tkinter in five lines, the closure trap — run and confirmed, the toast's two implementations, `_run_selected` as a decision list).

**Next (20.12):** chapter 16: `myhotkey.py`, `mymenubar.py`, `myinstance.py`, `myautostart.py`, `mytimerdisplay.py`.

## Step 20.12 (0.19.15) — the tour: the last five files of `app/`

**Done (comments, docstrings and docs only)**: `myhotkey.py` (its history v1→v3 written down: the old header was outdated about swallowing), `mymenubar.py`, `myinstance.py`, `myautostart.py`, `mytimerdisplay.py`. Tour chapter 16. The matcher example (`FIRED` twice) and `stray_pids` (`[11]`) were run. **The guided tour now covers every file of `cli/` and `app/`.**

**Next (optional):** a test that every source file is mentioned in the tour; consolidate the three `_rgb` copies; the older open items.

## Step 20.13 (0.19.16) — the tour protects itself

**Done**: `tests/test_step20.py` (2 tests): every `.py` file of `cli/` and `app/` must appear between backticks in a heading of `docs/03-implementation.md`, and the status line may not say "complete" while a chapter is marked next/later. Checked by adding a fake `cli/myfake.py`: the test failed and named it; removed again. 867 tests OK. No source file changed.

**Next (optional):** merge the three `_rgb` copies; the older open items (empty "2." of the 2026-11-16 message, pre-flight write test for the DatosSlave backup, Makefile/help.sh generation, shortcode protection for expand_article, shared `.env` reader).

## Step 20.14 (0.19.17) — one `hex_to_rgb`

**Done (a small refactor, no behaviour change)**: the three private colour helpers (`mychrome.hex_to_rgb`, `mytoast._rgb`, `mytimerdisplay._rgb`) are replaced by ONE `hex_to_rgb` in `app/mytheme.py` (the "#" is optional). `mychrome` re-exports it so `from mychrome import hex_to_rgb` still works. Tour chapters 14 and 16 updated. 2 new tests (`SharedColourHelper`): values with/without "#", and no private copy left. 869 tests OK.

**Checked honestly**: tkinter is not installed in this workspace, so `mytoast` cannot be imported normally here; I checked the imports with a stand-in `tkinter` module (all four modules load and share the same function). A real run on the Mac (`--toast-test`, `--timer-test`, and the window style) is what confirms the Cocoa side.

**Next (optional):** the older open items.

## Step 20.15 (0.19.18) — a real log taught two things

**What the log showed** (first run of `--show` and `--timer-test` on the Mac): the launcher was started with Homebrew's `python@3.15`, not the project's `.venv`, so `Quartz` and `AppKit` were missing. The toast worked (Tk fallback). Not a bug of the refactor; but two real defects came to light:
1. `QuartzTap.start` hid the `ImportError` inside its thread and reported "permission?"; and the watchdog then restarted the dead listener every 2 s for ever (each time a traceback). **Fixed**: the import is checked in the calling thread with a clear message (use `mlapp` / the venv), and a listener that failed to start is dropped, so there is no retry loop.
2. `[timer] big clock failed (...)` printed every second. **Fixed**: said once per kind of error, with the hint.
Also: `docs/01-installation.md` got a troubleshooting bullet. The old test that expected "keyboard tap" now expects "Quartz". 3 new tests. 871 tests OK.

**Tkinter in this workspace** (requested): `apt` is blocked here, so I installed a standalone Python 3.13 with `uv` (`~/.local/share/uv/python/...`), which includes tkinter, and ran the suite under `xvfb-run`: 871 tests, **0 skipped** (before: 124 skipped because there was no tkinter/screen). The tkinter-based window tests, not run before, now pass here. This is still Linux: the Cocoa parts remain Mac-only.

**Next (optional):** the older open items.

## Step 20.16 (0.19.19) — the shutdown loop, a documentation audit, a glossary

**The old bug (reported by you):** a personal `shutdownmac` function (also shuts down two other computers by ssh) ended with `pkill -9 -ix python` then `shut down`; the Mac then needed Force Quit. **Cause (deduced, not reproduced; there is no launchd here):** the agent has `KeepAlive: {SuccessfulExit: false}`; death by `SIGKILL` is not a successful exit, so launchd starts a new launcher at once; the new copy ignores macOS's quit request (since 9j) and accepts it only after the power-off notice or when `power.lock` is young, which a hand-made script never creates. `ml run shutdown` never kills the launcher, so it was not affected.
**Fix:** `mylauncher-autostart stop` (`launchctl bootout`, keeps the file, 4 new tests); a corrected `shutdownmac` in `05-troubleshooting.md` with a 10-second check that proves or disproves the cause on the Mac, and a line-by-line explanation; it also moves the "Shut down? [y/N]" question **before** the ssh shutdowns (before, answering N still left the other computers off). Notes in `01-installation.md`, `use_gui.md` (4.14) and tour chapter 16. The shell text was syntax-checked with `bash -n` and `sh -n` (zsh is not installed here).
**Documentation audit:** every source file starts with a docstring of ≥150 characters; no stale version string (the "Version of this text" lines in the topic pages are the revision of that page, on purpose); no broken link (what looked broken was Markdown examples inside code samples, and files that live in `conf/`); the tour table has no "next/later" rows. **Added:** `docs/06-glossary.md` (the words, a traceback read line by line with the real `Quartz` log, where each log lives), and two tests: every page of `docs/` is in `docs/README.md`; the troubleshooting page keeps its shutdown explanation. 877 tests OK (871 + 4 for `stop` + 2 for the docs index).

## Step 20.17 (0.19.20) — the `favorites` command

**You asked for** a command `favorites` with your short list: (i) the shutdown of the three computers (your `shutdownmac`, which you confirmed works), (ii) `content_creation`, (iii) the prayer on your website, (iv) the prayer as a Facebook post; more to come. **Point 1 (do not change `mypower`) was respected: nothing there changed.**
**Design:** `favorites` = `execute` with a second file (`conf/favorites.json`), no new action. Same fields (`description`, `emoji`, `command`, `terminal`, `confirm`), so adding a favorite is adding one `{…}`. The four entries are shipped in `conf/` and `defaults/`; `merge_conf.py` copies the file if you have none.
**Choices I made (tell me if you want them different):** all four run in a terminal (the shutdown because `ssh -t … sudo` may ask for a password; the Facebook one because you press Enter/Post); `confirm` on the shutdown and on the website post (they cannot be undone), not on content_creation and Facebook; the shutdown runs `shutdownmac --now` (the launcher already asked, so the function must not ask twice); `ml` is written `bash ~/macOS/mylauncher/cli/ml …` because aliases do not exist in the shell that runs favorites. **Your `ml daily_gospel_post` has underscores; the real subcommands are `daily-gospel-post` / `daily-gospel-facebook`** (a test checks that every prayer favorite names a real subcommand).
**Safety fix:** `ml run favorites` / `ml run execute` with nothing after the word would have run the FIRST entry of the list (for favorites: the shutdown). Now it is refused: "say which one". Tests for both.
**Code:** `myexecute.py` (parameters + `build_favorites_items`), `myconfig.py` (word, file, entries, checks), `mylauncher.py` (mode, hint row, doctor, the guard), `mytheme.py`, `mycatalog.py`, `merge_conf.py`. **Docs:** `use_gui.md` 4.6b, `use_cli.md`, `settings.md`, tour 10.4b. 12 new tests + 2 counts updated (`list` has one more item: 19). 890 tests OK.
**Not tested on a Mac:** actually opening Ghostty and running `shutdownmac` (the tests check the command that would be started, never a real shutdown).

## Step 20.18 (0.19.21) — seven more favorites, and `workspace`

**Added to `conf/favorites.json`** (now 11): `todo obsidian`, `daily obsidian`, `maintain_mac`, `gemini`, `google flow`, `webserver`, `arch_maintain`.
**New optional field `workspace`** (`"O"` for Obsidian, `"Z"` for Zen): after the command worked, `aerospace workspace X`. It lives in `myexecute.py` so it works in `execute.json` too. Ignored when `aerospace.enabled` is false or the program is not found.
**Choices (tell me if you want them different):** the two maintenance ones and the shutdown/website ask first (`confirm`), and their scripts run with `--yes`; the four "open a page" ones run in the background (no window; macOS notifies *finished* each time: `execute.notify: false` silences it); `maintain_mac` reuses the line already in `execute.json` (`sh ~/macOS/scripts/maintain-mac.sh --run --yes`; I read your "maintaining my back" as "Mac"); `arch_maintain` is ONE ssh line (`ssh -t myserver '… && . ./venv/bin/activate && python weekly-tasks.py'`; `.` instead of `source` because the remote shell may be sh; your function earlier uses the host `server`, this one `myserver`: kept as you wrote it); the Zen ones are `open -a Zen URL` (your router chooses the AI space).
**KeePassXC:** yes, via `--pw-stdin` (manual page of keepassxc) and `ml secret keypasswd`; documented in `use_gui.md` 4.6b, **not in the list yet because the path of your `.kdbx` file is needed.**
**Tests:** +4 test methods (shipped list, `sh -n` over every command, the switch happens only after success, off/missing aerospace) and 1 for a bad `workspace`, 894 tests OK in all.

## Step 20.19 (0.19.22) — new favorites reach an existing installation, and `keepassxc`

**Your report:** after unzipping `mylauncher-step20-18.zip`, `ml about` said 0.19.21 / Step 20.18 but the new favorites were missing. **Cause (my fault, not a bad zip):** you unzip with `conf/*` excluded (correct, it protects your settings), and `merge_conf.py` only *copied* `favorites.json` when it did not exist, so your 4-entry file stayed as it was.
**Fix:** `merge_conf.py` now merges `favorites.json` by name (`favorite_name`, `merge_favorites`): missing ones are added at the end, yours are never changed, `.bak` kept, `--dry-run` writes nothing.
**Added:** the 12th favorite `keepassxc` (🔐): `ml secret keypasswd | keepassxc --pw-stdin <your .kdbx>`, no key file, in the background.
**Tests:** 3 for the merge (adds by name and keeps yours, dry run, no file = copy), the shipped-list test now has 12 names and checks the keepassxc command. Simulated your exact case (old 4-entry file, then `merge_conf.py`): 8 added.
**Not tested on a Mac:** the KeePassXC pipe, the Keychain prompt.

## Step 20.20 (0.19.23) — `unlock`, `docker`, a gentler `searx.sh` and a calmer `mysearx.py`

**You asked for:** (1) a favorite that opens the Mac *Passwords* app with the Keychain secret `basic`; (2) both password apps configured in `conf/myconfiguration.json` as pairs `app` + `key` (+ the KeePassXC database); (3) a `docker` command, CLI and GUI, with `docker searx start` / `docker searx stop` (stop = quit Docker Desktop **always**, even with other containers); (4) the Docker crash dialog and the poor research results of `mysearx.py`.
**Done:**
- `cli/myunlock.py` + `ml unlock APP` + section `unlock` (checked at load, errors name the entry). The favorites `keepassxc` and `passwords` now just run `ml unlock ...`: the path and the secret name live in ONE place. KeePassXC: password through a pipe (`--pw-stdin`). Passwords: opened, then **typed with AppleScript** (it has no command-line option), password via an environment variable, nothing typed if it was already open. Needs the Accessibility permission. **Honest limit:** typing into a lock screen is fragile (timing, Touch ID prompt, keyboard layout), and it is untested on a real Mac.
- `docker` = the `execute` machinery again with `conf/docker.json` (`searx start`, `searx stop`, `searx status`, `quit`, `open`); `merge_conf.py` adds missing entries by name like favorites.
- `extras/searx.sh`: `stop --all`, `quit`, and a **gentle** Docker quit (docker desktop stop, Quit, wait for all processes, SIGTERM, SIGKILL last). `extras/mysearx.py`: pause 2.5 s, 1 page, automatic back-off after "too many requests", video/social links never take a download place, failed downloads are replaced.
**Diagnosis (honest):** the VM crash is most likely the old force-kill of Docker while its VM was alive; I could not reproduce it, so the cure is "do not kill", plus advice in `05-troubleshooting.md`. The poor results come from asking engines too fast from one IP.
**Tests:** 25 new: unlock with fakes, the docker list, `searx.sh` run for real with fake `docker`/`osascript`/`pgrep`/`pkill`/`sleep` (stop --all, quit, SIGKILL order), `mysearx.gather` with fakes (video skip, back-off).
**Not done on purpose:** changing `mypower`; running `ml daily-gospel-all`.
**Your action:** copy `extras/searx.sh` over `~/macOS/scripts/searx.sh` and `extras/mysearx.py` over your own `mysearx.py` (I do not know where it lives).

## Step 20.21 (0.19.24) — Passwords by clipboard, Zen on start, a polite `docker search_searx`, no searx in content_creation

**You reported:** the Passwords app is not unlocked even with Accessibility and Input Monitoring enabled; `docker searx start` should open Zen; SearXNG refuses searches (CAPTCHA, *too many requests*, *Suspended*), and `mysearx.py Isomorphism` prints only *No results*; remove searx from `content_creation.py`.
**Done:**
- **Passwords:** macOS does not let a program type into its lock screen, so the default is now `"mode": "clipboard"`: open the app, copy the secret `basic` to the clipboard, notify, you paste and press Enter; the clipboard is emptied after 30 s only if it still holds the password (SHA-256 fingerprint). `"mode": "type"` remains. New settings `mode`, `clear_after`. Documented in `secrets.md` section 8.
- **`docker searx start`** opens `http://localhost:8080/` in Zen (only if the start worked, `&&`) and goes to workspace Z. `merge_conf.py` upgrades an entry that still has the old shipped command; an entry you edited is never touched.
- **`docker search_searx QUESTION`** / `ml searx QUESTION` (`cli/mysearxsearch.py`, section `searx`): ONE request; hides YouTube, Facebook...; on a denial waits 30/60/120 s and stops after 4; for a CAPTCHA: bell, notification, Zen opens the engine, asks Enter/q. New list entries `searx restart` and `search_searx`.
- **Why "Suspended":** SearXNG switches an engine off for 1 h (too many requests) or 24 h (CAPTCHA/denied). `docker searx restart` forgets it; `searx.sh reconfigure` writes shorter times (15 min / 1 h) and keeps your `secret_key` (backup `settings.yml.bak-DATE`).
- **`extras/mysearx.py`:** `patient_search()` (same rules), the CLI uses it, `gather()` stops after 4 denials, 2 queries by default.
- **`extras/content_creation.py`:** every trace of searx removed (step, options, fixes, research for the rewrite). You can delete `content_searx.py`.
- **`docs/docker.md`** (new, long) explains all of it.
**Honest limits:** a CAPTCHA belongs to SearXNG's request, so solving it in Zen helps only sometimes; the engines may refuse again whatever we do (they dislike automated searches from one IP); the new `settings.yml` keys, Zen/workspace and Docker are untested on a real Mac.
**Tests:** the denial table (30/60/120, never a fifth request), CAPTCHA call, hidden sites, quoting, the clipboard flow with fakes, `reconfigure`, the merge upgrade, `mysearx` patience, content_creation without searx.

## Step 20.22 (0.19.25) — Tor in Docker, `bankinter`, `youtube`, and a portable folder

**You asked for:** (1) Tor in Docker with `docker tor start|stop|monitoring`; (2) a favorite `bankinter` (Zen, its workspace, two secrets in the clipboard); (3) your YouTube Studio numbers in a nice format, through your real Google Chrome; (4) everything documented, in code and docs, with the decisions; (5) from now on a package that is self-contained and transferable.
**Done:**
- `cli/mytor.py` + `ml tor start|stop|monitoring` + `docker/tor/compose.yaml` (inside the folder, port local-only, `${TOR_PORT:-9050}`) + section `tor` + three `docker.json` entries. `monitoring` = public IP with/without Tor (`check.torproject.org/api/ip`) and your script's curl (`--socks5-hostname`, 2xx/3xx = UP) for each `tor.monitor_urls`, with the honest warning that Tor exits are often refused.
- `ml copy-secrets` and the favorite `bankinter`: opens the login in Zen, workspace Z, copies `bankinterUsername;bankinterPassword`; **nothing typed, no automation**. `put_in_clipboard` was cut out of the Passwords code and is shared. I used `;` (your example) although your text said "commas".
- `tools/youtube_stats.py` (+ `requirements-youtube.txt`, favorite `youtube`): your own Chrome via Playwright's `channel="chrome"`, persistent profile outside the project (it holds Google cookies), parse by regular expressions over the visible text, up to N comments, boxed output with colours, Chrome always closed. Documented in `docs/youtube.md` including WHY Chrome, why no API and the limits (English Studio only, can break).
- **Self-containment:** the placeholder `{mylauncher}` in commands (`expand_placeholder`); every new entry uses it. `docs/portability.md` is the audit: what lives outside the folder and why (Keychain, Chrome profile, `.venv`, launchd, your scripts in `~/macOS/scripts`, hardcoded data paths in `conf/`), with proposals for you to decide.
- The tour test now also covers `tools/`; the tour has chapters 11b and 17.
**Tests:** Tor with fakes (start order, port wait, failures, monitoring verdicts), copy-secrets (values only in `pbcopy` stdin, names only in messages, fingerprint), the shipped bankinter entry (plain, no automation, `sh -n`), youtube parsing/rendering/run with fake pages (closes Chrome on every path).
**Not tested on a real Mac:** Docker/Tor, the clipboard flow, Zen and AeroSpace, Playwright, Chrome and the live Studio page.
**To apply:** unzip, `.venv/bin/python merge_conf.py` (adds the new settings, the tor entries, `bankinter`, `youtube`), `ml secret-set bankinterUsername`, `ml secret-set bankinterPassword`, `.venv/bin/pip install playwright`, `mlauto restart`.

## Step 20.23 (0.19.26) — portable paths, `scripts/` inside the folder, `ml export` / `ml import`

**You asked for:** the four proposals of `portability.md`.
**Done:**
- `cli/mypaths.py` + section `paths` (7 names) + `{paths.NAME}` in every list and setting; `{mylauncher}` for what is inside. Names may refer to each other; cycles/unknown names give a clear message. Reason: one block to edit on a new Mac instead of dozens of literals.
- `merge_conf.py` migration: old `~/macOS/...` literals become placeholders in all JSON files (`.bak`, idempotent, `--dry-run`); `paths.scripts` stays at the old folder until `ml adopt-scripts` (so nothing breaks in between).
- `extras/searx.sh` moved to `scripts/searx.sh`; `ml adopt-scripts` copies your other scripts in (copy only, never overwrite without `--force`). I do not have your `help.sh`/`maintain-mac.sh`, so this is how they get in.
- `cli/mypackage.py`: `ml export` / `ml import` (checklist with secret names only; zip-slip protection).
- `ml doctor` checks every `paths` entry.
**Tests:** paths (resolve, cycles, unknown, tree, loaders), migration, adopt-scripts, export/import (exclusions, no values, traversal, no overwrite), doctor line.
**Not tested on a real Mac:** everything that touches the real system (the copy and zip logic itself is tested with temporary folders).
**To apply:** unzip with `conf/*` excluded, `.venv/bin/python merge_conf.py`, `ml adopt-scripts`, `mlauto restart`.

## Step 20.24 (0.19.27) — the whole-Mac migration begins: repo cleanup guide, `inventory.sh`, safe `.gitignore`

**You asked for:** a complete, novice-proof migration of your Mac to a new one, documented in `docs/`; you answered my questions (same username, new SSH key, manifest instead of copies, `~/macOS` is a Syncthing folder, KeePassXC database and `claude/` outside git).
**Found in your public repo:** the root `.gitignore` is pytest's (`*`), so `git add .` skips every new file; the root README is pytest's; `.DS_Store` and `.stfolder` are tracked; `install.sh` is stale; duplicates (`maintain-mac.sh` x2, an older `mac-maintain`, two `searx.sh`); hard-coded `/Users/nmaximo7` in five places; Chrome missing from the Brewfile. No secrets found.
**Done:**
- `migration/gitignore.template`: DENY BY DEFAULT (`/*` + `!/folder/` allow-list + a safety net for `.env`, `*.kdbx`, keys, `.venv`, `*.bak`). Reason: simply deleting the `*` would publish `claude/` (OpenClaw) and `KeePassXC/` to a public repo. Tested on a clone of your repo with fake private folders.
- `migration/inventory.sh`: read-only report (machine, Homebrew vs Brewfile, apps, git state, stow state per package, dotfile names, ssh names, launch agents, secret NAMES, Syncthing folders, Ollama models, visible settings). Never writes except its report, never reads secrets. Tested with a fake HOME.
- `docs/migration.md`: Parts 0, 1, A (12 steps with What/Why/Do/Check/If it goes wrong/Undo) and B complete; Parts C-O outlined (DRAFT).
- Decisions recorded: stow with `--no-folding`; conflicts are MOVED to a dated backup, never deleted; never `stow --adopt`; Oh My Zsh with `KEEP_ZSHRC=yes`.
- Correction of my own advice: with a dotfiles repo do NOT run `ml adopt-scripts` (duplicate); `portability.md` says so.
**Not tested on a real Mac:** everything (brew, mas, defaults, launchctl, Syncthing).

## Step 20.25 (0.19.28) — your inventory analysed; two false alarms fixed; Espanso/Raycast cleanup steps

**You sent:** the first real `inventory.sh` report (466 lines), the Homebrew 7 error for `--describe`, and "I do not want Espanso / Raycast".
**Found in the report:** Part A worked (clean repo, everything stowed). Two false alarms were MY bugs: a new TOP-LEVEL file is ignored on purpose under deny-by-default (the check now uses `scripts/`), and `vs-code-extensions.txt` is in `.stow-local-ignore` (the script now honours it); the empty Syncthing folder is the default template. Real findings: the test clone `~/macOS/macOS-test` (Syncthing syncs it), Brewfile misses `python@3.13`/`python-tk@3.13` (mylauncher's setup needs them), `hugo`, `terminal-notifier` and others, `~/.git-credentials` (possible plain-text token), FileVault off, Time Machine on the same drive as the data, ~50 GB of Ollama models, `mflux` (uv tool) and OpenClaw outside the Brewfile, no `.stignore` while `.venv` folders are synced.
**Done:** `inventory.sh` fixed (+3 tests); `migration.md`: `--describe` fix (Homebrew 7), analysis table B5 (14 findings), steps B6.1-B6.7 (delete the clone, complete the Brewfile, Espanso agent/stow removal KEEPING the `.yml` files because mylauncher reads them as its snippet database, optional Raycast scripts, `.git-credentials`, commit, re-run the inventory), Part C-O outline updated.
**Not tested on a real Mac:** the B6 commands (launchctl, stow -D, brew).

## Step 20.26 (0.19.29) — SSH for git, btop package, Syncthing `.stignore`, after-brew list, OpenClaw procedure

**You asked for:** a way out of the `git push` failure after revoking your tokens; `btop` as a stow package; Ollama models documented; teach how to add `mflux` and OpenClaw; the best `.stignore`; FileVault on the new Mac (decisions recorded).
**Done:**
- `migration.md` Part B7 (7 steps): git over SSH (B7.1; the failure was the revoked token, not a mistake), `.gitignore` update (B7.2), btop package with `--no-folding` and only `btop.conf`/`themes` (B7.3; `btop.log` stays out), `.stignore` (B7.4), after-brew list (B7.5), OpenClaw procedure from OpenClaw's own docs (B7.6), commit + new inventory (B7.7).
- `migration/gitignore.template`: `!/btop/` and `*.log`. `migration/inventory.sh`: `btop` among the stow packages.
- `migration/stignore.template`: ignores `.venv`, caches, `.DS_Store`; `.git` and `/tools` left as commented decisions; never `(?d)`. Syntax checked against Syncthing's documentation.
- `migration/after-brew.list` + `after-brew.sh`: `uv-tool`, `ollama NAME GB`, `manual`; dry run by default, idempotent, refuses when the disk is too small, never runs a downloaded installer. Tested with fake `uv`/`ollama` programs.
**Honest limits:** the btop link behaviour when btop rewrites its config is unverified; what Syncthing does with already-synced ignored files is not spelled out in its docs (documented as "left where they are"); how `OpenClaw.app` was installed is unknown (I will ask in Part L). Nothing ran on a real Mac.

## Step 20.27 (0.19.30) — your answers of 1 December: mirrors, ChatGPT, OpenClaw rebuilt not restored

**You said:** the other Syncthing devices (MyWindows, archlinux) are mirrors and nobody edits there; ChatGPT goes in the Brewfile; no App Store apps; Ollama models only documented (no backup: models move fast); OpenClaw was installed with the curl installer, the CLI is newer than the Gateway after every update, and you proposed giving me the recipe to rebuild the skills and environments instead of restoring the old state.
**Decisions:** `.git` and `tools` stay synced (mirrors; they also keep the 2.9 GB `ggml-large-v3.bin`). OpenClaw is REBUILT, not restored: the state folder holds credentials, version differences make a restore fragile (OpenClaw's own docs warn about restoring older channel state), and the skills are already plain files that travel by Syncthing; only the `.venv`s, the program, the launch agent and the logins must be recreated. The old Mac, kept two weeks, is the backup; the archive commands stay documented as an emergency option.
**Done:** `inventory.sh` section 11 (OpenClaw: `type -a openclaw`, version, `~/.openclaw` NAMES and sizes only, each skill's recipe files and `.venv` Python; tested that no secret value or config content is printed); `after-brew.list` (Ollama lines are comments; no App Store/ChatGPT lines); `stignore.template` records the decision; `migration.md`: B7.6 rewritten (comparison table, plan for Part L, the update problem with sources), Part B8 (mirrors, ChatGPT cask with `--adopt`, read-only OpenClaw version diagnostics, new inventory) and the decisions list.
**Not done (waiting for the inventory FILE: only the screen text arrived):** the OpenClaw rebuild script and the exact recipe per skill.
**Sources for the OpenClaw part:** docs.openclaw.ai (installer, migrating, updates and rollbacks); a community page (not official) for the "separate copy in ~/.openclaw/bin" cause. Nothing here was run on your Mac.

## Step 20.28 (0.19.31) — incident: a browser profile in your local commits; OpenClaw twice

**You sent:** two inventory reports (10:26 and 13:10).
**Found:** `myPython/facebook-browser-profile/` (cookies and login sessions of a browser) was tracked by your local commits. Cause, MY design gap: deny-by-default protects only the top level; `myPython/` is allowed, and `git add -A` (steps A10, B6.6, B7.7) took everything inside. Very probably never published, because `origin` still pointed at https with a revoked token; B9.1 makes you prove it. Second finding: two OpenClaw programs (`~/.openclaw/bin` first in PATH because of the line I told you to add in A8; the npm one in `/opt/homebrew/bin` runs the Gateway).
**Done:** `migration/check-before-push.sh` (read-only; checks the staged files, every commit not yet pushed, optionally all tracked files; by name, size and content; prints file names and line numbers, never content; exit 1 = STOP; 10 tests incl. a real unpushed-profile repo and the soft-reset fix). `gitignore.template` section 5 (browser profiles, cookies, site storage, sqlite). `migration.md` Part B9 (B9.0-B9.5): proof, backup bundle, `reset --soft origin/main` + `rm --cached`, SSH switch, the published-case procedure, OpenClaw single install (`npm "openclaw"` in the Brewfile; B7.6 plan updated), the habit "run the checker before every commit and push", the leftover Espanso plist; A10/B6.6/B7.7 now call the checker.
**Honest limits:** a name/size/pattern check cannot prove a repository is clean; B9.1b (history purge) is only outlined, I will write exact commands if needed; the OpenClaw steps and the npm Brewfile line were not run on a real Mac.

## Step 20.29 (0.19.32) — the incident closed (documentation)

**What happened:** the profile was public (668 files, commit `a0e2871`). Done on your Mac with my steps: backup bundle, `git filter-repo` in a fresh clone, force-push after switching branch protection off and on, `reset --mixed` of `~/macOS`, ignore patterns, Dependabot PRs/branch removed, Push protection on. **Result of the check:** the profile contained no cookie database and Facebook opened logged out, so no web session was exposed. The leaked files stay reachable by their old commit IDs until GitHub Support purges them (optional; they only help when a credential cannot simply be revoked).
**Done:** `migration.md` B9.1b rewritten with the sequence that worked. **Still to do:** call `check-before-push.sh` from `maintain-mac.sh` (needs the file), clean the profile folder on the mirrors, OpenClaw single-install steps (B9.2) and the new inventory (B9.3).

## Step 20.30 (0.19.33) — OpenClaw: one launcher in front, updated to 2026.12.1; the inventory names the startup file

**What happened (your Mac, 2026-12-02):** the `PATH` line that put the OpenClaw.app launcher first was in `~/.zprofile` (not in the repository). Found with `grep` after two wrong guesses of mine (my first trace ran in a shell that already had the path; my first grep forgot `~/.zprofile`). Removed with a backup; then OpenClaw backup (639 MB, verified), `update --dry-run`, `openclaw update` to 2026.12.1; CLI and Gateway equal; `brew bundle check` satisfied after the update (it said "needs to be upgraded" before: not an error).
**Done:** `inventory.sh` section 11 lists the startup files that mention openclaw (file and line numbers only; test proves a token on such a line is never printed); `migration.md` B9.2 rewritten with the real sequence; `maintain-mac.sh` 1.2.0 (outside the zip: it lives in `~/macOS/scripts`) runs `check-before-push.sh`.
**Honest limits:** the OpenClaw commands are as your machine printed them; I have not run OpenClaw. An app update may rewrite the `~/.zprofile` line.

## Step 20.31 (0.19.34) — the OpenClaw rebuild kit

**You sent:** `pip freeze` of `daily-gospel` and `openclaw-feeds` (the same two packages: `feedparser==6.0.14`, `feedparser-sgmllib==2.1.0`); your own commit and push (done by hand: the checker did not run before it, it said OK afterwards); "forget the support ticket and the mirrors".
**Done:** `migration/openclaw-skills.list` (the recipe, one line per skill, Python version, `manual` reminders) and `migration/openclaw-rebuild.sh` (dry run by default; creates missing `.venv`/`node_modules`; never deletes, logs in or uses sudo; a broken `.venv` is reported, not touched; idempotent). 7 tests with a fake `python3.99`. `migration.md` Part B10 (4 steps with Check).
**Open question:** `openclaw-feeds` has both `.venv` and `venv` (B10.3).
**Not tested on a real Mac:** the script runs only against fakes here (no Homebrew Python 3.15 on the test machine).

## Step 20.32 (0.19.35) — Parts C to F written: old Mac last day, new Mac first boot, Xcode tools, Homebrew

**You said:** "start writing them". Your dry run of the rebuild kit passed (5 of 5 `ok (exists)`); the push went through the new checker.
**Done:** `migration.md` Part C (C1-C14: stop Docker/SearXNG, one full maintenance run, repository fully pushed, final inventory and `ml export` copies, last OpenClaw emergency backup, secrets only in the Keychain, the KeePassXC database and key file by hand, 2FA on the phone, Syncthing notes, personal files, app table, last Time Machine), Part D (D1-D9: Setup Assistant with "Not Now" for Migration Assistant, account name exactly `nmaximo7`, FileVault on with a paper recovery key, updates, the temporary name `macOS-new`, firewall), Part E (Xcode tools), Part F (Homebrew: installer downloaded and read, `brew shellenv` in `~/.zprofile`, `brew doctor`). The outline table keeps G-O.
**Things I found while writing and put in the guide:** `~/Documents/Passwords/passwords.kdbx` is in neither git nor Syncthing; the Keychain secrets do not travel; Documents/Desktop/Pictures are protected only by Time Machine (C11 asks for the sizes); `~/.zprofile` (the brew line) is not in the repository (F3).
**Honest limits:** nothing here was run on a Mac; macOS 27 is newer than what I can see, so a screen may differ (D says so); Homebrew's command and the PATH line were checked against docs.brew.sh. The FileVault wording comes from my knowledge of earlier macOS versions (Apple's page could not be fetched).

## Step 20.33 (0.19.36) — your answers on files, Obsidian, Deskflow; Parts G and H; a correction of my own

**You sent:** `du` of your home folders (Documents `0B`, Desktop 16K, Downloads 79M, Pictures 53M, Movies 12K, Music 194M); "the Obsidian vault is `~/macOS/docs`"; Deskflow is a client of `192.168.1.12` with TLS off; "continue as you see fit, advise me every time".
**Correction (mine):** C8 said the KeePassXC database is in neither git nor Syncthing. It is the stowed file `~/macOS/KeePassXC/Documents/Passwords/passwords.kdbx` (inventory: `[KeePassXC] linked=1`; that is also why `Documents` measures `0B`): not in git on purpose, but inside the Syncthing folder. C8 rewritten (still copy it to the external drive: a mirror is not a backup).
**Order fix:** the Brewfile is inside the repository, so the clone (Part G) comes BEFORE the Brewfile (Part H); the fixed order of the rest is kept.
**Done:** C11 completed (rsync of Desktop/Downloads/Pictures/Movies/Music, about 330 MB, dry run first); C12 rows for Obsidian and Deskflow; Part G (clone over HTTPS, `.stignore` that ignores `.git` ON THE NEW MAC ONLY, the overlap rule) and Part H (read the Brewfile, check, install, first start of each app with the permission dialogs, `after-brew.sh`); `after-brew.list` OpenClaw line now says brew + `openclaw-rebuild.sh`.
**Open decisions for you:** G3 (the new Mac ignores `.git`: recommended; alternative described) and H4 (do you use OpenClaw.app?).
**Not tested on a real Mac.**

## Step 20.34 (0.19.37) — Part I (stow) and stow-prepare.sh; OpenClaw.app cask; your answers

**You said:** accept that the new Mac ignores `.git`; you use the OpenClaw menu-bar app and do not remember how you installed it; Deskflow stays with TLS off (not to be raised again); the KeePassXC database copy on the external drive has the same SHA-256 as the original (checked); `xcode-select` on the old Mac says the tools are already installed (so E1 was a harmless test).
**Found:** Homebrew has an official cask `openclaw` that installs `OpenClaw.app` (formulae.brew.sh, 2026-12-03). KeePassXC's "safe saves" write a temporary file and rename it over the database, which would replace a link to a single file: hence the KeePassXC package is stowed as a FOLDER link (everything else `--no-folding`). My guess that `~/Documents/Passwords` is such a folder link on your Mac still waits for your three commands.
**Done:** `migration/stow-prepare.sh` (dry run by default; moves conflicting files and links to `~/stow-backup-DATE/` with a `MOVED.txt`, never deletes; a folder in the way of a file, a file in the way of a folder, or a parent link elsewhere are MANUAL and stop with exit 1; creates `~/.ssh` with mode 700; honours `.stow-local-ignore`; prints the stow commands to run, never runs stow; 9 tests); `migration.md` Part I (I1-I7: rehearsal on the old Mac, why KeePassXC differs, dry run, move, stow -n, stow, what stow does not do), B9.6 (OpenClaw.app in the Brewfile with `--adopt`, never `--force`), H4 rows (OpenClaw.app, Deskflow wording), decisions of 2026-12-03.
**Not tested on a real Mac:** stow itself (not available in the test container), `brew install --cask --adopt openclaw`.

## Step 20.35 (0.19.38) — a bug found by the rehearsal: stow-prepare.sh and folder links

**You ran** the I1 rehearsal on the old Mac: `already linked 13, to move 2` for `.config/ghostty/config` and `.config/aerospace/aerospace.toml`, and the KeePassXC commands (`~/Documents/Passwords` is a link to `../macOS/KeePassXC/Documents/Passwords`; both hashes equal: my KeePassXC assumption was right).
**Bug (mine):** on your old Mac `~/.config/ghostty` and `~/.config/aerospace` are FOLDER links into the repository, so the files inside look like real files. The script classified them as "real file, identical" and, with `--run`, would have moved them through the link, i.e. moved the repository's own files into a backup. Caught by the dry run, nothing was changed.
**Fix:** a folder link into the repository now counts as "already linked" (and if it leads to a different file it is MANUAL); `move_away` refuses any non-link whose real path is inside the repository (second, independent protection). Two regression tests reproduce the exact situation. The guide (I1) records the incident and says `--run` is never used on the old Mac.
**Lesson for the next scripts:** every script that moves files gets a dry-run rehearsal on a Mac whose real state I have seen.

## Step 20.36 — 2026-12-04 — the `.zshrc` OpenClaw line, and Part J

**Problem found in your pasted `.zshrc`:** OpenClaw had written `export PATH=".../.openclaw/bin:$PATH"` as line 1 of `~/macOS/zsh/.zshrc` (so also in the repository), putting its own launcher ahead of the npm `openclaw` the Gateway runs. **Fix:** line removed; `/opt/homebrew/bin` and `/opt/homebrew/sbin` are listed before `$path`, so Homebrew wins even if OpenClaw adds the line again. Verified by you: `type -a openclaw` lists `/opt/homebrew/bin/openclaw` first, no errors, repository already committed.
**Correction (mine):** Part I7 said that Oh My Zsh errors appear until Part J. Wrong: the `.zshrc` loads it only if the folder exists; only the plugin aliases are missing. Fixed.
**New:** Part J (J1 to J5), Oh My Zsh with `KEEP_ZSHRC=yes RUNZSH=no CHSH=no`, installer downloaded and read first. The outline now starts at Part K.
**Untested here:** zsh syntax and the installer run (no zsh and no Mac in my container); that is why J1 to J5 each have a Check.

## Step 20.37 — 2026-12-04 — Part K (the new SSH key)

You ran J1 on the old Mac by mistake of mine: Part J did not say "new Mac only". Now Parts J and K start with **Only on the NEW Mac**. **New:** Part K (K1 to K7): new ed25519 key with passphrase, Keychain, public key to GitHub, remote switched to SSH, old key retired only in Part O. The old private key is never copied. The outline now starts at Part L.

## Step 20.38 — 2026-12-04 — Part L (Syncthing, the database, the app logins)

**New:** Part L (L1 to L9). The new Mac accepts `macOS dotfiles` as **Receive Only** (it cannot send changes during the overlap; the button *Revert Local Changes* is never clicked because it deletes), pointing at the existing clone; the old Mac only adds a device (no file edited). KeePassXC is linked with stow after the folder arrives and checked with `shasum`. The folders of `MacDatosMaster` are **not shared yet** (decision: the drive is one object; Part O). Permissions and Login Items listed. The outline now starts at Part M.
**Untested here:** all Syncthing screens are described from its documentation, not from your Mac; wording of buttons may differ slightly.

## Step 20.39 — 2026-12-04 — Part M (mylauncher, secrets, login agents)

You ran L1 on the **old** Mac (you have no second Mac yet): the result is right for the old Mac (it has `claude`, `docs`... and the template's `.git` line is commented, the mirror decision). Parts D to M are for migration day; nothing has to be done on the old Mac for them.
**New:** Part M (M1 to M7): Python check, `setup.sh`, the permission, the eight secrets typed again with a hidden prompt (never on the command line), `ml doctor`, the login agents read first and started one by one (the exact `launchctl` lines need the labels inside your `.plist` files: M6 asks for the list), a restart check. The outline now holds N and O.

## Step 20.40 — 2026-12-04 — Part N (the rehearsal in a macOS virtual machine)

Your `ls ~/Library/LaunchAgent` failed only because of a missing final **s** (`LaunchAgents`); nothing was wrong. **New:** Part N (N1 to N8): Tart VM from a clean image, a spare clone, the guide followed inside it, five safety rules (no real logins, no Syncthing, no real secrets, no push, user is `admin`), notes brought out, VM and test key deleted, and an honest list of what a VM cannot prove. **Untested:** Tart commands come from two web articles (2026-12-04), not from a run; the tap/image names may differ today, hence the "check first" lines. The outline now holds only Part O.

## Step 20.41 — 2026-12-04 — Part O; the guide is complete; the rehearsal is dropped

**Decision (yours):** no rehearsal. `brew info cirruslabs/cli/tart` said the tap was not added (not that it is deprecated); you judged it not worth it. Part N stays as optional text, marked NOT done. **New:** Part O (O1 to O7): four rules for a first run without rehearsal, inventory comparison, "does it work" checklist, switch Syncthing from Receive Only to Send & Receive (old Mac paused first), mirrors and `MacDatosMaster` folders handed to the new Mac, the two weeks, what to do before the old Mac is erased, loose ends. The outline became a map of all parts. **Untested:** everything in D to O is written without a second Mac.

## Step 20.42 — 2026-12-05 — throw-away containers: kasm, tor-browser, gimp, ubuntu, hollywood

**You asked for:** start/stop of Kasm Desktop (with a notification giving user `kasm_user` and password `password`), Kasm Tor Browser, Kasm GIMP, an Ubuntu 26.10 shell and Hollywood, all **removed** when stopped. **Done:** `cli/mycontainers.py`, `ml container start|stop NAME`, ten rows in `docker.json` (`docker kasm start`...). `--rm` + fixed name at start; `docker stop` + `docker rm -f` + a check at stop. **Two deliberate differences, explained in `docker.md` section 12:** the Kasm ones run in the background (`-d`) instead of `-it`, and they listen only on `127.0.0.1` (the plain `-p 6901:6901` would offer a shell desktop with the password `password` to your whole Wi-Fi); each has its own port (6901, 6902, 6903). **To apply:** unzip, `.venv/bin/python merge_conf.py` (adds the ten rows), `mlauto restart`. **Untested on a real Mac:** the images and their Apple-silicon support, the notification.

## Step 20.43 — 2026-12-06 — kasm: an image with an Apple-silicon build

`docker kasm start` failed with *no matching manifest for linux/arm64*: `kasmweb/desktop:1.18.0` is amd64 only. Kasm's own image list (docs.kasm.com, custom-images page) marks `kasmweb/ubuntu-noble-desktop:1.19.0`, `tor-browser:1.19.0` and `gimp:1.19.0` as ARM64, so `kasm` now uses the first. **Untested on your Mac** (the list is documentation, not a run); the other two images are the ones you gave me and are marked ARM64 there.

## Step 20.44 — 2026-12-06 — `docker delete containers`, and the stop that said "still there"

**Bug (mine):** `docker kasm stop` ended with *ml-kasm is still there*: Docker deletes a `--rm` container a moment after it stops and the check ran at once. Now it waits up to 15 s (test with a container that lingers). **New:** `docker delete containers` / `ml container delete-all` removes every container (running or not) and nothing else; it names what it removed. The access text now says **https, not http** (with http Zen shows *connection reset*). **Python crash dialogs (13:25 to 13:29):** four SIGSEGV reports of Homebrew Python **3.15** started by a Python in Ghostty; the launcher's `.venv` is 3.13, so it is not mylauncher; reports moved to `~/ips-moved`. Not investigated further: nothing crashes now.

## Step 20.45 — 2026-12-08 — the AI commands through OpenRouter, and `llm.md`

**You asked for:** `explain_openrouter`, `deep_study_openrouter`, `describe_image_openrouter` (like the Ollama ones but with OpenRouter, using your `openrouter.py`), and one markdown with everything about these commands. **Done:** `cli/myopenrouter.py`; the three launcher words (also with dashes) and `ml explain-openrouter | deep-study-openrouter | describe-image-openrouter`; a new `openrouter` section in `myconfiguration.json` (model, vision_model, timeout_seconds, max_tokens, temperature, retries, prompts_file, keychain_*); catalog and help pages; `docs/llm.md` (both engines, GUI and CLI, prompts, settings, API setup, errors, picture memory). **A decision you should know:** `openrouter.py` itself is NOT imported: it needs `requests` and `keyring`, which mylauncher's `.venv` does not have, and you asked for everything to be self-contained; `myopenrouter.py` follows its behaviour with the standard library and reads the same Keychain item (`justtothepoint-toolkit` / `OPENROUTER_API_KEY`). The same `prompts.json` serves both engines. **To apply:** unzip, `.venv/bin/python merge_conf.py` (adds the `openrouter` section), `mlauto restart`, then `ml secret-set OPENROUTER_API_KEY` if the key is not in the Keychain yet. **Untested:** the real OpenRouter (no account here): a fake server tests everything else.

## Step 20.46 — 2026-12-09 — `prayer`: review the text and the pictures before posting

**You asked for:** a launcher/CLI word `prayer` with `prayer website`, `prayer facebook`, `prayer create` and `prayer image prompt1 prompt2 prompt3`; `prayer.md`; a non-destructive process where you choose the pictures by hand.
**Done:** `cli/myrevise.py` (pure helpers) + `cmd_prayer` in `mylauncher.py`; launcher rows (`prayer_items`, a prefix row, catalog entry); `prayer_website` / `prayer_facebook` removed from the shipped favorites (`merge_conf.py` removes them from YOUR file only if untouched); `docs/prayer.md` section 0; `tests/test_prayer.py`.
**Choices I made (tell me if you want them different):** (1) the one file that decides is `DATE-prayer-revised.md`, written once and never overwritten; the posting commands use its text and the pictures named in it. (2) `prayer image` never switches pictures for you: you edit the picture lines (I print the exact line to change). (3) In the launcher the prompts are separated by `|`; in the terminal they are separate quoted arguments. (4) `prayer create --refresh` MOVES old files to `old/DATE-HHMMSS/` instead of deleting. (5) the website title/description still come from the model once, from the reading, not from your edits.
**Untested here:** the real image model, VS Code opening, the clipboard and the upload were never run on a Mac (fakes in the tests).

## Step 20.47 — 2026-12-10 — one prompt per `prayer image`; favorites as words of their own; antigravity, openclaw

**You asked for:** (1) `prayer image "prompt"` with ONE prompt at a time; (2) `bankinter`, `facebook`, `gmail` typed alone (not `favorites ...`), Facebook and Gmail opening Zen in workspace Z, and the end of the bankinter password being cut; (3) `antigravity` and `openclaw` launching the apps in workspaces G and V.
**Done:** (1) `prayer image` takes one prompt (quotes optional), makes `THEME_nNewVersion` with n = 1, 2, 3, 4... at each call (a counter, not "replaces picture n"); the list shows the prompt beside each new picture; the three-prompt form and the `|` are gone. (2)-(3) a new favorites field **`"direct": true`** makes a favorite a word of its own (`ExecEntry.direct`, `build_direct_items`, rows in `build_items`); five shipped favorites use it; `merge_conf.py` adds the new rows and the flag on your `bankinter` row. `ml copy-secrets --lengths` prints how many characters each secret has.
**The cut password — honest answer:** I could not find a bug in the code (the secret is read whole, joined with `;` and copied whole; tests check it). The likely cause is the login page's first box having a maximum length when you paste `user;password` into it; `secrets.md` section 9 says how to check, with `--lengths`.
**Choices I made (tell me if you want them different):** facebook and gmail only OPEN the page (no credentials copied); the Gmail address is quoted because an unquoted `#` starts a comment in zsh; the app names `Antigravity` and `OpenClaw` are my best guess and are **untested** (check `/Applications`, see `use_gui.md`); only these five favorites are direct (add the flag to others if you want).

## Step 20.48 — 2026-12-11 — the shortcuts window; antigravity = Gemini.app

**You asked for:** (1) `antigravity` fixed (`open -a Gemini`, workspace G); (2) a big shortcuts window, like Niri's, organised by categories (AeroSpace, launcher, functions, scripts), staying until Esc, all configured in a file with sections, shortcut and description_action.
**Done:** (1) the favorite now runs `open -a Gemini`; `merge_conf.py` corrects YOUR row only when it still says exactly `open -a Antigravity`. (2) `ml shortcuts` / the word `shortcuts`: `conf/shortcuts.json` (sections → `shortcut` + `description_action`), `cli/myshortcuts.py` (data), `app/myshortcuts_app.py` (the window, a separate program), settings `shortcuts.file/columns/screen_percent`, `docs/shortcuts.md`.
**Choices I made (tell me if you want them different):** (a) the window is a separate program, so it cannot disturb the Cmd+D hotkey; (b) `"auto": "aerospace"` and `"auto": "functions"` list the REAL bindings of your `aerospace.toml` and the functions of your `.zsh_functions` by themselves, because I cannot see them; the other rows (launcher, prayer, scripts) are written by me from what the program knows: edit them; (c) no new global hotkey: docs/shortcuts.md section 4 shows one AeroSpace line (`alt-shift-slash`) if you want a key; (d) your existing `shortcuts.json` is never overwritten.
**Untested:** the window on a real Mac. This machine has no tkinter, so the tests run the drawing code against a stand-in for Tk (it catches typos and wrong calls, not how it looks) and the data/command parts for real.

## Step 20.49 — 2026-12-12 — `myollama`: your Espanso prompts on your document; your real AeroSpace keys in the shortcuts window

**You asked for:** (1) in the shortcuts window `Alt + T` = Go to workspace T (Terminal), `Alt + O` (Obsidian) and so on; (2) `myollama prompt` (e.g. `;pmath`, `;pglm`) that runs the prompts of `prompt.yml` and `prompt2.yml` over `/Users/nmaximo7/document.txt` with Ollama.
**Done:** (1) the AeroSpace section now has your nine workspaces with app names (T Ghostty, O Obsidian, Z Zen, C VS Code, D Deskflow, F Finder, G Gemini, S Safari, V OpenClaw), service mode, and `humanize` writes your multi-command bindings in words. (2) `ml myollama TRIGGER` (`--list`, `--show`, `--file`, `--model`), launcher word `myollama`, `cli/myprompt.py`, settings `myollama.document/files/model/num_ctx`, `docs/myollama.md`, `tests/test_myollama.py`.
**Choices I made:** the `;` may be left out in a terminal (zsh cuts an unquoted `;`); prompt before document; only the two named files are read; snippets with Espanso variables are listed as "not usable"; `num_ctx` is off (0) unless you raise it. I also corrected my earlier advice on the float rule: an `[[on-window-detected]]` table cannot sit next to your inline list (shortcuts.md).
**Untested:** your real `prompt.yml` (I never saw it; I assumed the standard `matches` / `trigger` / `replace`), a real Ollama run, the window on a Mac, `open -a OpenClaw`, the float-rule line.

## Step 20.50 — 2026-12-12 — app names in the shortcuts window; answer saved; edit in workspace C; floating shortcuts window

**You asked for:** (1) `Go to workspace T (Ghostty)`, `... Z (Zen)`, `... C (VSCode)`; (2) `myollama` also saves the answer in `~/documentResponse.txt`; (3) `edit` goes to workspace C; (4) the shortcuts window floating (or its own workspace).
**Why (1) was still wrong:** your `shortcuts.json` is yours and is never overwritten, so my new rows never reached it; the list comes from your `aerospace.toml` (`auto`). Now the names are added by the program: setting `shortcuts.workspace_apps` (shipped: T Ghostty, O Obsidian, Z Zen, C VSCode, D Deskflow, F Finder, G Gemini, S Safari, V OpenClaw), applied to `workspace X` and `move-node-to-workspace X`, also in rows you wrote yourself.
**Done:** (2) `myprompt.save_response`, setting `myollama.response`; (3) `edit.workspace` (`"C"`), done in `edit_file` before the editor opens, only if AeroSpace is on; (4) the window runs `aerospace layout floating` on itself 0.4 s after it opens (`shortcuts.float`), no change to `aerospace.toml`. I chose floating, not a new workspace: a workspace would also need a rule in your toml.
**Untested:** all of (3) and (4) on a real Mac (fakes in the tests); `aerospace layout floating` acts on the focused window, so if focus is late the wrong window could float: press Alt+Shift+; F to undo.

## Step 20.51 — 2026-12-12 — `ml quotes create` and `ml quotes add`

**You asked for:** two commands from your `content_quotes.py`: create quotes, and add a quote to `~/macOS/docs/assets/fortunes` in the format `%` / text / `    -- Anonymous`.
**Done:** `cli/myquotes.py` (a port of your choosing rules, reading ONLY your fortunes file), `ml quotes create [PAGE.md]` (writes nothing), `ml quotes add "QUOTE" [--author NAME]` (appends; Anonymous by default; `text -- Author` also works; refuses duplicates), launcher word `quotes`, settings `quotes.fortunes/site_folder/count/topic`, `docs/quotes.md`, `tests/test_quotes.py`.
**Choices I made (tell me if you want them different):** (1) the names are `quotes create` / `quotes add` (one group, like `prayer`), not `create quotes` / `add quote`; (2) `create` takes the article as an argument (without one: general quotes); (3) it is self-contained: no online sources, no `quotes-library`, no system `fortune`, no `.env`, no Rich (your script stays as it is); (4) `site_folder` defaults to the path in your script's docstring; (5) `add` creates the file if missing and, if `quotes.fortunes` is a folder, writes to a file `mine` in it.
**Untested:** your real fortunes file (I never saw it) and a real Mac run.

## Step 20.52 — 2026-12-13 — documentation audit: testing, environment, roadmap, docstrings

**You asked for:** a double check that all documentation is up to date for you and for me (where the project is going), every module/class/method/function documented with purpose, parameters, returns, exceptions, side effects and examples, and the testing and `.env` documented.
**Done:** new pages `roadmap.md` (state, map of the code, what is unproven on your Mac, direction, checklist for a new session), `testing.md`, `environment.md` (settings vs Keychain vs `.env` vs environment variables, every variable the code reads), `docstrings.md` (the format); the 1066 test methods got a one-line description; `tests/test_docstrings.py` fails on any NEW undocumented function and keeps `tests/docstring_baseline.txt` (what is still to write) shrinking; README status and stale numbers fixed.
**Result:** every module, class, function and method of `cli/`, `app/`, `extras/`, `tools/` and `merge_conf.py` now has a docstring (220 were missing; the baseline file is empty and the test keeps it that way): purpose, Args, Returns, Raises, side effects, examples where they are pure. In `tests/`, every test method has a one-line description and every test class and `setUp` a description built from its own tests.
**Follow-up (2026-12-14):** the remaining ~367 helpers and fakes in `tests/` now have docstrings too (written by helper agents, code checked identical by an AST comparison). Things they noticed in the tests, not changed: `support.good_config` creates a temp folder per call and never removes it; `FakeKeychain` ignores the service name and treats every non-add `security` command as a read; `test_app_logic.py` has a `unittest.main()` block in the middle of the file, so running that file directly runs only the classes above it; `test_containers.FakeDocker.slow/lingering` are never read.
**Remaining honesty:** Some source docstrings were written from reading the code, not from running it on a Mac: where the behaviour is macOS-only they say so. I also noticed: `myimage.get_key` and `myopenrouter.get_key` are the same code, and `mycontainers.default_run` / `mytor.default_run` too (candidates to share one function); `BUILT` in `myversion.py` was stale (now 2026-12-13). Pages written at 0.19.48 were not re-read line by line: the tests prove they are complete (every command, setting and file is listed), not that every sentence is still true.

## Step 20.53 — 2026-12-14 — same content as 20.52, new name (and how to run the tests on your Mac)

You pointed out that the updated zip had the same name as the previous one. **Step 20.53 (0.19.56) = Step 20.52 + the docstrings of the test helpers.** No behaviour changed. From now on a changed zip always gets a new step number. How to run the tests on the Mac: `docs/testing.md` section 2 (`cd ~/macOS/mylauncher && .venv/bin/python -m unittest discover -s tests`; the last line must say `OK`).

## Step 20.54 — 2026-12-15 — your first test run on the Mac: the guard, two fixed tests, a safe runner

**What you found:** running `python -m unittest discover` on the Mac (a) asked you several times for passwords, (b) showed about 14 `F` (failures) and (c) ended with a Tk abort: `-[NSApplication macOSVersion]: unrecognized selector` (the process died, so the failure messages were lost).
**Cause of (a), found and fixed:** two of my tests ran the REAL `security` command: `test_secret_notify...test_secret_set_saves_in_the_keychain...` (its second `secret-set NEWKEY` was outside the mock: it ran `security add-generic-password -U -s justtothepoint-toolkit -a NEWKEY -w`, which asks for a password twice) and `test_openrouter...test_the_commands_run_with_a_fake_opener` (a real `security find-generic-password` read). On Linux `security` does not exist, so nothing showed. **Possible leftover on your Mac:** a Keychain item `NEWKEY` in service `justtothepoint-toolkit`, holding whatever you typed (check and delete: `security find-generic-password -s justtothepoint-toolkit -a NEWKEY` / `security delete-generic-password -s justtothepoint-toolkit -a NEWKEY`). The password you typed was never printed or stored by the tests anywhere else. Other real commands may also have run on your Mac during that run (clipboard via `pbcopy`, notifications...): the clipboard may have been overwritten.
**Fix:** the guard in `tests/support.py` (no test can run `security`, `pbcopy`, `osascript`, `open`, `docker`... for real, any OS), `tests/test_guard.py`, both tests corrected, and `tests/run_on_mac.py` (one process per test file, no stdin, report in `~/mylauncher-test-report.txt`).
**Not solved yet (b) and (c):** I cannot see which tests failed (the abort hid them) nor why Tk aborted. Hypothesis for (c): Tk 9.1 from Homebrew aborts at `tk.Tk()` when macOS already has a plain `NSApplication` object created earlier in the same process (by PyObjC code run for real in an earlier test); the per-file runner will show which file. Next step: run `tests/run_on_mac.py` and send me `~/mylauncher-test-report.txt`.

## Step 20.55 — 2026-12-15 — the first safe run on the Mac: what it showed

**Report received:** 35 files, 1203 tests, 7 files not OK, `test_shortcuts` crashed Python (Tk 9.1 + real PyObjC), windows flashing on screen. No password was asked (Step 20.54 worked); the `NEWKEY` Keychain item was deleted by you.
**Fixed:** real AppKit/Quartz/objc blocked in tests (causes the flashing and, very probably, the crash); `mflux*` programs blocked; tests no longer read your `conf/` (3 tests) or your real AeroSpace (1 test) or real mflux (1 test); inventory tests run with a minimal PATH. Not verified on a Mac: send the new report. Unknown still: the 4 `test_migration` failures (messages were cut); a real Tk 9.1 crash, if it persists, will show in the report.

## Step 20.56 — 2026-12-15 — second safe run: 1 crash left, 3 inventory tests

**Report:** 33 of 35 files OK. Left: `test_migration` (3 failures) and `test_shortcuts` (Python crash, code -5, only that file).
**Causes found:** (1) your shell exports `DOTFILES` (your real `~/macOS`), so `inventory.sh` inspected your real repository instead of the test's fake home; the tests now run it with a clean environment (`clean_env()` in `tests/test_migration.py`: minimal PATH, no DOTFILES/STOW_PACKAGES). (2) In `test_shortcuts` the Esc key destroyed the real Tk root and the next `tk.Tk()` of the file killed Python (Tk 9.1 on macOS); the test now only checks that Esc CALLS `root.destroy()`. Not verified on a Mac. The remaining screen flashing is the real Tk windows the window tests open (they need a real screen); run the tests when you are not working.

## Step 20.57 — 2026-12-15 — third safe run: 34 of 35 files OK, one crash left

**Report:** only `test_shortcuts` still ended with a crash (code -5), although each of its tests passes alone: they crash only together. So the cause is a second real Tk window in the same process.
**Fix (not verified on a Mac):** `myshortcuts_app.show()` got a `front=` parameter (like the other code, the tests pass a do-nothing instead of the real `lift` / `-topmost` / `focus_force`); the tests switch the float timer off; the 3 `Window` tests share ONE Tk root (created once, destroyed once) instead of creating a new one per test. If it still crashes, the next step is to run that file test by test.

## Step 20.58 — 2026-12-16 — `document.txt` to iterate on, two pictures, `prayer image` without a prompt

**You asked for:** (2) the results of Ollama and of `prayer create` go to `~/document.txt` so you can iterate on them; (3) only two pictures, posted on the website and Facebook; (4) `prayer image` with no prompt takes it from `~/document.txt`, with the gospel of the day in it.
**Your three answers:** `prayer create` writes the whole revised prayer (it already contains the reflection and the Gospel reading, the layout of your example); the `myollama` answer REPLACES `document.txt`; `prayer image` uses the text itself (no extra Ollama call).
**Done:** `myprompt.save_response` keeps the replaced text in `~/document.previous.txt` (one step back) and is used by `myollama` and `prayer create`; `myrevise.prompt_from_document` (cleans, cuts at 1500 characters); `gospel.image_count` 3 → 2 and `myollama.response` → `~/document.txt` (shipped values; `merge_conf.py` takes them over in your conf); a launcher row "One new picture from ~/document.txt".
**Safety found on the way:** the new tests could have overwritten the REAL `~/document.txt` of the Mac running them, so `support.good_config` and the prayer tests now point `myollama.document/response` at a temporary folder (and a test checks it).
**Decisions and honest limits:** one step back only (a second `myollama` run loses the very first text; copy it if you care). A long prose text as a picture prompt gives a weaker picture; a typed prompt still wins. Not tried on your Mac: the picture quality from the document, and the real posting with two pictures.

## Step 20.59 — 2026-12-17 — the portable app `MyLauncher` (builder, not yet run on a Mac)

**You asked for:** a Mac app that is easy to install, moves between machines, and carries everything inside (documentation, configuration, source code), self-documented and very robust; size does not matter.
**Your three answers:** scope = mylauncher + your `~/macOS` kit; Python = bundled, no Homebrew; data = next to the app in one folder.
**Done:** `appbuild/build_app.py` (+ `build_app.sh`) builds on your Mac the folder `MyLauncher/`: `MyLauncher.app` (double-click menu), `bin/mlbox` (check, repair, install, start/stop, backup, kit, update, where, docs), a private Python, the libraries (installed offline from `wheels/`), the whole project, your `data/` (conf, backups, logs; never touched by an update), a snapshot of `~/macOS` (without the password database `*.kdbx`, `.venv`, caches, `Backups.backupdb`) and a `MANIFEST.sha256`. Guide: `docs/app.md`.
**Decisions:** the builder refuses to overwrite a previous build; `update` copies each part next to the old one and then swaps (no rsync needed); the kit is only restored into an empty or missing folder; the tool is called `mlbox` because your alias `mlapp` already exists.
**Not verified on a Mac:** everything real (uv Python with tkinter, arm64 wheels for PyObjC/pynput, the double-click menu, Gatekeeper, launchctl with the private Python, build time and size). Tested on Linux with a fake Python: 30 tests (`test_appbuild.py`). See `docs/app.md` section 9.

## Step 20.60 — 2026-12-18 — the app verified once on your Mac; `create image` with two rows; `prayer website/facebook` never make anything; installer guide

**Verified on your Mac:** the build (8 stages, nothing left uncopied), the full `mlbox check` (195 checksums, `ml doctor`), the double-click menu (*Check everything*, exit 0). Still unproven: moving the folder to ANOTHER Mac.
**You asked for:** (1) a more complete README and a separate guide for the installer; (2) `create image` with two options (no prompt = `~/document.txt`, or a prompt), which makes `prayer image` unnecessary; (3) `prayer website` / `prayer facebook` must never create anything: they recreated the whole prayer and pictures when run again.
**Done:** (1) README section "The portable app" and the new `docs/app-options.md` (create, zip, install, refresh after changing dotfiles, every option of the builder and of `mlbox`). (2) `ml create-image` with no words uses the text of `myollama.document`; the launcher word `create image` alone shows two rows; `prayer image` is no longer in the launcher or the shortcut list. (3) `prayer website` and `prayer facebook` only read: if the prayer, the pictures or the revised document of today are missing they stop with "run `ml prayer create` first" and write nothing; only `prayer create` makes things.
**Decisions and honest limits:** the older terminal command `ml prayer image` still works (removing it would break its tests and the NewVersion report); `create image` saves in `create_image.folder`, not in the prayer folder, so to use a picture in the prayer you copy it there and edit the picture line of the revised document. A previous `prayer website` used to make a missing revised document silently; now it refuses. Not tried on your Mac: all of it (the tests ran on Linux).

## Step 20.61 — 2026-12-20 — `check links` / `ml check-links` (the links of a page of your website)

**You asked for:** a new command `check_links` using your `content_links.py` code, to check the links of your website.
**Done:** `ml check-links [PAGE] [--hide-ok] [--toolkit FOLDER]` and the launcher word `check links [PAGE]` (also `check-links`). They start your myPython toolkit (`paths.mypython`, default `~/macOS/myPython`) with its own `.venv`: `content_creation.py --only links [PAGE]`, run inside the toolkit folder so its imports work; the exit code is the toolkit's. Guide: `docs/check-links.md`.
**Decisions:** (1) mylauncher does not contain a copy of `content_links.py`: it needs `content_urls.py`, `myconfig.py` and the toolkit's `.env`, which I have not seen, and a copy would drift from your toolkit; (2) `content_creation.py --only links` is used because it already finds "the page you edited last"; (3) one page at a time, like `check_links(page)`.
**Not verified:** never run against your real toolkit (my tests use a fake one). 5 new tests (`test_checklinks.py`), 1266 in all.

## Step 20.62 — 2026-12-20 — `check website` / `ml check-website` (ALL links and images + the live home page)

**You asked for:** a check of ALL links and images of the site on your local Hugo server (192.168.1.46:1313, from the toolkit configuration), no polite pauses (it is local), plus one check that https://justtothepoint.com answers, with the result in the terminal AND in a `check-website.md`.
**Done:** `extras/check_website.py`, started by `ml check-website` with the toolkit's own `.venv` python inside the toolkit folder. For every page in `HUGO_ROOT/content` (drafts skipped and listed) it runs your `check_links` and `check_images`, reads their lines, and prints one line per page plus the problems. Report: `~/check-website.md` (verdict READY / NOT READY, summary table, broken links and images grouped by target so a broken footer link is ONE row, unverifiable links, image remarks, crashed checks, drafts, what to do). Live site: one request, OK = 2xx, HTML, real size and a real `<title>` (not nginx / 502 / 404). Exit codes: 0 ready, 1 not ready, 2 wrong use, 130 Ctrl+C. `--section` / `--limit` runs are PARTIAL and are never called "READY". Guide: `docs/check-website.md`.
**Decisions:** (1) no copy of your modules, they are imported from the toolkit; (2) no pauses; (3) the typo `justtothepont.com` was read as `justtothepoint.com` (`--online-url` changes it); (4) external links still go to the internet through your toolkit, once per page.
**Not verified:** never run against your real toolkit (I have not seen `content_urls.py`); the report is read from your Rich output by pattern (if a format differs the report says so). 20 new tests (`test_checkwebsite.py`).

## Step 20.63 — 2026-12-21 — `check-website` also checks the content (front matter, duplicates, Hugo build, extras, squirrelscan)

**You asked for:** (1) front matter of every article well formatted with every field; (2) no duplicated pages; (3) Hugo's build exits successfully; (4) anything else useful; and what squirrelscan can do.
**Done:** new `extras/site_content.py` (standard library only) used by `check_website.py`. (1) Required: keywords, language (en/es), title, author, date (YYYY-MM-DD), categories (list), featured_image, weight (whole number), description; optional: firstarticle. Missing/empty/badly written = error (blocks); too long title, short/long description, few keywords, a future date (Hugo does not build it) = warning. YAML mistakes (no front matter, never closed, TOML, repeated key, unclosed quote, tab) = error. (2) Two files at the same address, or names differing only in case = error; same title or description = warning. (3) `hugo` builds into a temporary folder (deleted afterwards; cache and resources there too) in whole-site runs: exit code 0 and no ERROR lines and index.html present = OK; sitemap.xml/404.html missing and WARN lines are warnings. No hugo installed = said as NOT CHECKED, it does not block. (4) sitemap.xml and robots.txt of the live site (warnings). `--squirrel [--squirrel-pages N]` runs the squirrelscan audit of the Hugo server and saves its Markdown next to the report. Options: `--no-frontmatter --no-build --hugo PATH --squirrel --squirrel-pages`.
**Decisions:** I did NOT import your `content_frontmatter.py`: it asks Ollama for a proposal (slow, different answer each time) and does not validate; my reader follows the same field list and rules (title <= 80, description 150-300 asked, I only warn outside 50-320). Partial runs (`--section`, `--limit`) do not build. Squirrel's output is not parsed (I do not know its Markdown layout): only its exit code and the file are reported.
**Not verified:** never run against your real site, real `hugo` or real `squirrel` (tests use fakes); `HUGO_RESOURCEDIR`/`--cacheDir` to keep the build out of your site folder is from memory of Hugo's options. 15 new tests.

## Step 20.64 — 2026-12-22 — a full manual for every `ml` command (`ml COMMAND -h`)

**You asked for:** `ml check-website -h` (and every command) with all options explained extensively, with the matching option in the launcher, and a bare `ml prayer` that helps instead of a one-line error.
**Done:** `cli/myclihelp.py` + six `cli/mymanual_*.py` (48 commands, every option and word): description, per-option explanation with a "Launcher window:" line, examples, exit codes, what it touches, what it needs, documents. `ml -h` groups the commands by topic. Errors (missing action, unknown option, bad choice) print the error and the command's manual, exit 2. Program name is now `ml` in usage lines. Guide: `docs/cli-help.md`.
**Guard:** `tests/test_clihelp.py` (13 tests): every command and option documented with a launcher line, no text for a missing option, every example parses with the real parser, every `docs/...` named exists, `-h` works for all commands.
**Not verified:** the texts come from the code and docs, never checked on your Mac; exit codes of a few commands were not read line by line (those say less).

## Step 20.65 — 2026-12-24 — `obsidian` (open a note in Obsidian, add a link or a note) and the Temporal folder

**You asked for:** `obsidian todo` / `obsidian agenda` opening the document in Obsidian on its workspace (Alt + O), the names and paths in a configuration file, a folder `docs/Temporal` for the reports, the shared `document` and the pictures, and `obsidian addLink` / `obsidian addText`.
**Done:** `cli/myobsidian.py`, `ml obsidian [NAME | addLink URL [TITLE] | addText TEXT]` (options `--list --dry-run --no-switch --open`), launcher rows `obsidian ...` (they run in the background), `conf/obsidian.json` + `defaults/obsidian.json` (nine documents), manual (`ml obsidian -h`), `docs/obsidian.md`. New defaults: `myollama.document` / `myollama.response` = `docs/Temporal/document.md`, `check_website.report` = `docs/Temporal/check-website.md` (squirrel next to it), `create_image.folder` = `docs/Temporal/images` (your answer: pictures only there). `merge_conf.py` copies obsidian.json when missing and replaces the three old values.
**Decisions:** (1) JSON (your answer), named `obsidian.json` not `obsidian.conf`; (2) the shared document is `document.md`, because Obsidian cannot open `.txt` (one setting to revert); (3) opening uses `open obsidian://open?path=...` after a best-effort `aerospace workspace O`; the file must be in a vault; (4) addLink/addText only append and create the file when missing, the same URL is never added twice; (5) your list had `Daily Tasks, Basic recipes.md` with a comma: I read them as two documents (`daily`, `recipes`) in `docs/Agenda`.
**Not verified:** nothing ran against real Obsidian, AeroSpace or `open`; your old `~/document.txt` and `~/Pictures/mylauncher` pictures stay where they are; an Espanso snippet mentioning `~/document.txt` (not seen) needs the new path.

## Step 20.66 — 2026-12-24 — heavy images: check-website lists them, `ml shrink-images` lightens them, squirrel's 200 KB warning is left out

**You asked for:** (1) check-website also checks image sizes (squirrel: 6 images above 1.0 MB) and the images are reduced; (2) compression done locally on the Mac, in the synchronised folder; (3) maximum quality, and if quality would drop noticeably, do not do it; (4) squirrel's "image-file-size-warn: 229 images exceed 200 KB" must not show.
**Done:** `ml check-website` has a new check and report section "Heavy images" (files above `--image-limit-mb`, default 1.0, in static/assets/content; a warning, never blocks). New `ml shrink-images [PATH...] [--apply]` (`extras/shrink_images.py`, Pillow of your toolkit): best quality first, accepted only under the limit and with PSNR >= 40 dB, otherwise the file is left alone and the reason printed; looks only unless `--apply`; originals copied to `docs/Temporal/originals` first; launcher word `shrink images` (row 1 looks, row 2 does). squirrel's report no longer contains the `image-file-size-warn` lines (the report says how many were left out).
**Decisions:** (1) PNG only lossless, no conversion (file names and links stay); (2) dimensions never change; (3) the weight check is a warning, not a blocker; (4) 40 dB as the "no visible loss" line, adjustable with `--min-psnr`.
**Not verified:** never run on your images; the exact Markdown format of squirrel's report was not seen (the filter removes lines naming the rule, and a heading's section); some of your 6 files may be left alone if only visible loss could shrink them.

## Step 20.67 — 2026-12-26 — fix: the squirrel filter of Step 20.66 left the lists behind

**Found when:** you sent a real squirrel report (0.0.199). Its findings are `<details>` blocks with a list inside; the 20.66 filter removed only the summary line and the table row and would have left 85 + 229 orphan list items under the 1 MB rule.
**Fixed:** `hide_squirrel_rules` now removes the table row and the whole `<details>…</details>` block (and the blank line after it). Checked on your real report: 670 lines removed, no `image-file-size-warn` left, the 1 MB rule intact, every `<details>` closed. New test with the real layout.

## Step 20.68 — 2026-12-27 — fix: `ml shrink-images` (and check-website, check-links) printed nothing

**Found when:** `ml shrink-images; echo "exit code: $?"` printed only `exit code: 0`.
**Cause:** the launcher hands every command a runner that CAPTURES what the child prints (right for `pbcopy` or `open`). These three commands printed their report into that capture, so it was thrown away.
**Fixed:** new `live_runner` in `cli/mylauncher.py`: the three commands start the helper script so that it writes straight to the terminal; a runner injected by a test is kept. Test: `tests/test_liveoutput.py`.
**Not verified:** on your Mac; run `ml shrink-images` again and paste what it prints.

## Step 20.69 — 2026-12-27 — `ml fix-alt`: real alt texts with your Ollama vision model

**You asked for:** squirrelscan found pictures with no alt text (code/hugo3, selfhelp/oral-hygiene, selfhelp/personal-hygiene) and 20 alt texts equal to the file name; "missing alt text with Ollama".
**Done:** `cli/myfixalt.py`, `ml fix-alt [WORD...] [--apply] [--list] [--limit N] [--max-chars] [--language] [--model] [--root] [--report] [--backup] [--cache]`, launcher word `fix alt` (3 rows), manual, catalog, docs/fix-alt.md, tests/test_fixalt.py.
**Decisions:** (1) preview first, `--apply` only after you read before/after; (2) descriptions are cached so `--apply` does not ask the model again; (3) pages are backed up to `shrink_images.backup` before rewriting; (4) code blocks and front matter are skipped; (5) the model is `ollama.vision_model`, else `ollama.model` (it must understand pictures).
**Not verified:** never run with your real Ollama model or your real pages; the quality of the sentences depends on your model.

## Step 20.70 — 2026-12-28 — fix-alt: shorter sentences, `--only`, other sites left out

**Found when:** your first `ml fix-alt --limit 3`: 1208 pictures in 519 pages (most are `![Image](…)`), and sentences cut in the middle ("…depicting a glowing celestial"), because the model wrote long ones and the cut was at 125 characters. Pictures on other sites (treblo.com) were listed and counted.
**Fixed:** the prompt asks for at most 15 words and says not to copy a screenshot's text; endings like "with a" are removed; `--only missing,name,generic` chooses the problems (launcher rows use `missing,name`); pictures on other sites are not listed; each description shows its time.

## Step 20.71 — 2026-12-29 — fix-alt: fewer false alarms, quieter output, Spanish twin folders, prompt version in the cache

**Found when:** your `ml fix-alt --only missing,name --limit 3` (314 pictures): the list printed every waiting picture; "Cauchy Integral Formula" or "Google Calculator" were flagged because they match the file name once spaces are removed; two descriptions came from the old, longer prompt (kept in the cache); `content/selfhelpes/…` pages would get English texts.
**Fixed:** an alt text is flagged only if it is empty, EXACTLY the file name (any capitals), ends with an image extension, is a word with underscores, or is generic (`Image`); only described pictures are printed (the rest is counted, the report has everything); the cache key carries a prompt version; a top folder `Xes` next to `X` counts as Spanish.

## Step 20.72 — 2026-12-29 — fix-alt: `--only short` replaces every alt text of 3 words or fewer

**You asked for:** the descriptions are perfect and the old alt texts are empty or rubbish, so change ALL of them except those with more than three words.
**Done:** `--only short` (and `--short-words N`): any alt of N words or fewer is replaced, plus every other weak kind; longer alt texts are kept. The launcher rows (`fix alt`) use it. The tests prove an alt of 4+ words is never listed.
**Not verified:** on your site (how many pictures it finds: run `ml fix-alt --only short --list`).

## Step 20.73 — 2026-12-29 — fix-alt: a stopped run keeps its descriptions

**Found when:** preparing the full run (2634 pictures): the cache was written only at the end, so Ctrl+C (or a crash) would have lost every description, although the docs said the run continues from the cache.
**Fixed:** the cache is saved every 10 new descriptions and on Ctrl+C ("Stopped by you ... run the same command again"). Test: `test_a_stopped_run_keeps_what_it_already_described`.

## Step 20.74 — 2026-12-30 — squirrel filter extended: tutorial false positives stop cluttering the report

**You asked for:** "extend the squirrel filter so the tutorial false positives stop cluttering the report".
**Done:** `IGNORED_SQUIRREL_RULES` now has 19 rules (placeholder-content, unrendered-markup, keyword-stuffing, terminology-consistency, url-length, slug-convention, image-optimization-needed, markdown-response, answer-blocks, figure-sources, word-count, dom-total-nodes, internal-links-too-many, token-weight-*, enterkeyhint, csp-missing, x-frame-options-missing + the old image-file-size-warn); table rows are now matched exactly (`| rule |`), so a rule with a similar name is never removed; `--squirrel-show-all` keeps everything. On your 600-page report of 26 Dec: 7185 -> 5038 lines, details blocks balanced, no ignored rule left.
**Kept visible on purpose:** aria-roles, info-disclosure (they can hide real problems), typography and spelling-mix (a fixer is planned), label-content-name-mismatch, form-labels, color-contrast.
**Not verified:** on a fresh report from squirrel; the format is the one seen in your two reports.

## Step 20.75 — 2026-12-31 — `ml fix-front-matter`: keywords, language and weight with your Ollama model

**You asked for:** squirrel / check-website reported 177 front matter errors (keywords, language, weight missing); "send Ollama EVERY page" for keywords and language (your old keywords are bad), weight a random number up to 1000, fix all missing fields.
**Done:** `cli/myfixfm.py`, `ml fix-front-matter [WORD...] [--apply] [--list] [--limit] [--only] [--max-keywords] [--weight-max] [--model] [--root] [--report] [--backup] [--cache]`, launcher word `fix front` (3 rows), manual, catalog, docs/fix-front-matter.md, tests/test_fixfm.py. `site_root` and `safe_write` are now shared with fix-alt.
**Decisions:** (1) preview first; `--apply` only after you read before/after; (2) language is asked for EVERY page and replaces a wrong one (`th` becomes en or es); (3) weight only when missing or empty, derived from the page path so preview = apply; (4) the cache is keyed by the page text, saved every 10 answers and on Ctrl+C; (5) other fields are never touched.
**Not done:** `featured_image` and `description` (nothing honest to put there). **Not verified:** on your pages and model.

## Step 20.76 — 2026-12-31 — menu pages (`_index.md`) get keywords from the titles of their section

**What you saw:** in the 3-page test `content/_index.md` failed ("the answer has no keywords"): a menu page has no text, so the model had nothing to describe. About 25 `_index.md` pages were in the same situation.
**Done:** `add_section_titles` in `cli/myfixfm.py`: a page with less than 300 characters of text gets, in the question to the model, the titles of the pages in its folder and of the `_index.md`/`index.md` of the folders just below (at most 40). The home page therefore sees the section titles, not 1400 pages. Long pages are asked exactly as before, so answers already in the cache stay valid.
**Not verified:** on your real site; the keywords for menu pages are only as good as your titles.

## Step 20.77 — 2026-12-31 — `ml fix-description`: a description for pages that have none or a repeated one

**You asked for:** "Yes, start with ml fix-description" (the first idea of the website guide).
**Done:** `cli/myfixdesc.py`, `ml fix-description [WORD...] [--apply] [--list] [--limit] [--only missing,duplicate,short,long] [--model] [--root] [--report] [--backup] [--cache] [--toolkit]`, launcher word `fix description` (3 rows), manual, catalog, help group, docs/fix-description.md, tests/test_fixdesc.py (28 tests).
**Decisions:** (1) default pages are `missing` and `duplicate` only; `short` and `long` must be asked for, so a good description is never overwritten; (2) in a group of equal descriptions the first page in path order keeps its text; (3) 120–155 characters in the page's language, cut at a sentence or word if over 160; (4) two pages never get the same new text (so exact twin pages end up in the report instead of becoming new duplicates); (5) only the `description` line changes, backups and cache as in the other fixers.
**Not verified:** on your real site and model; the quality of the descriptions.

## Step 20.78 — 2027-01-01 — false alarms out of the link list; a default `featured_image`

**You asked for:** (1) the report should not count formulas and tutorial placeholders as broken links; (2) default `featured_image: /maths/images/multiverseai.jpg` for pages that have none.
**Done:** (1) `false_alarm_reason` in `extras/check_website.py`: a 404 whose target is not an address but a formula (`R−1`, `x^2`, `z_{i+1}`, `\begin{...}`, one letter, a number) and an address that exists only in a tutorial (localhost, private IPs, `.lan`/`.local`, host without a dot, `your-...`, `$VAR`, `{id}`) are moved to a "False alarms left out" section, not counted, and do not block READY; `--show-false-alarms` counts them again. On your report of 31 December that is about 33 of the 43 different items (about 10 stay). Missing pages, missing anchors and dead sites stay. (2) `ml fix-front-matter --only featured_image [--default-image PATH] --apply` fills only missing or empty `featured_image`, no model; refuses when the picture file is not under `static/`.
**Not verified:** on your real site. The filter was tested on the 43 addresses of your report (by hand) and with fake pages.
