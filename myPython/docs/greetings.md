# `greetings`

A console dashboard script that prints today's date, a monthly calendar (with
today highlighted), a random quote, weather, news headlines, and stock prices.

## Overview

`greetings.py` is a standalone top-level script (not installed as a package)
designed to run directly with `python greetings.py`. It is listed in
`pyproject.toml`'s `py-modules` but behaves as a script — importing it triggers
no side effects, while running it executes `today()`.

**Dependencies:** `calendar`, `re`, `datetime`, `feedparser`, `requests`,
`colorama`, plus the local `myconfig` and `util` modules.

**External services:** `wttr.in` for weather, RSS feeds for news, and `yfinance`
(via `util.stocks`) for stock quotes.

**Environment variables** (read via `myconfig.get_settings()`):

* `WEATHER_CITY` — city for the weather line (default: London). Empty/missing
  lets `wttr.in` guess from IP.

* `WEATHER_LANG` — weather language code, e.g. `en`, `es`, `fr`, `de` (default:
  `en`).

* `RSS_FEED_URLS` — space-separated RSS feed URLs for news.

**Cross-links:** see [mysystem](mysystem.md) for system diagnostics,
[util](util.md) for shared display helpers (`display_text_color`,
`display_alarm_color`, `select_quote`, `stocks`, `text_horizontalRuler`).

## Quick Example

```python
from greetings import today, get_weather, news

# Full dashboard: date, calendar, quote, weather, news, stocks
today()

# Weather only for a specific city
get_weather(city="Madrid", lang="es")

# Top 5 entries from each configured RSS feed
news(max_entries_per_feed=5)
```

## API Reference

### `show_calendar() -> None`

Prints the current month's calendar with today's day highlighted using ANSI
reverse video (`\033[7m`).

* **Returns:** `None` — output is printed to stdout.

### `news(max_entries_per_feed: int = 3) -> None`

Fetches and displays the latest headlines from each RSS feed in `RSS_FEED_URLS`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `max_entries_per_feed` | `int` | `3` | Maximum entries to show per feed |

* **Returns:** `None` — output is printed to stdout.
* **Raises:** catches all exceptions per feed and prints an alarm message; never
  propagates.

### `get_weather(city=None, lang=None) -> bool`

Queries `wttr.in` (format=4) for condition, temperature, wind, and humidity.
Falls back to `WEATHER_CITY`/`WEATHER_LANG` from `.env` when arguments are
omitted.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `city` | `str` or `None` | `None` | City; uses WEATHER_CITY |
| `lang` | `str` or `None` | `None` | Lang; uses WEATHER_LANG |

* **Returns:** `bool` — `True` on HTTP 200, `False` otherwise or on network
  error.

* **Raises:** none — `requests.RequestException` is caught and reported as a
  warning.

### `today() -> None`

Runs the full dashboard: date/time ruler, calendar, quote, weather, news, and
stocks.

* **Returns:** `None`.

## CLI

Run directly:

```bash
python greetings.py
```

This invokes `today()` via the `if __name__ == "__main__"` guard.
