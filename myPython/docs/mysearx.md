# `mysearx`

Search the web through YOUR OWN SearXNG (self-hosted metasearch: Google, Bing, DuckDuckGo, Wikipedia in one tracker-free answer), from Python, the terminal or Raycast.

## Overview

`mysearx.py` is SELF-CONTAINED: it needs nothing but the Python standard library (3.9+), imports no other file of the toolkit, so you can copy this single file anywhere (a Raycast script folder, another project) and it works. The Docker side (install, start, stop) is the companion shell script `searx.sh`; this module calls it when you ask it to, and it starts Docker + SearXNG only for the time you need it, then stops it again. Something that was already running is left alone unless you chose `SEARX_AUTOSTOP=always`.

Privacy: search QUERIES leave your Mac through SearXNG, which forwards them without your IP address or cookies. With `SEARX_FETCH=1` (the default of deep research) this module also DOWNLOADS the best result pages directly from your Mac, so those sites see your IP address like any browser visit. Set `SEARX_FETCH=0` to avoid that: you then get titles, snippets and URLs only. Private addresses (localhost, `192.168.x.x`...) are never fetched.

Related: [content_searx](content_searx.md) (research step built on this), [content_expand](content_expand.md) (receives the context text), [content_urls](content_urls.md).

## Quick Example

```python
from mysearx import search, build_query

answer = search("faraday law of induction")           # needs SearXNG running
for r in answer.results:
    print(r.title, r.url, r.snippet)
```

```python
# Start Docker + SearXNG only for the time you need it, stop it afterwards:
from mysearx import running, search

with running():                                       # starts it if it is not running
    answer = search("rust ownership", limit=5)
# ... and here it is stopped again (only if THIS block started it)
```

```sh
python3 mysearx.py "rust ownership" --limit 5
python3 mysearx.py "rust ownership" --json            # machine-readable (Raycast...)
python3 mysearx.py --status | --start | --stop        # manage the container
```

## CLI

`python3 mysearx.py QUERY [--limit N] [--language L] [--categories C] [--engines E] [--time-range T] [--json | --markdown] [--keep] [--status | --start | --stop]`

| Flag | Meaning |
|------|---------|
| `QUERY` | what to search for (words joined) |
| `--limit N` | results to show, 1–50 (default `SEARX_RESULTS`) |
| `--language` | `en`, `es`, `all`… (`SEARX_LANGUAGE`) |
| `--categories` | `general, it, science, news`… (`SEARX_CATEGORIES`) |
| `--engines` | comma list, e.g. `wikipedia,duckduckgo` (`SEARX_ENGINES`) |
| `--time-range` | `day, week, month, year` (`SEARX_TIME_RANGE`) |
| `--json` | print JSON (for scripts, Raycast…) |
| `--markdown` | print a Markdown list |
| `--status` | say whether SearXNG answers, and exit (0 when up, 1 when not) |
| `--start` | start Docker and SearXNG, and exit |
| `--stop` | stop SearXNG (and Docker if we launched it), and exit |
| `--keep` | with a query: do not stop SearXNG afterwards even if we started it |

Exit codes: `0` = results found / OK; `1` = no results or `SearxError`; `2` = usage error / bad arguments.

## Settings

Settings come from environment variables, or lines in the `.env` file next to this module; a real environment variable wins over `.env`. Everything is optional (see `.env.example`):

| Variable | Meaning | Default |
|----------|---------|---------|
| `SEARX_URL` | where SearXNG listens | `http://127.0.0.1:8080` |
| `SEARX_TIMEOUT` | seconds to wait for one search | `30` |
| `SEARX_RESULTS` | how many results to keep (1–50) | `8` |
| `SEARX_LANGUAGE` | `"en"`, `"es"`, `"all"`… (`""` = SearXNG's own default) | `""` |
| `SEARX_CATEGORIES` | `general, it, science, news`… comma list | `general` |
| `SEARX_ENGINES` | restrict to engines: `"wikipedia,duckduckgo"` (empty = all enabled) | `""` |
| `SEARX_TIME_RANGE` | `day, week, month, year` (`""` = any time) | `""` |
| `SEARX_EXCLUDE` | domains to drop from the results (your own site!), comma list | — |
| `SEARX_QUERIES` | deep research: how many query variants to search (1–8) | `4` |
| `SEARX_PAGES` | deep research: result pages per query (1–5) | `2` |
| `SEARX_FETCH` | `1` = also DOWNLOAD the best pages and keep their text; `0` = titles/snippets only | `1` |
| `SEARX_FETCH_PAGES` | how many pages to download (0–30) | `8` |
| `SEARX_FETCH_CHARS` | text kept from each downloaded page | `4000` |
| `SEARX_CONTEXT_CHARS` | size of the research text handed to the AI model | `30000` |
| `SEARX_DELAY` | seconds between two searches (engines block fast ones) | `1.0` |
| `SEARX_AUTOSTART` | `1` = start Docker/SearXNG when it is not running; `0` = fail with a message | `1` |
| `SEARX_AUTOSTOP` | `1` = stop afterwards, only when WE started it; `always` = stop EVERY time, even when it was already running; `0` = never stop it | `1` |
| `SEARX_RESTART` | `1` = when SearXNG will not start (or stops answering), force-quit and relaunch Docker Desktop no matter what, then try again | `1` |
| `SEARX_QUIT_DOCKER` | `1` = also quit Docker Desktop, only when WE launched it; `always` = quit every time (still stays open when other containers run); `0` = never quit it | `1` |
| `SEARX_SCRIPT` | path of `searx.sh` (default: `../scripts/searx.sh` next to this folder, then `~/macOS/scripts/searx.sh`, then next to this file) | — |

`SEARX_URL` parsing: `127.0.0.1:8080/` → `http://127.0.0.1:8080` (scheme added, final `/` removed). If you change the port, set the same one in `searx.conf` (`SEARX_PORT`) — see `searx.conf.example` (`SEARX_PORT`, `SEARX_HOME`, `SEARX_IMAGE`, `SEARX_MEMORY`, `SEARX_CPUS`, `DOCKER_WAIT`, `SEARX_WAIT`, `SEARX_TEST_QUERY`). `mysearx.py` passes the port of `SEARX_URL` to the script when it starts it for you.

## API Reference

### `class SearxConfig`

Every setting in one read-only object, built by `load_config()` from the environment / `.env`. Fields: `url`, `timeout`, `limit`, `language`, `categories`, `engines`, `time_range`, `exclude`, `autostart`, `autostop`, `stop_always`, `quit_docker`, `quit_docker_always`, `restart_on_fail`, `script`, `queries`, `pages`, `fetch`, `fetch_pages`, `fetch_chars`, `context_chars`, `delay`. Properties: `port` (of `url`, 80/443 when not written), `is_local` (SearXNG is on THIS Mac — only then can we start/stop it).

### `load_config() -> SearxConfig`

Build the configuration from the environment (and the `.env` next to this file). Raises `SearxError` for bad values (range/format).

### `normalize_url(raw) -> str`

`'127.0.0.1:8080/'` → `'http://127.0.0.1:8080'` (scheme added, final `/` removed). Raises `SearxError` when not an http(s) address.

### `class SearxError(RuntimeError)`

Any expected problem; the message says what to do next.

### `class SearxNotRunning(SearxError)`

SearXNG does not answer (container stopped, Docker not running, wrong URL).

### `class SearxResult`

One search hit (frozen): `title`, `url`, `snippet`, `engine` (the engine that found it first), `published` (date, when given). Property `domain` = hostname without `www.`.

### `class SearxResponse`

What `search()`/`gather()` return: `query`, `results`, `suggestions` ("did you mean" queries), `answers` (direct answers: calculator, definitions…), `unresponsive` (engines that timed out), `seconds`, `total_found` (hits before dedupe/exclusion/limit), `queries` (every query searched, `gather`), `pages` (`url -> text` of downloaded pages, `gather`), `errors`, `searches` (requests made, `gather`).

### `search(query, *, limit=None, language=None, categories=None, engines=None, time_range=None, exclude=None, pageno=1, config=None) -> SearxResponse`

Ask SearXNG one question and return the cleaned results. Any argument left out comes from the settings. Raises `ValueError` for a bad argument, `SearxNotRunning` when nothing answers, `SearxError` for every other problem (refused, rate-limited, not JSON, timeout…).

### `gather(queries, *, limit=None, pages=None, fetch=None, fetch_pages=None, language=None, categories=None, engines=None, time_range=None, config=None, progress=None) -> SearxResponse`

Deep research: search EVERY query (and `pages` result pages of each), merge the answers into one ranked list (reciprocal rank fusion: a link found by several queries, high in each, comes first), and download the text of the best pages. One failing search does not stop the others; `SearxNotRunning` (nothing answers) does. Raises `SearxError` only when no search worked at all, `ValueError` when `queries` is empty.

### `build_query(title, tags=(), description="", max_words=12) -> str`

Turn a page's title (and, if needed, tags) into search keywords. A SHORT title (fewer than 3 words, e.g. "Fourier") is ambiguous, so up to two tags are appended ("Fourier signal-processing"). No title at all: the first words of the description are used. At most `max_words` words, at most `MAX_QUERY_CHARS` characters.

### `build_queries(title, tags=(), description="", max_queries=DEFAULT_QUERIES, max_words=12) -> list[str]`

Several different searches about the same page, best first (no duplicates): the plain title query, "... tutorial", the description's own words, "... examples", the title with the page's tags, then "... explained", "... guide" and so on. Returns `[]` when there is nothing to search for.

### `fetch_page_text(url, max_chars=DEFAULT_FETCH_CHARS, timeout=FETCH_TIMEOUT) -> str`

Download ONE web page and return its readable text (at most `max_chars`): headings, paragraphs, list items, code; no menus or scripts. Safety: only http(s); never a private/local address (checked again after redirects); at most `MAX_PAGE_BYTES` read; only `text/html`/`application/xhtml+xml`/`text/plain` pages. Raises `SearxError` with a short reason.

### `parse_results(data, limit, exclude=()) -> tuple[list[SearxResult], int]`

Turn SearXNG's JSON into `(list of SearxResult, total hits seen)`: keeps only http(s) links, drops entries without title or URL, duplicates and excluded domains, then cuts at `limit`.

### `format_results(response, markdown=False) -> str`

The results as text for a person (plain, or a Markdown list with `[title](url)`).

### `as_context(response, max_chars=6000) -> str`

A text block for an AI prompt: numbered title, domain, date, snippet and URL, cut at `max_chars` on a whole-result boundary. With downloaded pages (`response.pages`): the same list takes at most 40% of `max_chars`, followed by "PAGE EXCERPTS": the readable text of the best pages, as many as fit. Returns `''` when there are no results.

### `is_up(config=None, timeout=3.0) -> bool`

True when SearXNG answers on its health URL (or home page).

### `start(config=None) -> bool`

Start Docker (if needed) and SearXNG via `searx.sh start`. True when WE started it, False if it already ran (returns immediately when `is_up()` is true). Only works for a local SearXNG. When it will not start and `SEARX_RESTART=1`, Docker Desktop is force-restarted and the start is retried. Raises `SearxError` when it cannot be started.

### `stop(config=None, quit_docker=None) -> None`

Stop the SearXNG container, and quit Docker Desktop according to `SEARX_QUIT_DOCKER` (`1` = only if `searx.sh` launched it, `always` = every time, `0` = never).

### `ensure_running(config=None, autostart=None) -> bool`

Make sure SearXNG answers; returns True when this call had to start it. Raises `SearxNotRunning` when it is down and starting is disabled (`SEARX_AUTOSTART=0`).

### `running(config=None, autostart=None, autostop=None)` (context manager)

`with running(): ...` — SearXNG is up inside the block and, if the block had to start it, it is stopped again afterwards (even when the block raises or you press Ctrl-C). Something that was already running is left alone, UNLESS you chose `SEARX_AUTOSTOP=always`. `autostop=False` (the `--keep` options) overrides everything and never stops it. Yields True when this block started it.

### `reset(config=None) -> None`

Restart EVERYTHING, no matter what: stop the container, force-quit Docker Desktop (even if it hangs or is busy), launch it again and start SearXNG. Raises `SearxError` when SearXNG still does not answer afterwards. Only for a SearXNG on this Mac.

### `find_script(config=None) -> Path | None`

Locate `searx.sh`: `SEARX_SCRIPT`, `../scripts/searx.sh`, `~/macOS/scripts/searx.sh`, next to this file.

### `status(config=None) -> str`

One line for a human: is it answering, and where.

### `cli(argv=None) -> int`

`python3 mysearx.py QUERY [--limit N] [--json|--markdown] [--start|--stop|--status|--keep]`.

### Constants

| Name | Value | Description |
|------|-------|-------------|
| `DEFAULT_URL` | `"http://127.0.0.1:8080"` | where SearXNG listens by default |
| `DEFAULT_TIMEOUT` / `DEFAULT_LIMIT` / `MAX_LIMIT` | `30.0` / `8` / `50` | per-search timeout; results kept; hard cap |
| `MAX_QUERY_CHARS` / `MAX_SNIPPET_CHARS` | `400` / `500` | search engines ignore the rest anyway |
| `TIME_RANGES` | `("", "day", "week", "month", "year")` | accepted `time_range` values |
| `USER_AGENT` | `"mysearx/1.0 (+local SearXNG client)"` | |
| `DEFAULT_QUERIES` / `MAX_QUERIES` | `4` / `8` | deep research: query variants |
| `DEFAULT_PAGES` / `MAX_PAGES` | `2` / `5` | deep research: result pages per query |
| `DEFAULT_FETCH_PAGES` / `MAX_FETCH_PAGES` | `8` / `30` | pages downloaded for their text |
| `DEFAULT_FETCH_CHARS` | `4000` | text kept per downloaded page |
| `DEFAULT_CONTEXT_CHARS` | `30000` | research text for the AI model |
| `DEFAULT_DELAY` | `1.0` | seconds between searches |
| `FETCH_TIMEOUT` / `FETCH_WORKERS` | `15.0` / `4` | page download timeout; parallel downloads |
| `MAX_PAGE_BYTES` | `1500000` | never read more than this from one web page |
| `QUERY_SUFFIXES` | `("tutorial", "examples", "explained", "guide", "how it works", "documentation", "best practices")` | query variants for deep research |
| `START_TIMEOUT` / `STOP_TIMEOUT` / `RESET_TIMEOUT` | `420` / `120` / `600` | first start downloads the image and may boot Docker: be patient |
