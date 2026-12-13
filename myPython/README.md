# Hugo Content Toolkit

A Python toolkit that **reviews, enriches and quality-checks Markdown pages of a Hugo website** using a local LLM (Ollama) and the live Hugo server. It also includes a "daily dashboard" script (calendar, quote, weather, RSS news, stock prices) and a small OpenRouter client (API key kept in the system keychain).

**Version:** 0.20.1 (`pyproject.toml`) · **Module docs:** `docs/` · **Architecture:** `docs/architecture.md` · **Test report:** `docs/tests.md`

> **Documentation status.** Every `.py` module is documented in `docs/` (one file per module), plus `architecture.md` (project-level structure) and `tests.md` (refreshed test report). This README keeps the progress tracker, quick start, troubleshooting, known issues and roadmap.

![Tests](https://github.com/nmaximo7/macOS/actions/workflows/tests.yml/badge.svg)

## Quick start

```bash
cd /Users/nmaximo7/macOS/myPython

# 1. Virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependencies
python3 -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Browser (optional, for content_render)
playwright install chromium

# 4. Configuration from the safe template
cp .env.example .env
# edit .env: HUGO_SERVER, HUGO_ROOT, MYMODEL_QUERY, … (see docs/myconfig.md)
python3 myconfig.py            # prints the resolved settings — verify them

# 5. Ollama (local LLM for front matter / expand)
ollama serve                   # if not already running
ollama pull qwen3:32b          # or whichever model you put in MYMODEL_QUERY

# 6. Hugo server (links/images/render checks need it running)
hugo server --bind 0.0.0.0     # from your Hugo site folder

# 7. Run all eight checks on one page
python3 content_creation.py /path/to/your/hugo/content/calculus/somepage.md
#    exit 0 = clean, 1 = needs attention, 2 = wrong usage

# 8. No page argument = the Markdown you edited most recently
python3 content_creation.py
```

Every `content_*.py` can also be run directly with a page path:

```bash
python3 content_frontmatter.py page.md
python3 content_latex.py      page.md
python3 content_links.py      page.md
python3 content_images.py     page.md
python3 content_quotes.py     page.md
python3 content_render.py     page.md
python3 content_searx.py      page.md        # web research (needs SearXNG)
python3 content_expand.py     page.md        # AI rewrite
```

## Documentation in `docs/`

| File | What it covers |
| :--- | :--- |
| `architecture.md` | Project-level structure, import graph, data flow, module responsibilities, conventions |
| `tests.md` | Test-suite status (229 passed), per-file coverage, run command, CI notes |
| `myconfig.md` | Configuration singleton (`.env` → `Settings`), every variable and default |
| `mymessages.md` | System prompts (`query_expand`, `expand_article`, `expand_article_research`, `check_proof`) |
| `myollama.md` | Self-contained Ollama client (`call_ollama`, `call_ollamas`, `list_models`) |
| `openrouter.md` | Hosted-model client; API key in the system keychain |
| `content_creation.md` | Orchestrator: the eight checks + rewrite on one page |
| `content_expand.md` | AI article rewrite with quality gate, saved outside `content/` |
| `content_frontmatter.md` | LLM-proposed front matter (title, keywords, categories, description) |
| `content_latex.md` | LaTeX detection/repair (Unicode scripts, fractions, functions, exponents) |
| `content_links.md` | Link checking (internal, external, anchors, Hugo `ref`/`relref`, theme) |
| `content_images.md` | Image checking (HTTP 200, image type, size, alt text, case-sensitivity) |
| `content_render.md` | Final rendered page (KaTeX/MathJax, formulas intact, console errors) |
| `content_urls.md` | Shared engine: scanning, URL resolution, parallel HTTP checker, verdicts |
| `content_quotes.md` | On-topic quotes from fortunes file / `fortune` / library / online APIs |
| `content_searx.md` | Web-research step through your own SearXNG |
| `mysearx.md` | Stdlib-only search through your own SearXNG (terminal/Raycast) |
| `greetings.md` | Daily dashboard: calendar, quote, weather, RSS news, stocks |
| `link_checker_page.md` | Legacy standalone checker for built `public/` HTML |
| `util.md` | Colored output, rulers, `select_quote`, `stocks` |
| `create_image.md` | Wrapper around `mflux-generate-flux2` (FLUX via mflux CLI) |
| `gemini_cli.md` | Thin wrapper around the `agy` (Antigravity) CLI |
| `mysystem.md` | Read-only macOS diagnostics (system info, AeroSpace, Espanso, skills, zsh) |
| `varios.md` | Prints today's date and liturgical celebration (`litcal_roman`) |
| `youtube.md` | Interactive Playwright script for YouTube Studio analytics |
| `automate_fb.md` | Interactive Playwright script dumping YouTube Studio page text |
| `GitHubActions.md` | CI workflow notes (pre-existing) |

## Progress tracker

Fixes are applied little by little. `[x]` done, `[ ]` pending.

| | Item | What was changed |
|---|---|:---|
| [x] | `util.py` normalize_string `NameError` | Added `import re` (batch 1). |
| [x] | `util.py` lazy `quote`/`yfinance` imports | Imported inside `select_quote()`/`stocks()`; missing package → yellow notice, nothing else breaks (batch 1). |
| [x] | `util.py` duplicate `display_alarm_color` | Duplicate removed (batch 1). |
| [x] | `util.py` `display_message` side effect | Writes `my_output.md` only with `save_to_file=True` (batch 1). |
| [x] | Corrupted emoji `�` | Restored in `util.py`, `greetings.py`, `link_checker_page.py`; all UTF-8 (batch 2). |
| [x] | `greetings.py` bare `except:` | Now `except requests.RequestException:` (batch 3). |
| [x] | `greetings.py` loads `.env` inside `news()` | Uses `get_settings().rss_feed_urls` from `myconfig` (batch 3). |
| [x] | `content_creation.py` hard-coded page path | Page is a CLI argument; `--only`/`--skip`/`--hide-ok`; exit codes 0/1/2 (batch 4). |
| [x] | `openrouter.py` key in source / request on import | Key in system keychain (`--set-key`/`--delete-key`); everything inside functions (batch 5). |
| [x] | `.env.example` + `.gitignore` | Template with every variable; `.env`/`.env.*` ignored except `.env.example` (batch 6). |
| [x] | Real `.env` cleaned | 8 unused variables removed; `NUMBER_QUOTES` 30 → 7 (batch 7). |
| [x] | Personal values moved to `.env` | Author, featured image, fortunes path, weather city/lang, stock tickers, link-checker roots (batch 8). |
| [x] | `mymessages.py` cleaned | Reduced to real system prompts; lookup functions moved here (batch 9). |
| [x] | `keyring` pin + `lxml` kept | `keyring==25.7.0`; `lxml` stays (required by `yfinance`) (batch 10). |
| [x] | `link_checker_page.py` internal links | Looked up as files in `public/` with exact capitals; `--live` option; issue list fixed (batch 10). |
| [x] | Shared helpers made public | `read_lines`, `front_len`, `make_ssl_context` (were private aliases) (batch 11). |
| [x] | Tests + `pyproject.toml` | 130 tests, CI workflow, dev extra (batch 12). |
| [x] | One quote engine | `util.select_quote` → `content_quotes`; `quote`/`gazpacho` dropped (batch 13). |
| [x] | CI + `.env` values confirmed | GitHub Actions runs `pytest` on Ubuntu Python 3.12 (batch 14). |
| [x] | AI rewrite + latest page by default | `content_expand.py`, `expand` step, `find_latest_page()` (batch 15). |
| [x] | Web research with SearXNG | `mysearx.py`, `content_searx.py`, `searx.sh`; self-contained stdlib-only modules (batch 16). |
| [x] | Per-module docs + architecture + tests.md | All 24 modules documented; `docs/architecture.md`, `docs/tests.md` (this release). |

## Understanding the reports

Links/images — one line per item:

```
   12  ✓ 200  /calculus/other/  [next lesson]
   15  ✗ 404  /calculus/missing/  [oops]  HTTP 404 Not Found
   18  ! 403  https://www.linkedin.com/in/xxx  [me]  HTTP 403 Forbidden - may block automatic checks
   21  – -    mailto:me@example.com  mailto: links are not checked
```

`✓` works, `✗` broken, `!` cannot be verified, `–` skipped. Items from the theme show a region (`nav`, `foot`…) instead of a line number. Return value = number of broken items; `-1` = could not run.

`check_render`: `✓` check passed, `✗` problems (counted), `!` warnings (not counted). Red text in `check_hugo_frontmatter` = new/changed value.

## Troubleshooting

| Symptom | Cause and fix |
| :--- | :--- |
| `The 'yfinance' package is not installed` | Only stock prices need it: `pip install yfinance` (or `pip install -r requirements.txt`). |
| `No quote today` | No source in `QUOTE_SOURCES` returned a usable quote (check `FORTUNES_PATH`, or add `fortune`/`library`). |
| `my_output.md` not created | Intended since batch 1: call `display_message(text, save_to_file=True)`. |
| `link_checker_page.py`: page not found in `public/` | `public/` is missing or old: run `hugo` to build it, or use `--live` to ask the running server. Capitals must match exactly. |
| `HUGO_SERVER is not set` / `HUGO_ROOT is not set` | Add both to `.env` (see `docs/myconfig.md`). |
| `Cannot reach Ollama at ...` | Start `ollama serve`; check `BASE_URL`. |
| `Ollama rejected the request … try: ollama pull <model>` | The model in `MYMODEL_QUERY`/`MODELS_NEWCONTENT` is not installed. |
| `must be a number, got …` | Fix `OLLAMA_TIMEOUT`/`OLLAMA_NUM_CTX`/`NUMBER_QUOTES`. |
| `could not get valid JSON from the model` | Use a stronger model or lower temperature. |
| `Playwright/Chromium is not installed` | `playwright install chromium`, or `browser=False`. |
| `fortune: command not found` | `brew install fortune` or drop `fortune` from `QUOTE_SOURCES`. |
| `file: … does not exist (FORTUNES_PATH)` | Set `FORTUNES_PATH` to an existing file/folder. |
| `library: quotes-library is not installed` | `pip install quotes-library` (Python 3.11+). |
| `zenquotes: no quotes (rate limit…)` | Wait ~30 s. |
| SSL certificate errors on macOS | Make sure `certifi` is installed (in `requirements.txt`). |
| `nothing answers at http://127.0.0.1:8080` | SearXNG/Docker not running: `bash ~/macOS/scripts/searx.sh start`. |
| `SearXNG … refused (HTTP 403)` | Enable JSON format in `~/.local/share/searxng/config/settings.yml` (`search: formats: - json`), then `searx.sh restart`. |
| `… answered 'too many requests' (HTTP 429)` | Turn the limiter off: `server: limiter: false` in `settings.yml`, then `searx.sh restart`. |
| `Docker did not start within 240s` | Open Docker Desktop once by hand and accept its licence, then run again. |
| `RWLayer … unexpectedly nil` (searx.sh start fails) | Since batch 16, `searx.sh start` removes a leftover container and retries once. If it still fails: restart Docker Desktop; `docker rm -f searxng ; docker container prune -f`; last resort Docker Desktop > Troubleshoot > Clean / Purge data. |
| `no results for … (duckduckgo: CAPTCHA)` | DuckDuckGo blocked the instance; add a second engine or wait. |
| `expansion failed: …` | Usually no API key (`python3 openrouter.py --set-key`) or no network. Skip with `--skip expand`. |
| `! N placeholder(s) found` / `SHORTER than the original` | The quality gate of `content_expand` found a bad rewrite. Run again with lower `--temperature` or a stronger `--model`. |
| `EXPAND_OUTPUT_DIR (...) is inside your Hugo content folder` | Choose another folder in `.env`; a file inside `content/` would be published by Hugo. |
| `No page given … HUGO_ROOT is not set` | Without an argument `content_creation.py` needs `HUGO_ROOT` in `.env` to find the latest page. |
| `No OpenRouter API key found` | Run `python3 openrouter.py --set-key` (key hidden, stored in the system keychain). Or set `OPENROUTER_API_KEY` in the environment. |
| `OpenRouter answered HTTP 401` | Saved key is wrong/revoked: run `python3 openrouter.py --set-key` again. |
| `OpenRouter answered HTTP 402` / `429` | No credits for that model (use `--model openrouter/free`) / rate limit (wait and retry). |

## Known issues and code observations

Factual notes from reading the code, not necessarily bugs:

1. ~~**`util.py` bug**: `normalize_string` uses `re` without importing it.~~ **Fixed in batch 1.**
2. ~~**`util.py` duplicates and side effects**~~ **Fixed in batch 1.**
3. ~~**`.env` contained a secret and variables nobody read**~~ **Fixed in batch 7:** 8 unused variables removed, `NUMBER_QUOTES` is 7. If a script you haven't shared needs one, add it back.
4. ~~**`openrouter.py`** had a placeholder key in the source.~~ **Fixed in batch 5:** key in the keychain, functions with timeout/error handling, `__main__` guard. Still open: not connected to `myollama`/the pipeline.
5. ~~**Duplicated quote logic**~~ **Fixed in batch 13:** `util.select_quote` uses `content_quotes`; `quote`/`gazpacho` dropped.
6. ~~**Hard-coded personal values**~~ **Fixed in batch 8:** now come from `.env`. Left on purpose: personal paths used only as *examples* in comments/docstrings, and `LANGUAGE`/`DEFAULT_WEIGHT` constants.
7. ~~**`mymessages`** had non-system prompts wrongly offered as selectable.~~ **Fixed in batch 9.**
8. ~~**`greetings.py`** bare `except:`, `.env` inside `news()`, `Fore.BLACK`.~~ **Fixed in batches 1–3.** Still open: city default.
9. ~~**`link_checker_page.py`** internal links became HTTP URLs; local-file branch unreachable.~~ **Fixed in batch 10.**
10. ~~**`requirements.txt`** redundant `dotenv` wrapper.~~ **Fixed in batch 9.**
11. ~~**Private helpers imported across modules** (`_front_len`, `_read_lines`, `_make_ssl_context`).~~ **Fixed in batch 11** (old names kept as aliases).
12. ~~**No tests, no `pyproject.toml`.**~~ **Added in batch 12.** CI added in batch 14.
13. **Open route:** `openrouter.py` is not wired into `content_frontmatter.py`/`content_expand.py` provider selection beyond `EXPAND_PROVIDER` — the hosted path works in `content_expand`, but front matter still uses `myollama`.
14. **`varios.py`, `automate_fb.py`, `youtube.py`, `create_image.py`, `gemini_cli.py`, `mysystem.py`** are standalone scripts importing nothing from the toolkit; they are not covered by the eight-step pipeline.

## Improvements and future releases

**Short term**
- Tests for the network parts with a fake local server.
- `--apply` options (opt-in) to write front matter or LaTeX fixes, with backup/diff.
- Batch mode: check a whole section or all pages changed in git; JSON/HTML report output.
- Retries (`EXPAND_RETRIES`) for OpenRouter and Ollama beyond the expand step.

**Medium term**
- Convert to a package (`hugo_content_toolkit/`) with a single CLI: `hugo-check links|images|latex|render|frontmatter|quotes|all PAGE`.
- Web research: multiple query variants per section, fetch and summarise top pages, cache results per page.
- Expand very long articles section by section (split at `##` headings).
- `--diff` view and `--apply` (opt-in, with backup) to merge the rewrite into the page after review.

**Long term**
- Pre-commit / CI integration, caching of external-link results, async checking.
- Prompt templates in files, multilingual front matter, Docker image.

## Documentation roadmap

| Item | Status |
| :--- | :--- |
| All 24 modules documented in `docs/` | Done |
| `docs/architecture.md` | Done |
| `docs/tests.md` | Done (refreshed; 229 passed) |
| Root `README.md` | Done (this file) |
| Where `check_proof` is used | Not used by any file; kept as a ready-made prompt |
| Hugo theme/CSS used for KaTeX | Unknown — would document exact formula-fit fixes `check_render` suggests |

## Contributing

This is a personal toolkit, not a library. Modules are plain scripts run directly from the project folder. If you change code:

1. Run `python3 -m pytest` (or `python3 -m unittest discover -s tests -t .`).
2. Run `pymarkdown --config tests/.pymarkdown.json scan docs/` and fix any lint errors.
3. Update `docs/tests.md` only if you change tests or it is older than 30 days; otherwise surface the existing one.
4. Do not add secrets to `.env` — the OpenRouter key goes in the system keychain.
