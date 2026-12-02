# 06 — Glossary, and how to read a traceback and a log

Written for a novice. Version of this text: mylauncher 0.19.33 (Step 20.30). The guided tour (`03-implementation.md`) explains each idea **where it is used**; this page is the quick dictionary, with the file where you can see it. Words in *italics* are other entries.

## Part 1 — the words

### The program and the system
| Word | In plain words | See it in |
|---|---|---|
| **process** | one running program, with its own number (*pid*). `ml search` run in Terminal is a process; so is the launcher window. | `myengine.py` (a process per keystroke) |
| **pid** | the number macOS gives a *process*. `pgrep -fl mylauncher_app.py` lists them; `kill PID` sends a *signal* to one. | `myinstance.py`, `mypower.py` |
| **signal** | a short message from the system to a *process*: `SIGTERM` (15) "please end" can be answered; `SIGKILL` (9) cannot be refused and gives no time to clean up. | `mylauncher_app.py` (`quit_now`), `mykill.py` |
| **exit code** | the number a program returns when it ends. `0` = all went well, anything else = a problem. A program killed by a *signal* did **not** exit with 0. | everywhere (`return 1`) |
| **thread** | a second line of execution inside one *process*. The launcher has three (window, hotkey, menu bar); they talk through a *queue*. | `mylauncher_app.py` |
| **queue** | a mailbox that several *threads* can safely share. | `mylauncher_app.py` (`messages`) |
| **launchd** | macOS's own supervisor of programs. It starts the launcher at login and restarts it if it crashes. | `myautostart.py` |
| **launch agent / plist** | the XML file `~/Library/LaunchAgents/<label>.plist` that tells *launchd* what to run. `KeepAlive: {SuccessfulExit: false}` = "start it again after an error"; a *signal* kill counts as an error. | `myautostart.py` |
| **Keychain** | macOS's safe for passwords. The only place where secrets are stored. | `mysecret.py` |
| **PyObjC / Cocoa / AppKit / Quartz** | PyObjC lets Python call Apple's frameworks: *Cocoa/AppKit* (windows, menus, panels) and *Quartz* (keyboard events, drawing). Installed **per Python**: Homebrew's own `python3` does not have it; the project's `.venv` does. | `mychrome.py`, `myhotkey.py`, `mymenubar.py` |
| **virtual environment (`.venv`)** | a private folder with its own Python and libraries for one project. `mlapp` uses it. | `setup.sh`, `01-installation.md` |
| **event tap** | a macOS function that sees every keystroke *before* the applications do. macOS switches it off if it is slow. | `myhotkey.py` |
| **Accessibility / Input Monitoring** | the two macOS permissions needed to see keys. They are granted to a *program* (the terminal, or the Python file itself under *launchd*). | `myhotkey.py` (`permission_report`) |

### Python ideas used all over the code
| Word | In plain words | See it in |
|---|---|---|
| **dataclass (frozen)** | a small record with named fields; *frozen* = it cannot be changed after creation. | `mytypes.py` (`Item`), `myconfig.py` (`Config`) |
| **dependency injection** | passing the things that touch the outside world (network, clock, programs, dialogs) **as parameters** with real defaults, so tests can pass fakes. | every file; `support.py` |
| **fake** | a stand-in object in a test that records calls and returns prepared answers. | `tests/support.py` |
| **closure** | a function defined inside another that remembers the outer variables. The trap: `lambda: i` in a loop remembers the *variable*; `lambda i=i: i` remembers the *value*. | `mywidgets.py` |
| **callback** | a function you give to someone else to call later ("when the text changes, call this"). | `mywidgets.py`, `myhotkey.py` |
| **regular expression (regex)** | a pattern for text. `.+?` = as little as possible, `(?m)` = per line, `(?<=a)` = "after an a" (lookaround). | `myreadme.py`, `myprayer.py`, `mykill.py` |
| **`(ok, message)` pair** | return a success flag and a sentence instead of raising. Used where a failure is *expected* and the caller decides what to show. | `myedit.py`, `myexpander.py` |
| **atomic write** | write to a temporary file, then `os.replace` it onto the real one: a crash can never leave half a file. | `myhistory.py`, `mysecret.py` |
| **plan versus do** | one function *decides* (returns a list of commands), another *runs* them. `--dry-run` prints the plan. | `mypower.py`, `mypost.py`, `myautostart.py` |
| **sentinel / `None` = "not here"** | `None` means "no value"; code checks `is not None` before using it. | `mytoast.py`, `mymenubar.py` |
| **`try / except / finally`** | `except` handles an error; `finally` always runs (closing a browser, releasing a lock). | `myfacebook.py`, `myinstance.py` |
| **keep-the-reference rule** | an object nobody refers to is deleted. Objects handed to macOS (observer, menu item) must be stored in a variable or they silently vanish. | `mylauncher_app.py` (`power_watch`), `mymenubar.py` |

### Data and network
| Word | In plain words | See it in |
|---|---|---|
| **JSON** | text format for data: `{"name": "x", "list": [1, 2]}`. The engine speaks it to the window. | `myengine.py` |
| **API request / POST** | sending a small JSON document to a program or site and reading its JSON answer. | `myassistant.py` |
| **streaming** | the answer arrives in small pieces while it is still being produced. | `myassistant.py` (`stream`) |
| **base64** | a way to write the bytes of a file as plain letters so they fit inside JSON. | `myassistant.py`, `myimage.py` |
| **RSS / Atom** | XML files in which a site lists its latest articles. | `mynews.py`, `mygospel.py` |
| **cache** | the remembered answer of a slow job, with a rule for when it is too old. | `mynews.py`, `myassistant.py` |
| **front matter** | the `---`-delimited block of `key: value` lines at the top of a Hugo post. | `mypost.py` |
| **ssh / scp** | run a command / copy a file on another computer. `BatchMode=yes` = never wait for a password nobody can type. | `mypost.py` |

## Part 2 — how to read a traceback

When Python fails without catching the error it prints a **traceback**: the chain of calls that led to the failure. **Read it from the bottom up.** The last line is *what* went wrong; the lines above say *where*.

A real one, from the first run of `--show` on the Mac (shortened):
```
Exception in thread hotkey-tap:                       ← 1. WHICH THREAD failed (not the main one)
Traceback (most recent call last):                    ← 2. "oldest call first, newest last"
  File ".../threading.py", line 1161, in run          ← 3. Python's own machinery: skip these lines
    self._target(*self._args, **self._kwargs)
  File ".../app/myhotkey.py", line 186, in _run       ← 4. OUR file and line: open it here
    import Quartz
ModuleNotFoundError: No module named 'Quartz'         ← 5. THE ANSWER: the library is not installed
```
How to use it: (5) says *what*; (4) says *where*; so the question becomes "why does **this** Python lack Quartz?". The **first line of the launcher's log** answers: `python: /opt/homebrew/opt/python@3.15/bin/python3.15` — Homebrew's Python, not the project's `.venv`. Lesson: **when something fails, read the first lines of the log, not the last** (the last ones are often the same message repeated).

Other things to learn from that log:
* *Repeated lines* (`restarting it` ×20) mean a loop with no stop condition. That was a real bug (Step 20.15): a failure that cannot be cured by retrying must be reported **once**.
* *A misleading message* ("permission?") hid the real cause for a while. Always check that an error message says what really happened; if it only says what usually happens, improve it.
* `ModuleNotFoundError` = not installed for **this** Python; `ImportError` is its parent; `FileNotFoundError` = a path or a program is missing; `PermissionError` = macOS said no.

## Part 3 — where the logs are
| What | Where |
|---|---|
| the launcher started by *launchd* | `~/Library/Logs/mylauncher/mylauncher.log` (`app/mylauncher-autostart logs`) |
| the launcher started by hand | the terminal you started it in |
| commands run from the launcher (`execute`) | `~/Library/Logs/mylauncher/execute/` |
| the shutdown/restart sequence | `~/Library/Logs/mylauncher/execute/power.log` |
| everything at once, to send for help | `ml report` |

First step for any problem: `ml doctor`, then `05-troubleshooting.md`.

- **`{mylauncher}` / `{paths.NAME}`** — placeholders in commands: the program folder, and a folder named once in the `paths` section of `myconfiguration.json` (see `settings.md`, `portability.md`).
