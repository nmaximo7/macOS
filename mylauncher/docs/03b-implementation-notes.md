# 3b. Implementation notes (per-step history)

> The old `03-implementation.md`, kept unchanged below. It is organised **by development step** (what was added when and why). For a *guided tour* of the code, file by file, read `03-implementation.md` instead.


## Architecture
```
 app/  window + hotkey ──calls──▶  cli/mylauncher.py  ──▶  myconfig / myapps / mysearch / myactions
                                              ▲ also usable by hand: ml search obs
```
The **engine is the CLI**. The window will be a thin layer launching `mylauncher.py search "<text>" --json` per keystroke
and `run --id <id> --yes` on Enter. Benefits: the engine is testable without a screen, you can understand it in a terminal first,
and the GUI toolkit can be changed without touching the logic.

## Files in `app/` (step 2)
- **mylauncher_app.py**: entry point. Reads the config (through `cli/myconfig.py`, the one thing it imports from `cli/`), creates the hidden tkinter root, starts the hotkey, runs `mainloop`. `--show`, `--hotkey-test`.
- **myengine.py**: `Engine.search(text)` and `Engine.run(item_id)` start `cli/mylauncher.py ... --json` as a subprocess (`sys.executable`, 15 s timeout) and parse the JSON. Note: the CLI exits 1 for "no match" but still prints JSON, so stdout is read whatever the exit code. Text is passed after `--` so that typing `-x` cannot be read as an option.
- **mystate.py**: no tkinter: `LauncherState` (results, completion, selected index, wrap-around `move`, `tab_text`).
- **mywindow.py**: `LauncherWindow` draws the state: Entry + Listbox + status label; key bindings; `show/hide/toggle`; `bring_to_front` (osascript trick). Confirmation for items with `confirm` is asked here with a message box, then `run --id ... --yes`.
- **myhotkey.py**: `normalise` (pynput key → "command"/"d"), `HotkeyMatcher` (tracks held modifiers, fires once when the key is pressed with EXACTLY the right modifiers; no pynput inside), `HotkeyListener` (lazy `import pynput`, connects `keyboard.Listener` to the matcher), plus the diagnostics `permission_report` and `watch_keys`. We do not use pynput's `GlobalHotKeys`: on a real Mac `--hotkey-test` printed nothing on a real Mac although `--keys` showed the keys arriving.
- **myautostart.py** (+ wrapper `mylauncher-autostart`): `build_plist` (a dictionary: Label, ProgramArguments with absolute paths, RunAtLoad, Aqua session only, KeepAlive on crash only, PYTHONUNBUFFERED, log paths), class `Autostart` (install/uninstall/restart/status/logs; `launchctl` runner, home and user id are injectable, `dry_run`). Uses `launchctl bootstrap/bootout/print/kickstart gui/<uid>`: the modern commands, not the deprecated `load/unload`. Writing the plist with `plistlib` (standard library) avoids hand-written XML.
- **mymenubar.py**: `MenuBar` (see above) and `load_appkit`.
- **mylauncher-app**: bash wrapper that prefers `.venv/bin/python`.

### Threads: the tricky bit
`pynput` calls our function in ITS thread; tkinter must only be touched from the main thread. So the callback only does `queue.put("toggle")`, and the main thread runs `root.after(100, poll)` repeatedly, emptying the queue and calling `window.toggle()`. Cost: up to 100 ms delay, invisible to a human.

### Per keystroke
`StringVar.trace_add("write")` → `refresh()` → `Engine.search` (a new Python process, ~50 ms) → `state.set_answer` → redraw. Slow by design? No: it is deliberately the simplest thing; step 3+ may keep one engine process alive if it ever feels slow.

## Step 4 in one page

### The new vocabulary: kinds of items
`Item.kind` is one of `app`, `command`, **`prefix`** (a hint that needs more text: `yt`, `kill`; Enter completes it instead of running it),
**`quicklink`** (a web search that is ready to open) and **`kill`** (a running app). `Item.complete` is what Tab writes (`"yt "`, `"kill ghostty"`); when empty, the title in lower case.

### Three modes of `_search` (cli/mylauncher.py)
The FIRST word you typed decides: (1) it is a quicklink keyword **and** there is a space → one result, built dynamically (`build_url`), score 200;
(2) it is the kill word → the apps running now (`mykill.running_apps`, which runs `ps`), ranked on their bare names, then titled "Kill X";
(3) otherwise the normal ranking over commands, hints and apps. `split_prefix` (mysearch.py) is the little function that separates "first word" from "the rest".
Dynamic items exist only for the text that created them, so the window passes the text back: `run --id link:yt --text "yt lofi"`.

### Most used first
`myhistory.History` keeps `{id: count}` in a JSON file; `rank(..., bonus=f)` adds `f(item)` to the score of items that already match.
`f` = `min(count * boost_per_use, max_boost)` with `max_boost < 20`, the gap between two kinds of match, so history can only reorder equals (and the empty search). `cmd_run` records an item only after a real, successful run (not `--dry-run`, not a hint).

### kill, step by step (myactions.kill_app)
quit via `osascript ... to quit` (fallback `kill -TERM` if macOS refuses) → poll `ps -p` every 0.25 s up to `grace` → if still alive: `auto_force` → `kill -KILL`; else return `needs_force=True`.
The window shows the question and calls `run --force`, which skips the polite part. `RunOptions` carries `force/grace/auto_force/sleep`; `sleep` is injectable so tests never wait.
Why not detect "not responding"? macOS offers no public way to ask; "did not quit in time" is the honest signal, and a save dialog looks the same, hence the confirmation.

### The menu bar (app/mymenubar.py)
PyObjC calls Apple's AppKit: `NSStatusBar.statusItemWithLength_` makes the icon, `NSMenu`/`NSMenuItem` the drop-down, and a tiny `NSObject` subclass receives the click (`chosen_` = Objective-C selector `chosen:`).
The click does not touch tkinter: it calls `on_choice("toggle"|"quit")` which puts the word in the same queue the hotkey uses. AppKit is imported inside `start()` and injectable, so the tests use a fake; the real one is only exercised on your Mac. Errors are caught by the app: no icon, everything else runs.

### Why `ConfigError` moved to mytypes.py
`myconfig` now reads `quicklinks.json` through `myquicklinks`, and both raise `ConfigError`. Putting it in the file everyone imports avoids a circular import. `from myconfig import ConfigError` still works.

## Step 5 in one page

### Espanso snippets (cli/myexpander.py)
`load_snippets(folder)` walks the folder (`os.walk`, skipping dot-folders), loads every `.yml`/`.yaml` with PyYAML's **safe** loader (the C version, `CSafeLoader`, when available), and `parse_matches` turns the `matches` list into `Snippet(trigger, text, label, source)`.
It never raises: a broken file goes to `scan.problems`, entries needing Espanso (`vars`, `form`, `{{`, regex) are counted in `scan.skipped`, repeated triggers in `scan.duplicates` (first file wins), a missing PyYAML sets `scan.missing_yaml`.
Pure functions take the parsed data, and `load_snippets(loader=...)` accepts any text→data function, so most tests need no YAML at all (they use `json.loads`, since JSON is valid YAML).
PyYAML is the **only** dependency of `cli/`, and it is optional: without it the launcher works and `doctor` says snippets are off. That is why `cli/ml` prefers `.venv/bin/python`.

### In the search
`build_snippet_items` makes `Item(kind="snippet", title=<trigger>, subtitle=<one-line preview>, target=<full text>, action="copy_snippet", complete=<trigger>)`.
`subtitle` is a new `Item` field: shown by the window after the title but never matched, which is what keeps a long text from matching everything you type. Snippets are added to the candidates only when the query is not empty, and `run --id` also looks among them, so a snippet can be run without `--text`.
The folder is scanned on every search (every key press is a new process). With a few dozen small files that is milliseconds; if it ever feels slow, a cache keyed on file modification times is the natural exercise.

### The action (myactions.copy_snippet)
`pbcopy` receives the text on **standard input**: `runner(["pbcopy"], input_text=text)`. `default_runner` sends it as UTF-8 and sets `LANG=en_US.UTF-8` for that command, because when launchd starts us there is no locale and `pbcopy` would garble accents and emoji (a real-process test checks it with `cat` and `env`).
Then `osascript -e 'display notification "..." with title "mylauncher" subtitle "..."'`; the text is cut to 120 characters and quotes/backslashes are escaped (`applescript_quote`). A failing notification never fails the action: the clipboard already has the text.

### Executable bits
Files copied by hand lose their `x` flag. `doctor` checks the three wrappers with `os.access(path, os.X_OK)` and prints the exact `chmod`; the aliases use `bash script`, which needs no flag.

## Step 6 in one page
**Engine.** `detect_mode(config, query)` returns `(mode, n)`: `run`, `kill`, `quicklink`, `snippets` or `normal`, and how many leading characters are the recognised command; `search --json` now includes `mode` and `highlight`, and every item has `icon`, `badge` (defaults per kind in `mytypes.DEFAULT_ICONS/KIND_LABELS`) and `subtitle`. `run` ranks only the `app` items, filtered by what follows; `;` shows one row per group (`build_group_items`, `myexpander.describe_groups`); with `group_length` or more characters it shows the snippets starting with the text. These long lists use `search.max_browse_results` instead of `max_results`; the window scrolls (`LauncherState.top`, `visible`).

**Browser.** `open_url` builds the command from `browser.command` (`{url}` replaced) and falls back to `open <url>` if the program is missing or fails; still http(s) only. It is `RunOptions.browser_command`.

**Step 11.** `QuartzTap` (myhotkey.py) is the default listener: `CGEventTapCreate` with a keyDown|keyUp mask on its own thread and run loop, calling `HotkeyListener.intercept`; when macOS disables the tap it is re-enabled at once. pynput remains only for `--keys`. `mysecret.py`: `split_notes` pulls `NAME.private_notes` blocks out before the normal parse; `set_notes` rewrites them; `vault_text`. `mylauncher.py`: `read_with_stars`, `cmd_secret_set` (value / echo modes), `cmd_secret_notes`, `cmd_crash`. `myactions.weather` runs `curl` through the runner.

**Hotkey.** pynput only *listens*, so the key also reached Ghostty. `HotkeyListener(swallow=True)` passes `darwin_intercept` to pynput: our `intercept(event_type, event)` sees each key event first and returns `None` for the hotkey (and its key-up and autorepeats). It calls `matcher.trigger()`, the same once-per-press guard the normal callbacks use, so a press is never counted twice. Any exception lets the event through (a bug must never take the keyboard away); an old pynput without the argument falls back to listening only (`swallowing` is False and is printed).

**Window.** `mychrome.py` talks to the Cocoa window with PyObjC: hides the title and the three buttons, transparent title bar, movable by background, floating level, background colour. Not `overrideredirect`: borderless windows cannot get keyboard focus on macOS. `mywidgets.py`: `CommandInput` (a one-line `tk.Text`; a *tag* colours the recognised command) and `ResultList` (rows of labels). `mytheme.py`: colours/fonts/`shorten`/`row_texts`. Styling is retried at the next show if it failed; `window.style: "standard"` skips it.

## Step 7 in one page: help, detail view, report
**cli/myhelp.py** turns your own files into *rows* (`Row(uid, title, subtitle, detail, target)`): one `LOADERS` function per topic (`alias_rows`, `function_rows`, `aerospace_rows`, `espanso_rows`, `skill_rows`, `keys_rows`, `script_rows`, `system_rows`, `launcher_rows`), each returning `(rows, problem)`; an empty topic becomes a "⚠️ Nothing to show" row that says why. `parse_alias_output` reads `zsh -ic alias` (including zsh's `'\''` quoting), `function_blocks` finds `name() {` ... balanced `}` with the `#` comment above it, `clean_shell_text` strips `echo "..."`, `printf` and colour codes from `help.sh` sections. Rows become `Item(kind="help", action="copy_snippet", target=..., detail=...)`; Enter in the engine copies `target` (reusing the snippet action). The window opens `detail` first.
`detect_mode` has a new mode `help`; its highlight includes the topic (`help zsh_alias` is all painted). Rows are ranked by title and by a longer `keywords` text (subtitle + start of detail) **without** fuzzy matching, because "letters in order" matches almost anything inside a long text. With nothing to filter by, our own order is kept (topics as listed, bindings as in the file).
**Cache** (`CACHED = aliases, system`): `zsh -ic` loads your whole `.zshrc`, too slow per keystroke, so rows are saved in `help-cache.json` (atomic write, damaged file ignored) for `help.cache_seconds`; `--refresh` bypasses it. Files are read every time (fast).
**Window**: `mywidgets.DetailView` (read-only `tk.Text`) replaces the list while `LauncherWindow.detail_item` is set. Enter → open; Enter again → engine `run` (copy); Esc → back; typing, `hide()` and `show()` close it; ↑↓ scroll it.
**`ml report`** (`cmd_report`): Python and its real file, package versions (`importlib.metadata`), the doctor output (captured with `redirect_stdout`), `launchctl print`, the last 25 lines of each log. It works even when the configuration is broken.
New tests: `tests/test_help.py` (FakeRunner gained `outputs={command_tuple: stdout}`).

## Step 8 in one page: edit and execute
**cli/myedit.py** reads `conf/edit.json` (`EditEntry(name, description, emoji, path)`; `split_description` takes the name from the words before the first comma; `parse_text_field` is shared with execute). `expand(entry)` turns a path into `(label, Path)` pairs: a plain path stays (the row says "Missing" if absent), a path with wildcards is globbed (`glob.glob(..., recursive=True)`, sorted, dot-files skipped, `SKILL.md` labelled with its folder). The globbing happens on every search, so new files show up at once. `build_edit_items` makes `Item(kind="edit", action="edit_file")`.
**cli/myexecute.py** reads `conf/execute.json` (`ExecEntry`) and builds the two zsh scripts: `background_script` = `( [ -f F ] && . F; COMMAND\n)`, `code=$?`, a notification through `osascript`, `exit "$code"`; `terminal_script` = the same, then prints the exit code and waits with `read`. The command goes inside a *sub-shell* so an `exit` in it cannot skip the notification, and its closing `)` is on its own line so a `# comment` at the end of the command cannot swallow it. The name in the notification passes through `plain()` (quotes, `$`, backslash and backticks removed) so it cannot break out of the quotes. Items: `kind="execute"`, action `execute_terminal` or `execute_background`.
**cli/myactions.py**: `edit_file` (editor command with `{path}`, fallback `open -t`, checks the file exists), `execute_background` (`default_spawn`: `Popen(start_new_session=True)` with the output in a log file; we never wait for the script), `execute_terminal` (`execute.terminal_command` with `{command}` replaced; falls back to background). `RunOptions` carries `editor_command, shell, source_files, terminal_command, log_dir, execute_notify, spawn`; `spawn` is injected in tests (`main(..., spawn=)`).
**Why no `-i`**: an interactive shell loads the whole `.zshrc` (slow, may print banners, and defines the aliases the owner wanted to avoid). `-l` gives the PATH; the functions come from the `source` files.
**Tab**: every row sets `complete` to `<word> <name>` (also the `help` rows), otherwise Tab would replace the word with the first row's title.
Modes: `detect_mode` knows `edit` and `execute`; five words (`run`, `kill`, `help`, `edit`, `execute`) must differ and are reserved against quicklink keywords. Tests: `tests/test_edit_execute.py`.

## Step 10b in one page: restarting for real
- `cli/mypower.py`: `other_instances` (`pgrep -f mylauncher_app.py` minus ourselves and our parent), `power_script` (polite quit of every app in parallel, `sleep grace`, `kill -KILL` of the survivors, THEN the System Events command), the 2-minute marker file (`already_asked` / `mark_asked`).
- The script is started with `spawn` (new session): killing the apps must not kill the script. The launcher window (our parent) is excluded from the list on purpose: killing it would take the engine, and the script, with it (launchd cleans a job's process group).
- `app/myinstance.py`: `flock` on `app.lock`, one copy at a time. `app/mypoweroff.py`: PyObjC observer of `NSWorkspaceWillPowerOffNotification`; the app then calls `os._exit(0)`. `protect_from_closing(..., may_quit)`: the Apple-event quit of 9j is accepted when the observer fired or the marker file is fresh.

## Step 10 in one page: AeroSpace workspaces, reboot, screenshots
- `cli/myaerospace.py` (new, ~100 lines, no side effects): `read_rules(toml)` keeps the `[[on-window-detected]]` rules that contain `move-node-to-workspace X` (app-id or name regex); `bundle_id(app)` reads `Info.plist`; `workspace_for` = your `aerospace.workspaces` first, then app-id, then name; `find_command` looks in PATH and the Homebrew places (a program started at login has a short PATH).
- `open_app` (in `myactions.py`): `aerospace workspace X`, THEN `open`; every failure of the AeroSpace part is a note in the message, never a failed launch.
- `reboot` = `shutdown` with `restart`. Both are `commands` of the configuration (`COMMAND_ACTIONS` lists the allowed actions).
- `screenshot_full` / `screenshot_region`: one shell script (`screenshot_script`) started in the BACKGROUND with the same `spawn` as `execute` (choosing a region takes as long as the user needs, the engine must not wait). It calls macOS `screencapture` (`-T n` waits so the launcher window is gone; `-i -s` is the mouse selection), then notifies. Tested by really running the script with a fake `screencapture`.
- `help screenshot` (`myhelp.screenshot_rows`): the macOS shortcuts as a fixed list, plus the two launcher commands.

## Step 9 in one page: secrets, notifications, toast
- `cli/mysecret.py`: parses a dotenv file (`export`, quotes, trailing comments, comment above = description), masks values, builds the rows (`secret:NAME`, an "all" row, warnings), creates the file with `os.open(..., 0o600)`.
- `cli/mynotify.py`: one place that knows how to notify (`resolve`, `argv`, `send` returning `(ok, detail)`, `script_line` for background scripts). Failures are reported in the result message instead of being swallowed.
- `copy_secret` copies with `pbcopy`, then spawns `sleep N; compare the SHA-256 of the clipboard; empty it` (the value is never in a command line; the fingerprint is). `run --json` hides `target`/`detail` of secret items.
- `app/mytoast.py`: a borderless topmost Toplevel closed by `root.after`; shown after actions of kinds in `TOAST_KINDS`.
- Keychain: `mysecret.keychain_get` runs `security find-generic-password -s SERVICE -a NAME -w` (nothing to install; compatible with `keyring`); `ml secret-set` uses `security add-generic-password -U ... -w` so the value is typed hidden and never on a command line.
- Copies are verified with `pbpaste` and logged (`copy.log`); the window hides before the engine runs (`Window._run_selected`); command words rank first when 2+ letters start them.
- New words `secret`, `keep_secret` (all seven command words must differ), `ml notify-test`, doctor lines.

## Files in `cli/` (dependency order)
- **mykill.py**: `running_apps` (parses `ps`), `alive`, `applescript_quote`. **myquicklinks.py**: `Quicklink`, `build_url`, `load_quicklinks`. **myhistory.py**: `History`. **myexpander.py**: `Snippet`, `Scan`, `find_yaml_files`, `yaml_loader`, `parse_matches`, `load_snippets`, `preview`.
- **mytypes.py**: `ConfigError` and two dataclasses. `Item(id, title, kind, action, target, keywords, confirm)` is anything selectable
  (ids: `app:<Name>`, `cmd:<id>`). `Match(item, score)`. Both have `to_dict()` for JSON.
- **myconfig.py**: `find_config_path` (explicit > `MYLAUNCHER_CONF` > default), `load_config` (read + JSON errors with line number),
  `parse_config` (validates every value; helpers `_section`, `_check`, `_text_list`; raises `ConfigError` naming the setting).
  Returns an immutable-style `Config` with `CommandDef`s. Valid command actions come from `myactions.COMMAND_ACTIONS`, so one list rules both.
- **myapps.py**: `find_apps(folders, exclude)` → sorted `(name, path)`. Not recursive, ignores files named `x.app`, skips missing folders, first folder wins.
- **mysearch.py**: `normalize` (lowercase, strip accents via `unicodedata` NFD, collapse spaces), `score_text` (the five rules, constants `SCORE_*`),
  `rank` (best score over title and keywords, sort by −score, command before app, title), `complete` (lowercase title of best match, or the text typed).
- **myactions.py**: `ACTIONS` registry name → function; `open_app` runs `open <path>`; `shutdown` runs
  `osascript -e 'tell application "System Events" to shut down'`. Every function receives a **runner** (default: `subprocess.run`),
  so tests inject a fake and nothing real happens. `dry_run` prints the command with `shlex.join`. Commands are lists, never shell strings: no quoting bugs or injection.
- **mylauncher.py**: `argparse` with sub-commands; `build_items` (commands first, then apps, "Run <Name>"); `main(argv, runner, ask)` so tests inject runner and keyboard.
- **ml**: two-line bash wrapper.

- **Step 8 files:** `cli/myedit.py`, `cli/myexecute.py`, `conf/edit.json`, `conf/execute.json`, `tests/test_edit_execute.py`.
- **Step 7 files:** `cli/myhelp.py`, `tests/test_help.py`, `docs/05-troubleshooting.md`.
- **Step 6 files:** `app/mychrome.py`, `app/mytheme.py`, `app/mywidgets.py`, `tests/test_browse.py`.

## Adding a command (the pattern for later steps)
1. Write `def restart(item, runner, dry_run)` in `myactions.py` and register it in `ACTIONS`; add the name to `COMMAND_ACTIONS`.
2. Add an entry to `commands` in the JSON.
3. Add a test in `tests/test_actions.py`. No other file changes.

## Tests (`tests/`)
`support.py` has helpers (`TempDirCase`, `FakeRunner`, `good_config`). Fake apps are empty folders named `X.app`. about 290 tests, run by unittest and pytest. `test_app_logic.py` needs no screen; `test_window.py` opens a REAL tkinter window and is skipped when tkinter or a screen is missing (it runs on your Mac).
The shipped JSON is tested too, so a typo in it fails the suite.

## Decisions
Standard library only; JSON (not YAML/TOML) because it reads and writes with no dependency and the GUI can reuse it;
confirmation is in the engine, not the window, so no front end can skip it by accident.

## Step 14
- `cli/mycatalog.py`: `Entry(word, summary, launcher, cli, text, section)`; `entries(config)`, `words(config)`. `myhelp.launcher_rows` and `parse_help_query` use it.
- `cli/mynews.py`: `load_feeds`, `parse_feed` (ElementTree; RSS/Atom), `fetch_category` (ThreadPoolExecutor, fetcher injected), `dedupe`, cache (`read_cache/save_cache/is_fresh/refresh/get`), `select`, `split_query`. Launcher: `news_items` (cache only), action `news_refresh` (RunOptions `news_*`), CLI `cmd_news`. The window keeps the answer of `news_refresh` on screen.
- `cli/mytimer.timer_script(..., volume, speak, system_volume)`; `app/mytimerdisplay.py`: `TimerDisplay` (logic, tested with fakes) + `ClockPanel` / `ConfettiPanel` (Cocoa, NOT testable on Linux).
- `cli/myimage.py`: `split_folder`, `via_ollama` (`ollama run MODEL PROMPT` in the folder, new files detected), `via_openrouter` (urllib, Keychain via `security`), `generate`. Launcher word `create_image` (`normalize_query` turns `create image`/`create-image` into it, same length).

## Step 15
- `app/myinstance.py`: `stray_pids(ps_text, me)`, `terminate`, `stop_old_instances`; `mylauncher_app.run(..., keep_old)`; SIGTERM handler `quit_now` (os._exit(0)).
- `cli/myreadme.py`: `read/write/block/is_fresh` (marked block in README.md); `myassistant.find_images` and `ask` use it.
- `cli/myimage.py`: `make(...)` (one picture, name, seed), `crop` (sips), `via_mflux/ollama/openrouter`.
- `cli/mygospel.py`: `parse`, `get_gospel`, `write_prompt`, `make_images`; actions `daily_gospel`, `daily_gospel_image` (terminal); `merge_conf.py` + `defaults/`.

## Step 19.3 (emoji)
- `cli/myemoji.py`: data (`emoji_data.json`), `search` (scores: exact word in name or extra words > starts-with > substring), `split_query` (category word + words), favorites file (`read_favorites`, `add_favorite`, `remove_favorite`; no file = defaults). `emoji_items` / `emoji_row` in `cli/mylauncher.py` build the rows for modes `emoji`, `emoji_add`, `emoji_remove` (`emoji-add` is normalised to `emoji_add` like `secret-set`); actions `copy_emoji`, `emoji_favorite`; the window pastes kind `emoji` after copying. `tools/make_emoji_data.py` + `tools/dump_emoji.mjs` rebuild the data. Tests: `EmojiData`, `EmojiCommands` in `tests/test_step19.py`.

## Step 19.2 (secrets)
- `cli/mysecret.py`: `keychain_set`, `format_value`, `rewrite_values` (line-based, protects `private_notes` spans, leaves unchanged lines untouched), `sync_file(path, runner, service, export)` (import = typed values -> Keychain -> line emptied; export = Keychain -> file lines), `scrub_names`; `read_secrets` calls `sync_file` first when it has a runner. `cli/myactions.py`: `secret_set` action, `edit_secret` exports before opening the editor. `cli/mylauncher.py`: `cmd_secret`, launcher mode `secret_set` (`secret-set` / `secret set` are normalised to `secret_set` like `create image`). Tests: `tests/test_step19.py`, `support.FakeKeychain` (a pretend Keychain).

## Step 18
- `cli/myfacebook.py`: `facebook_text` (= `myprayer.render` without images/notes), `copy_to_clipboard` (`pbcopy`), `load_playwright`, `open_browser` (persistent or CDP), `fill_post`, `run`. `cmd_daily_gospel_facebook` in `cli/mylauncher.py`; action `daily_gospel_facebook`; config section `facebook`. Playwright and `input()` are parameters, so the tests use a fake page (`FacebookFlow` in `tests/test_step14.py`). Post file is now `DATE.md`, remote dir `content/prayer/`, a 4th source (Vatican News).

## Step 17
- `cli/mypost.py`: `parse_meta`, `first_sentence`, `make_meta` (Ollama), `frontmatter`, `build_post` (uses `myprayer.render(g, image_prefix=...)`), `plan_upload` / `upload` (ssh+scp, `Plan`), `PostError`. `cmd_daily_gospel_post` in `cli/mylauncher.py`; action `daily_gospel_post` (terminal); config section `post`; prompt `gospel_post_meta`.
