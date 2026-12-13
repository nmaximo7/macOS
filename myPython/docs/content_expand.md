# `content_expand`

Rewrite and expand ONE Hugo article with an AI model, ready to paste. Nothing is ever written inside your Hugo `content/` folder and the page itself is never changed — you paste the result yourself after reading it.

## Overview

`content_expand.py` reads a page, drops its front matter, and sends only the article body to a model with the `expand_article` system prompt from `mymessages.py`. The default provider is `EXPAND_PROVIDER` of `.env` ("openrouter"):

* `openrouter` — hosted model through `openrouter.py` (API key in the Keychain); empty/busy answers are retried after a visible countdown (`EXPAND_RETRIES` extra attempts, `EXPAND_RETRY_WAIT` seconds apart).
* `ollama` — your local model (`MYMODEL_QUERY`) through `myollama.py`.

The answer is cleaned (a `thinking` block, a wrapping Markdown fence, a front matter block the model should not have written, and a chatty first line are removed), then checked against the original by `compare_texts()` (quality gate): placeholders, shorter-than-original answers, lost links/images/Hugo shortcodes, invented new links/images, and math written as `\(\)` / `\[\]` instead of `$ $` / `$$ $$` are flagged. A copy (`<page>-expanded-<date>.md`) is saved in `EXPAND_OUTPUT_DIR` (default `~/hugo-expanded`, never inside `content/`), the article is printed so you can copy it from the terminal, and `--copy` puts it on the macOS clipboard (`pbcopy`).

Related: [content_creation](content_creation.md) (runs "expand" as its last step), [content_urls](content_urls.md) (used to read the page), [mymessages](content_creation.md#api-reference) (system prompts).

## Quick Example

```python
from content_expand import expand_article

result = expand_article("content/calculus/maxwellfaraday.md")
print(result.text)          # the new article (Markdown, no front matter)
print(result.saved_to)      # where a copy was written
print(result.words_before, "->", result.words_after, "words")
```

```sh
python3 content_expand.py content/calculus/maxwellfaraday.md
python3 content_expand.py page.md --provider ollama
python3 content_expand.py page.md --model some/model --copy
python3 content_expand.py page.md --temperature 0.2 --no-save
```

```python
from content_expand import ExpandError, expand_article

try:
    result = expand_article("content/page.md", provider="ollama", save=False, copy=True)
except ExpandError as exc:
    print("expansion failed:", exc)
else:
    if result.serious:
        print("read the warnings before pasting:", result.warnings)
    print(result.text)
```

## API Reference

### `expand_article(page, provider=None, model=None, temperature=None, save=True, copy=False, show=True, research="", research_urls=()) -> Expansion`

Rewrite and expand the article of `page`; return an `Expansion`. The front matter is ignored, never sent, never changed.

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | `str \| Path` | — | the Markdown file to expand |
| `provider` | `str \| None` | `None` | `"openrouter"` or `"ollama"`; `None` = `EXPAND_PROVIDER` of `.env` |
| `model` | `str \| None` | `None` | model name; `None` = `OPENROUTER_MODEL` (openrouter) or `MYMODEL_QUERY` (ollama) |
| `temperature` | `float \| None` | `None` | `0..2`; `None` = the provider's default (`0.7` for ollama) |
| `save` | `bool` | `True` | write a copy in `EXPAND_OUTPUT_DIR` (never inside `content/`) |
| `copy` | `bool` | `False` | put the article on the macOS clipboard |
| `show` | `bool` | `True` | print the article and the report |
| `research` | `str` | `""` | optional web-search text (from `mysearx.as_context`); used with the `expand_article_research` prompt, cut to `MAX_RESEARCH_CHARS` |
| `research_urls` | `iterable` | `()` | URLs inside `research`; links to them are not reported as invented |

Raises `ExpandError` for every expected problem (empty page, no API key, network, bad output folder…).

### `class Expansion`

| Attribute | Type | Description |
|-----------|------|-------------|
| `text` | `str` | the cleaned article (Markdown, no front matter) |
| `provider` | `str` | `"openrouter"` or `"ollama"` |
| `model` | `str` | the model that answered |
| `words_before` | `int` | words of the original body |
| `words_after` | `int` | words of the rewrite |
| `seconds` | `float` | how long the model took |
| `saved_to` | `Path \| None` | where the copy was written, or `None` |
| `copied` | `bool` | whether it reached the clipboard |
| `warnings` | `list` | things to review before pasting (placeholders, lost links, invented URLs…) |
| `cautions` | `list` | worth a look, not a problem (little growth…) |
| `attempts` | `int` | how many times the model was asked |
| `notes` | `list` | harmless facts ("removed a code fence") |
| `serious` | `bool` (property) | `True` when the quality gate found warnings |

### `class ExpandError(RuntimeError)`

Anything that stops an expansion; the message is written for a human and never contains the API key.

### `article_body(page) -> str`

The Markdown of `page` without its front matter (leading/trailing blank lines removed).

### `clean_answer(answer) -> tuple[str, list[str]]`

Tidy the model's answer: remove a `thinking` block, a wrapping fence, a front matter block, and a chatty first line. Returns `(text, notes)`.

### `compare_texts(original, expanded, known_urls=()) -> tuple[list[str], list[str]]`

Check an expansion against the original; return `(warnings, notes)`. Warnings: placeholders, shorter answer, lost links/images/shortcodes, invented new links/images, wrong math delimiters. Notes: links added from web search, heading renames, word-count growth.

### `growth_caution(before, after) -> str`

A caution sentence when the rewrite grew less than 15% (`MIN_GROWTH`), else `""`.

### `output_dir() -> Path`

Folder where expanded articles are saved (`EXPAND_OUTPUT_DIR`, else `~/hugo-expanded`). Raises `ExpandError` if it is inside the Hugo `content/` folder.

### `save_expansion(text, page) -> Path`

Write the article to the output folder as `<slug>-expanded-<date>.md` and return the new file's path.

### `copy_to_clipboard(text) -> bool`

Put `text` on the macOS clipboard (`pbcopy`); `False` when unavailable.

### `cli(argv=None) -> int`

`python3 content_expand.py PAGE.md [--provider P] [--model M] [--temperature N] [--copy] [--no-save]`. Returns `2` when the page is not found, `1` on `ExpandError` or a serious rewrite, `0` otherwise.

### Constants

| Name | Value | Description |
|------|-------|-------------|
| `PROMPT_NAME` | `"expand_article"` | system prompt in `mymessages.py` |
| `PROMPT_RESEARCH` | `"expand_article_research"` | prompt used when web research is given |
| `MAX_RESEARCH_CHARS` | `60000` | hard cap on research text |
| `MAX_BODY_CHARS` | `100000` | same limit as `myollama.py` / `openrouter.py` |
| `MIN_BODY_CHARS` | `20` | a body shorter than this is not an article |
| `MIN_GROWTH` | `1.15` | "expanded" means at least 15% more words |
| `DEFAULT_OUTPUT_DIR` | `~/hugo-expanded` | default output folder |
| `OLLAMA_MAX_TOKENS` | `20000` | answer length allowed for the local model |
| `EXPAND_PROVIDERS` | `("openrouter", "ollama")` | accepted providers |
