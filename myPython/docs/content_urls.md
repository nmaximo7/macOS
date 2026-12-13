# `content_urls`

The shared engine behind `check_links()` and `check_images()`: page → served URL, scanner for every link and image of a page, and a concurrent prober that asks the servers and judges each address.

## Overview

`content_urls.py` is the plumbing other checks build on (`content_links`, `content_images`, `content_render`). Full navigation:

* `page_url(page)` — `/Volumes/.../justtothepoint/content/calculus/lineintegralspace.md` → `"http://192.168.1.46:1313/calculus/lineintegralspace/"`.
* `scan_page(page)` — finds every link and image of a page, with its editor line number, skipping fenced code blocks, inline code and HTML comments.
* `PageContext` — knows where the page is served and resolves any link, as written, to a full URL (`Target`), including Hugo `ref`/`relref` shortcodes.
* `Checker` — asks the servers, many at once, and remembers the answers (`Probe`).
* `evaluate(...)` — scan + resolve + ask + judge → one `Verdict` per link/image (`Evaluation`); also checks what the theme adds (menu, header logo, footer, icons) from the served HTML.
* `run_check(...)` — `evaluate` + print the Rich report (what `check_links`/`check_images` call).

Settings come from `.env` through `myconfig.py`: `HUGO_SERVER=192.168.1.46:1313` (where Hugo answers) and `HUGO_ROOT=/Volumes/MacDatosMaster/justtothepoint` (where the site lives on THIS computer). The two folders are kept in sync with Syncthing, so a page edited here is served there.

Nothing is ever written or changed: this file only READS pages and ASKS servers. Only the Python standard library is used for the network part; Rich draws the report.

Related: [content_creation](content_creation.md) (runs "links"/"images"), [content_frontmatter](content_frontmatter.md).

## Quick Example

```python
from content_urls import evaluate, page_url, scan_page

# The address where Hugo serves a page.
url = page_url(pathlib.Path("content/calculus/lineintegralspace.md"))
# -> "http://192.168.1.46:1313/calculus/lineintegralspace/"

# Every link and image of a page, in page order.
refs = scan_page(page)
for ref in refs:
    print(ref.line, ref.kind, ref.target, ref.source)
```

```python
from content_urls import PageContext, scan_page

ctx = PageContext(page)
t = ctx.resolve("images/foo.png")          # -> Target(status="fetch", url=...)
t = ctx.resolve("mailto:me@example.com")   # -> Target(status="skip", note="...")
```

## API Reference

### `page_url(page, include_scheme=True) -> str`

The address where Hugo serves `page`. `include_scheme=False` drops the `http://` prefix. Raises `HugoConfigError` (HUGO_SERVER / HUGO_ROOT missing in `.env`) or `ValueError` (page not inside `HUGO_ROOT/content`).

### `scan_page(page) -> list[Ref]`

Every link and image of the page as `Ref` objects, in page order. Skipped on purpose: fenced code blocks, `` `inline code` `` and `<!-- comments -->`.

### `class Ref`

One link or image found in a page.

| Field | Type | Description |
|-------|------|-------------|
| `line` | `int` | line number in the file (the editor's number) |
| `kind` | `str` | `"link"` or `"image"` |
| `target` | `str` | exactly as written in the page |
| `label` | `str` | link text, or alt text of an image |
| `source` | `str` | `markdown \| html \| shortcode \| autolink \| bare \| definition \| frontmatter \| theme` |
| `region` | `str` | only for `source="theme"`: `head \| nav \| main \| aside \| foot \| meta \| page` |

### `class PageContext`

Everything needed to know about ONE page: where it is served and how to read its links. Constructing it reads `HUGO_SERVER`/`HUGO_ROOT` from `.env` (raises `HugoConfigError` when missing).

| Attribute | Type | Description |
|-----------|------|-------------|
| `server` | `str` | e.g. `"http://192.168.1.46:1313"` |
| `root` | `Path` | the Hugo site root |
| `path` | `Path` | the page file, resolved |
| `netloc` | `str` | lower-cased host:port of the server |
| `url` | `str` | the page's served URL |

Methods:

* `resolve(raw, root_relative=False) -> Target` — turn a link exactly as written into a `Target` (`"fetch"` / `"skip"` / `"bad"`). `root_relative=True` starts relative paths at the site root (front matter images such as `featured_image: images/x.jpg`).
* `local_matches(url) -> list[tuple[str, Path, bool]]` — where a served file exists on THIS computer, as `[(folder, path, exact_bool)]` (`static`, `content`, `assets`).

### `class Target`

| Field | Type | Description |
|-------|------|-------------|
| `status` | `str` | `"fetch"`, `"skip"` or `"bad"` |
| `url` | `str` | absolute address without `#fragment` (when `"fetch"`) |
| `fragment` | `str` | the `#anchor`, decoded |
| `internal` | `bool` | served by YOUR Hugo server? |
| `note` | `str` | why skipped/wrong |

### `class Checker`

Asks servers for addresses, several at a time, and remembers every answer. Modes: `"head"` (HEAD, fallback GET), `"body"` (also reads the page for its `#anchors`), `"page"` (reads and keeps the HTML, to find theme items), `"image"` (first 512 bytes + size).

| Method | Signature | Description |
|--------|-----------|-------------|
| `probe` | `probe(url, mode="head") -> Probe` | ask once, cached |
| `run` | `run(jobs, on_done=None) -> dict` | `jobs = [(url, mode)]` → `{(url, mode): Probe}`, up to `workers` at once |

### `class Probe`

What a server answered for one address: `url`, `status`, `final_url`, `content_type`, `length` (bytes or `None`), `head` (first bytes in `"image"` mode), `ids` (the `#anchors`, modes `"body"`/`"page"`), `html` (mode `"page"`), `error`, `timeout`, `transient`, and `ok` (no error and 200 ≤ status < 300).

### `evaluate(page, *, kinds, probe_mode, judge, checker=None, include_theme=True) -> Evaluation`

Scan the page, ask the servers and judge every link/image. `kinds` is `("link",)` or `("image",)`; `probe_mode(ref, target)` returns `"head" | "body" | "image"`; `judge(ref, target, probe, ctx)` returns a `Verdict`. `include_theme=True` also checks what the theme adds (menu, header logo, footer…).

### `run_check(page, *, noun, kinds, probe_mode, judge, show_ok=True, include_theme=True) -> int`

`evaluate` + `print_evaluation`: what `check_links()` / `check_images()` call. Returns the number of broken items, or `-1` when nothing could be checked.

### `class Evaluation`

| Field | Type | Description |
|-------|------|-------------|
| `page` | `Path` | the page |
| `ctx` | `PageContext \| None` | the page context |
| `fatal` | `str` | why nothing could be checked (`""` when fine) |
| `warning` | `str` | suspicious situation (e.g. the server 404s the page itself) |
| `rows` | `list` | `[(Ref, Verdict)]` in page order |

### `class Verdict`

| Field | Type | Description |
|-------|------|-------------|
| `level` | `str` | `"ok" \| "warn" \| "bad" \| "skip"` |
| `code` | `str` | `"200"`, `"404"`, `"ERR"`, `"-"` |
| `note` | `str` | explanation |
| `extra` | `str` | additional yellow remark |

### `class HugoConfigError(RuntimeError)`

`HUGO_SERVER` / `HUGO_ROOT` are missing in `.env`.

### `read_lines(path) -> list[str]`

The lines of a file (UTF-8). Line *N* of the list is line *N+1* in your editor.

### `front_len(lines) -> int`

How many lines the front matter takes, `---` lines included (`0` = no front matter).

### `make_ssl_context()`

HTTPS context; uses the `certifi` certificates when installed (fixes macOS python.org builds).

### Constants

| Name | Value | Description |
|------|-------|-------------|
| `CONTENT_DIR` / `STATIC_DIR` / `ASSETS_DIR` | `"content"` / `"static"` / `"assets"` | folders of the Hugo site |
| `LOWERCASE_URLS` | `True` | Hugo lower-cases URLs by default |
| `TIMEOUT` | `12.0` | seconds to wait for each server |
| `MAX_WORKERS` | `8` | how many addresses are checked at once |
| `MAX_REDIRECTS` | `8` | |
| `MAX_BODY_BYTES` | `3000000` | how much of a page is read to look for `#anchors` |
| `LARGE_IMAGE_BYTES` | `1000000` | check_images warns above this size |
| `USER_AGENT` | `"Mozilla/5.0 ... Chrome/124.0 Safari/537.36 content-checker"` | |
| `FRONTMATTER_IMAGE_KEYS` | `("featured_image", "image", "thumbnail", "cover", "banner", "header_image")` | front matter keys that hold an image |
| `UNSURE_STATUS` | `{401, 403, 429, 451, 503, 999}` | external sites often refuse automatic requests: "cannot tell", not "broken" |
