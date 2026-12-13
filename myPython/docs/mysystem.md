# `mysystem`

Read-only macOS diagnostic CLI that reports system info, AeroSpace keybindings,
Espanso text expansions, OpenClaw skills, help.sh sections, and zsh
aliases/functions — without writing to disk or executing shell config.

## Overview

`mysystem.py` is both an importable module and a CLI (`python mysystem.py
[command] [--json]`). It never modifies files, never sources shell configs, and
never runs user shortcuts — safe to import from an interpreter.

**Requirements:** Python 3.11+ (stdlib `tomllib`) and PyYAML.

**Dependencies:** `tomllib`, `yaml`, `subprocess`, `argparse`, `json`,
`pathlib`, `re`, `os`, `shutil`, `sys`.

**External tools/commands read:** `sw_vers`, `uname`, `sysctl`, `zsh`,
`aerospace`.

**Config/data sources (read-only):**

- `~/.config/aerospace/aerospace.toml` — AeroSpace keybindings
- `$ESPANSO_MATCH_DIR` (default `~/Library/Application Support/espanso/match`) —
  Espanso match files

- `~/macOS/claude/skills/*/SKILL.md` — OpenClaw skill front matter
- `~/macOS/scripts/help.sh` — `sec_spotlight`/`sec_raycast`/`sec_keyboard`
  sections

- `~/.zsh_functions` — zsh function definitions

**Cross-links:** see [greetings](greetings.md) for the daily dashboard script
that `mysystem` can complement.

## Quick Example

```python
from mysystem import get_sys_info, parse_aerospace, parse_espanso, search_skills

# System metrics as a dict
info = get_sys_info(as_json=True)

# AeroSpace bindings as {mode: {key: action}}
bindings = parse_aerospace(as_json=True)

# Find skills matching a query
skills = search_skills(query="weather")
```

## API Reference

### `get_sys_info(as_json: bool = False) -> dict[str, str]`

Returns read-only system metrics: OS version, architecture, RAM, disk usage for
three volumes, zsh version, AeroSpace version.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return dict instead of printing |

- **Returns:** `dict[str, str]` — keys: `OS_Version`, `Architecture`, `RAM`,
  `Disk / (Macintosh HD)`, `Disk /Volumes/MacDatosMaster`, `Disk
  /Volumes/DatosSlave`, `Zsh_Version`, `AeroSpace`.

- **Raises:** none — missing binaries report `"not installed"`.

### `parse_aerospace(as_json: bool = False) -> dict[str, dict[str, str]]`

Parses `~/.config/aerospace/aerospace.toml` into `{mode: {key: action}}`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return dict instead of printing |

- **Returns:** `dict[str, dict[str, str]]` — empty dict if config missing or
  invalid TOML.

- **Raises:** none — TOML decode errors are printed to stderr and an empty dict
  is returned.

### `parse_espanso(as_json: bool = False) -> list[dict[str, str]]`

Scans `$ESPANSO_MATCH_DIR` for `.yml`/`.yaml` match files and extracts triggers
and replacements.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return list instead of printing |

- **Returns:** `list[dict[str, str]]` — each item has `file`, `trigger`,
  `replacement`.

- **Raises:** none — unreadable files are skipped with a stderr message.

### search_skills(query, root=...) -> list[dict[str, str]]

Returns OpenClaw skills whose name or description matches `query`
(case-insensitive).

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `query` | `str` or `None` | `None` | Search term; `None` returns all skills |
| `root` | `str` | skills root | SKILL.md directory |

- **Returns:** `list[dict[str, str]]` — each item has `name`, `description`,
  `path`.

### `parse_skills(as_json: bool = False) -> list[dict[str, str]]`

Convenience wrapper around `search_skills()` with the default root.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return list instead of printing |

- **Returns:** `list[dict[str, str]]` — same shape as `search_skills`.

### `parse_help_sections(as_json: bool = False) -> dict[str, str]`

Extracts `sec_spotlight`, `sec_raycast`, `sec_keyboard` bodies from
`~/macOS/scripts/help.sh`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return dict instead of printing |

- **Returns:** `dict[str, str]` — section name to body text; empty if `help.sh`
  is missing.

### `get_zsh_aliases(as_json: bool = False) -> dict[str, str]`

Dumps active aliases via an interactive, non-login zsh shell (`zsh -ic alias`).

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return dict instead of printing |

- **Returns:** `dict[str, str]` — alias name to value.

### `get_zsh_functions(as_json: bool = False) -> list[str]`

Lists public (non-underscore) function names from `~/.zsh_functions`.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `as_json` | `bool` | `False` | Return list instead of printing |

- **Returns:** `list[str]` — sorted function names.

## CLI

```text
python mysystem.py [info|aerospace|espanso|skills|help|zsh|all] [--json]
```

| Flag | Meaning |
| :--- | :--- |
| `command` | Section (default: `all`) |
| `--json` | Machine-readable JSON output |

Examples:

```bash
python mysystem.py info
python mysystem.py aerospace --json
python mysystem.py all
```
