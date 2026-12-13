# `youtube`

Interactive Playwright script that opens YouTube Studio in a persistent Chrome
profile, waits for manual sign-in, then extracts views, subscriber count, and
the latest visible comment.

## Overview

`youtube.py` is an interactive script, not a library module. It has **no `if
__name__ == "__main__"` guard** — the Playwright block runs at import time, so
importing it will launch a browser. It defines two functions,
`get_youtube_stats()` and `print_youtube_stats()`, but the top-level code drives
the whole flow.

**Dependencies:** `re`, `pathlib`, `playwright.sync_api`.

**External tools:** Playwright with Google Chrome (`channel="chrome"`); Chrome
must be installed.

**Profile:** uses a persistent profile at `~/chrome-youtube-profile` (created
with `mkdir(exist_ok=True)` on first run).

**Cross-links:** [automate_fb](automate_fb.md) — another interactive Playwright
script using a separate profile.

## Quick Example

```bash
python youtube.py
```

Then sign in manually when prompted, and press Enter after YouTube Studio loads.

## API Reference

### `get_youtube_stats(page: object) -> dict`

Extracts a summary from the YouTube Studio dashboard page text.

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `page` | Playwright `Page` object | Loaded YouTube Studio page |

* **Returns:** `dict` with keys `views_last_28_days`, `current_subscribers`,
  `latest_comment` — each `None` if not found in page text.

* **Raises:** none — regex misses yield `None` values.

### `print_youtube_stats(stats: dict) -> None`

Pretty-prints the stats dictionary.

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `stats` | `dict` | Output of `get_youtube_stats()` |

* **Returns:** `None` — printed to stdout.

## CLI / runtime behavior

Run directly:

```bash
python youtube.py
```

The script:

1. Launches Chrome with a persistent profile at `~/chrome-youtube-profile`,
   headful (`headless=False`), with automation-controlled blink features
   disabled.

2. Navigates to `https://studio.youtube.com/`.
3. Pauses for manual sign-in (`input(...)`).
4. Calls `get_youtube_stats(page)` and `print_youtube_stats(stats)`.
5. Pauses again before closing the browser context.
