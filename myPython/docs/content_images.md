# `content_images`

Check that every image on a Hugo page is really visible: HTTP 200, an image content type, non-empty, and not an error page in disguise.

## Overview

Part of the Hugo QA pipeline alongside `content_links` and `content_render` ([content_links](content_links.md), [content_render](content_render.md)). `check_images(page)` extracts images from Markdown (`![alt](...)`, `[![alt](...)](link)`, `<img src="...">`, `{{< figure src="..." >}}`) and front matter (`featured_image`, `image`, `thumbnail`, `cover`, `banner`, `header_image`, `images`), plus theme-added images when `include_theme=True` (header logo, footer icons, favicon, `og:image`, `srcset` variants). Each candidate is probed: the first bytes are read and matched against image magic bytes (JPEG, PNG, GIF, WebP, AVIF/HEIC, BMP, TIFF, ICO, SVG); a 200 answer that returns HTML or a non-image content type counts as broken. On 404 for your own site, a local hint is computed (file in `static/` but not yet synced/rebuilt, wrong upper/lower case, file in `assets/` or `content/` which Hugo does not serve directly). Prints a Rich report, one line per image. Never writes anything. Depends on `content_urls` (`LARGE_IMAGE_BYTES`, `STATIC_DIR`, `UNSURE_STATUS`, `Verdict`, `moved_note`, `reason`, `run_check`) — see [content_urls](content_urls.md). Returns the number of broken images (`-1` if the check could not run).

## Quick Example

```python
from pathlib import Path
from content_images import check_images

broken = check_images(Path("content/calculus/lineintegralspace.md"), show_ok=False)
print(f"{broken} broken image(s)")
```

CLI: `python3 content_images.py content/calculus/lineintegralspace.md`

## API Reference

### `check_images(page, show_ok=True, include_theme=True) -> int`

Print whether every image of `page` is visible; returns the number of broken images.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | `Path` or `str` | Required | Path of the `.md` file inside `HUGO_ROOT/content`. |
| `show_ok` | `bool` | `True` | `False` prints only the problems. |
| `include_theme` | `bool` | `True` | Also check images the theme adds (header logo, footer icons, favicon, `og:image`, `srcset` variants). `False` checks only the Markdown. |

* **Returns:** `int` — number of broken images; `-1` if the check could not run at all.
* **Raises:** none; the CLI exits with a usage message on the wrong argument count.

Files above 1 MB (see `LARGE_IMAGE_BYTES` in `content_urls`) and missing alt text are reported as yellow notes, not failures. Related: `check_links` [content_links](content_links.md).
