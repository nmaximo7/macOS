# `myollama`

Self-contained client for a local Ollama server: sends text to
one model or to several, choosing the task by prompt name.

## Overview

This module speaks Ollama's HTTP API (`POST /api/chat`) directly
with the standard library, so it needs only `mymessages.py`
beside it — no `ollama` package, `dotenv`, or [myconfig](myconfig.md)
required; it can be dropped into any folder or run from Raycast.
Configuration comes from the environment or a `.env` next to
this file, with real environment variables winning. A "prompt"
is a system message resolved by name from [mymessages](mymessages.md);
callers pass the name (default `query_expand`) or their own
`{"role", "content"}` dict. [openrouter](openrouter.md) offers
the hosted equivalent with the same prompt names.

## Quick Example

```python
from myollama import call_ollama, call_ollamas, list_models

answer = call_ollama("Raycast Launcher")                  # default prompt
answer = call_ollama("teh quick fox", prompt="check_proof", show=False)
answers = call_ollamas("Raycast Launcher")                # every MODELS_NEWCONTENT model
print(list_models())                                      # installed models
```

## API Reference

### `OllamaConfig(model, models, base_url, timeout, num_ctx)`

Frozen dataclass with this module's settings, built by
`load_config()`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `model` | `str` | `"qwen3:32b"` | Default model (`MYMODEL_QUERY`) |
| `models` | `tuple[str, ...]` | `()` | `MODELS_NEWCONTENT` models |
| `base_url` | `str` | `"http://127.0.0.1:11434"` | Ollama server (scheme added if missing) |
| `timeout` | `float` | `600.0` | Seconds to wait for an answer |
| `num_ctx` | `int \| None` | `None` | Context window; `None` = server default |

* **Returns:** an `OllamaConfig` instance.

### `load_config() -> OllamaConfig`

Reads settings from `os.environ`, falling back to KEY=VALUE lines
in the `.env` next to this module (comments, `export`, quotes and
trailing comment handled). Real environment variables win
over `.env` — the opposite of [myconfig](myconfig.md), which
suits terminal/Raycast use.

* **Returns:** the resolved `OllamaConfig`.
* **Raises:** `ValueError` when `OLLAMA_TIMEOUT`/`OLLAMA_NUM_CTX`
  is present but not a number.

### `available_prompts() -> dict`

Returns `{name: prompt_dict}` for every valid prompt in
[mymessages](mymessages.md), by delegating to that module.

* **Returns:** mapping of prompt name to `{"role", "content"}` dict.
* **Raises:** `ValueError` if `mymessages.py` is missing next to
  this file.

### `resolve_prompt(prompt) -> dict`

Turns a prompt name (or a ready-made dict) into a validated
prompt dict.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `prompt` | `str \| dict` | required | Name from `mymessages` or own `{"role", "content"}` dict |

* **Returns:** the prompt dict.
* **Raises:** `ValueError` for an unknown name, or a dict missing
  `role`/`content` keys.

### `call_ollama(content, prompt='query_expand', model_name=None, role='user', temperature=0.7, max_tokens=10000, clear_screen=True, strip_thinking=True, show=True, *, system_prompt=None) -> str`

Sends `content` to one Ollama model (shown with a spinner on a
real terminal), and returns the answer.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `content` | `str` | required | Text for the model (non-empty, max 100 000 chars) |
| `prompt` | `str \| dict` | `"query_expand"` | Prompt name or dict |
| `model_name` | `str \| None` | `None` | `None` = `MYMODEL_QUERY` |
| `role` | `str` | `"user"` | Role of the content message |
| `temperature` | `float` | `0.7` | Creativity, 0–2 |
| `max_tokens` | `int` | `10000` | Max answer tokens (`num_predict`) |
| `clear_screen` | `bool` | `True` | Clear terminal before printing (TTY only) |
| `strip_thinking` | `bool` | `True` | Remove `<think>...</think>` blocks |
| `show` | `bool` | `True` | Print the answer; `False` = return only |
| `system_prompt` | `str \| dict \| None` | `None` | Legacy alias of `prompt`; wins when given |

* **Returns:** the model's answer as a string.
* **Raises:** `ValueError` for invalid arguments or an unknown
  prompt; `RuntimeError` when Ollama is unreachable, times out,
  or returns an HTTP/error response (a 404 hints `ollama pull`).

### `call_ollamas(content, prompt='query_expand', models=None) -> dict`

Sends the same content sequentially to every model in
`MODELS_NEWCONTENT` (or the given list). A failing model is
reported and skipped; the others still run. Each call uses
`temperature=0.7`, `max_tokens=20000`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `content` | `str` | required | Text for the models |
| `prompt` | `str \| dict` | `"query_expand"` | Prompt name or dict |
| `models` | `list[str] \| None` | `None` | `None` = `MODELS_NEWCONTENT` |

* **Returns:** `{model_name: answer}` for the models that worked;
  `{}` when the input is invalid or no model succeeded.

### `list_models(config=None) -> list`

Lists installed model names (`GET /api/tags`), sorted. Uses a
timeout capped at 15 seconds.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `config` | `OllamaConfig \| None` | `None` | `None` = `load_config()` |

* **Returns:** sorted list of model name strings.
* **Raises:** `RuntimeError` if Ollama cannot be reached.

### `cli(argv=None) -> int`

Command-line entry point: `python3 myollama.py [TEXT...]
[--prompt NAME] [--model M] [--temperature T] [--max-tokens N]
[--keep-thinking] [--raw] [--all] [--list-models]
[--list-prompts]`. Text may come from a pipe.

* **Returns:** exit code — `0` success, `1` runtime error,
  `2` usage/validation error.

### Constants and environment variables

| Name | Value/Default |
| --- | --- |
| `DEFAULT_PROMPT` | `"query_expand"` |
| `DEFAULT_MODEL` | `"qwen3:32b"` |
| `DEFAULT_HOST` | `"http://127.0.0.1:11434"` |
| `DEFAULT_TIMEOUT` | `600.0` seconds |
| `MAX_CONTENT_CHARS` | `100000` |
| `ENV_FILE` | `.env` next to this module |
| `MYMODEL_QUERY` | default model |
| `MODELS_NEWCONTENT` | models for `call_ollamas`, space/comma separated |
| `BASE_URL` | Ollama server address |
| `OLLAMA_TIMEOUT` | seconds to wait |
| `OLLAMA_NUM_CTX` | context window in tokens |
| `NO_COLOR` | any value disables color output |

Private helpers (`_Spinner`, `_post`, `_ask_model`, etc.) are
internal. Note the host default differs from
[myconfig](myconfig.md) (`127.0.0.1` vs `localhost`).
