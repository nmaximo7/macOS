# testing.md — how the tests work, how to run them, how to add one

Written for a novice and for the next person (or the next Claude session) who must change the code without breaking it.

## 1. The numbers (Step 20.52)
* **About 1,200 tests (1216 at Step 20.52)**, all with Python's built-in `unittest` (no pytest needed).
* **127 are skipped on the machine where I (Claude) work**, because it is Linux without `tkinter` (124) and without macOS bits (3). On your Mac, with Python 3.13 + tkinter, those run too. Every run of the suite on a real Mac is therefore worth more than mine.
* Nothing in the tests touches the network, your Keychain, your clipboard, your real `~/Library`, Docker or Ollama: all of those are replaced by **fakes** (section 4).

## 2. Run them
From the project folder (`~/macOS/mylauncher`):
```bash
python3 -m unittest discover -s tests            # everything
python3 -m unittest discover -s tests -p "test_quotes.py"   # one file
cd tests && python3 -m unittest test_quotes.Adding.test_duplicate_and_bad_input   # one test
```
On a Mac use the project's Python: `.venv/bin/python -m unittest discover -s tests`.
On Linux without a screen, prefix with `xvfb-run -a` (a fake display, so Tk can open windows), and run once with `uv run --python 3.13` to check Python 3.13.
A run takes about 15 seconds. **Always run all of them before you send or install anything**; the last line must say `OK`.

## 3. What is tested, file by file
| File | Area |
|---|---|
| `test_config.py`, `test_step20.py` (part) | the settings file: reading, validation messages, `{paths.*}` |
| `test_search.py`, `test_apps.py`, `test_history.py`, `test_modes.py`, `test_browse.py` | the launcher's search, the list of apps, usage history, the "modes" (kill, edit, execute, secret...) |
| `test_actions.py`, `test_aerospace_screenshot.py`, `test_kill.py`, `test_edit_execute.py` | the actions that touch the Mac (open, shutdown, kill, edit, workspaces, screenshots) |
| `test_cli.py` | `ml` on the command line (`list`, `search`, `run`, exit codes) |
| `test_expander.py`, `test_quicklinks.py` | Espanso snippets and web searches typed in the launcher |
| `test_help.py`, `test_step14.py` | `help`, the catalog (every word documented), timers, weather |
| `test_secret_notify.py`, `test_step19.py`, `test_step11.py` | secrets (Keychain, never printed), notifications, emoji |
| `test_openrouter.py`, `test_step12.py`, `test_step13.py` | AI commands: Ollama, OpenRouter, briefing, news, images |
| `test_prayer.py`, `test_step11.py` | the prayer family (create, image, website, facebook) |
| `test_containers.py` | Docker, Tor, SearXNG |
| `test_shortcuts.py`, `test_step20_50.py` | the shortcuts window and its AeroSpace labels, `edit` in workspace C |
| `test_myollama.py`, `test_quotes.py` | `myollama` and `quotes` |
| `test_window.py`, `test_menubar.py`, `test_app_logic.py`, `test_autostart.py` | the GUI parts (Tk, menu bar, hotkey, launchd): most of them need tkinter |
| `test_migration.py` | the migration scripts and their templates |
| `support.py` | the shared toolkit (not a test): `good_config`, `TempDirCase`, fake runners |

### The "documentation stays true" tests
Some tests read the **documentation** and fail when it is out of date. They are the reason the docs have not drifted:
* every launcher word and every `ml` subcommand has a catalog entry (`mycatalog.py`) and appears in `use_gui.md` / `use_cli.md`;
* every settings key is in `settings.md`;
* every source file under `cli/` and `app/` has a heading in `03-implementation.md`;
* every `docs/*.md` is listed in `docs/README.md`;
* **every function, method and class has a docstring** (`test_docstrings.py`, Step 20.52; see section 6).
So: when you add a command or a setting and a test fails with "not found in ...md", it is telling you which page to update.

## 4. How the tests avoid the real world (the pattern of the whole project)
Every function that would touch the world receives the thing it needs **as a parameter**, with the real one as the default:
```python
def get_key(runner, service, user, env=None): ...          # runner = how to run `security`
def generate(config, body, out, opener=urlopen, spawn=None, sleep=time.sleep): ...   # opener = how to open a URL
```
A test passes a fake: `lambda cmd: SimpleNamespace(returncode=0, stdout="secret")`, a list that records the commands, a `FakeResponse` with canned JSON lines, `sleep=lambda s: None` (no waiting), a temporary folder instead of `~`. This is called **dependency injection**. Consequences you should know:
* A passing test proves the **logic** (which command, which arguments, which message), **not** that macOS or Ollama behaves as assumed. Every "untested on a Mac" in the docs and the journal means exactly this.
* `support.good_config()` builds a valid configuration where history, logs, timers and clipboard are switched off or point to temporary folders, so a test cannot write into your real `~/Library`. Use it, or `dataclasses.replace(load_config(support.REAL_CONFIG), field=...)`, for new tests.
* Tk windows are tested under a virtual screen (`xvfb`) when tkinter exists, otherwise with a `MagicMock` stand-in (which catches typos and wrong calls, not how the window looks).

## 5. Add a test (recipe)
1. Put it in the file of the area (or a new `tests/test_x.py`; it is found automatically if it starts with `test_`).
2. `import support` first (it fixes `sys.path` so `import mylauncher` works), then the module under test.
3. Subclass `unittest.TestCase` (or `support.TempDirCase` for a temporary folder in `self.tmp`).
4. Name the method after the behaviour: `test_a_duplicate_quote_is_refused`; add a one-line docstring.
5. Fake everything that touches the world (section 4). Assert on the **result**, and on what was **not** done (no second `%`, no file written).
6. Run the file alone, then all.
A new command also needs: catalog entry + `EXAMPLES`, `use_gui.md`, `use_cli.md`, settings rows, a heading in `03-implementation.md`, a line in `docs/README.md`, a journal entry. The "documentation stays true" tests will tell you which of these you forgot.

## 6. The docstring rule
`tests/test_docstrings.py` parses every `.py` file of `cli/`, `app/`, `extras/`, `tools/` and `merge_conf.py` and fails when a module, class, function or method has no docstring, **except** the ones listed in `tests/docstring_baseline.txt` (documentation still to be written). The file only ever shrinks: the test also fails when a listed item has been documented, to make you delete the line. New code must be documented from the start. Style: `docs/docstrings.md`.

## 6b. Documentation of the tests themselves
Every test method has a one-line description. Test classes and `setUp` have a description built from their own tests. About 367 small helpers and fake classes inside the test files still have no docstring (`tests/test_docstrings.py` checks the program code, not `tests/`); `support.py`, the shared toolkit, is fully documented. When you touch a test file, document the helpers you pass.

## 7. Known limits (be honest with yourself)
* No test has ever run on a real Mac by me. The first real run of a new feature is the real test; report failures with `ml report`.
* The 127 skipped tests are the GUI ones; if you change the window, run the suite on the Mac.
* Timing-dependent code (`sleep`, thread joins, 0.4 s waits) is tested with fake clocks, so real timing problems cannot be seen.
