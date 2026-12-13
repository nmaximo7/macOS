# Architecture

Hugo Content Toolkit — read-only checks and proposals for Hugo Markdown pages, version 0.20.1 (`pyproject.toml`).

> The detailed reference (`myconfig`, every module, `.env` variables, dependencies, CI) lives in [docMymac/mypython.md](https://github.com/nmaximo7/macOS/blob/main/docs/docMymac/mypython.md); this file covers the project-level structure and design instead.

## Project

`/Users/nmaximo7/macOS/myPython/` is a folder of 24 independent Python scripts (`py-modules` in `pyproject.toml`), ~11,000 lines total, plus `tests/` (7 files, 229 tests), `docs/` (26 files) and `pyproject.toml`. It is deliberately **not** an installable package yet — scripts are run directly from the project folder (`python3 myconfig.py`, `python3 content_creation.py PAGE.md ...`). `tests/` imports modules directly (`pythonpath = ["."]` in `pyproject.toml`), which keeps every test runnable with plain `python3 -m pytest` or `unittest`.

## Guiding principles (from the code)

1. **One configuration point.** `myconfig.py` reads `.env` once (cached singleton), builds the shared `Settings` and the shared Ollama client. Importing it never fails — errors surface only when settings are actually requested.
2. **Read-only and safe.** Modules print proposals and reports; nothing is ever written inside Hugo `content/`. AI rewrites are saved as separate files outside `content/` (`EXPAND_OUTPUT_DIR`, default `~/hugo-expanded`), and the CLI refuses any output folder inside `content/` because Hugo would publish it as a page.
3. **Your real environment, not guesses.** Pages are checked against the *running Hugo server* (possibly another computer, kept in sync with Syncthing), so you see exactly what visitors see. Case-sensitive file lookups catch the macOS-vs-Linux capitalization trap.
4. **Friendly failures.** Missing settings, unreachable servers or missing models produce explanatory messages that usually name the command to fix them (`ollama serve`, `ollama pull <model>`, `searx.sh status`, ...).
5. **Every module is also a script.** Every `content_*.py` can be run directly with a page path; the CLI entry points (`cli(argv)`) return exit codes `0` = clean, `1` = needs attention, `2` = wrong usage.
6. **Self-contained where it matters.** `myollama.py` and `mysearx.py` speak their HTTP APIs with the standard library only (no `ollama` package, no `requests`) and read their own `.env`-next-to-file, so they can be dropped into Raycast folders. A test intentionally blocks all toolkit imports and runs them alone to keep that guarantee.

## Import graph

```text
                            .env ──► myconfig.py (Settings + Ollama client, cached)
                                                    │
                              ┌─────────────────────┼─────────────────────┐
                              ▼                   ▼                     ▼
                        myollama.py  ◄── mymessages.py   content_urls.py  content_quotes.py
                        (LLM calls)   (prompts)          (shared engine)   (fortunes/online APIs)
                              │                   │
                              │        ┌──────────┴──────────┐
                              │        ▼                     ▼
                              │   content_links.py    content_images.py   content_render.py
                              │   check_links()       check_images()      check_render()
                              │
                        util.py ┘   content_frontmatter.py   check_hugo_frontmatter() ──► myollama.py
                         (helpers,   content_creation.py     greetings.py   today()
                          quotes,    content_searx.py        link_checker_page.py   (standalone, legacy)
                           stocks)   content_expand.py       openrouter.py
                                              │
                                              ▼
                                  openrouter.py (hosted)  or  myollama.py (local)
                                              │
                                  prompt from mymessages.py
```

### Important import chains

- `content_frontmatter` → `myollama` → `util`. Since v0.4, `util.py` imports `content_quotes` and `yfinance` **inside** `select_quote()` and `stocks()` only, so the content checks run without them.
- `content_links` / `content_images` / `content_render` / `content_quotes` → `content_urls` → `myconfig` (HUGO_SERVER / HUGO_ROOT).
- `content_searx` → `mysearx` → standard library only (`searx.sh` for Docker orchestration).
- `content_expand` → `content_urls` + `myconfig` (EXPAND_* settings); provider is `openrouter.py` (keychain) or `myollama.py` (local).
- `create_image.py`, `gemini_cli.py`, `mysystem.py`, `automate_fb.py`, `youtube.py`, `varios.py` import nothing from the toolkit — standalone scripts.

## Data flow: `content_creation.py` (the orchestrator)

```text
page path  →  find_page() (as written → HUGO_ROOT/<path> → HUGO_ROOT/content/<path>)
                    │
      ┌─────────────┼─────────────┐
      ▼             ▼             ▼
  frontmatter   latex           links  →  content_urls.scan_page → PageContext.resolve
                                          → Checker.run (parallel HTTP, cached)
                                          → judge_* → Verdict
      ▼             ▼             ▼
   images      quotes          searx  →  mysearx.search() → Research (titles + snippets)
      │             │             │
      └─────────────┴─────────────┘
                    │
                  expand  →  expand_article(page, research=research_text)
                              quality gate → warnings/notes → saved copy outside content/
                    │
        print_summary() → exit code 0 / 1 / 2
```

Exit-code convention used by every script CLI: `0` OK, `1` needs attention (problems, unchecked step, crash), `2` wrong usage.

## Module responsibilities

| Module | Role |
| :--- | :--- |
| `content_creation.py` | Orchestrator: runs the eight steps (six checks + searx + expand) on one page or the latest-modified page; summary table + exit code. |
| `content_urls.py` | Shared engine: page→served-URL mapping, Markdown scanner (`scan_page`), `PageContext`/`Target`/`Ref`, parallel HTTP `Checker`, verdicts, Rich report. Used by links/images/render/quotes. |
| `content_links.py` / `content_images.py` / `content_render.py` | Per-kind judges built on `content_urls`; verdict `ok/warn/bad/skip`, HTML rendering checks (KaTeX/MathJax, formula intactness, typeset check via Playwright). |
| `content_frontmatter.py` | LLM-proposed front matter (title/keywords/categories/description) via `myollama`; red highlights for changed values; `AUTHOR`/`FEATURED_IMAGE` from `.env`. |
| `content_latex.py` | Detects/repairs LaTeX candidates in prose and math (Unicode scripts, fractions, function names, exponents); pure text processing, Rich only. |
| `content_quotes.py` | On-topic quotes from fortunes file / `fortune` command / `quotes_library` / online APIs (zenquotes, dummyjson); de-duplicates against already-used quotes in `content/`. |
| `content_searx.py` | Web-research step: searches your own SearXNG for the page title/tags, prints a table, returns a `Research` object fed into the rewrite. |
| `content_expand.py` | AI article rewrite (OpenRouter hosted or local Ollama via `myollama`), answer cleaning, quality gate (placeholders, lost/invented links, wrong math delimiters), saved outside `content/`. |
| `greetings.py` | Daily dashboard: calendar, quote (`util`), weather (wttr.in), RSS news (`feedparser`), stocks (`yfinance`, lazy import). |
| `link_checker_page.py` | Legacy standalone checker of built `public/` HTML (internal files by exact case, external sites via real HTTP). |
| `myconfig.py` | `.env` → frozen `Settings` dataclass + cached `ollama.Client`; every module's single config source. |
| `mymessages.py` | System prompts (`query_expand`, `expand_article`, `expand_article_research`, `check_proof`) plus `available_prompts()`/`resolve_prompt()` shared by `myollama`/`openrouter`. |
| `myollama.py` | Self-contained Ollama client (`POST /api/chat` stdlib only): `call_ollama`, `call_ollamas`, `list_models`, Raycast-friendly. |
| `openrouter.py` | Hosted-model client; API key in the macOS keychain (`keyring`), env var fallback; timeouts and clear error messages (401/402/429/timeouts). |
| `mysearx.py` | Stdlib-only search through your own SearXNG (`urllib`, JSON format), terminal/Raycast CLI, starts/stops Docker only for runs it began. |
| `util.py` | Colored terminal output, rulers, `select_quote` (lazy `content_quotes`), `stocks` (lazy `yfinance`). |
| `automate_fb.py` / `youtube.py` | Interactive Playwright scripts for YouTube Studio analytics (persistent Chrome profile, manual sign-in). |
| `create_image.py` | Wrapper around `mflux-generate-flux2` (FLUX via mflux CLI) with error diagnosis (gated models, out of memory). |
| `gemini_cli.py` | Thin wrapper around the `agy` (Antigravity) CLI for planning/documentation tasks on a local workspace. |
| `mysystem.py` | Read-only macOS diagnostics: system info, AeroSpace bindings, Espanso matches, OpenClaw skills, `help.sh` sections, zsh aliases/functions. |
| `varios.py` | Prints today's date and liturgical celebration (`litcal_roman`). |

## Key conventions

- **Exit codes:** scripts return `0`/ `1`/ `2` as above; `content_creation` returns `-1` from count-returning checks means "could not run".
- **Front matter:** never modified; proposals only, printed with changes in red.
- **Output folder:** AI rewrites land in `EXPAND_OUTPUT_DIR` (default `~/hugo-expanded`), never inside `content/` (enforced at runtime).
- **No secrets in repo:** `.env` and `.env.*` (except `.env.example`) are in `.gitignore`; the OpenRouter key lives in the system keychain.
- **Testing:** `tests/` builds throw-away sites in temp folders or sets environment variables — no network, no Ollama, no Hugo, no real `.env`. CI (`.github/workflows/tests.yml` at the `macOS` repo root) runs `pytest` on Ubuntu Python 3.12 on pushes touching `myPython/**`; last run: 229 passed, 0.37s.
- **Versions:** `pyproject.toml` pins Python ≥ 3.11; `requirements.in` lists the 12 direct imports, `requirements.txt` the pinned full list (`pip-compile` from `requirements.in`).
