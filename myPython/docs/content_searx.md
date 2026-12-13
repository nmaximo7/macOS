# `content_searx`

Search the web for the topic of ONE Hugo page through your own SearXNG, as the "searx" research step before an AI rewrite.

## Overview

`content_searx.py` turns a page (its title, keywords, description) into well-built queries and hands web results to the OpenRouter rewrite (prompt `expand_article_research`). The title is searched because you already wrote it to say what the page is about:

* Title is used. A very short title (under 3 words, e.g. "Fourier") is ambiguous, so up to two of the page's keywords/tags are added ("Fourier signal-processing").
* No title: the first `# Heading` of the article, then the file name.
* `--query "..."` (or the `search_query` option) overrides everything.

Only those short queries leave your Mac through your own SearXNG; the article itself is never sent to the search. Downloading pages (deep research) is done by your Mac directly, so those sites see your IP address; `SEARX_FETCH=0` avoids it. Docker is started for the search and stopped again right after it (`SEARX_AUTOSTART` / `SEARX_AUTOSTOP`, see [mysearx](mysearx.md)); something that was already running is never stopped (unless `SEARX_AUTOSTOP=always`).

Deep research (default) does not stop at ten links. For one page it:

1. builds several query variants (`mysearx.build_queries`: the title, "... tutorial", "... examples", the description's words, title plus tags...) — `SEARX_QUERIES`, default 4;
2. reads `SEARX_PAGES` result pages of each (default 2) and merges everything into ONE list, the links found by several queries first;
3. downloads the text of the best `SEARX_FETCH_PAGES` pages (default 8; `SEARX_FETCH=0` turns it off);
4. hands up to `SEARX_CONTEXT_CHARS` characters (default 30000) of titles, snippets and page excerpts to the AI rewrite as reference material.

`deep=False` (CLI: `--quick`) does the old single search instead. Related: [mysearx](mysearx.md) (the module that actually talks to SearXNG), [content_creation](content_creation.md) (coordinates this step before "expand").

## Quick Example

```python
from content_searx import research_page

research = research_page("content/calculus/maxwellfaraday.md")
print(research.query)         # what was searched
print(research.text)          # compact text for an AI prompt (titles, snippets, URLs)
```

```sh
python3 content_searx.py content/calculus/maxwellfaraday.md
python3 content_searx.py page.md --query "faraday law of induction explained" --limit 10
```

```python
from content_searx import research_page, Research
import mysearx

try:
    research = research_page("content/page.md", deep=False, show=False)  # one plain search
except mysearx.SearxError as exc:
    print("search failed:", exc)
else:
    for r in research.response.results:
        print(r.title, "—", r.url)
```

## CLI

`python3 content_searx.py PAGE.md [--query Q] [--limit N] [--keep] [--quick]`

| Flag | Meaning |
|------|---------|
| `PAGE` | the `.md` file (path, or relative to `HUGO_ROOT/content`) |
| `--query Q` | search for this instead of the page title |
| `--limit N` | how many results (default `SEARX_RESULTS`) |
| `--keep` | do not stop SearXNG afterwards |
| `--quick` | one plain search (no query variants, no page downloads) |

Returns `2` when the page is not found, `1` when the search errors or returns no results, `0` otherwise.

## API Reference

### `research_page(page, query=None, limit=None, show=True, autostart=None, autostop=None, deep=True) -> Research`

Search the web for the topic of `page` and return a `Research`.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | `str \| Path` | — | the Markdown file |
| `query` | `str \| None` | `None` | what to search; `None` = built from the page title |
| `limit` | `int \| None` | `None` | results per search page; `None` = `SEARX_RESULTS` |
| `show` | `bool` | `True` | print the results table |
| `autostart` | `bool \| None` | `None` | start Docker/SearXNG when down; `None` = `SEARX_AUTOSTART` |
| `autostop` | `bool \| None` | `None` | stop it afterwards when WE started it; `None` = `SEARX_AUTOSTOP` |
| `deep` | `bool` | `True` | `True` = several queries/pages merged plus best-page text; `False` = one plain search |

Raises `mysearx.SearxError` (not running, refused, no query…) and `ValueError`.

### `class Research`

What the step found: keep it, show it, or hand it to `expand_article()`.

| Attribute | Type | Description |
|-----------|------|-------------|
| `query` | `str` | what was searched |
| `response` | `mysearx.SearxResponse` | the merged response |
| `text` | `str` | `mysearx.as_context()`: what the AI model receives |
| `urls` | `tuple[str, ...]` | every URL in `text` |
| `notes` | `list` | notes (engine failures, SearXNG started/stopped, download failures) |
| `count` | `int` (property) | number of results |

### `page_fields(page) -> tuple[str, list[str], str]`

`(title, tags, description)` of a page, for building the query. Title: front matter `title:`, else first `# Heading`, else file name (`index.md` → its folder name). Tags: keywords, then tags, then categories (most specific first). Description: front matter `description` (`""` if none).

### `cli(argv=None) -> int`

`python3 content_searx.py PAGE.md [--query Q] [--limit N] [--keep] [--quick]`.
