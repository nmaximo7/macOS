# `content_frontmatter`

Propose the Hugo front matter of a page (read-only, like `check_latex`): it only PRINTS the front matter that suits the page, ready to copy and paste — nothing is ever written or created.

## Overview

`content_frontmatter.py` asks Ollama ONE question for the whole page (local models are slow) and turns the small JSON answer into clean YAML: title, keywords, categories, description, language, author, date, featured_image, weight. Fields the script does not know (e.g. `firstarticle`, `draft`, `series`) are kept verbatim at the end.

Who decides each field:

| Field | Source |
|-------|--------|
| `keywords` | Ollama, 15–25 key phrases, comma separated, one line |
| `language` | always `"en"` |
| `title` | Ollama, at most 80 characters |
| `author` | always `AUTHOR` of `.env`; when `AUTHOR` is not set, the page's own author is kept |
| `date` | always today, `"YYYY-MM-DD"` |
| `categories` | Ollama, 2–4 short lowercase strings, preferring categories the site already uses |
| `featured_image` | kept if the page has one, otherwise `FEATURED_IMAGE` of `.env` (none proposed when unset) |
| `weight` | kept if the page has one, otherwise `DEFAULT_WEIGHT` (100) |
| `description` | Ollama, 1–2 sentences, 150–300 characters |
| `firstarticle` (and unknown fields) | kept exactly as they are |

Values that are new or different from what the page has now are printed in RED; unchanged or kept values print in the normal colour.

Related: [content_creation](content_creation.md) (runs "frontmatter" as its first step), [myconfig](content_creation.md#api-reference) (`AUTHOR`, `FEATURED_IMAGE`).

## Quick Example

```python
from content_frontmatter import check_hugo_frontmatter, page_frontmatter

page_frontmatter(Path("content/calculus/page.md"))   # -> the text between the two "---" lines
check_hugo_frontmatter(Path("content/calculus/page.md"))  # -> prints the proposed front matter
```

```sh
python3 content_frontmatter.py page.md
```

The script prints `---`, then one line per field in bold key + coloured value, then `---`, and a hint line explaining that red means new or different from the page now.

## API Reference

### `check_hugo_frontmatter(page) -> None`

Print the front matter that suits `page` (nothing is written anywhere). `page` is a `Path` or `str`. New or different values print in red; unchanged/kept values print in the normal colour.

### `page_frontmatter(page) -> str`

Return the front matter of `page`: the text between the two `---` lines, or `""` when the page has no front matter.

### `_read(page) -> str`

Read a file as UTF-8 text with `\n` line endings (accepts a `str` path).

### `_split_page(text) -> tuple[str, str]`

Return `(front_matter, body)`. `front_matter` is the text between the first two `---` lines (without them); `""` when there is no front matter. `body` is everything after the closing delimiter.

### `_parse_blocks(front: str) -> dict[str, list[str]]`

Split front matter into `{key: [its lines]}`, keeping the original text. A block is the `key: value` line plus its continuation/indented list lines. No YAML library is needed.

### `_block_value(lines: list) -> str | tuple`

The value of a block, normalised for comparison: a scalar becomes a normalised string; a list (`[a, b]` or `- item` lines) becomes a tuple.

### `_unquote(value: str) -> str`

`'"abc"'` -> `'abc'` (also single quotes).

### `_clean_text(value) -> str`

One line, single spaces, without wrapping quotes/backticks/asterisks.

### `_as_list(value) -> list`

Accept a JSON array or a comma/newline-separated string.

### `_clean_keywords(value) -> str`

`'a, b, c'` — lowercase (macOS-style spellings such as `macOS`, `iPhone` kept), unique, no `:` or `#`, limited to `MAX_KEYWORDS`. Raises `ValueError` when there are no keywords.

### `_clean_categories(value, known) -> list[str]`

Lowercase, unique, spelled like the site already spells them, at most `MAX_CATEGORIES`. Raises `ValueError` when there are no categories.

### `_clean_title(value) -> str`

Title without trailing period; raises `ValueError` when empty.

### `_clean_description(value) -> str`

Cleaned one-line description, cut cleanly at a sentence/word boundary when it exceeds 320 characters.

### `_quote(text: str) -> str`

Always double-quoted YAML scalar (escapes backslashes and quotes).

### `_scalar(text: str) -> str`

Plain YAML text when safe, double-quoted when not.

### `_comparable(value) -> tuple`

Normalise a value so `'"x"'` and `'x'`, or `'a, b'` and `['a', 'b']`, compare as equal.

### `_build_blocks(existing, ai, known_categories) -> list[tuple[str, list[str], bool]]`

Return `[(key, lines, changed?)]` in print order: keywords, language, title, author, date, categories, then `featured_image`/`weight` (kept or proposed defaults) before `description`, then unknown fields kept verbatim at the end.

### `_print_block(lines: list, changed: bool) -> None`

Print one field: bold key, red value when new/different.

### `_site_categories(content_root) -> tuple[str, ...]` (cached)

Categories already used in the site, most frequent first (so the model reuses them). Scans at most `CATEGORY_SCAN_LIMIT` pages.

### `_known_categories(page) -> tuple[str, ...]`

Categories used elsewhere in the same Hugo site (`""` when the page is not under `.../content/`).

### `_article_digest(body, current_title, known_categories) -> str`

Build the text sent to the model: hints (current title, known categories, headings) plus the start (and end) of the article.

### `FRONTMATTER_PROMPT`

The system prompt dict (`role: "system"`) sent to the model. It demands ONE JSON object with exactly `title`, `keywords`, `categories`, `description` and nothing else (no code fences, no comments).

### `_ask_model(digest) -> dict`

Ask Ollama silently for the four fields; retry once with a stricter request when the JSON is bad.

### Constants

| Name | Value | Description |
|------|-------|-------------|
| `LANGUAGE` | `"en"` | always English |
| `DEFAULT_WEIGHT` | `100` | used only if the page has no weight |
| `KEEP_EXISTING_DATE` | `False` | `False` = always today's date |
| `MAX_KEYWORDS` | `30` | hard limit after cleaning |
| `MAX_CATEGORIES` | `4` | |
| `MAX_ARTICLE_CHARS` | `10000` | how much of the article start is sent to the model |
| `MAX_TAIL_CHARS` | `2000` | … plus this much of its end |
| `MAX_HEADINGS` | `60` | headings listed for the model |
| `CATEGORY_SCAN_LIMIT` | `5000` | at most this many pages scanned to learn categories |
| `FRONTMATTER_IMAGE_KEYS` | `("featured_image", "image", "thumbnail", "cover", "banner", "header_image")` | front matter keys that hold an image |
