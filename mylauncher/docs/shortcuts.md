# shortcuts.md — the shortcuts window (`ml shortcuts`)

## 1. What it is
One big window (94 % of the screen) with every shortcut you care about, in sections, until you press **Esc**. It is the same idea as the hotkey overlay of Niri on Arch: you forget a key, you look, you close it.

**Open it:**
* in the launcher type `shortcuts` and press Enter (it is a favorite with `"direct": true`, see `use_gui.md` 4.12);
* in a terminal: `ml shortcuts` (and `ml shortcuts --print` prints the same list as text, `--json` as JSON: useful over SSH or to search with `grep`);
* with a key of your own: see section 4.

**Close it:** Esc (or Cmd+W). It does **not** close when you click another window: it stays until you say so. Scroll with the mouse wheel, Up / Down, Page Up / Page Down or Space when the list is taller than the screen.

## 2. What is in it (and where to change it)
Everything comes from ONE file, `conf/shortcuts.json` (setting `shortcuts.file`). It is a list of sections; a section is a title and its rows:

```json
[
  {"section": "AeroSpace: windows and workspaces",
   "auto": "aerospace",
   "shortcuts": [
     {"shortcut": "Alt + O", "description_action": "Go to the Obsidian workspace (O)"}
   ]},
  {"section": "Functions (your .zshrc)", "auto": "functions", "shortcuts": []}
]
```

| Key | Meaning |
|---|---|
| `section` | the title of the block (required) |
| `shortcuts` | the rows; each has `shortcut` (what you press or type) and `description_action` (what it does), both text |
| `auto` | optional, adds rows by itself: `"aerospace"` lists every key binding of your `aerospace.toml`; `"functions"` lists every shell function of your functions file (`help.functions_file`, default `~/.zsh_functions`) with the first line of its comment |

* **A row you write wins** over an automatic row with the same shortcut (spaces and case do not count).
* **Order** = the order of the file; the window puts each section in the shortest column, so the columns stay about equally tall. A section is never cut in two.
* The shipped AeroSpace rows follow YOUR `aerospace.toml` (Alt + T Terminal, O Obsidian, Z Zen, C VS Code, D Deskflow, F Finder, G Gemini, S Safari, V OpenClaw); the rest of its bindings (arrows, h j k l, layout, resize...) are added by `auto`.
* Shipped sections: AeroSpace, Launcher keys, Launcher apps and files, Launcher words of their own, the daily prayer, AI and tools, Functions, Scripts and terminal. **They are a starting point written from what the program knows**: your real AeroSpace keys and functions come from your own files through `auto`, the rest you edit.
* `python merge_conf.py` copies `shortcuts.json` to `conf/` only when you have none: **your file is never overwritten**. New shipped rows are not added to an existing file (copy what you like from `defaults/shortcuts.json`).
* A mistake in the file (a missing comma, a row without `description_action`) is **shown in the window** in orange with the section number, and `ml shortcuts` says the same in the terminal.

## 3. The settings (`shortcuts` section of `myconfiguration.json`)
| Key | Default | Meaning |
|---|---|---|
| `file` | `shortcuts.json` | the file (relative = next to `myconfiguration.json`) |
| `columns` | `0` | `0` = as many columns as fit (one per ~560 pixels); 1..6 forces a number |
| `screen_percent` | `94` | how much of the screen the window covers, 50..100 |

The colours and font are those of the launcher (`window.colors`, `window.font`, `window.font_size`): change them there.

## 4. A key of your own (optional)
The launcher's own hotkey (Cmd+D) is for the launcher. For this window the simplest key is an **AeroSpace binding**, which you already use for everything else. In `~/.config/aerospace/aerospace.toml`, in `[mode.main.binding]`:

```toml
alt-shift-slash = 'exec-and-forget ~/macOS/mylauncher/cli/ml shortcuts'
```
then `aerospace reload-config`. (`alt-shift-slash` is Alt+Shift+/ , the Mac keyboard's "?" key on a US layout; pick another if it clashes. Once added, this very key shows up in the window by itself, through `auto`.)

**Floating (Step 20.50, automatic):** when the window opens it runs `aerospace layout floating` on itself (setting `shortcuts.float`, default `true`), so you need to change nothing in `aerospace.toml`. It waits 0.4 s so that the window exists and has the keyboard focus (AeroSpace acts on the focused window). Not tested on a Mac; if the window still tiles, `~/Library/Application Support/mylauncher/...` / `execute.log_dir/shortcuts.log` says why, and the manual ways below still work.

**If the window is tiled instead of floating** (AeroSpace tiles every window; with one window per workspace this one would fill a whole workspace): press `Alt + Shift + ;` then `F` while it is focused: it floats. To make that automatic, add a rule to YOUR `on-window-detected` list (it is an inline list in your file; do **not** add a separate `[[on-window-detected]]` table next to it, TOML does not allow both):
```toml
    { if.window-title-regex-substring = 'mylauncher shortcuts', run = 'layout floating' },
```
Put it as the FIRST line of the list (the first matching rule wins). **Not tested:** your other rules use the `if = 'test %{app-bundle-id} = ...'` form, and I could not check that both forms can live in one list on your AeroSpace version; if `aerospace reload-config` complains, remove the line and use Alt+Shift+; then F by hand.

## 5. How it works, in short
`ml shortcuts` (`cmd_shortcuts`) reads the file with `myshortcuts.load` (so a mistake is reported in the terminal), then starts `app/myshortcuts_app.py` as a **separate program** (`spawn`, log in `execute.log_dir/shortcuts.log`). Separate on purpose: the launcher's hotkey listener is never involved, so this window cannot break it. The window is Tk (like the launcher); `bring_to_front` asks macOS to activate it so that Esc reaches it. Tour: `03-implementation.md` 11.5d5 and 11.5d6.

## 6. If something goes wrong
| What you see | Meaning and what to do |
|---|---|
| nothing opens | read `~/Library/Logs/mylauncher/execute/shortcuts.log` (or run `python3 app/myshortcuts_app.py` in a terminal to see the error) |
| it opens but Esc does nothing | the window did not get the keyboard: click it once; the log line `could not activate the window` says why (PyObjC missing: `.venv/bin/pip install pyobjc-framework-Cocoa`) |
| `file not found: ...shortcuts.json` | run `python merge_conf.py` |
| orange message at the top | a mistake in your `shortcuts.json`; it names the section and row |
| the AeroSpace section has only my own rows | `(file not found ...)` under its title: set `aerospace.config` to your `aerospace.toml` |
| the Functions section is empty | the file `help.functions_file` is missing or has no `name() { ... }` at the left margin |
| not tested | the window on a real Mac (focus and PyObjC activation): the tests draw it on a virtual screen on Linux |
