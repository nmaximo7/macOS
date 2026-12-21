# environment.md — settings, `.env` files and environment variables (what is read from where)

Written for a novice and for the next maintainer. The short answer: **mylauncher itself has no `.env` file.** Its settings are in a JSON file, its secrets are in the macOS Keychain. `.env` files belong only to two older helper scripts in `extras/`, which come from your other project (`myPython`).

## 1. The four places a value can live
| Place | What goes there | Read by | Page |
|---|---|---|---|
| `conf/myconfiguration.json` (+ the small JSON/MD lists next to it) | every setting: hotkeys, paths, models, folders, workspaces... Nothing secret | `cli/myconfig.py` (`load_config`, checked, errors say which key) | `settings.md` |
| **macOS Keychain** | every secret (passwords, API keys, the Bankinter pair). **Only here**: never in a file, the chat, a log or a zip | `cli/mysecret.py`, `cli/myopenrouter.py`, `cli/myimage.py` through the `security` program | `secrets.md` |
| `~/.config/mylauncher/secrets.env` | a **view**: the NAMES of your secrets, comments and private notes (values only while you edit). Looks like a `.env`, but it is not read as one | `cli/mysecret.py` | `secrets.md` |
| `extras/.env` (only for `extras/mysearx.py`) | SearXNG client tuning, see section 3 | `extras/mysearx.py` | its module docstring |

## 2. Environment variables the program reads
| Variable | Read in | Meaning | Default |
|---|---|---|---|
| `MYLAUNCHER_CONF` | `cli/myconfig.py` `find_config_path` | use another settings file (same as `--config FILE`; `--config` wins) | `conf/myconfiguration.json` |
| `OPENROUTER_API_KEY` | `cli/myopenrouter.py`, `cli/myimage.py` `get_key` | OpenRouter key, used **only if the Keychain has none** (the Keychain is looked at first) | none |
| `TOR_PORT` | set BY `cli/mytor.py` for `docker/tor/compose.yaml` | the local Tor port, from the setting `tor.port` | 9050 |
| `SEARX_PORT` and the `SEARX_*` family | `scripts/searx.sh`, `extras/mysearx.py` | see section 3 | see section 3 |
| `ML_UNLOCK_PW` | set BY `cli/myunlock.py` for one `osascript` call | carries the password to the typing script without putting it on a command line; exists only inside that child process | none |
| `MallocStackLogging*` | removed by `cli/mylauncher.py` | macOS debugging noise that would pollute command output | removed |
| `LANG=en_US.UTF-8` | set by `cli/myactions.py` when text is sent to `pbcopy` | so accents are copied correctly | set |
A real environment variable always wins over a `.env` line.

## 3. `extras/mysearx.py` and its `.env`
The file is `extras/.env` (next to `mysearx.py`; one `KEY=VALUE` per line, `#` for comments; parsed by a tiny reader inside the module, **no python-dotenv needed**). All keys are optional:
`SEARX_URL` (`http://127.0.0.1:8080`), `SEARX_TIMEOUT` (30), `SEARX_RESULTS` (8), `SEARX_LANGUAGE`, `SEARX_CATEGORIES` (`general`), `SEARX_ENGINES`, `SEARX_TIME_RANGE`, `SEARX_EXCLUDE`, `SEARX_QUERIES` (2), `SEARX_PAGES` (1), `SEARX_FETCH` (1), `SEARX_FETCH_PAGES` (8), `SEARX_FETCH_CHARS` (4000), `SEARX_CONTEXT_CHARS` (30000), `SEARX_BROWSER` (`Zen`), `SEARX_DENIAL_WAIT` (30), `SEARX_MAX_DENIALS` (4), `SEARX_DELAY` (2.5), `SEARX_AUTOSTART` (1), `SEARX_AUTOSTOP` (1), `SEARX_RESTART` (1), `SEARX_QUIT_DOCKER` (1), `SEARX_SCRIPT`.
Meaning of every key, privacy notes (what leaves your Mac) and the "always stop SearXNG and Docker Desktop afterwards" flow: the docstring at the top of `extras/mysearx.py` and `docker.md`. The launcher's own `docker search_searx` command takes the same values from the section `searx` of `myconfiguration.json`, so for the launcher you do **not** need `extras/.env`.

## 4. `extras/content_creation.py` and the `.env` of `myPython`
That script (from your `myPython` project, kept in `extras/` for reference) imports `myconfig` of **that** project, which reads **that** project's `.env`. Keys it names: `HUGO_ROOT` (your Hugo site), `HUGO_SERVER`, `MODELS_NEWCONTENT`, `AUTHOR`. In `content_quotes.py` (also yours, not in this repo): `TOPIC`, `NUMBER_QUOTES`, `FORTUNES_PATH`, `QUOTE_SOURCES`.
`ml check-website` reads the same toolkit `.env` (`HUGO_ROOT`, `HUGO_SERVER`) through the toolkit's own `myconfig.get_settings()`; mylauncher never reads it itself.
`ml quotes` does **not** read any of these. Their equivalents are in `myconfiguration.json`, section `quotes`: `fortunes` (= `FORTUNES_PATH`), `count` (= `NUMBER_QUOTES`), `topic` (= `TOPIC`), `site_folder` (= `HUGO_ROOT/content`). Nothing to copy by hand.

## 5. Secrets: the rules (never break them)
1. A secret value exists only in the Keychain. Not in `myconfiguration.json`, not in `secrets.env`, not in `.env`, not in a journal, not in a chat, not in a zip (`ml export` leaves them out).
2. A command may **use** a secret (copy it to the clipboard, send it to an API) but never **print** it. `ml copy-secrets --lengths` prints only character counts.
3. The clipboard is emptied again after `secret.clear_seconds` (30 s).
4. A key that was ever pasted somewhere public must be considered leaked: replace it.
5. If you add a new `.env` key anywhere, say so here and in `settings.md`, and add its default to the code, not only to the file.

## 6. Python and libraries (the "environment" of the program)
`bash setup.sh` builds `.venv` with Python 3.13 **with tkinter** (`brew install python@3.13 python-tk@3.13`), installs `app/requirements.txt` (`pynput`, `pyobjc-framework-Cocoa`, `pyobjc-framework-Quartz`, `PyYAML`) and the YouTube tool's `tools/requirements-youtube.txt` only if you use it. The `cli/` code uses the standard library plus PyYAML (Espanso files; reading `aerospace.toml` needs Python 3.11+ for `tomllib`). The `.venv` is never copied to another Mac: rebuild it (`portability.md`).
