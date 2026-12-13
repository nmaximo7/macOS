# `util`

Terminal display helpers (colored messages, log lines, rulers)
plus the daily dashboard's quote and stock lines.

## Overview

A grab-bag of small presentation functions built on `colorama`
and `rich`, used by the CLI tools and [greetings] dashboard.
Heavy optional dependencies are imported lazily: `yfinance`
inside `stocks()`, and `content_quotes` inside `select_quote()`,
so importing this module stays light and does not require
`.env`/settings. When `stocks()` is called without tickers it
reads `STOCK_TICKERS` via [myconfig](myconfig.md)'s
`get_settings()`, falling back to `DEFAULT_TICKERS`. Note that
[myollama](myollama.md) no longer depends on this module.

## Quick Example

```python
from util import (
    display_message, display_text_color, display_log_color,
    select_quote, stocks,
)

display_message("Build finished")
display_log_color("Cache warmed", level="INFO")
select_quote()              # one random quote for the dashboard
stocks()                    # closing prices for STOCK_TICKERS
stocks(["AAPL", "MSFT"])    # explicit tickers
```

## API Reference

### `normalize_string(s) -> str`

Normalizes a string for case- and whitespace-insensitive
comparison.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `s` | `str` | required | Input string |

* **Returns:** lowercased string with runs of whitespace
  collapsed to single spaces.

### `display_message(text, save_to_file=False, filename=OUTPUT_MARKDOWN) -> None`

Prints `text` in yellow between magenta rules.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | required | Message to display |
| `save_to_file` | `bool` | `False` | Also append to a markdown file |
| `filename` | `str` | `"my_output.md"` | File used when `save_to_file` is `True` |

* **Returns:** `None`. Side effect (opt-in): appends a yellow
  `<span>` with the text to `filename`.

### `print_color(color, text) -> None`

Prints raw `color` (an ANSI code, e.g. `"32"`) around `text`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `color` | `str` | required | ANSI color code |
| `text` | `str` | required | Text to print |

* **Returns:** `None`.

### `clear_output_markdown(filename=OUTPUT_MARKDOWN) -> None`

Truncates the output markdown file to empty.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `filename` | `str` | `"my_output.md"` | File to clear |

* **Returns:** `None`.

### `display_text_color(text='Welcome to our CLI Assistant', color=Fore.GREEN, newline=True) -> None`

Prints `text` in `color`, with or without a trailing newline.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | `"Welcome to our CLI Assistant"` | Text to print |
| `color` | `str` | `Fore.GREEN` | `colorama` color |
| `newline` | `bool` | `True` | `False` prints inline (trailing space) |

* **Returns:** `None`.

### `display_alarm_color(text, color=Fore.RED, emoji='⚠️') -> None`

Prints an attention-grabbing message prefixed by an emoji.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | required | Alarm text |
| `color` | `str` | `Fore.RED` | `colorama` color |
| `emoji` | `str` | `"⚠️"` | Prefix shown before the text |

* **Returns:** `None`.

### `text_horizontalRuler(text='Welcome to our CLI Assistant') -> None`

Prints `text` in magenta via `rich.Console`, followed by a
horizontal rule.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | `"Welcome to our CLI Assistant"` | Text above the rule |

* **Returns:** `None`.

### `select_quote() -> None`

Prints one random quote (with author) for the daily dashboard,
using `content_quotes.pick_daily_quote()` (honouring
`QUOTE_SOURCES`/`FORTUNES_PATH` from [myconfig](myconfig.md)).
Imported lazily so `util` stays light; prints a yellow notice
when no quote is available.

* **Returns:** `None` (prints instead of returning the quote).

### `stocks(tickers=None) -> None`

Prints today's closing price per ticker, fetched with
`yfinance` (Yahoo Finance data; intended for research/education).

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `tickers` | `list[str] \| None` | `None` | `None` = `STOCK_TICKERS` from `.env`, else `DEFAULT_TICKERS` |

* **Returns:** `None`. Prints a yellow notice and returns early
  if `yfinance` is not installed; tickers without data print
  `No data`.

### `display_log_color(text, color=Fore.GREEN, level='INFO') -> None`

Prints a timestamped, leveled log line:
`YYYY-MM-DD HH:MM:SS [LEVEL] text`.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | required | Log message |
| `color` | `str` | `Fore.GREEN` | `colorama` color |
| `level` | `str` | `"INFO"` | Label shown in brackets |

* **Returns:** `None`.

### `display_chunck(text, color=Fore.GREEN) -> None`

Prints `text` without a newline (note the historical spelling
of the name), flushing immediately — for streaming chunks.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | `str` | required | Chunk to print |
| `color` | `str` | `Fore.GREEN` | `colorama` color |

* **Returns:** `None`.

### Constants

| Name | Value | Description |
| --- | --- | --- |
| `DEFAULT_TICKERS` | `("AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "BRK-B", "NVDA", "META", "JPM", "V")` | Fallback tickers when `STOCK_TICKERS` is unset |
| `OUTPUT_MARKDOWN` | `"my_output.md"` | Default file for `display_message`/`clear_output_markdown` |
