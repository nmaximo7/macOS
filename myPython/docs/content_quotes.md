# `content_quotes`

Propose 2-3 on-topic quotes for a Hugo article, read-only, from your fortunes files, the system `fortune`, `quotes-library`, or free online APIs.

## Overview

Part of the Hugo QA tooling. `provide_quotes(page)` reads the page (title, headings, keywords, categories, beginning of the body) via `page_profile`, resolves a topic via `resolve_topic` (from `TOPIC` in `.env`, or `"auto"` guessed from the page), collects candidate `Quote` objects from the sources in `QUOTE_SOURCES` (default `file`, `fortune`), ranks them (on-topic first, then shared page words, then a little randomness), filters out quotes already used anywhere in `HUGO_ROOT/content`, and prints the best ones in fortunes format (`text`, then an indented `-- Author` line). Returns them as a list of `Quote` objects. Nothing is cached or written. Sources that are missing or fail print a yellow note; the others keep working. Online sources (`zenquotes`, `dummyjson`) need the network and are opted in via `QUOTE_SOURCES`. Depends on `myconfig` (`get_settings`) and `content_urls` (`USER_AGENT`, `make_ssl_context`, `read_lines`, `front_len`) — see [content_urls](content_urls.md).

## Quick Example

```python
from pathlib import Path
from content_quotes import provide_quotes

quotes = provide_quotes(Path("content/calculus/lineintegralspace.md"))
for q in quotes:
    print(q.as_fortune())
```

CLI: `python3 content_quotes.py [page.md]` — with no argument it prints general quotes from every available source (`general_quotes`).

## API Reference

### `Quote` (dataclass, frozen)

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `text` | `str` | Required | The quote, lines separated by `\n`. |
| `author` | `str` | `""` | Attribution; `""` means unknown. |
| `source` | `str` | `""` | Where it came from, e.g. `file:tech`, `fortune:computers`, `zenquotes`. |
| `on_topic` | `bool` | `True` | Whether it matches the resolved topic. |
| `hits` | `tuple` | `()` | Page words it shares (shown as `matches: …`). |
| `score` | `float` | `0.0` | Ranking value; bigger = better. |

`quote.as_fortune() -> str` renders `text` plus an indented `-- Author` line when an author exists.

### `Topic` (dataclass, frozen)

`name` (str, `""` = any topic), `files` (frozenset of fortune file names), `words` (frozenset of key words). `active` is `True` when a topic is set; `matches_file(stem)` and `matches_text(text)` test membership.

### `resolve_topic(raw, page_text="") -> Topic`

`'technology'` / `'tech'` / `'chess'` / `'auto'` / `""` → `Topic`. Known names and aliases give file names and key words; an unknown word is still looked up as a file name and key word; `'auto'` picks the first known topic whose name or alias appears in `page_text`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `raw` | `str` | Required | Topic name/alias, typically `TOPIC` from `.env`. |
| `page_text` | `str` | `""` | Page front matter/keywords used by `auto`. |

* **Returns:** `Topic`.

### `parse_fortunes(raw, source="") -> list[Quote]`

Split fortunes-format text (text blocks, a `-- Author` line, `%` separators) into `Quote` objects; keeps original line breaks, dedents, ignores empty blocks.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `raw` | `str` | Required | Fortunes file content. |
| `source` | `str` | `""` | Source label stamped on each quote. |

* **Returns:** `list[Quote]`.

### `provide_quotes(page, count=None, topic=None, sources=None, rng=None) -> list[Quote]`

Print `count` quotes suited to `page` and return them. Writes nothing.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | `Path` or `str` | Required | Path of the `.md` file. |
| `count` | `int` or `None` | `None` | `NUMBER_QUOTES` from `.env` (default 3). |
| `topic` | `str` or `None` | `None` | Overrides `TOPIC` in `.env`. |
| `sources` | `tuple` or `None` | `None` | Overrides `QUOTE_SOURCES`, e.g. `("file",)`. |
| `rng` | `random.Random` or `None` | `None` | For repeatable results (tests). |

* **Returns:** `list[Quote]` — chosen quotes (empty list when none available).
* **Raises:** none; prints an error and returns `[]` if the page cannot be read.

### `daily_quote(sources=None, rng=None) -> Quote | None`

Pick one random quote for a daily dashboard; no page needed, same length/author filter, does not avoid already-used quotes, prints nothing.

### `pick_daily_quote(sources=None, rng=None) -> tuple[Quote | None, list]`

Like `daily_quote`, but also returns notes explaining why a source failed. A broken source never breaks the dashboard.

### `general_quotes(per_source=2, topic="", rng=None) -> list[Quote]`

Print and return general quotes from every source in `SOURCES`.

### Constants

`SOURCES = {"file": ..., "fortune": ..., "library": ..., "zenquotes": ..., "dummyjson": ...}` maps source names to collector functions; `TOPICS` defines `technology`, `maths`, `science`, `humor`, `wisdom`, `education` with aliases, files, and key words. `MAX_LINES = 6`, `MAX_CHARS = 420`, `MIN_CHARS = 25`, `HTTP_TIMEOUT = 8`, `REQUIRE_AUTHOR = True`.

### `acceptable(quote) -> bool`

Good length (25–420 chars, ≤6 lines), has an author by default, contains no HTML or URLs.

### `rank(quotes, weights, rng) -> list[Quote]`

Score best-first: `10` if on-topic + weighted shared page words (max 6) + small randomness.

### `choose(ranked, count, site="") -> list[Quote]`

Best `count` quotes: not already used in the site, no duplicate text, one per author when possible (a second pass relaxes the author rule).

Return conventions: `None` / empty list when nothing can be proposed; a missing source is reported, never raised.
