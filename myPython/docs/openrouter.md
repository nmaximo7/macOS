# `openrouter`

Asks a hosted model through OpenRouter, with the API key kept
in the system keychain.

## Overview

This is the hosted counterpart of [myollama](myollama.md): the
same prompt names from [mymessages](mymessages.md) work here,
via `call_openrouter()`, and the low-level `ask_openrouter()`
takes a raw system string. Settings (`OPENROUTER_MODEL`,
`OPENROUTER_TIMEOUT`, `OPENROUTER_MAX_TOKENS`) come from
[myconfig](myconfig.md). The key never lives in code or `.env`:
it is read from the OS keychain through the `keyring` package
(service `justtothepoint-toolkit`, user `OPENROUTER_API_KEY`),
falling back to the `OPENROUTER_API_KEY` environment variable.
Importing the module does nothing; a request happens only when
a function is called. Dependencies: `requests`, `keyring`.

## Quick Example

```python
from openrouter import ask_openrouter, call_openrouter, OpenRouterError

try:
    text, model_used = call_openrouter("Raycast Launcher")   # prompt "query_expand"
    text, model_used = ask_openrouter("Hello!")              # raw user prompt
except OpenRouterError as exc:
    if exc.retryable:
        pass  # wait and try again later
    raise
```

One-time setup (input hidden): `python3 openrouter.py --set-key`

## API Reference

### `OpenRouterError(message='', *, retryable=False, status=None)`

Exception for every expected failure here (no key, network, HTTP
error, odd answer). Its message never contains the API key.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `message` | `str` | `""` | Human-readable explanation |
| `retryable` | `bool` | `False` | `True` when waiting and retrying may work |
| `status` | `int \| None` | `None` | HTTP status, when there was one |

Attributes `retryable` and `status` are set from the arguments.
Retryable covers timeouts, connection errors, empty answers,
busy free models, and HTTP 408/409/425/429/5xx statuses; a wrong
key or no credits is not retryable.

### `get_api_key() -> str`

Returns the API key: keychain first, then the
`OPENROUTER_API_KEY` environment variable.

* **Returns:** the stripped key string.
* **Raises:** `OpenRouterError` with the `--set-key` remedy (and
  a note if keyring is missing/unreadable) when no key is found.

### `set_api_key(key=None) -> None`

Saves the key in the keychain. Without `key`, prompts with
hidden input via `getpass`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `key` | `str \| None` | `None` | `None` = ask interactively |

* **Returns:** `None`.
* **Raises:** `OpenRouterError` if `keyring` is not installed,
  nothing was entered, or the keychain write fails.

### `delete_api_key() -> bool`

Removes the key from the keychain.

* **Returns:** `True` if a key was removed, `False` if none existed.
* **Raises:** `OpenRouterError` if `keyring` is not installed or
  deletion fails for another reason.

### `ask_openrouter(prompt, model='openrouter/free', timeout=60.0, system=None, temperature=None, max_tokens=None) -> tuple`

Low-level call: sends `prompt` as the user message, optionally
with a raw system string, to `POST /api/v1/chat/completions`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `prompt` | `str` | required | User message (must be non-empty) |
| `model` | `str` | `"openrouter/free"` | Model id; `openrouter/free` lets OpenRouter choose |
| `timeout` | `float` | `60.0` | Seconds to wait |
| `system` | `str \| None` | `None` | Optional system message |
| `temperature` | `float \| None` | `None` | 0–2; `None` = model default |
| `max_tokens` | `int \| None` | `None` | `None` = model default |

* **Returns:** `(answer_text, model_used)`.
* **Raises:** `OpenRouterError` for an empty prompt, missing key,
  timeout/connection failure, non-2xx status, error object in a
  200 reply, malformed JSON, or an empty answer.

### `call_openrouter(content, prompt='query_expand', model=None, timeout=None, temperature=0.7, max_tokens=None, show=False, strip_thinking=True) -> tuple`

Named-prompt equivalent of [myollama](myollama.md)'s
`call_ollama`: resolves `prompt` through
[mymessages](mymessages.md) and falls back to [myconfig](myconfig.md)
settings for unset model/timeout/max_tokens.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `content` | `str` | required | Text to work on (max 100 000 chars) |
| `prompt` | `str \| dict` | `"query_expand"` | Prompt name or `{"role", "content"}` dict |
| `model` | `str \| None` | `None` | `None` = `OPENROUTER_MODEL` (`openrouter/free`) |
| `timeout` | `float \| None` | `None` | `None` = `OPENROUTER_TIMEOUT` (300 s) |
| `temperature` | `float \| None` | `0.7` | 0–2 |
| `max_tokens` | `int \| None` | `None` | `None` = `OPENROUTER_MAX_TOKENS` or model default |
| `show` | `bool` | `False` | Print the answer when `True` |
| `strip_thinking` | `bool` | `True` | Remove `<think>...</think>` blocks |

* **Returns:** `(answer_text, model_used)`.
* **Raises:** `ValueError` for bad arguments or an unknown prompt
  name; `OpenRouterError` for request failures.

### `cli(argv=None) -> int`

Command line: `python3 openrouter.py [PROMPT] [--model M]
[--timeout S] [--system NAME] [--set-key] [--delete-key]`.
Default prompt is `"Hello!"`.

* **Returns:** exit code — `0` success, `1` on `OpenRouterError`/
  `ValueError`.

### Constants, key handling, and environment variables

| Name | Value |
| --- | --- |
| `API_URL` | `https://openrouter.ai/api/v1/chat/completions` |
| `DEFAULT_MODEL` | `"openrouter/free"` |
| `DEFAULT_TIMEOUT` | `60.0` seconds (CLI/low-level default) |
| `MAX_CONTENT_CHARS` | `100000` |
| `KEYRING_SERVICE` | `"justtothepoint-toolkit"` |
| `KEYRING_USER` | `"OPENROUTER_API_KEY"` |
| `ENV_VARIABLE` | `"OPENROUTER_API_KEY"` |
| `RETRYABLE_STATUS` | frozenset of 408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529 |

Key lookup order: (1) keychain via `keyring`, (2) environment
variable `OPENROUTER_API_KEY` — handy on a server or in CI.
Never store a real key in `.env` or code; use
`python3 openrouter.py --set-key`. On macOS, allow Python in the
Keychain dialog ("Always Allow") on first use. Model/timeout
settings are read by [myconfig](myconfig.md) from `.env`
(`OPENROUTER_MODEL`, `OPENROUTER_TIMEOUT`,
`OPENROUTER_MAX_TOKENS`); `call_openrouter` imports `myconfig`
and `mymessages` lazily so the CLI works with only `requests`
and `keyring` installed.
