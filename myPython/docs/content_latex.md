# `content_latex`

Show, in colour, which lines of a Hugo page need LaTeX fixes — read-only, nothing is written.

## Overview

Part of the Hugo QA pipeline. `check_latex(page)` reads a Markdown page (skipping front matter, fenced code, inline code, link/URL targets, shortcodes and HTML tags) and prints with Rich only the lines that need a fix: the line number, then the line with new or corrected expressions in red. It recognises Unicode math in prose (π → $\pi$, ∇ → $\nabla$, ≤ → $\leq$, ² → $^2$, ½ → $\frac{1}{2}$, …), HTML `<sup>`/`<sub>` tags, function names (`sin` → $\sin$), glued exponents (`x^10` → $x^{10}$), `smallmatrix` wrapped in bars → `vmatrix`, and repairs math you already wrote (`$...$`, `$$...$$` over several lines). Only changed pieces are coloured red; the rest of your math is left as it was. Lines with an unpaired `$` are shown as-is with a `?`. Depends on `rich` (exits with an install hint if missing). See also `content_render` [content_render](content_render.md), which checks formulas after Hugo serves the page.

## Quick Example

```python
from pathlib import Path
from content_latex import check_latex

check_latex(Path("content/calculus/thedivergenceth2.md"))
```

CLI: `python3 content_latex.py content/calculus/thedivergenceth2.md`

## API Reference

### `check_latex(page) -> None`

Print every line of the Markdown page that needs a LaTeX fix. Nothing is written or returned.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `page` | `Path` or `str` | Required | Path of the `.md` file. Front matter and fenced code blocks are skipped. |

* **Returns:** `None`.
* **Raises:** none; requires `rich` (`python3 -m pip install rich`); the CLI exits with a usage message on the wrong argument count.

### `fix_math(s: str) -> str`

Repair the content of a math span. Changed pieces come back wrapped between the private marks `S` (`\ue000`) and `E` (`\ue001`); use `_strip` to remove the marks. Idempotent: fixing the result again does not change it.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `s` | `str` | Required | The text inside a math span. |

* **Returns:** `str` — repaired LaTeX with marks around corrected pieces.

### Symbol tables (public constants)

Briefly: `GREEK` (α…Ω → `\alpha`…`\Omega`), `VULGAR` (½…⅞ → `\frac{1}{2}` …), `STRONG_SYMBOLS` (∇, ∂, ∫, ∞, ≤, ℝ, … → commands that wrap a word in `$...$`), `WEAK_SYMBOLS` (·, →, °, …, ⟨, ⟩ → `\cdot`, `\to`, `^\circ`, …, converted inside math only), `SUPERSCRIPTS` (⁰…⁹, ⁺, ⁻, ⁿ, ⁱ), `SUBSCRIPTS` (₀…₉, ₊, ₋, ₙ…ₜ), `FUNCS` (sin, cos, tan, ln, log, lim, …), `PROSE_FUNCS` (`FUNCS` minus `max`/`min`, too ambiguous in prose). Names with a leading underscore (`_convert_line`, `_prose`, `console`, `NEW_STYLE`, `S`, `E`, …) are private.
