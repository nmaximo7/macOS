# roadmap.md — where the project is, and where it is going (2026-12-18, Step 20.60, version 0.19.63)

For you, and for the next Claude session: read this first, then `04-journal.md` (newest entries at the bottom) and `testing.md`.

## 1. What mylauncher is
A Raycast/Alfred-like launcher for **your** Mac: a keyboard-driven window (`Cmd+D`) and a command line (`ml`) over the same code. Principles you set and I keep:
* **Honest**: every doc says what was never run on a real Mac. This machine (Linux, no tkinter/AppKit) tests logic with fakes only.
* **Easy for a novice**: guided tours in every module, step-by-step guides (What / Why / Do / Check / If it goes wrong / Undo), one short step at a time.
* **Self-contained** inside `~/macOS/mylauncher` when possible; secrets **only** in the Keychain; nothing destructive without asking.
* Settings in JSON (`conf/`, mirrored in `defaults/`), checked with sentences, never silently ignored.
* **Do not**: run `ml daily-gospel-all`; change `mypower`; raise the Deskflow TLS topic; leave SearXNG/Docker Desktop running after a maintenance flow; copy `Backups.backupdb`.

## 2. Map of the code (details: `03-implementation.md`)
| Layer | Files | Job |
|---|---|---|
| Settings | `myconfig.py`, `mypaths.py`, `merge_conf.py`, `conf/`, `defaults/` | read/validate JSON; `{mylauncher}` and `{paths.NAME}`; merge new shipped settings into yours without overwriting |
| Brain | `mylauncher.py`, `mysearch.py`, `mycatalog.py`, `myhelp.py` | build the list of rows, search it, every `ml` subcommand, the help catalog |
| Actions | `myactions.py`, `myexecute.py`, `myedit.py`, `myaerospace.py`, `mykill.py`, `mypower.py` | open, run, edit, kill, workspaces, shutdown |
| AI & content | `myassistant.py`, `myopenrouter.py`, `myimage.py`, `mybriefing.py`, `mynews.py`, `myprompt.py` (`myollama`), `myquotes.py` | Ollama/OpenRouter, pictures, briefing, news, Espanso prompts, quotes |
| Prayer & posting | `mygospel.py`, `myprayer.py`, `myrevise.py`, `mypost.py`, `myfacebook.py` | daily prayer, reviewing it, website and Facebook |
| Secrets | `mysecret.py`, `myunlock.py` | Keychain only |
| Containers | `mycontainers.py`, `mytor.py`, `mysearxsearch.py`, `extras/mysearx.py`, `scripts/searx.sh` | Docker, Tor, SearXNG, polite web search |
| Small features | `myexpander.py`, `myemoji.py`, `myshortcuts.py`, `mytimer.py`, `myquicklinks.py`, `myhistory.py` | snippets, emoji, shortcuts window data, timers, web searches, usage history |
| GUI (macOS) | `app/*` | Tk window, hotkey (pynput/Quartz), menu bar, toasts, autostart (launchd), shortcuts window |
| Tests & docs | `tests/`, `docs/` | `testing.md`; the docs are checked by tests |

## 3. Where we are (Steps 20.46 to 20.52, this week)
Prayer group with review/one-prompt-per-image · direct favorites (bankinter, facebook, gmail, antigravity = `open -a Gemini`, openclaw) · shortcuts window (`ml shortcuts`, floating under AeroSpace, app names after workspaces) · `myollama` (Espanso prompts on `~/document.txt`, answer saved in `~/document.txt`, the same file you iterate on (Step 20.58)) · `edit` goes to workspace C · `quotes create/add` · docstring + testing + environment documentation (this step).

## 4. Not yet proven on your Mac (the honest list)
First real runs are the next real work; report with `ml report`:
1. The shortcuts window: size, focus (Esc), `aerospace layout floating` timing, labels.
2. `myollama`: your real `prompt.yml`/`prompt2.yml` format (I never saw them; entries with Espanso variables are "not usable"), long documents (`myollama.num_ctx`).
3. `open -a OpenClaw` (name unknown: check `/bin/ls /Applications | grep -i openclaw`), `open -a Gemini` workspace G.
4. `quotes` on your real fortunes file; `site_folder` mounted?
5. `prayer create / image / website / facebook`, OpenRouter commands, `docker tor-browser / gimp / ubuntu / hollywood`.
6. The bankinter password "cut" mystery: `ml copy-secrets --lengths`, see `secrets.md` section 9 (most likely the login box's maxlength).
7. All GUI tests (124 skipped here): run the suite on the Mac once.

## 5. Direction (my proposals; you decide)
* **Close the loop on the Mac**: one session where you run the list of section 4 and I fix what breaks, before adding features.
* Keep the three safety nets growing: tests with fakes, docs-completeness tests, and now the docstring test.
* Small debts: four duplicated small functions (`get_key` in `myimage.py` and `myopenrouter.py`; `default_run` in `mycontainers.py` and `mytor.py`).
* Candidates, in my order of value: (a) a `ml selftest` that runs the safe real checks on the Mac (apps found, workspaces, Ollama reachable, fortunes readable) and prints one report; (b) `quotes create` with the online sources of your script if you miss them; (c) an alias `create quotes` / `add quote` if you prefer those words; (d) split `mylauncher.py` (2800 lines, ~100 functions) into smaller modules, **only** when a bug demands it: the tour and tests depend on the current layout.
* Not planned: migration steps, Deskflow TLS, anything that stores a secret outside the Keychain.

## 6. How to continue in a new session (checklist for Claude)
1. Read this file, `testing.md`, the last 3 entries of `04-journal.md`.
2. Run the suite (`testing.md` section 2). It must be OK before you change anything.
3. Work in small steps; document each (module docstring, function docstrings, `use_gui.md`/`use_cli.md`, `settings.md`, catalog, tour heading, `docs/README.md`, journal).
4. Build the zip (no `__pycache__`, `.bak`, `.venv`, `.git`), send it with `SendUserFile`, announce it, and give the apply steps: unzip over `~/macOS/mylauncher`, `python merge_conf.py`, `mlauto restart`.
5. Say plainly what is untested.

## 7. Small debts found by the documentation pass (2026-12-14)
`tests/support.py`: `good_config` leaves a temp folder per call; `FakeKeychain` ignores the service name. `tests/test_app_logic.py`: a `unittest.main()` block in the middle of the file. `tests/test_containers.py`: unused fake attributes. None affects the program; fix them when you next touch those files.
