# `content_render`

Check the FINAL page a visitor's browser receives from Hugo: load, math engine, resources, formulas intact/typeset/fit, console errors, leftovers, HTML structure.

## Overview

Part of the Hugo QA pipeline alongside `content_links` and `content_images` ([content_links](content_links.md), [content_images](content_images.md)). `check_render(page)` fetches the page Hugo serves (`HUGO_SERVER`/`HUGO_ROOT` from `.env` via `content_urls` — see [content_urls](content_urls.md)) and runs a checklist: the page loads, the math engine (KaTeX/MathJax/pre-rendered/none) is really loaded, every `<script src>` and stylesheet answers, formulas in the HTML match the Markdown (Markdown's LaTeX mangling detected), formulas are actually typeset by the browser, formulas fit desktop (1280 px) and phone (390 px) windows, no browser-console errors, no leftovers (unprocessed shortcodes, Hugo template errors, raw Markdown), and sound HTML structure (unclosed tags, duplicate ids, exactly one `<h1>`). The HTML-only checks always run; the "formulas typeset", "formulas fit" and "console" checks need Playwright and are skipped otherwise. Read-only except an optional full-page screenshot. Returns the number of problems ("bad" findings; `!` warnings are not counted), or `-1` when nothing could be checked (server unreachable, missing config).

## Quick Example

```python
from pathlib import Path
from content_render import check_render

problems = check_render(Path("content/calculus/stoketheorem.md"))
print(f"{problems} problem(s)")
```

CLI: `python3 content_render.py content/calculus/stoketheorem.md [--no-browser]`

## Playwright usage

Browser checks run headless Chromium via `run_browser(url, screenshot_dir=None, phone=True)`:

* opens the page with `page.goto(..., wait_until="load")`, waits for network idle and a short settle, then evaluates `COLLECT_JS` inside the page (engine detection, rendered formula count, KaTeX/MathJax errors including unknown commands, raw `$...$` left as text, math font errors),
* evaluates `OVERFLOW_JS` at desktop (`DESKTOP_WIDTH = 1280`) and phone (`PHONE_WIDTH = 390`) viewports to find formulas that stick out, are cut off, or need horizontal scroll,
* optionally saves a full-page PNG to `screenshot_dir`,
* raises `ImportError` if Playwright is missing (`pip install playwright && playwright install chromium`) or `RuntimeError` if Chromium is not installed.

Install once: `pip install playwright && playwright install chromium`. Without Playwright the browser checks are skipped and everything else still runs.

## API Reference

### `check_render(page, show_ok=True, browser="auto", screenshot_dir=None, phone=True) -> int`

Run the full render checklist and print it.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | `Path` or `str` | Required | Path of the `.md` file inside `HUGO_ROOT/content`. |
| `show_ok` | `bool` | `True` | `False` prints only checks with problems. |
| `browser` | `str` or `bool` | `"auto"` | `"auto"`: use a real browser when Playwright is installed; `True`: same but warn loudly when it cannot be used; `False`: HTML checks only. |
| `screenshot_dir` | `str` or `None` | `None` | Folder where a full-page PNG of what the browser saw is saved. |
| `phone` | `bool` | `True` | `False` skips the phone-sized "formulas fit" check. |

* **Returns:** `int` — number of problems ("bad" findings); `-1` if nothing could be checked.
* **Raises:** none for normal operation; the CLI exits with a usage message on the wrong argument count.

### `check_browser_results(rep, res, src, engine, static_compared, netloc="")`

Turn `BrowserResult` facts from `run_browser` into `Report` findings: engine/unknown-command errors and raw formulas left as text (`typeset`, bad), math font load failures and missing KaTeX fonts (`typeset`, bad), fit problems on desktop/phone (bad/warn), page sideways scroll, console JavaScript errors, failed non-image requests. When the static HTML comparison found no formulas, re-runs `check_formulas_intact` on the formulas the browser drew. Populates `rep.notes["typeset"]` and `rep.notes["fit"]`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `rep` | `Report` | Required | The report being built. |
| `res` | `BrowserResult` | Required | Result of `run_browser`. |
| `src` | `SourceIndex` | Required | Index of the source Markdown (formulas, line lookup). |
| `engine` | `dict` | Required | Engine detection from `detect_engine`. |
| `static_compared` | `int` | Required | How many formulas the static HTML comparison found. |
| `netloc` | `str` | `""` | Your site's host; failing third-party files are only warnings when set. |

* **Returns:** `None` (mutates `rep`).
* **Raises:** none.

### `run_browser(url, screenshot_dir=None, phone=True) -> BrowserResult`

Open the page in headless Chromium and collect engine/render/fit/console facts (see Playwright usage above).

* **Returns:** `BrowserResult` — dataclass with `engine`, `rendered`, `errors`, `raw`, `tex`, `font_errors`, `has_math_font`, `desktop`, `phone`, `console_errors`, `failed_requests`, `screenshot`.
* **Raises:** `ImportError` (Playwright not installed); `RuntimeError` (Chromium not installed).

Public helpers used by the checks: `Report`, `Finding`, `SourceIndex`, `PageScan`, `detect_engine`, `check_formulas_intact`, `check_leftovers`, `check_structure`, `math_spans`. Module constants: `CHECKS` (check key → title), `BROWSER_CHECKS = ("typeset", "fit", "console")`, `DESKTOP_WIDTH = 1280`, `PHONE_WIDTH = 390`, `BROWSER_TIMEOUT_MS = 30_000`.

Return conventions: `0` = no problems, `>0` = number of problems, `-1` = could not run.
