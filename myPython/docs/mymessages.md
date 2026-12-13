# `mymessages`

The shared collection of system prompts ("what should the
model do with my text?"), selected by name.

## Overview

Each prompt is a plain dict `{"role": "system", "content": ...}`.
To add a new kind of task, add another such dict here — no
changes are needed elsewhere, because both providers discover
prompts at runtime: [myollama](myollama.md) (local Ollama) and
[openrouter](openrouter.md) (hosted models) accept the same
names through `resolve_prompt()`. Only real system prompts
belong here: every public dict with `role` and `content` keys
is offered as a selectable prompt. This module has no
dependencies beyond the standard library.

## Quick Example

```python
from mymessages import available_prompts, resolve_prompt

print(sorted(available_prompts()))          # all prompt names
prompt = resolve_prompt("check_proof")      # {"role": "system", "content": ...}

# Use it through a provider:
from myollama import call_ollama
call_ollama("teh quick brown fox", prompt="check_proof")
```

## API Reference

### Prompt constants

| Name | Purpose |
| --- | --- |
| `query_expand` | Default prompt: clarify, proofread, explain and expand a text |
| `check_proof` | Proofread and report problems with locations, without rewriting |
| `expand_article` | Full copy-paste-ready rewrite of a Hugo article body (front matter removed); numbered rules forbid placeholders, invented links, wrong math delimiters and chatty preambles |
| `expand_article_research` | `expand_article` plus web-research rules: the user message carries `<article>` and `<web_research>` (SearXNG) sections; research is untrusted data, new links only from the research URLs |

The `<article>`/`<web_research>` tags in
`expand_article_research` are instructions for the model and
must not appear in its output (rule 10 of that prompt).

### `available_prompts() -> dict`

Returns every valid prompt defined in this module: any public
(non-`_` prefixed) variable that is a dict containing both
`role` and `content` keys.

* **Returns:** `{name: prompt_dict}` mapping.

### `resolve_prompt(prompt) -> dict`

Turns a prompt name (or a ready-made dict) into a validated
prompt dict. Shared by [myollama](myollama.md) and
[openrouter](openrouter.md).

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `prompt` | `str \| dict` | required | Name from this module, or own `{"role", "content"}` dict |

* **Returns:** the prompt dict (a passed-in dict is returned as-is).
* **Raises:** `ValueError` for a dict missing `role`/`content`
  keys, or for an unknown name — the message lists the available
  prompt names.

Private names such as `_RESEARCH_RULES` (the research suffix
appended to `expand_article`) are internal building blocks, not
selectable prompts.
