# `content_creation`

Run every content check on ONE Hugo page (front matter, LaTeX, links, images, quotes, rendering, AI expansion) and report the result with an exit code scripts and git hooks can act on.

## Overview

This module is the CLI entry point of the Hugo content pipeline (`content_creation.py PAGE.md`). It runs checks as *steps*: each step imports its own module only when it runs (`content_frontmatter`, `content_latex`, `content_links`, `content_images`, `content_quotes`, `content_render`, `content_expand`), so a missing package or broken module affects that single check, never the whole script. Steps are coordinated from here: every step returns a `(status, detail)` pair; statuses are `ok`, `proposal`, `problems`, `unchecked`, `error`. Every check prints its own report, then `print_summary()` prints one line per check plus a verdict and returns exit code 0 (clean), 1 (something needs attention) or 2 (wrong usage).

The steps run in this fixed order (the names used by `--only`/`--skip`):

1. `frontmatter` — `content_frontmatter`
2. `latex` — `content_latex`
3. `links` — `content_links`
4. `images` — `content_images`
5. `quotes` — `content_quotes`
6. `render` — `content_render`
7. `expand` — `content_expand`

Related: [content_expand](content_expand.md), [content_frontmatter](content_frontmatter.md), [content_urls](content_urls.md), [content_searx](content_searx.md).

"frontmatter", "latex" and "quotes" only make PROPOSALS to review by hand — they never change the exit code unless they crash. "expand" is a proposal too, except it counts as PROBLEMS when the rewrite has issues (placeholders, lost links, shorter than the original…) and as "could not run" when there is no API key or no network. One crashing check never stops the others.

Without a page, since v0.18 the script scans `HUGO_ROOT/content` for the most recently modified Markdown file (`.md`, `.markdown`), names it, and runs everything on it. Hidden folders/files and `_index.md` section pages are ignored unless `--include-index` is given; it needs `HUGO_ROOT` in `.env`.

PAGE can be a full path, relative to the current folder, or relative to the Hugo site (`HUGO_ROOT` in `.env`), with or without the leading `content/`:

```sh
python3 content_creation.py
python3 content_creation.py PAGE.md
python3 content_creation.py content/calculus/page.md   # relative to HUGO_ROOT is fine too
python3 content_creation.py PAGE.md --only links images
python3 content_creation.py PAGE.md --skip render quotes expand
python3 content_creation.py PAGE.md --hide-ok            # print only the problems
python3 content_creation.py PAGE.md --only expand --provider ollama --copy
```

## Quick Example

```python
from content_creation import main

# Run all seven steps on the most recently modified page of the site.
exit_code = main()                       # 0 = clean, 1 = needs attention, 2 = wrong usage

# Run only the links check on one page.
exit_code = main("content/calculus/stoketheorem.md", only=["links"])
```

```python
from content_creation import main, STEP_KEYS

# Inspect the results programmatically instead of printing them.
from content_creation import run_checks, StepResult

results = run_checks("content/posts/mypage.md", only=["links", "images"])
for result in results:
    if result.needs_attention:
        print(result.key, result.detail)
```

## CLI

`python3 content_creation.py [PAGE] [options]`

| Flag | Meaning |
|------|---------|
| `PAGE` | path of the `.md` file inside `HUGO_ROOT/content`; default: the most recently modified page |
| `--only CHECK [CHECK ...]` | run only these checks (`frontmatter latex links images quotes render expand`) |
| `--skip CHECK [CHECK ...]` | leave these checks out |
| `--hide-ok` | in the links / images / render reports, print only the problems |
| `--include-index` | when no page is given, also consider `_index.md` section pages |
| `--provider P` | who rewrites the article: `openrouter` (hosted) or `ollama` (local); default `EXPAND_PROVIDER` |
| `--model M` | model for the rewrite (default `OPENROUTER_MODEL` / `MYMODEL_QUERY`) |
| `--temperature N` | creativity of the rewrite, 0 … 2 |
| `--copy` | put the rewritten article on the clipboard |
| `--no-save` | do not write the rewrite to `EXPAND_OUTPUT_DIR` |

Exit codes:

| Code | Meaning |
|------|---------|
| 0 | nothing needs attention |
| 1 | at least one check found problems, could not run, or crashed |
| 2 | wrong usage (no page found, file not found, unknown check name) |

## API Reference

### `run_checks(page, only=None, skip=None, show_ok=True) -> list[StepResult]`

Run the selected checks on `page` and return one `StepResult` per check. `page` is a `Path` or `str`. `only`/`skip` filter by check name. `show_ok=False` makes the links/images/render reports print only the problems. A check that raises is recorded as `ERROR` and the next check still runs.

### `print_summary(results: list[StepResult]) -> int`

Print one line per check plus a final verdict; return exit code 0 or 1.

### `find_page(raw) -> tuple[Path | None, list[Path]]`

Locate the Markdown page named by the user, trying the path as written, then `HUGO_ROOT / path`, then `HUGO_ROOT / content / path`. Returns `(path or None, places tried)`.

### `find_latest_page(content_root, include_index=False) -> tuple[Path | None, float]`

The most recently modified Markdown file under `content_root`: `(path, mtime)` or `(None, 0)`.

### `main(page=None, only=None, skip=None, show_ok=True, include_index=False, expand_options=None) -> int`

Run the checks, print the summary, return the exit code (0, 1 or 2). `page=None` uses the most recently modified page. `expand_options` is a dict for the "expand" step: `provider`, `model`, `temperature`, `copy`, `save`.

### `cli(argv=None) -> int`

Command-line entry point: parse arguments and call `main()`.

### `StepResult`

| Attribute | Type | Description |
|---------|------|-------------|
| `key` | `str` | check name, e.g. `"links"` |
| `title` | `str` | human-readable name |
| `status` | `str` | one of `OK`, `PROPOSAL`, `PROBLEMS`, `UNCHECKED`, `ERROR` |
| `detail` | `str` | extra message from the check |
| `needs_attention` | `bool` | `True` when the status makes the run "not clean" (`PROBLEMS`, `UNCHECKED`, `ERROR`) |

### Constants

| Name | Value | Description |
|------|-------|-------------|
| `OK` | `"ok"` | check ran, nothing wrong |
| `PROPOSAL` | `"proposal"` | suggestions printed for review |
| `PROBLEMS` | `"problems"` | something broken |
| `UNCHECKED` | `"unchecked"` | check could not run |
| `ERROR` | `"error"` | check crashed |
| `STEPS` | list of `(key, title, func)` | the seven checks in run order |
| `STEP_KEYS` | `list[str]` | the check names used by `--only`/`--skip` |
