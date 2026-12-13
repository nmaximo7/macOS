# `link_checker_page`

Check the links and images of one page of the BUILT Hugo site (`public/`): internal files by exact case, external sites by real HTTP requests.

## Overview

Standalone Hugo QA tool (the newer `content_links` / `content_images` checkers start from the Markdown and a running server instead — see [content_links](content_links.md), [content_images](content_images.md)). `link_checker_page.py` reads the HTML Hugo wrote in `HUGO_ROOT/public` (run `hugo` first; `hugo server` keeps everything in memory) and checks every `<a href>` and `<img src>`: links to your own site must exist as files in `public/` with exact capitals (macOS ignores case, a Linux web server does not); links to other sites get a real HTTP request (HEAD, then GET on 403/405). `mailto:`, `tel:`, `javascript:` and same-page anchors are skipped. Nothing is written. Depends on `requests` and `bs4`; configuration (`HUGO_ROOT`, `HUGO_SERVER`) comes from `.env` via `myconfig` or from arguments.

## CLI usage

```bash
python3 link_checker_page.py /complex/chainrule/
python3 link_checker_page.py complex/chainrule --live
```

| Flag | Meaning |
| :--- | :--- |
| `local_path` (positional) | Page path in the site, e.g. `/complex/chainrule/` or `complex/chainrule`. |
| `--live` | Request your own links from the Hugo server instead of looking for the files in `public/`. |

A run prints per-link results and a summary (`SUCCESS`, `REDIRECTS`, `BOT BLOCKED`, `BROKEN`, `SERVER ERRORS`, `TIMEOUTS`, `CONNECTION ERRORS`, `MISSING FILES`) plus issue details.

Exit codes: `0` nothing critical, `1` broken links or missing files, `2` page/config problem (missing `HUGO_ROOT`/`HUGO_SERVER` or page not found in `public/`).

## API Reference

### `check_page(local_path, hugo_root=None, base_url=None, live=False) -> dict | None`

Check all links and images in one Hugo page; prints results and returns a summary dict.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `local_path` | `str` | Required | Page path relative to site root, e.g. `/complex/chainrule/`. |
| `hugo_root` | `str` or `None` | `None` | Hugo root; falls back to `HUGO_ROOT` in `.env`. |
| `base_url` | `str` or `None` | `None` | Hugo server URL; falls back to `HUGO_SERVER` in `.env`. |
| `live` | `bool` | `False` | `True` probes your own links against the server instead of `public/`. |

* **Returns:** `dict` with counters `success`, `redirect`, `bot_blocked`, `broken`, `server_error`, `timeout`, `connection_error`, `missing_file` and an `issues` list; `None` on config/page problems (the `cli` exit-code-2 path).
* **Raises:** none; configuration problems are printed and `None` is returned.

### `check_url(url, headers, timeout=10) -> dict`

HEAD a URL (GET on 403/405), politely; returns `{"status", "url", "final_url", "error"}`.

### `local_file_for(public_dir, url_path) -> Path | None`

Map an internal URL path to the file in `public/` that serves it (`/a/b/` → `a/b/index.html`, `/a/b` → `a/b`, `a/b/index.html`, or `a/b.html`, `/` → `index.html`), URL-decoding first and never leaving `public/`. Compares every path component with the real on-disk names so case mismatches are caught.

Exit-code convention of `cli(argv)`: `0` ok, `1` critical issues, `2` could not run.
