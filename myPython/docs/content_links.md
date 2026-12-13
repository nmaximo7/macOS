# `content_links`

Check every link on a Hugo page: internal anchors, site links served by your Hugo server, external sites, and theme-added links.

## Overview

Part of the Hugo QA pipeline alongside `content_images` and `content_render` ([content_images](content_images.md), [content_render](content_render.md)). `check_links(page)` reads a Markdown page, extracts its links (and, optionally, the links the theme adds when Hugo renders the page — menu, header logo, footer, social icons), asks the running Hugo server (`HUGO_SERVER` from `.env`) whether each one answers, and prints a Rich report — one line per link in page order, marked `✓` works, `✗` broken, `!` cannot be verified, `–` skipped (`mailto:`, `tel:`, `javascript:`). Internal `#anchor` links are verified against the page body itself. `http://localhost:1313/...` URLs are treated as your server, not the internet. It never writes anything. Depends on `content_urls` (`run_check`, `Verdict`, `UNSURE_STATUS`, `reason`, `moved_note`) — see [content_urls](content_urls.md). Returns the number of broken links (`-1` if the check could not run at all, e.g. the Hugo server is unreachable).

## Quick Example

```python
from pathlib import Path
from content_links import check_links

broken = check_links(Path("content/calculus/lineintegralspace.md"))
print(f"{broken} broken link(s)")
```

CLI: `python3 content_links.py content/calculus/lineintegralspace.md`

## API Reference

### `check_links(page, show_ok=True, include_theme=True) -> int`

Print whether every link of `page` works; returns the number of broken links.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | `Path` or `str` | Required | Path of the `.md` file inside `HUGO_ROOT/content`. |
| `show_ok` | `bool` | `True` | `False` prints only the problems. |
| `include_theme` | `bool` | `True` | Also check links the theme adds (menu, header logo, footer, social icons), read from the page as Hugo renders it. `False` checks only the Markdown. |

* **Returns:** `int` — number of broken links; `-1` if the check could not run at all.
* **Raises:** none; the CLI exits with a usage message on the wrong argument count.

Internal links go to your Hugo server, never the internet; external links are probed with HEAD then GET. See also `check_images` [content_images](content_images.md).
