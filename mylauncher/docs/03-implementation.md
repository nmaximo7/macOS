# 3. Implementation — a guided tour of the source code

> **Who this is for.** Someone who is just starting in programming, or who knows some Python but has never read a
> project of this size. Nothing is assumed. Every concept is explained the first time it appears, with an example.
> The tour goes **a few files at a time**. Each chapter says what to open, what to look for, and what you should be
> able to answer when you finish. The same explanations are also written inside the source files as comments and
> docstrings, so you can read the code and this page side by side.
>
> **Status of the tour (Step 20.16).** The tour is complete: chapters 0–16 cover every file of `cli/` and `app/`. The rest is listed in the table of chapter 0 and
> will be added a few files per step. The older per-step notes are in `03b-implementation-notes.md`.

---

## Chapter 0 — The map

### 0.1 What the program is, in one paragraph
mylauncher is a small program that you call with a key (Option+D). A window appears, you type, it shows
suggestions, and Enter does the thing: open an app, search the web, copy a snippet, start a timer, close an app...
There are **two programs** in one repository:

| Folder | Program | What it is | Needs a screen? |
|---|---|---|---|
| `cli/` | **`ml`** (the *engine*) | Reads the settings, builds the list of everything you can do, ranks it for what you typed, and does it. | No: it works in a terminal. |
| `app/` | **the window** (the *skin*) | Draws the window, listens to the hotkey, and **asks the engine** for every answer. | Yes (tkinter). |

This split is the most important design decision. The window never decides anything: on each keystroke it runs
`ml search --json "<text>"` and draws what comes back; on Enter it runs `ml run --id <id>`. Consequences you will
meet again and again:

* You can use and **test the engine in a terminal** without any window.
* The window can be replaced (another toolkit) without touching the logic.
* Every behaviour can be shown with one command line, which is how this documentation gives examples.

### 0.2 The map of `cli/` (the files, grouped by job)

| Group | Files | Job |
|---|---|---|
| **Core** | `mytypes.py`, `myconfig.py`, `myactions.py`, `mylauncher.py` | The data shapes, the settings, the doing, the command line. **Chapters 1–4.** |
| Finding things | `myapps.py`, `mysearch.py`, `myquicklinks.py`, `myhistory.py`, `myexpander.py` | Apps on disk, the ranking, web searches, "most used first", Espanso snippets. |
| Modes of the window | `mykill.py`, `myedit.py`, `myexecute.py`, `myhelp.py`, `mycatalog.py` | `kill`, `edit`, `execute`, `help`, the catalogue behind `help`. |
| Secrets & emoji | `mysecret.py`, `myemoji.py` | Keychain, clipboard that empties itself; the emoji search. |
| Mac system | `mynotify.py`, `mypower.py`, `mytimer.py`, `myaerospace.py`, `myespanso.py` | Notifications, restart/shutdown, timers, AeroSpace workspaces, Espanso. |
| AI & content | `myassistant.py`, `myimage.py`, `mybriefing.py`, `mynews.py` | Local model (Ollama), images, daily briefing, RSS news. |
| Daily gospel | `myprayer.py`, `mygospel.py`, `mypost.py`, `myfacebook.py` | The prayer → pictures → website → Facebook routine. |
| Small helpers | `myversion.py`, `myreadme.py`, `myhistory.py` | Version, README scanning, usage counts. |

And `app/`: `mylauncher_app.py` (entry point), `mywindow.py` (the window), `mystate.py` (what the window knows, no
tkinter), `myengine.py` (talks to `ml`), `myhotkey.py`, `mymenubar.py`, `mytimerdisplay.py`, `mytoast.py`,
`mytheme.py`, `mychrome.py`, `mywidgets.py`, `myautostart.py`, `myinstance.py`, `mypoweroff.py`.

### 0.3 The tour (what is written, what comes next)

| Chapter | Files | Status |
|---|---|---|
| 1 | `mytypes.py` — the vocabulary (`Item`, `Match`) | **written** (chapter 7 has the line-by-line) |
| 2 | `myconfig.py` — one settings file, checked | **written** |
| 3 | `myactions.py` — everything that touches the Mac | **written** |
| 4 | `mylauncher.py` part A — build the list and search it | **written** |
| 5 | `mylauncher.py` part B — the sub-commands `cmd_*` | **written** |
| 6 | `mylauncher.py` part C — the parser and `main()`; `mysearch.py` | **written** |
| 7 | `mytypes.py` line by line, `myapps.py`, `myquicklinks.py`, `myhistory.py` | **written** |
| 8 | `myhelp.py`, `mycatalog.py`, `myreadme.py`, `myversion.py` | **written** |
| 9 | `mysecret.py`, `myemoji.py`, the emoji data tools | **written** |
| 10 | `myexpander.py`, `myespanso.py`, `myedit.py`, `myexecute.py` (and `favorites`, 10.4b) | **written** |
| 11 | `mykill.py`, `mynotify.py`, `mypower.py`, `mytimer.py`, `myaerospace.py` (the Mac helpers) | **written** |
| 12 | `myassistant.py`, `myimage.py`, `mybriefing.py`, `mynews.py` (AI and content) | written |
| 13 | the daily-gospel files (`myprayer.py`, `mygospel.py`, `mypost.py`, `myfacebook.py`) | written |
| 14 | `app/`: `mylauncher_app.py`, `myengine.py`, `mystate.py`, `mytheme.py`, `mychrome.py`, `mypoweroff.py` | written |
| 15 | `app/`: `mywindow.py`, `mywidgets.py`, `mytoast.py` | written |
| 16 | `app/`: `myhotkey.py`, `mymenubar.py`, `myinstance.py`, `myautostart.py`, `mytimerdisplay.py` | written |

### 0.4 How to read code (a method, not a talent)
1. **Read the docstring at the top** of a file first. In this project it says what the file is for, what it uses and
   what it must never do.
2. **Read the names of the functions** (`def` lines) before the bodies. A good name is a one-line summary.
3. **Follow one example from input to output** with your finger. Each chapter gives you one.
4. **Run it.** `ml search kill`, `ml run safari --dry-run`, `ml config`. Reading is slow, trying is fast.
5. **Read the tests** (`tests/`) as *executable examples*: a test is a question ("what does `detect_mode` return for
   `kill gh`?") with the answer written next to it.

### 0.5 Ten Python ideas used everywhere (read this once; each is also explained where it appears)

| Idea | Tiny example | Where here |
|---|---|---|
| **Function** | `def add(a, b): return a + b` | everywhere |
| **Dataclass** (a class that is mostly data) | `@dataclass class Item: id: str` | `Item`, `Config`, `ActionResult` |
| **Frozen** (read-only) object | `@dataclass(frozen=True)` | `Config`, `CommandDef` |
| **Default value** | `def f(x=5)` / `field: int = 5` | `RunOptions`, `Config` |
| **Keyword arguments** | `f(name="a", size=3)` | `Config(...)`, `Item(...)` |
| **Tuple / list / dict** | `("a","b")` / `["a"]` / `{"k": 1}` | tuples for fixed data, dict for lookups |
| **Functions are values** | `ACTIONS = {"open_app": open_app}` | the "phone book" in `myactions.py` |
| **Exception** | `raise ConfigError("...")` / `try: ... except ...` | settings errors |
| **Dependency injection** | `def run(x, runner=default_runner)` | every `cmd_*` and every action |
| **f-string** | `f"opened {name}"` | all messages |

---

## Chapter 1 — `mytypes.py`: the vocabulary

Open `cli/mytypes.py`. It is small on purpose. It defines the nouns every other file talks about:

* **`Item`** — one row of the launcher. Fields: `id` (unique: `app:Safari`, `cmd:shutdown`, `link:yt`), `title` (what you
  read), `kind` (the *family*: `app`, `command`, `prefix`, `snippet`, `emoji`, `secret`...), `action` (which function of
  `myactions.py` runs it), `target` (what that function works on), and presentation extras (`subtitle`, `icon`, `badge`,
  `complete` = what Tab writes, `detail` = the long text of the preview pane).
* **`Match`** — an `Item` plus a `score`: how well it matched what you typed.
* **`ConfigError`** — the one exception for a wrong settings file.

`Item` is `frozen` too (read-only): to change a row, build a modified copy with `dataclasses.replace(item, title="…")`.

Why a class and not a dict? A typo in a dict key (`item["titel"]`) fails *late and silently*; a typo in an attribute
(`item.titel`) fails at once with a clear message, and editors can autocomplete it.

> **You should now be able to answer:** *What is the difference between an `Item`'s `kind` and its `action`?*
> (`kind` says how to **show** and group it; `action` says what to **do**. Many kinds can share one action: snippets and
> secrets both end in the clipboard but differ in kind.)

---

## Chapter 2 — `myconfig.py`: one settings file, checked

**Open:** `cli/myconfig.py` (about 900 lines; ~85 % of it is the same pattern repeated).

### 2.1 The problem it solves
All settings live in **one** JSON file, `conf/myconfiguration.json`. JSON is *only text*: Python does not know that
`"max_results"` must be a whole number ≥ 1. If nothing checked it, a typo would crash the search code, far from the
cause, with an unreadable message. `myconfig.py` is the **border control**: nothing enters the program unchecked.

```
conf/myconfiguration.json ──json.loads──▶ dict ──parse_config──▶ Config (frozen) ──▶ everybody else
     text on disk                       plain Python   checks      read-only object
```

### 2.2 The four parts of the file (top to bottom)
1. **Constants and small shapes** — `DEFAULT_COLORS`, `HEX_COLOR` (a *regular expression*: `^#[0-9a-fA-F]{6}$` means
   "start, a `#`, exactly six hex digits, end"), `VALID_MODIFIERS`, `CommandDef`, `BRIEFING_DEFAULTS`.
2. **The `Config` class** — a `@dataclass(frozen=True)`. *Dataclass* = Python writes `__init__` for you.
   *Frozen* = after creation nobody can change a field. Why? Because settings are read in many places; a function
   that modified one "just for itself" would change it for everybody. Read-only removes that whole family of bugs.
   Fields **without** a default come first (they are *required* in the JSON); fields **with** a default are optional.
   The naming rule is `section_key`: `"kill": {"grace_seconds": 5}` → `config.kill_grace_seconds`.
3. **`find_config_path` and `load_config`** — *which file?* then *read it*.
4. **`parse_config`** — the long checker.

### 2.3 Which file is read? (`find_config_path`)
First hit wins:

| # | Source | When you use it |
|---|---|---|
| 1 | `--config /some/file.json` | trying a copy of the settings |
| 2 | environment variable `MYLAUNCHER_CONF` | the tests, or a second launcher |
| 3 | `conf/myconfiguration.json` next to `cli/` | normal life |

`Path(__file__).resolve().parent.parent / "conf" / ...`: `__file__` is this very file (`…/cli/myconfig.py`), `.parent`
is `cli/`, the second `.parent` is the project folder. Anchoring to the file (not to "the current folder") means it
works wherever you launch it from. Note `find_config_path(explicit, environ)` receives the environment **as a parameter**
(default: the real one). The tests pass a fake dict. This is *dependency injection*, and you will see it in every module.

### 2.4 The pattern repeated ~150 times
```python
max_results = _check(search.get("max_results"), int, "search.max_results")
if max_results < 1:
    raise ConfigError('search.max_results must be at least 1')
```
1. `search.get("max_results")` — the value from the JSON, or the default you give as second argument (`.get("key", 5)`).
2. `_check(value, int, "search.max_results")` — verifies the **type**; on failure raises
   `ConfigError('setting "search.max_results" must be a whole number')`. The third argument is only for that message.
   A subtle point: in Python `True` is also an `int`, so `_check` rejects booleans for numbers explicitly.
3. The `if` checks the **meaning** (range, allowed words, "must start with http").
4. The value is kept in a local variable, and at the very end the big `return Config(name=value, ...)` assembles them.

**Required vs optional sections.** `hotkey`, `apps`, `search`, `commands` are required (`_section` fails if missing).
All others use `data.get("name", {})`: a missing section becomes an empty dict and every key falls back to its default.
That is why an *old* settings file keeps working when a new version adds settings.

### 2.5 Cross-checks
Some rules involve several sections. The clearest: the magic words (`run`, `kill`, `help`, `edit`, `execute`, `secret`,
`keep_secret`) must all be different, otherwise typing one would be ambiguous:
```python
words = [run_word, kill_word, help_word, ...]
if len(set(words)) != len(words):   # a set drops duplicates, so it is shorter if two were equal
    raise ConfigError("... must all be different words")
```
`load_config` adds the things stored in *other* files (quicklinks, edit list, execute list) with `dataclasses.replace`,
which makes a **copy** of the frozen object with some fields changed.

### 2.6 Recipe: add a new setting (you will do this)
1. Add a field to `Config` **with a default**: `my_thing: int = 5`.
2. In `parse_config`: `my_thing = _check(sec.get("my_thing", 5), int, "sec.my_thing")` (+ any range check).
3. Pass it in `return Config(... my_thing=my_thing ...)`. **If you forget this, the setting is read, checked, then
   silently thrown away.**
4. Put it in `conf/myconfiguration.json` **and** `defaults/myconfiguration.json`, and document it in `settings.md`
   (a test fails if a key is undocumented: that is on purpose).
5. Use it: `config.my_thing`.

### 2.7 Try it
```bash
ml config                       # where the file is and what it says
ml config --json | head -30     # the same as data
MYLAUNCHER_CONF=/tmp/bad.json ml config   # see a ConfigError: write {"hotkey": 1} in /tmp/bad.json first
```
> **You should now be able to answer:** *Why does `Config` have `frozen=True`? Where would you add a setting `weather.units`,
> and what happens if you forget the last step?*

---

## Chapter 3 — `myactions.py`: everything that touches the Mac

**Open:** `cli/myactions.py` (~850 lines). This is **the only file that does things to the machine**. That makes it the
only file whose mistakes could shut your Mac down, so it is built to be safe and testable.

### 3.1 The five layers (top to bottom)
1. **Vocabulary:** `COMMAND_ACTIONS`, `ActionResult`, `RunOptions`.
2. **The three doors to the OS:** `default_spawn`, `default_runner`, `_execute`.
3. **One function per action** (`open_app`, `kill_app`, `copy_snippet`, `timer`, `weather`, ...).
4. **`ACTIONS`**, the phone book: action name (text) → function.
5. **`run_item`**, the one entry point.

### 3.2 The contract every action obeys
```python
def an_action(item, runner=default_runner, dry_run=False, options=None) -> ActionResult:
```
| Parameter | Meaning |
|---|---|
| `item` | the `Item` chosen; `item.target` is what to work on |
| `runner` | a function `runner(command_list)` that runs a program. Real: `default_runner`. Tests: a fake that records and runs nothing |
| `dry_run` | `True` → say what you *would* do, do nothing |
| `options` | a `RunOptions` (all the settings actions need) |

and returns an **`ActionResult(ok, message, command)`**. *Actions never print and never raise for expected problems*:
they return `ok=False` with a sentence a human understands. The caller decides how to show it (terminal: print; window: toast).

### 3.3 A command is a **list**, not a string
`["open", "/Applications/Safari.app"]` — never `"open /Applications/Safari.app"`. With a list there is no shell, so a file
called `a; rm -rf ~` is just a strange name, not an attack (*shell injection*). `shlex.join(list)` is used only to
*display* a command. Where a real shell is unavoidable (timers, screenshots) the script text is built with
`shlex.quote` around every value.

### 3.4 Layer 2 in detail
* **`default_runner(command, input_text=None)`** → `subprocess.run(...)`, waits, captures output. `check=False` because we
  read `returncode` ourselves (0 = success, anything else = failure: a Unix convention). `input_text` is typed into the
  program's standard input, like `echo text | pbcopy`. We also set `LANG=en_US.UTF-8`: when macOS starts us at login
  there is no language and `pbcopy` would garble accents and emoji.
* **`default_spawn(command, log_path)`** → `subprocess.Popen(...)`, does **not** wait. Output goes to a log file.
  `start_new_session=True` detaches it so it survives the launcher closing (needed for timers, restart, long scripts).
* **`_execute(command, runner, dry_run, done)`** → the helper most actions finish with. Decision table:

  | Situation | Result |
  |---|---|
  | `dry_run` | ok, "dry run, nothing was done. Would run: …" |
  | program not found (`FileNotFoundError`) | not ok, "the program 'x' was not found (is this a Mac?)" |
  | exit code ≠ 0 | not ok, "failed: <stderr>" |
  | otherwise | ok, the `done` sentence |

### 3.5 Walk through two actions
**`open_app`** (the simplest real one): build `["open", path]` → if the app no longer exists, say so →
(optionally) switch the AeroSpace workspace first → `_execute`. About 15 lines.

**`kill_app`** (a small *state machine*): ask politely (`osascript … to quit`, like ⌘Q) → wait up to `grace` seconds,
polling every 0.25 s → if still alive: with `auto_force` kill it, otherwise **do not decide for the user**: return
`needs_force=True` and let the caller ask, then call again with `force=True`. Force quit loses unsaved work, which is
why it is not the silent default. `options.sleep` is injected so the tests do not really wait.

### 3.6 The phone book and the single door
```python
ACTIONS = {"open_app": open_app, "kill_app": kill_app, ...}

def run_item(item, runner=default_runner, dry_run=False, options=None):
    function = ACTIONS.get(item.action)       # look the name up
    if function is None:
        return ActionResult(False, f"unknown action '{item.action}'", [])
    return function(item, runner=runner, dry_run=dry_run, options=options)   # call it
```
*Functions are values in Python*: you can store them in a dict and call them later. Adding a trick to the launcher =
write a function + add one line to `ACTIONS`. Nothing else in the program changes.

### 3.7 Recipe: add a new action
1. `def my_action(item, runner=default_runner, dry_run=False, options=None) -> ActionResult:` (dry-run first!).
2. Add `"my_action": my_action,` to `ACTIONS`.
3. If a command in the JSON may use it, add the name to `COMMAND_ACTIONS` (`myconfig.py` refuses unknown names).
4. Produce an `Item(..., action="my_action", target=...)` in `mylauncher.py`.
5. Test it with the fake runner (see `tests/test_actions.py`): check the command list, never run it.

### 3.8 Try it
```bash
ml run safari --dry-run          # "Would run: open /Applications/Safari.app"
ml run --id cmd:shutdown --dry-run   # the whole restart sequence, described, not executed
ml run kill ghostty --dry-run
```
> **You should now be able to answer:** *Why does every action take a `runner` instead of calling `subprocess` itself?
> Why does `copy_secret` compare a SHA-256 fingerprint before emptying the clipboard?* (So tests can't touch the Mac;
> so we empty the clipboard only if it still holds the secret, without ever putting the secret in a command line.)

---

## Chapter 4 — `mylauncher.py`, part A: build the list and search it

**Open:** `cli/mylauncher.py` (~1900 lines). Its docstring now contains the whole tour; here is the long version.

### 4.1 The three parts of the file
| Part | Banner | What |
|---|---|---|
| **A** | `Step A` | Build the list of `Item`s and search it. The **brain**. *(this chapter)* |
| **B** | `Step B` | One `cmd_*` function per sub-command. *(chapter 5)* |
| **C** | `Step C` | `make_parser()` and `main()`. *(chapter 6)* |

### 4.2 The life of one keystroke
You type `yt lofi`:
```
window ──▶ ml search --json -- "yt lofi" ──▶ main() ──▶ cmd_search() ──▶ _search()
                                                              │ normalize_query → split_prefix("yt lofi") = ("yt","lofi")
                                                              │ "yt" is a quicklink keyword
                                                              ▼
                                         [Match(Item(kind="quicklink", action="open_url",
                                                     target="https://www.youtube.com/results?search_query=lofi"), 200)]
window ◀── JSON rows ◀───────────────────────────────────────┘
Enter ──▶ ml run --id link:yt --json -- "yt lofi" ──▶ cmd_run() ──▶ run_item() ──▶ open_url ──▶ open https://…
```
A **new short program per keystroke**: Python starts in ~50 ms, and in exchange the engine has *no hidden state* and is
trivial to test: arguments in, text out.

### 4.3 `build_items`: the static list
Four steps, in order:
1. the **commands** of the JSON become `Item(id="cmd:<id>", kind="command", ...)`;
2. the **prefix rows** (`kill`, `secret`, `help`, `edit`, `execute`, `about`, `timer`, `explain`, ... `run`): words that need
   more text. Their action is `prefix_hint`, which only explains ("type something after it"); Tab writes the word and a space;
3. one prefix row per **quicklink**;
4. every **application** found by scanning the folders (`myapps.find_apps`) → `Item(kind="app", action="open_app")`.

Snippets are *not* here: there may be hundreds; `build_snippet_items` adds them only when you type something.

### 4.4 Rows made on demand
`tool_items` (timer/explain/…), `news_items`, `emoji_items`/`emoji_row`, `build_group_items`, `snippet_problem` all follow
one recipe: *read what is stored → build `Item(...)`s → return them*. They **describe**, they never act. Acting is
`myactions.py`'s job, reached through the `action` field.

### 4.5 `normalize_query` and `detect_mode`
Humans write `create image`, `secret-set`, `emoji-add`; the code wants one word with underscores. `normalize_query`
rewrites **only the start**, and keeps the **same length**: the window paints the first *N* characters in colour, where
*N* is what `detect_mode` returns, so changing the length would shift the colours.

`detect_mode(config, query)` returns `(mode, n)`:

| You type | Returns | Meaning |
|---|---|---|
| `kill gh` | `("kill", 4)` | list running apps; paint 4 characters |
| `yt lofi` | `("quicklink", 2)` | one web search |
| `;pclar` | `("snippets", 6)` | begins with a symbol: an Espanso trigger |
| `safari` | `("normal", 0)` | nothing special |

It is a plain chain of `if word == …: return …`. **Order matters** (first match wins) and it is deliberately not clever:
you can follow it with your finger.

### 4.6 `_search`: special cases first, the normal case last
Read it as a list of situations, each ending in `return`: a quicklink; a tool word; `run`; `help`; `secret`; emoji; `edit`/
`execute`; snippets; `kill`; and finally **the normal case**:
```python
items = build_items(config)
if query.strip(): items += build_snippet_items(config)
matches = rank(items, query, limit, **options)
```
`rank` (in `mysearch.py`, chapter 6) scores every item against the text. Special rows get a **fixed high score** (200 or
100) so they sit above ordinary matches. `_bonus` adds up to `usage.max_boost` points to what you use most; the cap is below
20 so a *better text match always beats a merely popular item*.

### 4.7 Try it
```bash
ml list | head                # every item
ml search --json -- "kill gh" # the running apps whose name contains gh
ml search --json -- "yt lofi" # the quicklink (options BEFORE the --)
ml search -- "emoji brain"
```
> **You should now be able to answer:** *Why must `normalize_query` keep the length? Where would you add a new "magic word"
> like `todo`?* (detect_mode + a branch in `_search` + a `prefix` row in `build_items` + `myconfig` word & the "all words
> differ" check.)

---

## Chapter 5 — `mylauncher.py`, part B: one function per sub-command

**Open:** the middle of `cli/mylauncher.py` (search for `Step B`). About 40 functions named `cmd_something`.

### 5.1 The shape of every `cmd_*`
```python
def cmd_something(args, config, runner=default_runner, **_) -> int:
    ...                # use args (typed words/options) and config (settings)
    return 0           # 0 ok · 1 nothing found / failed / cancelled · 2 used wrongly
```
* `args` is what `argparse` built from your command line: `ml search --limit 5 yt lofi` gives `args.limit == 5` and
  `args.query == ["yt", "lofi"]`.
* The returned integer becomes the program's **exit code** (`echo $?` shows it). Scripts and the window use it to know
  whether it worked. By convention 0 = success.
* `**_` means "accept and ignore any other keyword argument". `main()` passes *all* the injected helpers (`runner`, `ask`,
  `sleep`, `spawn`, `opener`, …) to every command and each one keeps only what it needs.

### 5.2 The injected helpers (why the tests are fast and safe)
| Name | Real life | In a test |
|---|---|---|
| `runner(cmd)` | runs a program, waits, captures output | a fake that records the command and returns a canned result |
| `spawn(cmd, log)` | starts a program and does **not** wait | a fake that records |
| `sleep(s)` | really waits | does nothing |
| `ask(prompt)` | `input()` — asks you | returns a prepared answer |
| `opener(url)` | an HTTP request | returns a canned reply (no network) |
| `fetcher(url)` | download a feed/page | returns canned text |
| `today` | today's date | a fixed date |
| `out` | stderr (progress messages) | a buffer to inspect |

This is why about 1,200 tests (see `testing.md`) run in about fifteen seconds without ever opening an app, shutting anything down, touching the network or waiting.

### 5.3 `cmd_search` — what the window calls on every keystroke
`ml search --json -- "yt lofi"` prints one JSON object:
```json
{"query": "yt lofi", "completion": "yt lofi", "mode": "quicklink", "highlight": 2,
 "results": [ {"id": "link:yt", "title": "Search youtube.com for lofi", "action": "open_url", "target": "https://…"} ]}
```
`completion` is what Tab writes; `mode` and `highlight` say how many letters to paint orange. When nothing matches the exit code is
1 **but the JSON is still printed**: the window reads the output whatever the code.

### 5.4 `cmd_run` — the Enter key (read this one slowly)
Four numbered steps in the code:
1. **Which item?** `--id` (exact: what the window sends) or the best match of the typed words. With an id we still search with
   `--text` first, because some items exist only for the text that created them (*Kill Safari* exists while Safari runs;
   *Search youtube for lofi* exists for the query `yt lofi`).
2. **Confirm?** Items with `confirm=True` (restart, shutdown, publish) ask `are you sure? [y/N]`. Not with `--yes` or `--dry-run`.
   In `--json` mode it **never asks** (a JSON consumer cannot answer a question): it fails with "needs confirmation: run again with
   `--yes`", and the window shows its own dialog, then re-sends `--yes`. `EOFError` (nobody to answer, e.g. a script) counts as "no".
3. **Do it.** `RunOptions(...)` copies, one by one, the settings that actions need from the `Config`; then `run_item(...)`.
   It is long and boring on purpose: a new action that needs a setting = one field in `RunOptions` + one line here.
4. **Remember it.** Count the use (so favourites rise) — but **not** for secrets or emoji, so the usage file never reveals which secret you copy.
   In JSON mode a secret's `target`, `detail` and `subtitle` are replaced by `(hidden)`.

### 5.5 Families of commands
| Family | Functions | Idea |
|---|---|---|
| Looking | `cmd_list`, `cmd_search`, `cmd_complete`, `cmd_history`, `cmd_config` | print things, change nothing |
| Doing | `cmd_run`, `cmd_timer` | go through `run_item` / the `timer` action |
| Emoji | `cmd_emoji`, `cmd_emoji_add`, `cmd_emoji_remove` | find → choose (emoji, exact name or a number) → change favorites |
| Secrets | `cmd_secret`, `cmd_secret_set`, `cmd_secret_notes` | values only in the Keychain; `ml secret NAME` prints *only* the value so `$(ml secret google)` works |
| AI | `cmd_explain`, `cmd_deep_study`, `cmd_describe_image`, `cmd_find_image`, `cmd_copy_image_topic`, `cmd_daily_briefing` | thin: collect arguments, call `myassistant`/`mybriefing` (Ollama) |
| Content | `cmd_news`, `cmd_create_image` | cache/network → filter → print |
| Daily gospel | `cmd_daily_gospel_image` → `cmd_daily_gospel` → `cmd_daily_gospel_post` / `cmd_daily_gospel_facebook` | one pipeline; each step makes the missing earlier ones |
| Diagnosis | `cmd_doctor`, `cmd_report`, `cmd_about`, `cmd_crash`, `cmd_notify_test`, `cmd_espanso_config` | prove it works, or explain why not |

### 5.6 The daily-gospel pipeline as a picture
```
daily-gospel-image   Gospel ─▶ theme + image prompt (Ollama) ─▶ pictures
daily-gospel         + guided prayer (Ollama) ──▶ DATE-gospel.json / .md / .html        ◀─ uses the pictures
daily-gospel-post    + title/description ─▶ DATE.md (Hugo) ─▶ ssh/scp to the server     ◀─ makes daily-gospel if missing
daily-gospel-facebook + text ─▶ clipboard ─▶ browser pastes, attaches pictures; YOU press Post
```
All of them keep their state in a small JSON file for the day (`myprayer.load_day`/`save_day`) and first ask *"is the prayer done?
are the pictures done?"* They only do what is missing, so running one twice is harmless (*idempotent*) and an interrupted run loses
nothing: the prayer is **saved before** the slow pictures start.
Notice how `cmd_daily_gospel_post` re-uses `cmd_daily_gospel` by building the `argparse.Namespace` by hand: one command calling
another, no code copied. `getattr(args, "x", default)` is used because such a hand-made Namespace may lack options.

### 5.7 Try it
```bash
ml doctor                    # ✔ fine, ! worth a look, ✘ broken
ml run --id cmd:shutdown --json   # fails: "needs confirmation: run again with --yes" (nothing happens)
ml run --id cmd:shutdown --dry-run
ml history --limit 5
ml secret                    # the table of names (values come from the Keychain)
echo $?                      # the exit code of the last command
```
> **You should now be able to answer:** *Why does `cmd_run --json` refuse to ask "are you sure?"? Why is the prayer saved before the
> pictures are made? What does `**_` do?*

---

## Chapter 6 — Part C: the command line (`make_parser`, `main`) and `mysearch.py`

### 6.1 `make_parser` — describing the command line
Nothing runs here: it only *describes*. `argparse` is a small language:

| You write | Meaning |
|---|---|
| `sub.add_parser("run", help=…)` | a sub-command: `ml run …` |
| `add_argument("query", nargs="*")` | positional words (`*` zero or more, `+` one or more, `?` optional) |
| `add_argument("--json", action="store_true")` | a switch: absent `False`, present `True` |
| `add_argument("--limit", type=int)` | an option with a value, converted to `int` |
| `choices=["mflux","ollama","openrouter"]` | only these values; others give a clear error (exit code 2) |
| `aliases=["daily_gospel"]` | a second name for the same sub-command |
| `help=argparse.SUPPRESS` | accepted, hidden from `--help` (old options kept) |
| `set_defaults(func=cmd_x)` | **the link to part B**: `args.func` is `cmd_x` |

Options shared by all sub-commands (`--config`, `--json`) live in a **parent** parser (`common`) and are added with `parents=[common]`:
write once, used everywhere. The `help=` texts are the real documentation printed by `ml COMMAND --help`.

### 6.2 `main` — the whole program in a few lines
1. parse the command line → `args` (and `args.func`);
2. find and load the configuration (`find_config_path` → `load_config`); a `ConfigError` becomes text;
3. if the configuration is broken: print it and exit **2** — *except* for `doctor` and `report`, whose job is to diagnose exactly that;
4. `return args.func(args, config=…, runner=…, ask=…, …)`.

`main()` **returns** the code instead of calling `sys.exit`, so tests can call it and compare the number. Only
`if __name__ == "__main__": sys.exit(main())` exits. That condition is true only when the file is *run*, not when it is *imported*.

### 6.3 Recipe: add a sub-command
1. Write `cmd_x(args, config, **_) -> int` in part B (dry-run first if it acts).
2. Declare it in `make_parser` with `set_defaults(func=cmd_x)`.
3. Document it in `docs/use_cli.md` **and** add an example in `mycatalog.py` — `tests/test_step19.py::DocsStayComplete` fails otherwise.
4. Add a test in `tests/` using the fake `runner`.

### 6.4 `mysearch.py` — ranking, in five small functions
A file of *pure thinking*: no disk, no screen, no Mac. Items and a text in, matches out.

| Function | Does |
|---|---|
| `normalize` | `"  Café  OBS "` → `"cafe obs"` (lower case, accents removed with Unicode NFD, single spaces) |
| `_is_subsequence` | are the letters in order? (`"sfr"` in `"safari"`) — the trick behind *fuzzy* |
| `score_text` | one query vs one text → 100 exact, 80 starts with, 60 a word starts with, 40 inside, 20 fuzzy, 0 no |
| `rank` | every item (title **and** keywords) → sorted `Match`es; adds the usage bonus |
| `complete` | what Tab writes |

Sorting uses a **key**: `(-score, kind != "command", title)`. Python compares tuples element by element; the minus sign flips
"highest first"; `False` sorts before `True`, so commands win ties; then A–Z.
Why is the usage bonus below 20? Because the smallest gap between two rules is 20 points: a popular item can reorder *equal* matches
but never beat a better text match.

> **You should now be able to answer:** *What does `set_defaults(func=…)` connect? Why do `doctor` and `report` run even with a broken
> configuration? Which score does `"obs"` get against `"Run Obsidian"`, and against `"Obsidian"`?* (60; 80.)

---

## Chapter 7 — The small files: `mytypes.py`, `myapps.py`, `myquicklinks.py`, `myhistory.py`

Four short files (82, 44, 99 and 66 lines). They are the best place to see *good small code*: each does one thing, never crashes
on bad input, and has its own tests.

### 7.1 `mytypes.py` line by line
```python
from __future__ import annotations      # type hints like `int | None` work everywhere; no effect at run time
from dataclasses import dataclass       # the tool that writes __init__ for us
```
* **`class ConfigError(Exception): ...`** — a *new kind of error*. `raise ConfigError("...")` stops the normal flow and jumps to the nearest
  `except ConfigError`. A class of its own lets callers catch "problems in the settings" without also swallowing unrelated bugs. It lives in
  this file because *everybody* imports `mytypes`; `myconfig.py` and `myquicklinks.py` can then both raise it **without importing each other**
  (two files that import each other cause a famous Python problem, the *circular import*).
* **`DEFAULT_ICONS` / `KIND_LABELS`** — two dictionaries: the emoji and the little badge used when an `Item` does not choose its own.
  `DEFAULT_ICONS.get("app", "")` = the value, or `""` if the key is missing (a plain `[...]` would raise `KeyError`).
* **`@dataclass(frozen=True) class Item`** — 12 fields. Required: `id`, `title`, `kind`, `action`. All others have a default. Python wants
  required fields first, hence the order. Tuples (`keywords: tuple = ()`) rather than lists because a frozen object should hold only
  unchangeable things.
* **`Item.to_dict()`** — the bridge between *Python objects* and *JSON text* (JSON has dicts, lists, strings, numbers, booleans, null — no objects).
  `self.icon or DEFAULT_ICONS.get(self.kind, "")` means "the icon if it is not empty, otherwise the default of the kind" (`or` returns its first
  non-empty side).
* **`Match`** — an `Item` plus `score`. Its `to_dict()` is the item's dict plus `"score"`.

An item and what `ml search --json` prints for it:
```python
Item(id="app:Obsidian", title="Run Obsidian", kind="app", action="open_app", target="/Applications/Obsidian.app")
```
```json
{"id": "app:Obsidian", "title": "Run Obsidian", "kind": "app", "action": "open_app", "target": "/Applications/Obsidian.app",
 "keywords": [], "confirm": false, "complete": "", "subtitle": "", "detail": "", "icon": "🚀", "badge": "Application"}
```
(`icon` and `badge` were empty in the object; `to_dict` filled them from the two dictionaries.)

### 7.2 `myapps.py` — finding the applications
On macOS an application is a **folder** whose name ends in `.app`. So the whole file is one function with a classic shape:
```
found = {}                         1. an empty "already seen" dictionary
for folder in folders:             2. loop over the places to look
    if it is not a folder: continue     (skip it: `continue` = go to the next round)
    for entry in the folder:       3. loop over what is inside
        if not an .app: continue
        if excluded or already seen: continue
        found[key] = (name, path)  4. remember it
return sorted(found.values())      5. return it, sorted by name
```
* A **dict**, not a list: `key in found` is instant and assigning `found[key]` keeps one entry per name — so if `Safari` is in two folders,
  **the first folder wins** (the order of `apps.folders` matters).
* `Path` pieces: for `Path("/Applications/Obsidian.app")`: `.suffix` is `".app"`, `.stem` is `"Obsidian"`, `.name` is `"Obsidian.app"`.
* A folder that does not exist (`~/Applications`) or cannot be read is **skipped, not an error**: the launcher must start whatever the disk looks like.
* It reads **one level only**, because it runs on every keystroke and must be quick. For `/Applications/Utilities` you list that folder too.

Try: `python3 -c "import sys; sys.path.insert(0,'cli'); import myapps; print(myapps.find_apps(['/Applications'])[:3])"`

### 7.3 `myquicklinks.py` — `yt lofi` becomes a web search
`conf/quicklinks.json` is a list of `{"keyword": "yt", "url": "https://…{query}"}`.
* **`Quicklink`** — one checked entry (frozen dataclass).
* **`site_name(url)`** — `urlsplit` cuts a URL into parts; `.hostname` is the domain: `https://www.youtube.com/x` → `youtube.com`.
* **`build_url(link, query)`** — puts the text where `{query}` is, or at the **end** if there is no `{query}` (right for `…search/?query=`).
  The text goes through **`quote_plus`**: a URL cannot contain spaces or symbols, so `c++ & rust` travels as `c%2B%2B+%26+rust`. This also
  means nothing you type can add extra parts to the address.
  `build_url(youtube, "lo fi")` → `https://www.youtube.com/results?search_query=lo+fi`
* **`parse_quicklinks(data, where, reserved)`** — the border control for this file. Every check has the same three lines: *is it the right
  type? if not, `raise ConfigError(...)` naming the exact entry* (`quicklinks.json[2].url must be …`). `enumerate(data)` gives `(0, first),
  (1, second)…` so the message can say *which* entry. A `set` (`seen`) catches a keyword used twice. `reserved` stops you naming a quicklink
  `kill`. `url.startswith(("http://", "https://"))` (a tuple means "any of these") refuses `javascript:` and `file:` addresses.
* **`load_quicklinks(path)`** — read, `json.loads`, then `parse_quicklinks`. A missing file means *no quicklinks* (optional). `raise … from None`
  hides the technical traceback so the user sees one clear sentence. `FileNotFoundError` is caught **before** `OSError` because the first is
  a special case of the second and Python uses the first `except` that fits.

### 7.4 `myhistory.py` — "most used first"
A **class with state** (the file path and an on/off switch) and five small methods:

| Method | Does |
|---|---|
| `counts()` | read the file → `{id: n}`. **Any** problem (missing, damaged, wrong types) returns `{}`: the launcher never refuses to start because of its memory |
| `_write(counts)` | save it. **Atomic**: write a `.tmp` file, then `os.replace` swaps it in one step, so a crash or power cut leaves the old file or the new one, never half of one |
| `record(id)` | read, add 1, write (called by `ml run` after a successful real run — not for secrets or emoji) |
| `clear()` | delete the file |
| `top(n)` | most used first: `key=lambda pair: (-pair[1], pair[0])` = highest count, then alphabetical |

The file holds only ids and counts (`{"counts": {"app:Obsidian": 14}}`), never what you typed, and lives in `~/Library/Application Support/`, **outside the
git project**: it is personal data. `__init__` stores the two values on `self`; the other methods read them back as `self.path` / `self.enabled`.
The bonus is applied in `mysearch.rank` (chapter 6): `count × usage.boost_per_use`, capped by `usage.max_boost` (< 20).

### 7.5 Try it
```bash
ml list | grep app:            # the apps myapps found
ml search --json -- "yt hello" # a quicklink built by build_url
ml history --limit 5           # what myhistory remembers
ml history --clear             # forget it all
```
> **You should now be able to answer:** *Why is `ConfigError` defined in `mytypes.py` and not in `myconfig.py`? Why does `_write` write a temporary
> file first? What happens to `find_apps` when `~/Applications` does not exist? What does `quote_plus("a b&c")` return?* (`a+b%26c`.)

---

## Chapter 8 — Help and bookkeeping: `myhelp.py`, `mycatalog.py`, `myreadme.py`, `myversion.py`

### 8.1 `myhelp.py` — one idea, eleven times
`help` is a memory aid for *your* Mac: aliases, shell functions, AeroSpace keys, snippets, skills, cheat sheets, scripts, system facts, the
launcher's own commands, screenshots, and "about". Eleven different sources, **one** simple pattern:

```python
def something_rows(config, runner) -> (rows, problem):
    # read a source (a shell, a file, a folder) and return
    #   rows    = a list of Row(uid, title, subtitle, detail, target)
    #   problem = "" if all is well, else ONE sentence: what is missing and how to fix it
```
A **loader never raises** for a missing file: for a help system that is a normal situation, so it becomes a row *"Nothing to show for aliases:
file not found … (help.aliases_file)"*. The file has five parts:

| Part | Content |
|---|---|
| 1 | `TOPICS` (emoji, description, badge), `SYNONYMS` (`zsh_alias` → `aliases`), `CACHED` (the slow ones), `Row` |
| 2 | helpers: `resolve_topic`, `comment_above`, `read_text`, `first_line` |
| 3 | **one loader per topic** (`alias_rows`, `function_rows`, `aerospace_rows`, `espanso_rows`, `skill_rows`, `keys_rows`, `script_rows`, `system_rows`, `launcher_rows`, `screenshot_rows`, `about_rows`) |
| 4 | `LOADERS` (the phone book *topic → loader*, like `ACTIONS`) and `load_rows` + the cache |
| 5 | `row_item`, `topic_items`, `problem_item`, `parse_help_query`, `help_search`, `help_end` |

**Following `help aliases ll`:**
1. `parse_help_query("help aliases ll")` → topic `aliases`, filter `ll`, and how many characters to colour.
2. `load_rows(config, "aliases", runner)` → is there a young-enough cache entry? use it; else `alias_rows` runs `zsh -ic alias`
   (**we ask the shell**: only it knows the aliases that are really active, some come from plugins), parses the `name='value'` lines with
   `parse_alias_output`, adds the comments you wrote above each alias in `help.aliases_file` (`comment_above` walks *upwards* collecting `#` lines),
   and stores the rows in the cache.
3. `row_item` wraps every `Row` in an `Item(kind="help", action="copy_snippet")`: Enter shows the `detail`, Enter again copies it. The row's
   `keywords` are its subtitle and the first 400 characters of its detail, so you can find a row by words **inside** it.
4. `rank(items, "ll", fuzzy=False)` — no "letters in order" matching: against long texts it would match almost anything.

**Why a cache?** `zsh -ic alias` starts a whole interactive shell (about a second). The rows of the slow topics are stored in a JSON file with the
time they were made and reused for `help.cache_seconds`; `ml help --refresh` ignores it. If the cache has an old format (`TypeError`) it is simply
rebuilt: *a cache must never be a source of errors*. `asdict(row)` turns a `Row` into a dict, `Row(**r)` rebuilds it (`**` unpacks a dict into keyword arguments).

**Parsing other people's files, three techniques you can reuse:**
* **Regular expressions** (`FUNCTION_START`, `ALIAS_DEFINITION`, `SECTION`, `ECHO_LINE`, `ANSI`, `FRONT_MATTER`). `re.S` lets `.` match newlines; `re.M` makes `^`/`$`
  match at every line; `(?P<name>…)` is a *named group* you read with `m["name"]`.
* **A real parser when one exists**: AeroSpace's config is TOML, read with `tomllib` (standard library, Python 3.11+) into nested dicts:
  `data["mode"]["main"]["binding"]` is `{"alt-h": "focus left", …}`. `x or {}` guards against a section that exists but is empty.
* **Counting braces** (`function_blocks`) to find where a shell function ends. It is *not* a real parser (a brace inside a string fools it) but is right for
  ordinary scripts, and the comment says so honestly. Know the limits of your shortcut and write them down.

`_out(runner, command)` runs one command through the injected runner and returns its text (or `"not installed"`/`"unknown"`): that is what makes
`system_rows` testable — the fake runner answers `sw_vers`, `uname`… with canned text.

### 8.2 `mycatalog.py` — data, not logic (on purpose)
"What commands exist, and how do I use each one in the launcher and in the terminal?" is knowledge. Instead of repeating it in the docs, the help and the
tests, it lives in **one list**: `entries(config)` returns an `Entry(word, summary, launcher, cli, text, section)` for every command, and `EXAMPLES` has one
worked example per word. `entries` is a *function* taking the config (not a constant) because the words can be renamed in the settings: if `kill_word`
is `"quit"`, the help must say `quit`. Three consumers keep it honest: `help launcher` (`launcher_rows`), `help <word>`, and the **tests**, which fail
if a launcher word or an `ml` command has no entry, or if `use_cli.md` does not mention it.
*To add a command to the help: one `Entry` + one line in `EXAMPLES`.*

### 8.3 `myreadme.py` — a program and a human sharing one file
The image tools remember what the model said about each picture in a `README.md` inside the scanned folder (you can read it, edit it, copy the folder
to another Mac and keep the knowledge). The trick is **two marker comments**:
```
<!-- mylauncher:images:start -->
## Image descriptions
Updated: 2026-11-22 09:31:07
Model: qwen3.8:27b

- `images/jesusChrist.jpg`: a long description written by the model ...
<!-- mylauncher:images:end -->
```
The program only touches what is between the markers; everything else you wrote stays **byte for byte**. `read` returns `(updated, model, {name: text})`,
`block` builds the text, `write` replaces the old block (or appends one), and `is_fresh` answers *"is this picture already described and unchanged since?"*
— the efficiency trick: the model (minutes per picture) is asked again only for a picture that is not listed, is newer than `Updated`, or was described by
another model. `write` uses the same **atomic** pattern as `myhistory` (temporary file, then swap).
The regular expression `^- `(?P<name>[^`]+)`: (?P<text>.*)$` reads: start of line, a dash, a space, a backtick, **one or more characters that are not a backtick**
(the name), a backtick, `": "`, then the rest of the line (the text).

### 8.4 `myversion.py` — which files are these?
`VERSION`, `STEP`, `BUILT` are plain text you change at each delivery. The interesting part is the **fingerprint**: a SHA-256 *hash* is a long number computed
from bytes; change **one byte of any file** and it changes completely. `fingerprint()` feeds the hasher every Python file's relative name and content (in
**sorted** order, essential so every Mac computes the same number) and keeps the first 8 hex characters. Two Macs with the same fingerprint have the same
code, which is how a half-copied zip (old `cli/`, new `app/`) is spotted by `ml about`.

### 8.4b `myclihelp.py` and the manuals `mymanual_engine.py`, `mymanual_ai.py`, `mymanual_images.py`, `mymanual_prayer.py`, `mymanual_website.py`, `mymanual_system.py` (Step 20.64)

`ml COMMAND -h` prints a full manual. The machinery is `myclihelp.py`: `FriendlyParser` (an ArgumentParser whose `error()` prints the error AND the whole manual of the command, exit 2), `ManualFormatter` (keeps line breaks, wraps to the terminal width), `apply_manuals(parser)` (called at the end of `make_parser`: puts the description, the detailed help of every option with its "Launcher window:" line, and the epilog into every sub-command) and `GROUPS` (the topics of `ml -h`). The TEXTS are data, one `register("command", ...)` call each, in the six `mymanual_*.py` modules. `tests/test_clihelp.py` fails when a command or option has no text, when a text names something that no longer exists, when an example does not parse, or when a document named under READ NEXT is missing. Recipe: add the argparse line, then its `args` and `gui` text; the test tells you what is missing. Guide: `docs/cli-help.md`.

### 8.4c `myobsidian.py`, the `obsidian` command and the Temporal folder (Step 20.65)

`ml obsidian NAME` opens a document in Obsidian; `addLink` / `addText` append one line. `myobsidian.py` is plain logic: `parse` checks `conf/obsidian.json` (names are one word, unique, not `addLink`/`addText`; `add_link_to` / `add_text_to` must name a document) after `mypaths.expand_tree`; `load` reads `conf/obsidian.json` or the shipped `defaults/obsidian.json`; `uri`/`open_command` build `open obsidian://open?path=<percent-encoded path>`; `add_link` / `add_text` append (creating the file with a heading; the same URL is never added twice); `switch` goes to the AeroSpace workspace, best effort. `cmd_obsidian` in `mylauncher.py` only wires the injectable `runner`, so tests never start a program. The launcher rows are `obsidian_items`.

### 8.4d `shrink_images.py` and the image weight check (Step 20.66)

`extras/shrink_images.py` (Pillow, run with the toolkit's python by `cmd_shrink_images`): `plan` decides per file (best quality first, accepted only if under the limit and `psnr` >= 40 dB, else left alone), `apply_plan` backs up then replaces through a temporary file + `os.replace`. `site_content.find_heavy_images` lists files above a limit for check-website; `hide_squirrel_rules` removes the `image-file-size-warn` findings from squirrel's report.

### 8.4e `myfixalt.py` (Step 20.69)

`cli/myfixalt.py` (stdlib only, run by `cmd_fix_alt`): `mask_code` hides code/front matter, `scan_text` finds Markdown, `<img>` and `figure` pictures with a weak alt (`weak_reason`), `resolve_image` finds the file, `describe_all` asks Ollama (through `myassistant`) once per picture with a cache file, `new_text`/`apply_page` rewrite a page after backing it up (temporary file + rename), `report_text` writes Temporal/fix-alt.md, `find_root` asks the toolkit for HUGO_ROOT.

### 8.4f `myfixfm.py` (Step 20.75)

`cli/myfixfm.py` (stdlib only, run by `cmd_fix_front_matter`): `split_page`/`parse_blocks`/`set_field`/`render` edit only the front matter lines, `weight_for` makes the same random weight from the page path, `digest`/`build_prompt`/`parse_answer` ask the model for language + keywords as JSON, `process` keeps a cache and stops after 3 failures in a row, `run` previews or (`--apply`) writes through `myfixalt.safe_write`. `add_section_titles` (Step 20.76) adds the titles of the section to pages with almost no text. The Hugo site folder is found by `site_root` in `mylauncher.py`.

### 8.4g `myfixdesc.py` (Step 20.77)

`cli/myfixdesc.py` (stdlib only, run by `cmd_fix_description`): reuses `myfixfm.scan`/`set_field`/`render`/`quote` and `myfixalt.safe_write`. `find_reasons` marks each page `missing`/`duplicate`/`short`/`long` (the first page of a duplicate group keeps its text), `build_prompt`/`parse_answer`/`clean_description` ask for and tidy ONE description (cut at a sentence or word, at most 160 characters), `process` keeps a cache, refuses a new text equal to any other page's, and stops after 3 failures in a row; `run` previews or (`--apply`) writes only the `description` line.

### 8.5 Try it
```bash
ml help                       # the topics
ml help aliases git           # your aliases about git
ml help launcher              # every command with GUI, CLI and Example
ml help timer                 # the row of one command
ml about                      # version, files, fingerprint, Python, settings
ml --version
```
> **You should now be able to answer:** *What does a loader return when its file is missing, and why not an exception? Why is the cache ignored with `--refresh`
> and rebuilt on `TypeError`? What two things does a test check about `mycatalog`? Why must `python_files` be sorted before hashing?*

---

## Chapter 9 — Secrets and emoji: `mysecret.py`, `myemoji.py`, `tools/`

### 9.1 `mysecret.py` — the file that must be read slowly
Security code is the code where you want to read every line. The file has six parts:

| Part | Functions | Job |
|---|---|---|
| 1. Shape + file format | `Secret`, `parse_value`, `split_notes`, `parse_secrets`, `parse_all` | text of the file → list of `Secret` |
| 2. The Keychain doors | `keychain_get`, `keychain_set` | the **only** two functions that talk to `security` |
| 3. Writing back | `format_value`, `rewrite_values`, `_write_keeping_mode` | change one value, touch nothing else |
| 4. Synchronisation | `sync_file`, `scrub_names`, `read_secrets` | file ⇄ Keychain |
| 5. Safety | `add_name`, `file_problems`, `ensure_file` | permissions, git, creating the file |
| 6. What the window shows | `mask`, `table`, `vault_text`, `build_secret_items`, `edit_item`, `set_notes` | rows |

**The key idea — two places, one source of truth.**
```
 Keychain (encrypted by macOS)  = the ONLY place a value lives for good
 secrets.env (a text file)      = a VIEW: names, comments, notes — and values only while YOU are editing
```
You type `google=newpassword` in the editor (a *pending change*). The next time anything reads secrets, `sync_file` runs:
* **import**: `google` has a real value → `keychain_set(...)` → the line becomes `google=` again. If the Keychain refuses, **the value stays in the file**: nothing is ever lost silently.
* **export** (only just before `keep_secret` opens the editor): every empty line is filled from the Keychain so you can see and change it.

**The Keychain doors.** `security find-generic-password -s SERVICE -a ACCOUNT -w` prints a value; `add-generic-password -U … -w VALUE` stores/updates one
(`-U` = update if it exists). Both are called through the **injected `runner`**, so the tests use `FakeKeychain` and no real Keychain is touched. Both return
`(result, problem)` pairs instead of raising: the caller always gets an answer. Exit code **44** is `security`'s "item not found": a normal case, explained with
the command that fixes it.

**Text surgery.** The file is also edited by you, with comments and multi-line notes, so the program may change **only the value after `=` of one line**.
* `parse_value` reads `abc`, `"a b"`, `'x'` or `abc  # comment`; `format_value` is its **inverse** (a value with spaces at the ends, a leading quote or ` #` is wrapped in
  double quotes; a value with a line break cannot be written, so the line stays empty and the value stays in the Keychain). Always ask the *round-trip question*:
  *if I write this and read it back, do I get the same thing?*
* `rewrite_values` is the surgeon: `splitlines(keepends=True)` keeps each line's ending so nothing shifts; `offset` tracks where each line starts to know if it is inside a
  **protected span** (a `private_notes` block); a line whose new value equals the old one is not even touched.
* `split_notes` uses `re.sub(pattern, function, text)`: the *function* is called for every match, **remembers** the notes in a dict (a closure writing to the outer
  variable) and returns `""`, so the notes vanish from the text parsed next.
* `partition("=")` cuts at the **first** `=` only: a base64 key may contain `=`.

**Permissions.** `os.open(path, …, 0o600)` creates the file readable and writable by the owner only **from the first byte**. Writing first and `chmod` afterwards would
leave a moment when other users could read it. In `0o600` each digit is *owner/group/others* and 6 = read+write. `file_problems` tests `mode & 0o077`: if *any* group/others
bit is set, report it; then it walks up the parent folders looking for `.git`, because a secrets file inside a git project may be committed by accident.

**The rows.** `build_secret_items` orders them: problem rows, `all`, `private_vault`, then one per secret. Their action is `copy_secret` (chapter 3): copy, then empty the
clipboard later **only if it still holds the secret**. The subtitle legend: 🔒 value read from the Keychain, 📝 has private notes.

> **You should now be able to answer:** *Why is the file created with `0o600` at creation and not chmod-ed afterwards? What happens if the Keychain refuses a value? Why does
> `rewrite_values` skip lines inside notes blocks? Why does `partition("=")` and not `split("=")` matter?*

### 9.2 `myemoji.py` — searching 1,600 emoji
**What an emoji really is.** A character (or a few glued together) from Unicode. `🧠` is **one** code point, U+1F9E0. `❤️` is **two**: U+2764 followed by U+FE0F, the
*variation selector 16* ("draw me as a colour emoji"). Python strings are sequences of code points, so `len("🧠")` is 1 and `len("❤️")` is 2.
Try: `python3 -c "print(len('🧠'), len('❤️'), [hex(ord(c)) for c in '❤️'])"` → `1 2 ['0x2764', '0xfe0f']`. That is why `bare()` removes the VS16 before comparing:
otherwise your favorite ❤️ would not match a plain ❤.

Five parts: (1) data and vocabulary (`CATEGORIES`, `CATEGORY_WORDS`, the frozen `Emoji` dataclass, whose `label` is an `@property` — a method you read without brackets, computed from
`CATEGORIES` so it cannot get out of date); (2) loading (`load_all` reads the JSON **once** into a module variable and uses `global` to assign it; `Emoji(*row)` unpacks a list into arguments);
(3) understanding a query (`match_category`, `split_query`: `smileys happy` → `("smileys", "happy")`); (4) `search`; (5) favorites.

**`search` scoring.** Every typed word must be found (a word found nowhere gives −1 and drops the emoji). Per word: **+4** a whole word of the name or the extra words, **+3** a name
word starts with it, **+2** an extra word starts with it, **+1** merely inside. The scores add up. Sorting by `(-score, original position)` puts the best first and, on a tie, keeps the
original order — which preserves the *favorites first* order the caller prepared. Example: `pray` → 🙏 (extra word *pray*, +4) beats something that only contains "pray" inside a word (+1).

**`select`** is the one function behind `emoji …` in both the window and `ml emoji`: a category word → that category (or your favorites); else words → everything, **favorites first**
(sorting by `bare(char) not in favorites` puts `False` before `True`, and `sorted` is stable); else nothing typed → show the list of categories.
Favorites are a small JSON file written atomically; `ensure_ascii=False` keeps `🧠` readable in it. An emoji missing from the data (a newer one) gets a made-up entry named by Python's
own Unicode table, so `emoji-add` still works.

### 9.3 `tools/` — where the data comes from (you never need to run these)
Python has no list of emoji with categories, so two tiny tools built `cli/emoji_data.json` once:
1. `tools/dump_emoji.mjs` (**Node**): JavaScript's regular expressions know Unicode **properties** (`/\p{Emoji}/u`: "is this character an emoji?"), which Python's `re` cannot ask, and
   `Intl.DisplayNames` knows every country's English name. A flag is **two regional-indicator letters** (Spain = `ES` = U+1F1EA U+1F1F8); the tool tries every pair `AA…ZZ`.
2. `tools/make_emoji_data.py`: the official name from `unicodedata.name`, a category from **code-point ranges** (sets built with the helper `R(...)`, hexadecimal numbers as in the Unicode
   charts), extra search words from `ALIASES`, then JSON. `for … else` in `main` runs the `else` only if the loop ended **without** `break`: "no category claimed this code point".
To improve a category: move the code point between the sets and re-run the two commands in the docstring.

### 9.4 Try it
```bash
ml emoji                      # the categories with counts
ml emoji pray                 # 🙏 first
ml emoji-add brain            # asks which if several match
ml emoji my_favorites
ml secret                     # names and values (values come from the Keychain)
ml secret-set demo "a value"  # then:  ml secret demo
ls -l ~/.config/mylauncher/secrets.env   # -rw-------  (600)
```
> **You should now be able to answer:** *Why does `len("❤️")` give 2? What does `bare()` fix? What does the favorites-first sort rely on? Why was Node used to build the emoji data?*

---

## Chapter 10 — Snippets, editing and commands: `myexpander.py`, `myespanso.py`, `myedit.py`, `myexecute.py`

### 10.1 `myexpander.py` — reading another program's files
Espanso (a text expander) keeps its snippets in YAML files. mylauncher **does not expand anything while you type**; it reads the same files so you can *find* a
trigger in the launcher and copy its text. One place for your snippets, two tools using them.

**The design rule: be liberal in what you read, honest about what you skip.** Your snippet folder was written for another program. We take only what we fully understand
(a trigger and a plain-text `replace`) and **count the rest with the reason**, so `ml doctor` can say *"12 skipped: has {{...}}"*. We never guess: a snippet with a
`{{clipboard}}` variable would copy the literal text `{{clipboard}}`, which is worse than not offering it. (Hugo shortcodes such as `{{% pborder %}}` look similar but are plain text for
Espanso, so the regular expression `VARIABLE = \{\{\s*[\w.]+\s*\}\}` — double braces around a *name* — leaves them alone.)

| Function | Job |
|---|---|
| `Snippet`, `Scan` | one usable snippet; the **report** of a whole scan (snippets, files read, skipped + why, duplicates, problems, "PyYAML missing") |
| `find_yaml_files` | walk the folder tree. `dirs[:] = sorted(...)` edits the list **in place**, so `os.walk` never enters `.git` and visits folders in a stable order |
| `yaml_loader` | a function *text → data*, or `None` if PyYAML is absent — so the launcher still works without snippets. `CSafeLoader` is the fast C version; *safe* means a file can only describe data, never run code |
| `parse_matches` | **the heart**: one file's data → snippets. Never raises |
| `load_snippets` | the folder: files → `parse_matches` → drop duplicate triggers (first file wins) → a `Scan` |
| `preview`, `group_of`, `describe_groups` | presentation: one-line preview with `⏎`; `;p` groups; group names taken from the file where most of its snippets live |

**`parse_matches`, per entry:** (1) is it a dict? (2) triggers = `triggers: [..]` or one `trigger:` → a clean list; (3) text = `replace` (a bare number becomes text); (4) *dynamic*?
(`vars`, `form`, or a `{{variable}}`) → skip and **write down why**; (5) otherwise one `Snippet` per trigger (an entry with two triggers gives two snippets with the same text).
Details worth noticing: `isinstance(x, (int, float)) and not isinstance(x, bool)` because in Python `True` is an `int`; `Scan` is a *non-frozen* dataclass (we fill it as we go) and uses
`field(default_factory=list)` so every `Scan` gets **its own** list (`snippets: list = []` would share one list between all of them — a classic trap that `dataclasses` refuses);
`except Exception` around each file is deliberately broad: **one bad file must not hide all the others**.

```
- trigger: ";bsite"                    →   Snippet(trigger=";bsite", text="https://justtothepoint.com/", label="", source="bookmark.yml")
  replace: "https://justtothepoint.com/"
```

### 10.2 `myespanso.py` — keeping Espanso out of the launcher window
**The problem:** you type `;pmath` in the launcher to *find* it, but Espanso, running all the time, sees those keys too and **expands** the trigger inside the launcher: it types or pastes the whole text,
replaces the clipboard, and floods the keyboard with events (long texts made copying unreliable and made macOS switch the hotkey off).
**The fix:** Espanso accepts one config file per application. `config_text` writes a tiny one: `filter_title: '^<launcher title>$'` (a regular expression over the window title; `re.escape` makes
`(` and `.` literal, and `'` is doubled because that is how YAML single-quoted strings escape it) and `enable: false`. `config_dir` finds Espanso's `config` folder starting from the snippets folder
and looking at it and its parents (`(folder, *folder.parents)`); `status` is the check `ml doctor` prints; `install` writes the file. Both return **`(ok, message)`**, this project's usual way to
report a result without exceptions.

### 10.3 `myedit.py` — `edit aero` opens a file
Same shape as `myquicklinks.py` (chapter 7): a frozen dataclass, a parser that checks, a loader. Two new ideas:
* **Name from the description.** `"AeroSpace, a tiling window manager"` → name `AeroSpace` (what you search for, before the first comma) and grey text `a tiling window manager`.
  `parse_text_field` holds the checks shared with `execute.json`: *don't repeat yourself*. Its loop over a small table `(("description", …), ("name", …), ("emoji", …))` turns three near-identical `if` blocks into one.
* **Wildcards.** `~/macOS/claude/skills/**/SKILL.md` stands for *many* files. Crib: `*` any characters inside one folder name · `?` one character · `**` any number of folders · `[ab]` a or b.
  `expand` finds the first wildcard, takes everything before it as the fixed *base* folder, lets `glob(..., recursive=True)` list the matches **now** (so a new skill appears without any setting change),
  drops hidden paths, and labels each file by its name — or by its **folder** for `SKILL.md`, because "SKILL.md" says nothing.
A path that does not exist is **not** an error: the row gets the badge *Missing*, so you notice and can fix it.

### 10.4 `myexecute.py` — `execute help` runs a command
Same loading shape (it even reuses `parse_text_field`). The new part is **building a small shell script as text**:
```sh
( [ -f ~/.zsh_functions ] && . ~/.zsh_functions; YOUR COMMAND
)
code=$?                                      # remember how it ended (0 = success)
if [ "$code" -eq 0 ]; then msg="finished"; else msg="failed (exit $code), see the log"; fi
exit "$code"                                 # the launcher learns the real exit code
```
* the command runs inside `( … )`, a **sub-shell**: if your command contains `exit 3`, only the sub-shell exits, so the lines *after* it (the notification) still run;
* a newline before the `)` is deliberate: if your command ends with a `# comment`, a `)` on the same line would be swallowed by the comment;
* `[ -f FILE ] && . FILE;` = "if the file exists, load it" (`.` is `source`); a missing file is not an error. That is how **your zsh functions** exist (aliases do not: they exist only in an interactive shell);
* two modes: **background** (output to a log, a notification at the end) or **terminal** (a window that waits for Enter so you can read the output; started with `open -na Ghostty --args -e /bin/zsh -lc "{command}"`, where `{command}` is replaced by the whole script);
* `terminal: bool | None` has **three** states — true, false, and *not said: use the global setting* — which a plain `bool` cannot express;
* the two protections: `plain()` deletes characters that could break out of a shell or AppleScript string (`"`, `\`, `$`, backtick, newline) from a *name* that is only displayed, and `shlex.quote()` protects paths.
  Rule: **never trust text that becomes part of a shell line**.

### 10.4b `favorites` — the same machine, another list (Step 20.17)
A good example of **not writing new code**. `favorites` needed no new action, no new parser, no new kind of row:
* `build_execute_items(config, entries=None, word=None, id_prefix="execute")` got three optional parameters; `build_favorites_items` calls it with `config.favorites_entries`, the word `favorites` and the id prefix `favorites`. The rows are `execute` rows, so they run through `execute_terminal` / `execute_background` and `confirm` exactly as before.
* `myconfig.py`: `favorites_word`, `favorites_path`, `favorites_entries` (loaded by the same `load_execute`, so a mistake is reported as `favorites.json[2].command …`), a `favorites` section `{word, file}`, and the word joins the "all words different" check and the reserved words of the quicklinks.
* `mylauncher.py`: `detect_mode` returns `"favorites"`; the list branch became a small **dictionary of functions** `{"edit": build_edit_items, "execute": build_execute_items, "favorites": build_favorites_items}[mode](config)`; a hint row; a line in `ml doctor`; `mytheme.py` has the label `⭐ Favorites`; `mycatalog.py` has the entry and its example (the docs tests insist on both).
* **A safety lesson** (`cmd_run`, see 5.4): `ml run favorites` with nothing after the word would have run the **first entry of the list**, and the first favorite is the shutdown. Before the best match is taken, a list word alone is refused: *say which one*. The same hole existed for `ml run execute`; it is closed too. Rule: **a convenience that can pick "the first thing" must never be able to pick something dangerous.**
* `merge_conf.py` copies `defaults/favorites.json` if you have none (it is *your* list: never overwritten).
The shipped list has twelve entries (the 12th, `keepassxc`, was added in 20.19; `merge_conf.py` now adds missing favorites by name) (see `use_gui.md` 4.6b for the table). **Step 20.18 added one optional field, `workspace`:** `ExecEntry.workspace` (checked: one word), and in `build_execute_items` the row's `target` becomes `{ COMMAND` *newline* `} && /path/to/aerospace workspace O`. Three details: the **braces** group the command (even one ending in `&` or a `# comment`) so `&&` applies to the whole of it; **`&&`** means "only if it worked"; and the **full path** comes from `myaerospace.find_command` (a program started at login has a short PATH). Nothing is added when `aerospace.enabled` is false or the program is not found: the command still runs. The *row* still shows the plain command (`subtitle`), only the `target` that is run is longer. Tests run `sh -n` (read, never run) over every shipped command, with and without the switch, so a missing quote cannot ship. `ml` is written as a real command because **aliases do not exist in the non-interactive shell** that runs it (10.4).

### 10.5 Try it
```bash
ml search -- favorites         # your short list
ml run "favorites content_creation" --dry-run
ml doctor                      # snippets: N trigger(s) from M file(s); espanso: ...
ml espanso-config              # what would be installed, and where
ml search --json -- ";p"       # your prompt snippets
ml search -- "edit aero"       # a row per edit.json entry
ml run "execute help" --dry-run
```
> **You should now be able to answer:** *Why does `parse_matches` count skipped entries instead of failing? Why `field(default_factory=list)`? What does `**` mean in a path pattern? Why is the command run
> inside a sub-shell? Why can a `terminal` setting not be a plain `bool`?*

---

## Chapter 11 — The Mac helpers: `mykill.py`, `mynotify.py`, `mypower.py`, `mytimer.py`, `myaerospace.py`, `myunlock.py`, `mysearxsearch.py`, `mytor.py`, `mycontainers.py`, `myopenrouter.py`

Five files, one theme: **ask the system, decide in Python, act through the injected `runner`.**

### 11.1 `mykill.py` — which applications are running?
We ask the system for its process list: `ps -axo pid=,command=`, one line per process: `  812 /Applications/Obsidian.app/Contents/MacOS/Obsidian --flag`.
An application's main program lives in `<Name>.app/Contents/MacOS/`; helper processes (the dozens of *Google Chrome Helper*) live deeper, inside **another** `.app`.
One regular expression reads a line:
```
^\s*(\d+)\s+(.+?\.app)/Contents/MacOS/
   spaces  pid   spaces  the path up to a ".app" that is followed by /Contents/MacOS/
```
`.+?` is a **lazy** match ("as few characters as possible"). For a helper `/A.app/Contents/Frameworks/B.app/Contents/MacOS/x` the first `.app` is *not* followed by `/Contents/MacOS/`,
so the match keeps extending and the group becomes `/A.app/Contents/Frameworks/B.app`; that path contains `.app/` in the **middle**, and `running_apps` skips every such path — which is how
helpers are left out (I checked this by running it, because my first explanation of it was wrong; *test your explanations too*). `/System/Library/` (Dock, Finder, loginwindow) and the names in
`kill.protected` (by default `python`: the launcher itself) are skipped as well. `found.setdefault(path, []).append(pid)` **groups** pids by application.
`alive()` asks `ps -p 1,2,3 -o pid=` and keeps the pids that were printed, using a **set** for the quick "is it in there?". `applescript_quote` escapes the backslash **first**, then the quote:
the other order would double the backslash just added.

### 11.2 `mynotify.py` — one place that knows how to notify
Three methods (`osascript`, `terminal-notifier`, `none`) plus `auto`. Four functions feeding each other: `resolve` (which program will *really* be used: terminal-notifier if installed, else
osascript), `argv` (its command line **as a list**), `send` (run it and return `(ok, detail)`; *ok* means "the helper accepted it", **not** "you saw it": macOS may still hide it, and `osascript`
says "success" even when nothing is shown), and `script_line` (the same as **one line of shell text** for the end of a background script, where the message is in the shell variable `$msg`).
`which=shutil.which` as a default parameter is injection again: tests give a fake `which`, so they never depend on what is installed. Every text that comes from you goes through
`applescript_quote` (a quote in a title must not end the AppleScript string early) or `shlex.quote`.

### 11.3 `mypower.py` — plan and script, never *do*
This file does not restart anything. It **plans and writes a script**; `myactions._power` starts it. Splitting *decide* from *do* makes the dangerous part testable: a test reads the script's
text, and nothing is ever shut down. Why a script at all? `osascript … restart` alone fails when one application says "no" (a terminal with a running `ssh`, a document asking to save, or the
launcher itself). The script: stop other copies of the launcher → ask every app to quit politely (like ⌘Q), in the background with `&` → `sleep grace` → `kill -KILL` the pids still alive
(`kill -0 PID` only **tests** whether a process exists; `&&` runs the kill only if it does) → `sleep 1` → the real restart/shutdown, with nothing left to say no.
* **A lock file as a message.** `mark_asked` writes a marker; `already_asked` compares its modification time with now. A second request within 120 s is ignored (*"reboot two times" is a bug, not a wish*).
  The window also reads it to accept macOS's quit request. Failing to write the marker is ignored **on purpose**: a safety feature must never block the thing it protects.
* `own_pids()` = this process and its parent: never touched, or the script would kill its own launcher.
* `chr(34)` is the double-quote character: inside an f-string of older Pythons you cannot reuse the same quote, so we ask for it by number.

### 11.4 `mytimer.py` — four layers
1. **Parsing** `parse_duration` (text → seconds or `None`): `90`, `5m`, `1h30m`, `1.5m`, `1:30`, `1:02:03`. A colon means *minutes:seconds* or *h:m:s* (digits only). Otherwise words are replaced by letters
   first (`WORDS`, **longest first** so `minutes` is replaced before `min`), then a loop reads pieces with `PART = (\d+(?:\.\d+)?)\s*([hms]?)` — a number, optional decimals, optional spaces, an optional unit.
   `PART.match(text, position)` matches **at** a position and `m.end()` says where it stopped; anything left over means "not a duration". `1h 30` is rejected (ambiguous). `divmod(5400, 3600)` is `(1, 1800)`.
2. **Display** `format_duration` (`5400` → `1h 30m`), `clock` (`90` → `00:01:30`; the `+0.999` makes 0.2 s left still show `00:00:01`).
3. **State: a file per timer.** `start_file`, `running`, `cancel` use one tiny JSON file per running timer in a folder. The window and the menu bar read the folder every second, and the timer's own script
   checks that its file still exists: **deleting the file *is* the cancel button** — a file used as a message. `running` also cleans up dead timers (an end time more than 2 minutes past: a reboot killed the script).
   `cancel` uses `Path(timer_id).name`, which strips any folder part, so `../../x` cannot escape the folder.
4. **The script** `timer_script`: `end=$(( $(date +%s) + N ))` then `while [ now -lt end ]; do sleep 1; done`. It asks the **clock** every second instead of one long `sleep`, so a Mac that sleeps in the middle rings
   as soon as it wakes. Then: notify (`script_line`), ring (`afplay` in a loop, falling back to the terminal bell), `say` a sentence, and optionally raise then restore the system volume. All quoted with `shlex.quote`.

### 11.5 `myaerospace.py` — go to the app's workspace
`find_command` shows a real-life trap: a program started at **login** has a short `PATH` (no `/opt/homebrew/bin`), so *"it works in my terminal"* is not enough; it tries the setting, then `PATH`, then the usual places.
`next((x for x in places if exists(x)), "")` is the idiom for *first match, or a default*. `read_rules` reads `aerospace.toml` (TOML via `tomllib`, with `try: import tomllib / except ModuleNotFoundError` keeping older
Pythons working, only without this feature). `bundle_id` reads an application's identity from `Contents/Info.plist` (Apple's *property list*, binary: open with `"rb"`, parse with `plistlib`), e.g. `com.microsoft.VSCode`.
`workspace_for` decides in priority order: your explicit setting by name → a rule whose app-id equals the bundle id → a rule whose regex matches the name; the first hit wins and `""` means *do not move*.
A broken user-written regex (`re.error`) is skipped, not fatal. `read_id=bundle_id` as a default parameter lets tests pass a fake reader.

### 11.5b `myunlock.py` — open a password app with a secret from the Keychain (Step 20.20)
**The idea:** the master password of KeePassXC and of the Mac's *Passwords* app already lives in the Keychain (`mysecret.py`). `ml unlock keepassxc` fetches it and hands it to the app. **What you write** is only a *pair*, in `conf/myconfiguration.json`, section `unlock`: `app` (the name you type) and `key` (the *name* of the secret; the value is never written anywhere), plus `database` for KeePassXC.
**Two apps, two techniques** (the file is short because it shows both):
1. **KeePassXC has a command-line option**, `--pw-stdin` ("Reads password of the database from stdin", its manual page). `unlock` starts the program itself with `subprocess.Popen([program, "--pw-stdin", database], stdin=PIPE, ...)` and **writes the password into that pipe**: `process.stdin.write(password + "\n")`, `close()`. A *pipe* is a private tube between two programs, so the password never appears in `ps`, a log or the shell history. `start_new_session=True` lets KeePassXC live on after `ml` ends.
2. **The Passwords app has no such option.** We `open -a Passwords`, wait `wait` seconds for its lock screen, and run an AppleScript that **types** the password (`keystroke`) and presses Return (`key code 36`). Two safety details: the password reaches `osascript` in an **environment variable** (`ML_UNLOCK_PW`, read in the script with `system attribute`), not on its command line where `ps` would show it; and when the app **was already running** (`pgrep -xq`) nothing is typed, because it is probably unlocked and the password would land in a search box. Typing needs *System Settings > Privacy & Security > Accessibility* for the program that runs `ml`.
**Testing without touching the Mac:** `unlock(entry, password, program, *, popen=..., run=..., sleep=..., exists=...)`: every system call is a parameter with the real one as default, so the tests pass fakes and check *what would have happened* (the pipe received `s3cret\n`, the password is in no argument list, a running app gets no keystrokes). **Not tested on a real Mac:** the pipe into KeePassXC and the keystrokes into Passwords.
`cmd_unlock` in `mylauncher.py` is the thin wrapper: find the pair (`find_app`, any case), read the Keychain (`keychain_get`), call `unlock`, print one line. Without a name it lists the configured apps and exits with 2 (it never opens "the first one"). The favorites `keepassxc` and `passwords` just run `ml unlock keepassxc` / `ml unlock Passwords`.

### 11.5c `mysearxsearch.py` — one polite search (Step 20.21)
**The idea:** SearXNG asks other engines for you, from your IP; ask too often and they refuse, then SearXNG switches them off for an hour or a day. So the module makes **one** request and, when it is *denied*, waits in powers of two and gives up after four. Read it in this order:
* `is_denied(notes)`: a regular expression (`BLOCKED`, `re.IGNORECASE`) over the engine notes ("brave: too many requests"). A *denial* is **nothing came back AND a note matches**; an empty answer with no complaint is an honest "no results" and returns at once.
* `search(query, settings, *, fetch, sleep, say, notify, open_page, ask)` is the loop: `for denial in range(1, max_denials + 1)`; `wait *= 2` after every denial; `break` on the last one so it never waits for nothing; a `SearxProblem` (my own exception class: an *expected* problem whose message says what to do) at the end. **Look at the signature:** every contact with the world (the HTTP request, sleeping, the notification, the browser, the question) is a **parameter whose default is the real thing** — the same trick as `myunlock.unlock`. The tests pass fakes and the "wait 30, 60, 120 seconds" test runs in milliseconds.
* `fetch` uses `urllib` only (standard library): `urlencode` builds the query string, `urlopen(..., timeout=)` asks, `HTTPError`/`URLError` become messages (403 = the JSON format is off, 429 = the limiter); the answer is read with a size limit (`read(MAX + 1)`) and parsed with `json.loads`.
* `parse` keeps only http(s) links, drops duplicates and the `exclude` sites (`excluded` compares the host with `==` or `endswith("." + d)`, so `m.youtube.com` is caught but `notyoutube.com` is not).
* `notify` writes the terminal bell `"\a"` and runs `osascript` with the text as an **argument** (`on run argv ... item 1 of argv`), never glued into the script, so no quote in the text can break it. `captcha_page` picks the engine's own page from a dictionary.
`cmd_search` in `mylauncher.py` is the wrapper (`ml searx`), `build_search_searx_item` in `myexecute.py` builds the launcher row (the question goes through `shlex.quote`, so `it's $HOME; rm -rf x` is one harmless word), and `parse_searx` in `myconfig.py` checks the section `searx`. **Not tested against the real engines:** their reaction, and whether solving a CAPTCHA in Zen helps SearXNG's own requests (probably only sometimes).

### 11.5d `mytor.py` — a container as a service (Step 20.22)
**The shape** is the same as everything in this chapter: a few small functions, each contact with the world a **parameter with the real thing as default** (`run=default_run`, `sleep=time.sleep`, `is_open=port_open`, `app=DOCKER_APP`), so `TorFakes` in `tests/test_step20.py` tests Docker, the port and curl **without any of them**. Read in this order: `TorSettings` (a frozen dataclass with defaults; `compose_path` is a *property*: a method you use like an attribute, computed from `compose_file` or from `INSTALL_DIR`, the folder of this code, found with `Path(__file__).resolve().parent.parent`, which is why the compose file is found wherever the folder lives); `docker_ready` (`docker info` has exit code 0 only when the engine answers); `ensure_docker` (`open -g -a Docker`, then a polling loop `while not ready: sleep(2)` with a time limit, because a loop without a limit is a hang waiting to happen); `compose_command` and `compose_env` (the port goes to the compose file through the environment variable `TOR_PORT`, read there as `${TOR_PORT:-9050}`: a default when the variable is unset); `start` (up, then wait for the port with `socket.create_connection`); `stop`; and `monitoring`: `curl_command` builds the argument list (**a list, never a string glued together**, so no shell is involved and no quoting problem exists), `public_ip` parses JSON, `check_site` applies the rule `code[:1] in ("2", "3")`, and `monitoring` assembles the report and the verdict. A `TorProblem` (my own exception class for *expected* problems) is turned into exit code 1 and a message by `main_action`; `cmd_tor` in `mylauncher.py` prints it. **Honest limit:** many sites refuse Tor exit nodes; a 403 is reported with that warning.

### 11.5d2 `mycontainers.py` — throw-away containers (Step 20.42)
One table, `SPECS`, says what each name is (image, background or terminal, port); `run_command(spec)` builds the `docker run` line; `start` and `stop` do the work with `run=`, `sleep=`, `is_open=`, `interactive=` and `notify=` as parameters (tests use a `FakeDocker` that remembers which containers exist). **The rule is in the design:** `--rm` and a fixed name at start; at stop `docker stop`, then `docker rm -f`, then a check that the name is gone (otherwise an error that names the command to run by hand). The web ones publish only on `127.0.0.1`, each on its own port; the notification (`notify=`) carries URL, user and password.

### 11.5d3 `myopenrouter.py` — the three AI commands through OpenRouter (Step 20.45)
The twin of `myassistant.py`: same prompts (`load_prompts`, `build_prompt` are **reused**), same README memory for pictures, same exit codes, but the model is hosted. It uses **only the standard library** (urllib) and the macOS `security` command, because `openrouter.py` lives in another project and needs `requests` and `keyring`, which the mylauncher `.venv` does not have. Pieces: `get_key` (Keychain, then `OPENROUTER_API_KEY`), `payload` (an OpenAI-style `messages` list; a picture is a base64 `data:` URL part), `stream` (server-sent events: skip `:` comment lines, stop at `[DONE]`, text in `choices[0].delta.content`, an `error` object in the middle of the stream is an error even though HTTP said 200), `attempt` (a busy model is asked again, only when nothing was printed yet), `ask`. Every outside thing (opener, runner, sleep, env) is a parameter, so the tests never touch the network. Full user guide: `docs/llm.md`.

### 11.5d4 `myrevise.py` — review the prayer before it is posted (Step 20.46)
Small **pure** functions (text in, text out, no network, no model), so each is easy to test: `revised_path` (where `DATE-prayer-revised.md` lives), `image_names` (the picture names a Markdown text mentions, found with one regular expression), `plain_text` (the text without picture lines: clipboard and Facebook), `site_markdown` (local picture names become `/prayer/images/NAME`), `split_prompts` (three arguments, or one text with `|`), `all_pictures`, `switch_lines` and `picture_report` (the list of every picture and which are in use). The commands that use them are `cmd_prayer` and its helpers in `mylauncher.py`: they call `cmd_daily_gospel`, `mypost` and `myfacebook` as functions rather than copy them. The design choice: **one file decides** (the revised document), so there is no hidden state about "which picture is chosen". `myfacebook.run` got one optional argument, `text=`, so it can post the revised text.

### 11.5d4c `myquotes.py` — quotes for an article, and a new quote in the fortunes file (Step 20.51)
A port of your `content_quotes.py` that keeps only what mylauncher needs: your fortunes file is the one source. `parse_fortunes` / `load_quotes` read it (a folder works too), `page_profile` weighs the words of the article, `rank` and `choose` apply your rules (author required, length, on-topic first, shared words, not already in your site, one per author), `propose` runs them all. `add_quote` is the only function that writes: it APPENDS `%`, the quote and `    -- Author` and refuses a duplicate. `cmd_quotes` and `quotes_items` are in `mylauncher.py`.

### 11.5d4b `myprompt.py` — an Espanso prompt on a document (Step 20.49)
`scan` reads ONLY the Espanso files named in `myollama.files`, with the reader of `myexpander.py` (`find_yaml_files`, `parse_matches`), so a snippet with variables is reported as "not usable" instead of being sent half-expanded. `normalize` makes `;pmath`, `pmath` and `PMATH` the same trigger (an unquoted `;` is cut by the shell). `find` gives the exact prompt or suggestions, `compose` puts the prompt before the document, `read_document` turns a missing/empty/binary file into a sentence, `body` is the request of `explain` plus `options.num_ctx`. `cmd_myollama` and `myollama_items` (the launcher rows) are in `mylauncher.py`; the model call is `myassistant.generate`, shared with `explain`.

### 11.5d5 `myshortcuts.py` — the data of the shortcuts window (Step 20.48)
Pure functions, no screen. `load` reads `conf/shortcuts.json` (sections, each with `shortcuts`: `shortcut` + `description_action`) and checks every part, with errors that name the section number. Two optional automatic sources add rows you did not write: `aerospace_rows` (the `binding` tables of `aerospace.toml`, with `pretty_key` and `humanize` turning `alt-shift-o` / `workspace O` into words) and `functions_rows` (the shell functions found by `myhelp.function_blocks`). A row you wrote wins over an automatic row with the same shortcut. `columns_for` and `balance` decide the layout (greedy: each section into the shortest column; a section is never cut); `as_text` is the same data for `ml shortcuts --print`.

### 11.5d6 `myshortcuts_app.py` — the shortcuts window
A SEPARATE small program (started by `cmd_shortcuts` with `spawn`), so it cannot disturb the launcher's hotkey. `size_for` (94 % of the screen, centred), `build` (a Canvas holding a Frame of columns; scrolls with wheel, arrows, Page keys, Space), `bring_to_front` (PyObjC `activateIgnoringOtherApps_` + Tk `focus_force`, so Esc reaches this window), `show` (a mistake in the file is displayed in the window), `main`. Esc and Cmd+W close it; clicking elsewhere does not.

### 11.5e The clipboard helpers in `myunlock.py` (Step 20.22)
`put_in_clipboard(text, clear_after, run=, popen=)` was cut out of the Passwords code so a second feature could reuse it: `copy_secrets` (the favorite `bankinter`: `sep.join(values)`). Three safety details, each with a test: the text enters `pbcopy` through its **standard input** (`run(["pbcopy"], input=text)`), never as an argument that `ps` would show; the background shell that empties the clipboard receives only a **SHA-256 fingerprint** (`hashlib.sha256(text.encode()).hexdigest()`), never the text; and it compares the fingerprints before clearing, so a clipboard you changed meanwhile is respected. The messages and notifications contain only secret **names**.

### 11.6 Try it
```bash
ps -axo pid=,command= | head -5              # what mykill reads
ml search --json -- "kill ob"                # running apps whose name has "ob"
ml notify-test                               # which method, and did the helper accept it
ml timer 1h30m --dry-run ; ml timer list     # parse and show (the dry run starts nothing)
python3 -c "import sys; sys.path.insert(0,'cli'); import mytimer as t; print(t.parse_duration('1h30m'), t.parse_duration('1:30'), t.clock(90))"   # 5400 90 00:01:30
ml run --id cmd:shutdown --dry-run           # prints the plan; nothing happens
```
> **You should now be able to answer:** *Why does `mykill` skip a path that contains `.app/` in the middle? What does `kill -0` do? How can deleting a file cancel a timer? Why does the timer ask the clock every second?
> Why does `find_command` look in fixed places? Why is `mypower` split into planning and doing?*

---

## Chapter 11b — `{mylauncher}`: one folder, any place (Step 20.22)
In `myexecute.py`, `INSTALL_DIR = Path(__file__).resolve().parent.parent` is the folder that holds `cli/`, `app/` and `conf/` (this file is `cli/myexecute.py`: `.parent` is `cli/`, `.parent.parent` is the project). `expand_placeholder(command)` replaces the text `{mylauncher}` by it (quoted with `shlex.quote` only if the path has a space), and `build_execute_items` does it for every row of `execute`, `favorites` and `docker`. **Why:** the shipped lists said `bash ~/macOS/mylauncher/cli/ml ...`, which works only when the folder lives exactly there; with the placeholder the whole folder can be copied anywhere. `docs/portability.md` lists what is still not portable and why.

## Chapter 12 — AI and content: `myassistant.py`, `myimage.py`, `mybriefing.py`, `mynews.py`

Four files that fetch things from outside (a local model, an image generator, your calendar and mail, news sites) and turn them into text or files. They share one lesson: **the outside world fails, so every call is a parameter and every failure is a sentence, not a crash.**

### 12.1 What an API request is (read this first)
Ollama runs on your Mac and listens on `127.0.0.1:11434` (`127.0.0.1` always means *this computer*). We send it a small JSON document with an HTTP POST and it answers with JSON. With `"stream": true` it answers with **many small JSON lines**, one per few words, the last with `"done": true`:
```
{"response": " the", "done": false}
```
Only the standard library (`urllib`) is used, so there is nothing to install. An image travels as **base64**: the bytes turned into plain letters that fit inside JSON.

### 12.2 `myassistant.py`, layer A — talking to the model
| Function | Job |
|---|---|
| `load_prompts` → `build_prompt` | read `conf/prompts.json` (a prompt may be a list of lines, joined; `_`-keys are notes) and fill the `{topic}` hole of the template |
| `payload` | the JSON body: model, prompt, stream, and the optional `think`, `images`, `keep_alive` only when set |
| `stream` | POST, then read the response **line by line while the model is still writing**, printing each piece with `flush` |
| `is_down`, `ensure_server` | tell "not running" from other errors; start `ollama serve` and poll `/api/tags` once per second, at most 20 times |
| `generate` | stream; on *connection refused* start the server and retry **once** |
| `ask` | the whole job of `explain`, `deep_study`, `describe_image`; returns an exit code |

`with ... as response` closes the connection even after an error. `AssistantError` is our own error type: expected problems carry a sentence, `ask` prints it, bugs still show a traceback on purpose. `describe_image` first looks in the folder's README: a picture already described by the same model and unchanged is printed from there (the model takes minutes). A missing model gives the hint `ollama pull`.

### 12.3 `myassistant.py`, layers B and C — find pictures by topic
`find_images(folder, topic)` works in three phases:
1. **List** the pictures. With `names_only` stop here and match on file names (`words_of` splits `jesusChrist_01.jpg` into `jesus christ 01 jpg` with two regular-expression steps). Instant, no model.
2. **Describe** the ones not yet described, saving to the README as a checkpoint every 5 pictures and on Ctrl-C (`except BaseException: save; raise` — clean up, then re-raise the same error).
3. **Ask** the model which numbered descriptions fit, 30 at a time (a long list would not fit its memory). `parse_numbers` accepts `[2, 5, 7]` or "2, 5 and 7", keeps only numbers that exist, removes duplicates. *Never trust what a model returns: validate it.*

The cache key contains path, size, modification time **and** model, so an edited picture or another model simply never finds the old entry: a cache that invalidates itself. `copy_images` never overwrites: `unique_target` returns "same" for identical content (`filecmp.cmp(..., shallow=False)`) or `name_2.ext`, `name_3.ext`, …

### 12.4 `myimage.py` — three backends, one job
`via_mflux` (default, a local program), `via_ollama` (new files detected by modification time), `via_openrouter` (a web service; key from the Keychain, then the environment; returned as base64 and decoded). `make` picks one by name with `if / elif / else: raise`: a **strategy chosen by a string**. A fourth backend = one function, one `elif`, one allowed value in `myconfig`.
Helpers: `split_folder` (the last word is a folder only if it starts with `/`, `~`, `./`, `../`), `slug` (`"A red fox!"` → `a-red-fox`), `unique_path` (never overwrite), `crop` (`sips`, multiples of 16), `convert` (PNG→JPEG; the PNG is removed **only if the JPEG exists**). The API key is never printed, logged or put in an error. `*list` unpacks a list inside another; a *seed* is the starting number of the random noise (same prompt + seed = same picture).

### 12.5 `mybriefing.py` — gather, then ask
`commands` builds the programs to run (calendar, mail, todo; any can be off), `gather` runs each and records `(ok, text)`: **a failure becomes text, never an exception**, so one broken source cannot stop the others; text is cut to `max_chars`. `build_prompt` fills `{today}`, `{calendar}`, `{mail}`, `{todo}`; `run` streams the answer, optionally saves `DATE-briefing.md`, and exits 1 only if **no** source answered. No parsing of the tools' output: the model reads it raw. Less code, nothing breaks when a tool changes format; the price is that the model may misread, fine for a summary, not for money.

### 12.6 `mynews.py` — feeds, cache, search
RSS 2.0, RSS 1.0 and Atom spell things differently (`<item>` vs `<entry>`, two date formats). `parse_feed` strips the XML namespace (`{...Atom}title` → `title`) with `rsplit("}", 1)[-1]`, and `parse_date` tries RFC 822 then ISO 8601, returning `0` when unsure. `fetch_category` uses `ThreadPoolExecutor`: the inner function `one` returns `(url, entries, error)` and never raises, so 20 feeds take as long as the slowest and one dead feed cannot stop the rest. `dedupe` sorts newest first and keeps the first of each address/title.
**The design point:** the launcher runs a search at every keystroke, so it only **reads** the cache; a *Refresh* row or `ml news --refresh` **fills** it. Two speeds, one file. A total failure (offline) never erases the last good cache. `select` keeps the last `days` and requires **all** typed words (`all([])` is true, so no words = show everything).

### 12.7 Try it
```bash
python3 -c "import sys; sys.path.insert(0,'cli'); import myassistant as a; print(a.words_of('jesusChrist_01.jpg'), a.parse_numbers('[2, 5, 99]', 10))"
python3 -c "import sys; sys.path.insert(0,'cli'); import myimage as i; print(i.slug('A red fox, in SNOW!'), i.split_folder('a fox ~/Pictures', '/tmp/out'))"
python3 -c "import sys; sys.path.insert(0,'cli'); import mynews as n; print(n.parse_date('Thu, 26 Nov 2026 10:00:00 +0100'), n.parse_date('2026-11-26T09:00:00Z'))"
ml briefing --raw        # on a Mac with your tools: the raw answers, no model
```
> **You should now be able to answer:** *Why stream instead of waiting? What does `except BaseException: save; raise` do? Why is a model's answer validated? How does the cache key invalidate itself? Why is the launcher not allowed to download news? Why does `gather` return text instead of raising?*

---

## Chapter 13 — the daily-gospel files: `mygospel.py`, `myprayer.py`, `mypost.py`, `myfacebook.py`

Four files that form a **pipeline**, each one using the previous: *get the reading → make the prayer and pictures → make a website post → prepare a Facebook post.* Read them in that order. (Reminder: `ml daily-gospel-all` is not run in this tour; you do it step by step.)

### 13.1 The one rule
**The reading is never written by the model.** It comes from the feed, word for word. The model writes only the prayers around it (and the image prompt, title and description). If the model fails, the reading is still shown with a note. Nothing is invented to fill a gap.

### 13.2 `mygospel.py` — the reading and the pictures
*Part 1, the reading.* `fetch` downloads the feed (with a `User-Agent`, because some sites refuse anonymous requests); `get_gospel` receives it as a parameter `fetcher`, so tests give it canned bytes. `parse` walks the XML to the **first** `<item>` or `<entry>` and returns at once. It reuses `mynews._local` and `_child_text` from chapter 12: no second copy of the namespace logic. In Atom the link is an attribute (`<link href="…">`), not text, hence one extra search. The body is HTML, so `html_to_text` uses Python's `HTMLParser`: `handle_data` collects text, `handle_starttag` puts a space at `<p>`/`<br>`, and `" ".join(text.split())` collapses all whitespace.
*Part 2, the pictures.* `write_prompt` asks the model for `NAME:` and `PROMPT:`; `parse_image_reply` is **tolerant** (bold `**NAME**`, no labels, `<think>` blocks) because models drift from the format you ask. `safe_name` turns `JesusGoodShepherd` into `Jesus_Good_Shepherd` using *lookaround* regexes that match a **position** between a lowercase and a capital letter. `make_images` makes `count` pictures, each with its own seed (`int(now) % 100000 + number`, so tests that fix `now` get the same seeds).

### 13.3 `myprayer.py` — four rooms
1. **Prayer files:** `split_prayers` cuts a text at lines holding only `---` (`(?m)` makes `^`/`$` work per line).
2. **The model:** `strip_answer` removes `<think>…</think>` (lazy `.*?` plus `re.DOTALL`), code fences and outer quotes. `fill` replaces `{holes}` with `.replace`, **not** `str.format`, because a reading may contain `{` or `}`. `compose` asks three questions from one table of `(key, prompt name, prayers file)` in a loop; each is in its own `try/except`, so one failure is appended to `notes` and the loop goes on.
3. **Layout:** `blocks()` returns a list of `(kind, value)` pairs, *what and in which order*; `render` (Markdown) and `render_html` (a web page) only decide *how it looks*. One list, two drawings. `html.escape` is applied to all text put in HTML, always. `pictures[0:1]` is a slice that is a list or empty, never an error.
4. **One per day:** three files named by date (`.md`, `.json`, `.html`). The `.json` is the memory; `prayer_done` says complete = opening and closing and ≥1 question and **no notes** (a note means something failed, so it is worth retrying).
`liturgical_name` is an optional decoration: a broad `except Exception` is deliberate because it must never break the prayer.

### 13.4 `mypost.py` — a Hugo post, uploaded safely
Hugo reads a **front matter** block (YAML `key: value` between `---` lines). `yaml_scalar` writes a value bare only if it is safe and not a special word (`yes`, `no`, `null`, a number); otherwise it double-quotes with `json.dumps` (valid YAML). `bool` is tested before `int` because in Python `True` is an `int`. `make_meta` falls back to the feed title and `first_sentence` if the model fails, so a post is always possible.
The upload is a **plan**: a list of `(what, command, hint)`, built by `plan_upload` and run by `upload`. Same plan-vs-do idea as `mypower` (11.3): `--dry-run` prints exactly what would run. **Pictures first**, checked with `test -s`, then the post, then checked again, so the site never shows a post with missing pictures. `BatchMode=yes` makes ssh fail instead of waiting for a password nobody sees; `shlex.quote` protects every path sent to the remote shell.

### 13.5 `myfacebook.py` — the human stays in the loop
`facebook_text` reuses `myprayer.render` with pictures and notes removed. `pbcopy` takes the text as its **input**. `load_playwright` imports lazily with a friendly message. `open_browser` returns a pair `(context, close)`; in `cdp` mode `close` is `lambda: None` because it is *your* Chrome. `fill_post` pastes with `Meta+V`, checks something landed, else types it. `run` pauses with `ask` where **you** sign in, open the dialog and press **Post**; `try/finally` closes the browser. Selectors like `[role="dialog"] [role="textbox"]` are the fragile part: if Facebook changes, only the three constants change. *Only fake-Playwright tests ran here; a real Facebook was not tested.*

### 13.6 Try it
```bash
python3 -c "import sys; sys.path.insert(0,'cli'); import mygospel as g, myprayer as p; print(g.html_to_text('<p>Hello&amp;</p><p>world</p>'), g.safe_name('JesusGoodShepherd'), p.fill('Hi {x}', x='{z}'))"
ml daily-gospel-post --dry-run     # prints the six ssh/scp commands; sends nothing
```
> **You should now be able to answer:** *Why must the reading never come from the model? Why `.replace` and not `str.format` in `fill`? How do `render` and `render_html` share one `blocks` list? Why upload pictures before the post? What does `BatchMode=yes` prevent? Why does the Facebook script not press Post?*

---

## Chapter 14 — the skin begins: `app/` (conductor, engine bridge, state, theme, chrome, power-off)

From here on we leave `cli/` (the engine) and read `app/` (the skin: the window). Remember the split: **the window only draws and sends key presses; every decision is made by the engine, a separate process.** Six small files first; the window itself is chapter 15.

### 14.1 `mylauncher_app.py` — the conductor
It plays no instrument; it creates the parts and connects them. Read it in this order:
1. **The entrance:** `make_parser` (switches via `action="store_true"`), `main` (read settings, then pick **one** job), and four test modes — `--keys`, `--hotkey-test`, `--toast-test`, `--timer-test`. Each proves one thing in isolation: when something fails on your Mac, run the matching test mode *before* guessing.
2. **`run()` is the real program**, in this order: (a) take the single-instance lock (by default the *newest* copy stops the old ones); (b) create the hidden Tk root and the `LauncherWindow` with an `Engine`; (c) watch for shutdown and refuse accidental closing; (d) start the hotkey listener and a **watchdog** that restarts it if macOS switched it off; (e) start the menu bar icon; (f) schedule two repeating jobs, `tick` (every second: timers, menu bar title) and `poll` (every 100 ms: the queue); (g) `root.mainloop()`, where the program lives. Everything after it is clean-up in `finally`.
3. **Safety nets:** `log_exit_calls` (an *audit hook* prints who called `sys.exit`) and `enable_stack_dumps` (`faulthandler`: `kill -USR1 PID` prints every thread's stack, for a program that seems frozen).

**Threads, in one picture.** A *thread* is a second line of execution inside one program. Three run here: the **main** thread (Tk, the only one allowed to touch the window), the **hotkey** thread (pynput) and the **menu bar** thread. A thread never calls window methods; it does `messages.put("toggle")`, and the main thread empties the `queue.Queue` in `poll`. `root.after(ms, f)` means *call `f` in `ms` ms from the main loop*; a function that ends with `root.after(ms, itself)` repeats forever **without** a `while` loop that would freeze the window. `tick` re-arms *after* its `try/except`, so even an error does not stop the clock. `sys.path.insert(0, …)` is how `app/` can `import myconfig` from `cli/`.
Two boxes appear: `leaving = {"now": False}` and `shown_title = [None]`. A nested function cannot *reassign* an outer variable, but it can *change what a container holds*; a one-item dict or list is the cheap way.

### 14.2 `myengine.py` — the only connection to the engine
`Engine._call` builds `[python, cli/mylauncher.py, "search", "--json", …]` as a **list** (no shell: typed text can never become shell commands), runs it with `capture_output=True, text=True, timeout=15`, and decodes the JSON. The engine uses exit code 1 for "no match" yet prints valid JSON, so stdout is read whatever the code. `search` passes `-- TEXT` so typing `-x` is text, not an option; `run` passes `--text=value` in one piece for the same reason, and always `--yes` because the window already asked for confirmation. `RunResult` is a frozen dataclass; `EngineError` is our own error. *Why a process per keystroke?* It keeps the halves honest: whatever the window does, you can type in Terminal. Cost: about a tenth of a second of start-up. The 15 s timeout turns a stuck engine into an error row, never a frozen launcher.

### 14.3 `mystate.py` — the window's memory, with no tkinter
`LauncherState` holds `results` (the whole list), `selected`, `top` (first visible index) and `rows` (8). `visible` is the slice `results[top : top+rows]`. `move(step)` uses `(selected + step) % len(results)`: with 5 results `4 + 1 → 0` and `0 − 1 → 4` (Python's `%` is never negative), so one expression wraps both ends. `_scroll_into_view` moves `top` by the **smallest** amount that keeps the selection visible: that is all scrolling is. Because there is no UI code, tests can press "down" 20 times with no screen. `@property` makes `visible` and `current` read like data.

### 14.4 `mytheme.py` — colours, labels, fitting text
`Theme` is one frozen object built by `make_theme` from the config; widgets never read the config for looks. `hex_to_rgb("#ff9f0a")` turns a colour into the three 0..1 numbers Cocoa wants (hexadecimal pairs read with `int(x, 16) / 255`); it is the one shared copy, used by `mychrome`, `mytoast` and `mytimerdisplay`. `row_size` and `small_size` derive from the main size with a **floor** (`max(size − 4, 12)`): unreadable fonts are a bug, not a preference. `MODE_LABELS` turns the engine's mode (`"kill"`) into the text at the right of the box. `shorten` cuts at a limit and ends with `…`; `row_texts` shares the line: with 60 characters, title `Obsidian` (8) and badge `app` (3), `60 − 8 − 3 − 6 = 43` are left for the subtitle (6 = margin). I ran this: a long subtitle comes out as exactly 43 characters.

### 14.5 `mychrome.py` — a launcher-looking window (macOS)
tkinter draws the content; the frame belongs to macOS, an **NSWindow** (Cocoa, Objective-C). **PyObjC** lets Python call it; `setTitleVisibility_(1)` is `setTitleVisibility:` (each colon becomes `_`). We hide the title and buttons, make the bar transparent, let you drag from anywhere, and float above other windows. It is **not** a borderless window (`overrideredirect`): such a window cannot take keyboard input on macOS. `hex_to_rgb` (now imported from `mytheme`, 14.4) gives `(1.0, 0.62, 0.04)` for `#ff9f0a`. `appkit` is a parameter (a fake in tests). On any failure it logs `window style:` and keeps the normal window.

### 14.6 `mypoweroff.py` — leaving when the Mac shuts down
Since step 9j the launcher **ignores** quit requests; but a program that refuses to quit also blocks a restart ("Python failed to quit"). So it subscribes to macOS's **notification center** (a message board of named system events) for `NSWorkspaceWillPowerOffNotification` and leaves at once. The observer object must be **kept in a variable** (`power_watch`): if Python deleted it, the subscription would silently end. `None` means PyObjC is absent.

### 14.7 Try it
```bash
python3 app/mylauncher_app.py --hotkey-test        # does macOS let us see the hotkey? (a real Mac)
python3 app/mylauncher_app.py --toast-test         # the toast alone
python3 cli/mylauncher.py search --json -- obs | head -c 400     # exactly what the window reads
python3 -c "import sys; sys.path.insert(0,'app'); from mystate import LauncherState as S; s=S(rows=3); s.set_answer({'results':[{}]*5}); s.move(-1); print(s.selected, s.top, len(s.visible))"   # 4 2 3
```
> **You should now be able to answer:** *Why does a hotkey callback only `put` a word in a queue? What does `root.after` do and why is there no `while True`? Why does the engine run as a separate process? How does `%` wrap the selection? What would break if `power_watch` were not stored? Why is the window not borderless?*

---

## Chapter 15 — the window itself: `mywindow.py`, `mywidgets.py`, `mytoast.py`

### 15.1 tkinter in five lines
A tkinter program is a **tree of widgets** (`Frame`, `Label`, `Text`…); you create one with its parent: `tk.Label(parent, text="hi")`. It does not appear until you **place** it: `.pack()` stacks it (`side="left"/"right"` glues it to a side, `fill="x"` stretches it, `padx/pady` add space), `.pack_forget()` removes it again. **Events:** `widget.bind("<Return>", f)` calls `f` when the key is pressed; if `f` returns the string `"break"`, tkinter stops there and does **not** run its default behaviour (without it Return would add a new line and Tab would jump to another widget). Nothing is drawn until the main loop runs (chapter 14).
Two habits recur in all three files: **create widgets once, change their text later** (creating and destroying at every keystroke would flicker), and **the UI never dies** (a failure becomes a sentence in the status line, not a crash).

### 15.2 `mywidgets.py` — three small wrappers
- **`CommandInput`** wraps a `Text` widget (an `Entry` cannot colour *part* of its text; a `Text` can, with **tags**). `paint_command(n)` adds the tag `command` to positions `1.0` → `1.n` (Tk positions are `line.column`; `"end-1c"` is the end minus Tk's own final newline). It hears every edit through the **virtual event** `<<Modified>>`; tkinter fires it only when its `edit_modified` flag goes False→True, so the handler **resets** the flag to hear the next change. `_changed` compares with the last value so the same text never searches twice (`set()` triggers it as well as the event).
- **`ResultList`** builds `rows` rows once with a list comprehension, then `draw()` re-fills them (`.config(text=…)`), hides the unused ones with `pack_forget`, and `select()` repaints backgrounds. **The closure trap:** `lambda _e, i=index: self.on_click(i)` — the `i=index` is essential. Without it every lambda remembers the *variable* and all rows would report the last index. I ran this: `[lambda: i for i in range(3)]` gives `[2, 2, 2]`, while `lambda i=i: i` gives `[0, 1, 2]`.
- **`DetailView`** is a read-only `Text` (`state="disabled"` ignores typing *and* our own `insert`, so `show()` switches it to `normal`, writes, and switches back) that replaces the list to show the full text of a help row.

### 15.3 `mytoast.py` — one idea, implemented twice, with a fallback
`native_panel` makes a real Cocoa `NSPanel` (PyObjC); `Toast.show` tries it and, if it returned `None`, builds a Tk `Toplevel` instead. *Why two?* A hard-won fact: right after a copy the launcher **hides** its Tk window, and on macOS a Tk child window of a hidden window stays hidden: the toast would never show. A Cocoa panel does not care. Cocoa's origin is the **bottom**-left (y grows upward, unlike Tk), so "`top` pixels from the top edge" is `y = screen height − top − panel height`. Flags are combined with `|`: `(1 << 0) | (1 << 8)` = bit 0 and bit 8, "every Space, also over full-screen apps". `overrideredirect(True)` removes the title bar (fine here: a toast never needs the keyboard, which is exactly why the launcher window itself *cannot* be borderless). `close()` calls `after_cancel` so an **old** timer cannot close a **new** toast too early, and every part checks `is not None`, so closing twice is harmless.

### 15.4 `mywindow.py` — the one big class
**The loop that is the whole program:** type a letter → `CommandInput` calls `on_change` → `refresh()` → `engine.search(text)` → `state.set_answer(json)` → `_draw_list()`. Press Enter → `_run_selected()` → `engine.run(id, text)` → look at the result → hide, toast, paste, or stay open.
- **Two helpers.** `press_command_v` sends key-down then key-up for key code 9 (the physical **V** key) with the Command flag, through Quartz. `bring_to_front` runs `osascript` to set our process `frontmost` (a program started from Terminal is not in front, so typing would go to the previous app); failures are ignored because we would only lose the keyboard focus.
- **`LauncherWindow.__init__`** takes four **injected** helpers with real defaults — `front`, `confirm` (the yes/no dialog), `style`, `paste` — so tests run the whole window logic with fakes and never ask a human.
- **`_build`** makes the search bar, the list, the detail view (created but **not packed**, so invisible until swapped in), the status line, and binds the keys. `characters` is an *estimate* (a character is ≈ 0.55 × font size wide) used only to decide where a subtitle is cut.
- **`show`** — order matters: clear and fill; centre with `//` (a pixel cannot be a fraction); size; `deiconify`; `-topmost` + `lift`; style **once**, after the real Cocoa window exists (`root.update()`); bring to front; focus. **`_resize`** uses a geometry string `WIDTHxHEIGHT+X+Y` with `winfo_reqheight`: few rows, short window.
- **`refresh`** has **two** `try/except` blocks on purpose: the first protects "ask the engine", the second "draw", so the status line tells you which half broke. `min(highlight, len(typed))` guards an answer slightly older than the text.
- **`tick`** does the timer arithmetic **in the window**: a running-timer row stores its end timestamp in `detail`; each second `remaining = end − now`, no engine call; only when a timer expired does it `refresh()`.
- **`_open_detail` / `_close_detail`** swap the list and the detail view; `before=self.status` keeps the frame above the status line.
- **`_run_selected`** is a **decision list**: no item → nothing; the weather answer → close; help/secret → first Enter opens the full text, the next copies (a named secret copies at once); a `prefix` hint → write it into the box; needs confirmation → ask; run it (offer force-quit if an app would not quit); then what to do with the answer (timers and news stay open, success hides, maybe pastes after `root.after(delay)` so the previous app is in front again, and toasts; failure → status line). Every `print("[run] …")` goes to the log: when something "does nothing" you can see how far it got. `TOAST_KINDS` and `SHOW_RESULT_IDS` are **policy as data**: change a list, not an `if` chain.

### 15.5 Try it
```bash
python3 app/mylauncher_app.py --show          # the window with the engine; type "ob", press Down, Tab, Esc
python3 app/mylauncher_app.py --toast-test    # the toast alone (Cocoa panel, or the Tk fallback: the line says which)
python3 -c "fs=[lambda: i for i in range(3)]; gs=[lambda i=i: i for i in range(3)]; print([f() for f in fs],[g() for g in gs])"   # [2, 2, 2] [0, 1, 2]
```
> **You should now be able to answer:** *What does returning `"break"` do? Why are widgets created once? What is the closure trap and how does `i=index` fix it? Why does the toast have a Cocoa version and a Tk version? Why does `refresh` have two `try/except` blocks? Who computes the countdown of a running timer, the window or the engine? Why does the window paste after a delay?*
> *Not tested on a real Mac here: the window, the Cocoa panel, the paste and the focus trick (only the fake-based tests ran).*

---

## Chapter 16 — the last five files: hotkey, menu bar, single instance, autostart, timer display

### 16.1 `myhotkey.py` — the global hotkey (read the history first)
The file grew in layers, and its original header describes only the first. **v1:** pynput's `Listener` plus our own `HotkeyMatcher`. **v2:** `swallow=True`, a function that can throw a key away so the app in front does **not** also receive Command+D. **v3 (today's default):** `QuartzTap`, our **own** listener on macOS's *event tap*, with no pynput in the normal path, because pynput's `Listener` decodes keys with an API macOS only allows on the main thread and on recent macOS that crashed Python. pynput remains in `--keys` (`watch_keys`) and, through the `factory` argument, in tests. So the old "we do not swallow the key" paragraph is outdated: with `hotkey.swallow = true` the key **is** swallowed. Five parts, bottom to top:
1. **Vocabulary** — `normalise` turns a pynput key into `("modifier", "command")` or `("key", "d")`. `getattr(key, "name", None)` reads an attribute that may not exist; `cmd_r` and `cmd` are the same kind (the part before `_`).
2. **`HotkeyMatcher`** — pure logic. `held` is the set of modifiers down; the hotkey letter fires only when `held == modifiers` **exactly** (Command+Shift+D must not fire Command+D). `armed` stops repeats (holding D sends many presses; we want one); it re-arms on key-up, or after 0.6 s so a lost key-up cannot disable the hotkey for ever. `time.monotonic()` never goes backwards, the right clock for "how long since". I ran it: command down, `d`, `d` (repeat), release, `d` prints `FIRED` **twice**.
3. **The event tap** — a function macOS calls for every keyboard event **before** the applications; return the event to let it pass, `None` to throw it away. It runs in its own thread with a *run loop*. Modifier state arrives packed in one integer; `flags & mask` is non-zero exactly when that bit is set. `QuartzTap` carries a comment recording a real crash (a NULL port is a segmentation fault), hence the `mine` box. `threading.Event` lets `start()` wait up to 5 s for the thread to say "the tap exists".
4. **`HotkeyListener`** — the glue **and self-repair**. macOS switches a tap off when its function is too slow, and the hotkey silently dies. `healthy()` checks that the thread lives, that no "tap disabled" event came, and `starved()`: did the keyboard hardware see a key press that **our** tap never saw? A **guard thread** checks every 1.5 s and restarts, no more often than `minimum_gap`. **`intercept` obeys one rule: in every doubtful case return the event.** Only a confirmed hotkey press is swallowed, and its key-up too (`_swallowed_down`).
   *A real-log lesson (Step 20.15):* started with Homebrew's own `python3` (no PyObjC), the tap thread died with `No module named 'Quartz'`, `start()` blamed "permission?", and the watchdog retried every 2 seconds for ever. Two fixes: `QuartzTap.start` now checks `import Quartz` **in the calling thread** and raises a message that names the library and the cure (`mlapp`, the project's venv); and `HotkeyListener.start` sets `_listener = None` when starting fails, because a listener that never started is not "dead and to be repaired" (`healthy()` answers True for `None`). **When something fails, read the FIRST lines of the log: `python: …` says which Python ran.**
5. **Diagnostics** — `ctypes` calls macOS C functions directly (`AXIsProcessTrusted`, `IOHIDCheckAccess`); `permission_report` takes them as parameters so tests pass fakes; each check has its own `try/except`.

### 16.2 `mymenubar.py` — how Apple's framework calls Python
`load_appkit` bundles the PyObjC pieces in a `SimpleNamespace` so a test passes a fake with the same names. In `start()` a class `Target(NSObject)` is defined **inside** the method (it needs `ns`, which may be fake). Cocoa works by sending **messages** to objects: the menu item needs a target object with a method matching its action; our Python `chosen_` becomes the selector `chosen:` (each `_` is a colon), hence the action string `"chosen:"`. Objective-C objects are made in two steps, `alloc()` then an `init…` method. Each item carries a `representedObject` (the word `"toggle"` or `"quit"`): data in the item, one handler for all. **The key line is a comment:** `_item` and `_target` must stay referenced, or Python deletes them and the icon vanishes (the same lesson as `power_watch`). `hide_dock` switches to the *accessory* policy (no Dock icon).

### 16.3 `myinstance.py` — only one copy, and the newest wins
**Layer 1, `acquire`:** `fcntl.flock(handle, LOCK_EX | LOCK_NB)` asks the OS for an exclusive lock on an open file, failing at once if taken. The lock belongs to the **process**: when it ends, even by `kill -9`, the system releases it, so a lock file beats a pid file, which can lie after a crash. Mode `"a+"` opens without erasing (mode `"w"` would wipe the owner's pid before we know whether we may lock). Keep the handle open for the life of the program. **Layer 2, added after a real problem** (several "Python" entries in Force Quit, a shutdown that waited for them): the new copy stops the old ones. `stray_pids` finds them by **command line** from `ps -axo pid=,command=` — never by a pid in a file, because pids get reused — requiring an interpreter then the script in the first two words (an editor, `tail`, or a `--keys` test run is not "a copy"). `terminate`: `SIGTERM`, wait up to `patience` (counting laps, so a fake `sleep` finishes instantly), then `SIGKILL` the rest; `kill(pid, 0)` sends no signal, it only asks whether the process exists. I ran `stray_pids` on three sample lines: it returns only `[11]`.

### 16.4 `myautostart.py` — a program that edits the system
It is written to be safe to look at first: `show` and `--dry-run`. `build_plist` returns the launch agent as a **dict**, `plistlib.dumps` makes Apple's XML. Remember `ProgramArguments`, `RunAtLoad` and `KeepAlive: {"SuccessfulExit": False}` = *restart me if I crash or exit with an error; stay stopped after a clean exit* (this is why chapter 14's app exits with 0 only on purpose). `stop` (Step 20.16, from a real bug) runs `launchctl bootout`: the launcher gets a polite `SIGTERM`, leaves with code 0, and **nothing restarts it** (the file stays, so it is back at the next login). It exists because `pkill -9 python` makes launchd start a new copy at once (a signal kill is a "crash" for `KeepAlive`), and that new copy ignores macOS's quit request: see `05-troubleshooting.md`. `Autostart` returns **lists of lines** and prints nothing itself; `_launchctl` is the **only** method that runs a program, and in dry-run it returns `would run: …`. `str.partition(" = ")` parses `key = value` lines (`sep` is empty when there is no match). `getattr(auto, args.command)()` calls the method named by the typed word, safe only because `argparse` `choices` validated it. **Permissions:** macOS grants Accessibility/Input Monitoring to a *program*; started by launchd it is the Python binary, so `install` prints the **real** file (`os.path.realpath` resolves the `.venv` link). *Not tested on a real Mac: only with a fake `launchctl`.*

### 16.5 `mytimerdisplay.py` — a brain and two bodies
`TimerDisplay.update` (the brain, no Mac code) is called every second; `ClockPanel` (a 150-point monospaced label in a rounded panel) and `ConfettiPanel` (a full-screen transparent panel with a `CAEmitterLayer` spawning coloured rectangles) are the bodies, built by two factories that return `None` on any problem. The pattern is the toast's again. **How does it know a timer rang when its file is simply gone?** `last` remembers `{id: seconds left}`; a timer in `last` but not in `current` vanished; if it had ≤ 4 s left it **rang**, otherwise somebody **cancelled** it — both leave the same trace, only the last remaining time tells them apart. `celebrate` uses `after` twice: stop emitting at 2.5 s (paper in the air keeps falling), clean up at 9 s. `_rgb` used to exist in three files; since Step 20.14 there is one `hex_to_rgb` in `mytheme.py` (see 14.4).

### 16.6 Try it
```bash
python3 -c "import sys; sys.path.insert(0,'app'); import myinstance as m; print(m.stray_pids('11 python /x/mylauncher_app.py\n12 vim mylauncher_app.py\n13 python /x/mylauncher_app.py --keys', 99))"   # [11]
app/mylauncher-autostart show                 # prints the agent file and the commands; changes nothing
app/mylauncher-autostart install --dry-run    # prints what would run
python3 app/mylauncher_app.py --keys          # a Mac: every key macOS lets us see
python3 app/mylauncher_app.py --timer-test    # a Mac: big clock, then confetti
```
> **You should now be able to answer:** *Why must `held == modifiers` be exact? Why `armed`? What does `intercept` return in a doubtful case, and why? How can the hotkey die without any error, and how do we notice? Why is a lock file better than a pid file? Why look for old copies by command line? What does `KeepAlive: SuccessfulExit False` mean? How does the display tell a ring from a cancel?*
> *Not tested on a real Mac here: the event tap, the menu bar icon, `launchctl` and the Cocoa panels (only fakes ran).*

---

## Chapter 17 — The `tools/` folder: `make_emoji_data.py`, `youtube_stats.py`
`tools/` holds programs you run **by hand**, outside the launcher's engine: they import nothing from `cli/` or `app/`, so each one can be read, copied and run alone.

### 17.1 `make_emoji_data.py` — the generator of the emoji list
Already described in 10.x (the emoji command): it builds `cli/emoji_data.json` from Unicode names and ranges. You never need to run it; the result is shipped.

### 17.2 `youtube_stats.py` — read your own dashboard (Step 20.22)
Full explanation, with the decisions (why your own Google Chrome, why no API, why the profile lives outside the project), in `docs/youtube.md`; the header of the file says the same. In code terms: `parse_stats` is a **pure function** (the walrus operator `if m := VIEWS_RE.search(text):` assigns and tests in one line), `render` builds the box (it pads the plain text *before* adding colour codes), `fetch_stats` reads `page.locator("body").inner_text()`, and `run` is a `try/finally` whose `finally: context.close()` guarantees Chrome is closed even when something fails. The Playwright factory, `input` and printing are parameters, so the tests use fake pages. **Not tested on a real Chrome.**

### Companion pages
`06-glossary.md` is the dictionary of the words used here (process, signal, launchd, closure, regex…) with the file where each one can be seen, plus how to read a traceback and a log, using the real `Quartz` log as the worked example.

### The tour is complete
Chapters 0–17 now cover every file of `cli/`, `app/` and `tools/`. Since Step 20.13 a test (`tests/test_step20.py`) fails when a source file of `cli/` or `app/` has no heading in this tour, the same way `DocsStayComplete` protects the command docs: a new file cannot be added without writing its section. The `_rgb` consolidation noted earlier was done in Step 20.14. What remains are the older open items listed in the journal.

## Chapter 18 — Making the folder portable: `mypaths.py`, `mypackage.py` (Step 20.23)

### 18.1 `mypaths.py` — one place for every outside folder
The problem: `~/macOS/...` was written in dozens of places, so a Mac with another layout needed dozens of edits. The solution: the section `paths` of `conf/myconfiguration.json` names each folder once and every other place writes `{paths.NAME}`. `resolve` lets names refer to each other (`{paths.macos}/scripts`) and detects cycles and unknown names with a message; `expand` replaces the placeholders in a text; `expand_tree` does it for a whole JSON structure (except the `paths` section itself). `{mylauncher}` is the folder of the program, so anything inside the project needs no setting at all. `load_config`, `load_execute` and `load_edit` call it; `merge_conf.py` rewrites old literal paths into placeholders (it first keeps `paths.scripts` pointing at the old folder until `ml adopt-scripts` copies the scripts in).

### 18.2 `mypackage.py` — adopt, export, import
`adopt_scripts` copies `*.sh`/`*.conf` into `scripts/` (never deletes, never overwrites without `--force`); `switch_scripts_setting` edits `paths.scripts` (with a `.bak`). `export_package` writes one zip with a single top folder, leaving out `.venv`, caches, `.git`, `*.bak`, logs, and adds `PORTABLE-CHECKLIST.md` (secret NAMES, never values). `import_package` rejects absolute or `..` paths and several top folders (zip-slip), refuses an existing folder without `--force`, never touches `.venv`. Every contact with the world is an argument, so the tests use temporary folders.

## Chapter 19 — The `migration/` folder (not Python)
`migration/inventory.sh` (read-only report, bash 3.2 compatible, no `set -e` so one failing section does not stop the report) and `migration/gitignore.template` (the deny-by-default `.gitignore` of the dotfiles repository). Both are explained line by line in their own comments and used by `docs/migration.md`. Tests: `tests/test_migration.py` runs the inventory in a fake HOME, checks it with a static list of forbidden commands, and checks the template with a real temporary git repository.
