# `myconfig`

Central configuration: reads `.env` once and provides the shared
project settings and Ollama client.

## Overview

All modules obtain configuration through this module instead of
reading the environment themselves. The `.env` file sits next to
`myconfig.py` (`ENV_PATH`), regardless of the working directory,
and is loaded lazily on first use, so importing the module never
fails. Key dependencies are `python-dotenv` (`dotenv`) and the
`ollama` package. Values flow in one direction: `.env` variables
become an immutable [Settings](#settings) object via
`load_settings()`, cached by `get_settings()`, and then consumed
by `get_client()` and by callers such as [myollama](myollama.md),
[openrouter](openrouter.md), [util](util.md), and the
`content_*`/`greetings` modules.

## Quick Example

```python
from myconfig import get_settings, get_client

settings = get_settings()
print(settings.model_query, settings.base_url)

client = get_client()
response = client.chat(
    model=settings.model_query,
    messages=[{"role": "user", "content": "Hello!"}],
)
print(response["message"]["content"])
```

## API Reference

## Settings

Frozen dataclass holding every project setting. Constructed
normally by `load_settings()`; rarely built directly.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `model_query` | `str` | `"qwen3:32b"` | Model for summaries/queries |
| `models_newcontent` | `tuple[str, ...]` | `()` | Models for expansion |
| `base_url` | `str` | `"http://localhost:11434"` | Ollama server address |
| `timeout` | `float` | `600.0` | Ollama wait, seconds |
| `num_ctx` | `int \| None` | `None` | Context window; `None` = server default |
| `hugo_server` | `str` | `""` | Hugo server, scheme added if missing |
| `hugo_root` | `Path \| None` | `None` | Local Hugo site folder |
| `topic` | `str` | `""` | Quote topic; `""` = any |
| `number_quotes` | `int` | `3` | Quotes proposed (minimum 1) |
| `fortunes_path` | `Path \| None` | `None` | Fortunes file or folder |
| `quote_sources` | `tuple[str, ...]` | `("file", "fortune")` | Quote sources in order |
| `rss_feed_urls` | `tuple[str, ...]` | `()` | RSS feed URLs |
| `weather_city` | `str` | `""` | `""` = guess from IP |
| `weather_lang` | `str` | `"en"` | Weather language code |
| `stock_tickers` | `tuple[str, ...]` | see below | Dashboard tickers, uppercased |
| `author` | `str` | `""` | Proposed `author:`; `""` = keep page's own |
| `featured_image` | `str` | `""` | Proposed image; `""` = none |
| `openrouter_model` | `str` | `"openrouter/free"` | Hosted model id |
| `openrouter_timeout` | `float` | `300.0` | OpenRouter wait, seconds |
| `openrouter_max_tokens` | `int \| None` | `None` | Answer cap; `None` = model default |
| `expand_provider` | `str` | `"openrouter"` | `"openrouter"` or `"ollama"` |
| `expand_output_dir` | `Path \| None` | `None` | Expanded output; `None` = `~/hugo-expanded` in consumers |
| `expand_retries` | `int` | `2` | Extra OpenRouter attempts (minimum 0) |
| `expand_retry_wait` | `float` | `300.0` | Seconds between attempts (minimum 0) |

* **Returns:** a `Settings` instance; assignment to a field raises `dataclasses.FrozenInstanceError`.

### `load_settings() -> Settings`

Builds a `Settings` object from the current environment variables
only. It does not read `.env`, which makes it easy to test by
setting `os.environ` first.

* **Returns:** a freshly built `Settings`.
* **Raises:** `ValueError` naming the variable when a numeric
  variable is not a number, or when `EXPAND_PROVIDER` is not one
  of `EXPAND_PROVIDERS` (`"openrouter"`, `"ollama"`).

### `get_settings() -> Settings`

Cached singleton accessor. On first call it loads `.env` with
`load_dotenv(..., override=True)` (so `.env` wins over shell
variables) and delegates to `load_settings()`.

* **Returns:** the shared `Settings` object.
* **Raises:** `ValueError` as in `load_settings()`.

### `get_client() -> ollama.Client`

Cached singleton accessor returning an `ollama.Client` built
from `get_settings()` (`host=settings.base_url`,
`timeout=settings.timeout`).

* **Returns:** the shared Ollama client.
* **Raises:** `ValueError` as in `get_settings()`.

### `reload_settings() -> Settings`

Clears both caches and re-reads `.env`. Useful after editing
`.env` in a long-running process, and in tests.

* **Returns:** the newly read `Settings`.

### Constants

| Name | Value | Description |
| --- | --- | --- |
| `ENV_PATH` | `Path(__file__).parent / ".env"` | Location of the `.env` file |
| `DEFAULT_MODEL` | `"qwen3:32b"` | Default `model_query` |
| `DEFAULT_HOST` | `"http://localhost:11434"` | Default `base_url` |
| `DEFAULT_TIMEOUT` | `600.0` | Default Ollama timeout, seconds |
| `DEFAULT_NUMBER_QUOTES` | `3` | Default quote count |
| `DEFAULT_QUOTE_SOURCES` | `("file", "fortune")` | Online sources are opt-in |
| `DEFAULT_WEATHER_LANG` | `"en"` | Default weather language |
| `DEFAULT_OPENROUTER_MODEL` | `"openrouter/free"` | Default hosted model |
| `DEFAULT_OPENROUTER_TIMEOUT` | `300.0` | Default OpenRouter timeout, seconds |
| `DEFAULT_EXPAND_RETRIES` | `2` | Default retry attempts |
| `DEFAULT_EXPAND_RETRY_WAIT` | `300.0` | Default wait between attempts, seconds |
| `DEFAULT_EXPAND_PROVIDER` | `"openrouter"` | Default expansion provider |
| `EXPAND_PROVIDERS` | `("openrouter", "ollama")` | Accepted provider names |
| `DEFAULT_STOCK_TICKERS` | `("AAPL", "MSFT", ...)` | Ten major US tickers |

### Environment variables read

| Variable | Field | Default |
| --- | --- | --- |
| `MYMODEL_QUERY` | `model_query` | `qwen3:32b` |
| `MODELS_NEWCONTENT` | `models_newcontent` | none |
| `BASE_URL` | `base_url` | `http://localhost:11434` |
| `OLLAMA_TIMEOUT` | `timeout` | `600` |
| `OLLAMA_NUM_CTX` | `num_ctx` | Ollama default |
| `HUGO_SERVER` | `hugo_server` | none |
| `HUGO_ROOT` | `hugo_root` | none |
| `TOPIC` | `topic` | none |
| `NUMBER_QUOTES` | `number_quotes` | `3` |
| `FORTUNES_PATH` | `fortunes_path` | none |
| `QUOTE_SOURCES` | `quote_sources` | `file fortune` |
| `RSS_FEED_URLS` | `rss_feed_urls` | none |
| `WEATHER_CITY` | `weather_city` | guessed from IP |
| `WEATHER_LANG` | `weather_lang` | `en` |
| `STOCK_TICKERS` | `stock_tickers` | `DEFAULT_STOCK_TICKERS` |
| `AUTHOR` | `author` | none |
| `FEATURED_IMAGE` | `featured_image` | none |
| `OPENROUTER_MODEL` | `openrouter_model` | `openrouter/free` |
| `OPENROUTER_TIMEOUT` | `openrouter_timeout` | `300` |
| `OPENROUTER_MAX_TOKENS` | `openrouter_max_tokens` | model default |
| `EXPAND_PROVIDER` | `expand_provider` | `openrouter` |
| `EXPAND_OUTPUT_DIR` | `expand_output_dir` | none |
| `EXPAND_RETRIES` | `expand_retries` | `2` |
| `EXPAND_RETRY_WAIT` | `expand_retry_wait` | `300` |

See `.env.example` for a commented template. Notes: list values
accept spaces and/or commas as separators (except `RSS_FEED_URLS`,
whitespace only, since URLs may contain commas); `HUGO_SERVER`
gains an `http://` scheme if missing and loses any trailing `/`;
`~` in path variables is expanded. Private helpers (`_read_*`,
`_split_list`, `_normalize_server`) are internal implementation
details. Running `python3 myconfig.py` prints the effective
settings.
