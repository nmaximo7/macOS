# `create_image`

Wrapper around the `mflux-generate-flux2` CLI that generates images from text
prompts using FLUX models, with typed parameters and structured error reporting.

## Overview

`create_image.py` is a standalone script (not in `pyproject.toml`'s
`py-modules`) that exposes a single importable function, `generate_image()`, and
a `__main__` block that generates a default cinematic image.

**Dependencies:** `subprocess`, `shutil`, `pathlib`.

**External tool:** `mflux-generate-flux2` (from the `mflux` package, installable
via `uv tool install mflux` or `pip install mflux`).

**Custom exception:** `MfluxGenerationError(RuntimeError)` — raised on any
failure, with the underlying cause chained via `from exc`.

**Cross-links:** none within this docs set; standalone image-generation helper.

## Quick Example

```python
from create_image import generate_image, MfluxGenerationError

try:
    out = generate_image(
        prompt="Cinematic wide shot of a mountain lake at sunrise",
        output_path="my_image.png",
        model="flux2-klein-9b",
        steps=4,
        width=1280,
        height=720,
    )
    print(f"Image written to {out}")
except MfluxGenerationError as e:
    print(f"Generation failed: {e}")
```

## API Reference

### generate_image(...) -> Path

Builds and runs an `mflux-generate-flux2` subprocess, then verifies the output
file exists and is non-empty.

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `prompt` | `str` | Required | Text description of the image |
| `output_path` | `str` | `"output.png"` | Destination file path |
| `model` | `str` | `"flux2-klein-9b"` | FLUX model identifier |
| `quantize` | `int` | `8` | Compression level (8-bit saves memory) |
| `low_ram` | `bool` | `True` | Pass `--low-ram` flag |
| `steps` | `int` | `4` | Number of diffusion passes |
| `guidance` | `float` | `1.0` | Prompt adherence strength |
| `width` | `int` | `1280` | Image width in pixels |
| `height` | `int` | `720` | Image height in pixels |
| `seed` | `int` or `None` | `42` | RNG seed; None omits --seed |

* **Returns:** `pathlib.Path` — path to the generated image file.
* **Raises:** `MfluxGenerationError` in these conditions:
  * `mflux-generate-flux2` not found on PATH — install with `uv tool install
    mflux` or `pip install mflux`.

  * Model is gated on Hugging Face (`Cannot access gated repo` / `gated` in
    stderr) — log in via browser and run `hf auth login`.

  * Out of memory (`out of memory` / `memory` in stderr) — try `--quantize 4`,
    `--low-ram`, `--vae-tiling`, a smaller model, or lower resolution.

  * Any other subprocess failure — includes exit code and last 2000 chars of
    stderr.

  * Command exits 0 but the output file is missing or empty.

### `class MfluxGenerationError(RuntimeError)`

Custom exception raised by `generate_image()` on any failure. Preserves the
original exception via `__cause__` (`from exc`).

## CLI

```bash
python create_image.py
```

Runs `generate_image()` with a hardcoded default prompt and writes `output.png`.
