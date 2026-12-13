# `gemini_cli`

Thin wrapper around the `agy` (Antigravity) CLI that runs planning/documentation
tasks on a local workspace and returns parsed JSON output.

## Overview

`gemini_cli.py` is a standalone script (not in `pyproject.toml`'s `py-modules`)
that exposes `run_antigravity()` and a `__main__` block demonstrating a
documentation-planning call.

**Dependencies:** `json`, `subprocess`, `pathlib`.

**External tool:** `agy` CLI — must be installed and on PATH. Accepts
`--output-format json`, `--mode`, `--add-dir`, `--print-timeout`, `--model`, and
`-p <prompt>`.

**Cross-links:** none within this docs set; standalone CLI helper.

## Quick Example

```python
from gemini_cli import run_antigravity

output = run_antigravity(
    prompt="Summarize the project structure",
    mode="plan",
    workspace="/Users/nmaximo7/macOS/myPython",
)
print(output.get("status"))
print(output.get("response"))
```

## API Reference

### run_antigravity(...) -> dict

Builds an `agy` command, runs it in `workspace`, and parses stdout as JSON.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `prompt` | `str` | Required | Prompt via -p (last flag) |
| `workspace` | `str` | default | Working dir; also --add-dir |
| `mode` | `str` | `"plan"` | Antigravity mode flag |
| `model` | `str` or `None` | `None` | Optional --model override |

* **Returns:** `dict` — parsed JSON from `agy` stdout (typically includes
  `status`, `conversation_id`, `response`).

* **Raises:** `RuntimeError` — when `agy` exits non-zero, message includes exit
  code and stderr.

## CLI

```bash
python gemini_cli.py
```

Runs `run_antigravity()` with a hardcoded documentation-planning prompt and
prints status, conversation ID, and response.
