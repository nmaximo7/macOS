# `varios`

Eight-line script that prints today's date and the current liturgical
celebration using the `litcal_roman` package.

## Overview

`varios.py` is a tiny standalone snippet (8 lines) that is **not listed** in
`pyproject.toml`'s `py-modules`. It imports `date` from the standard library and
`get_liturgical_day` / `CalendarConfig` from `litcal_roman`, then prints today's
ISO date and the name of today's liturgical celebration on the US calendar.

**Dependencies:** `datetime.date`, `litcal_roman` (third-party package:
`get_liturgical_day`, `CalendarConfig`).

**External tools:** none.

**Cross-links:** none within this docs set; standalone liturgical-date helper.

## Quick Example

```bash
python varios.py
```

Sample output:

```text
2026-12-10
Wednesday of the Second Week of Advent
```

## API Reference

No importable functions or classes — top-level script only.

## CLI / runtime behavior

Run directly:

```bash
python varios.py
```

Prints two lines: `date.today()` (ISO format) and
`liturgical_day.celebration.name` using `CalendarConfig.us()`.
