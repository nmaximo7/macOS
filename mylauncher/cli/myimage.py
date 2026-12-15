"""create image: make a picture from a prompt and save it in a folder.

IMPORTANT: qwen3.8:27b (your Ollama model) reads and writes text and can LOOK at pictures, but it cannot DRAW them.
Making pictures needs an image model. Three backends (`create_image.backend` in the configuration):

  "mflux"       DEFAULT. mflux runs Z-Image-Turbo / FLUX.2 Klein on Apple Silicon (MLX) from a Python CLI in your venv
                (~/macOS/myPython/.venv). Free, local, no server. Z-Image-Turbo needs no licence; FLUX models are gated on huggingface.co.

  "ollama"      a local image model: `ollama run x/z-image-turbo "prompt"` (also x/flux2-klein). Free, private,
                experimental, macOS only; Ollama saves the picture in the folder where the command runs.
  "openrouter"  OpenRouter's image endpoint (POST https://openrouter.ai/api/v1/images). Paid per picture.
                The key is read from the macOS Keychain (service/user of your openrouter.py: `python3 openrouter.py --set-key`),
                otherwise from the environment variable OPENROUTER_API_KEY. It is never printed or logged.

Network and programs are parameters (runner, opener), so the tests need neither.

GUIDED TOUR: one function per backend, plus helpers and one entry point.
  split_folder / slug / unique_path        helpers: "a red fox ~/Pictures/fox" -> prompt + folder; a safe file name; never overwrite.
  get_key / error_message                  (openrouter only) the API key from the Keychain, and a friendly message for HTTP errors 401/402/429.
  via_mflux / via_ollama / via_openrouter  THREE BACKENDS with the same job: given a prompt and a folder, return a list of Paths. Same signature idea,
                                           different mechanics (a local program; a model through the ollama CLI; a web service).
  crop / convert                           two post-processing steps with macOS's `sips`: cut to an exact size, PNG -> JPEG.
  make                                     choose the backend by name and run it, then convert.
  generate                                 the entry point used by the CLI.
THE PATTERN WORTH LEARNING: a "strategy" chosen by a string. `make` has `if backend == "mflux": ... elif ... else: raise`. Adding a fourth backend = one new
via_x function + one elif + one allowed value in myconfig. No other file changes. This is much simpler than a class hierarchy and it is enough here.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shlex
import time
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://openrouter.ai/api/v1/images"
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".gif")
SUFFIX_OF = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp", "image/svg+xml": ".svg", "image/gif": ".gif"}


class ImageError(Exception):
    """A problem the person can fix; the message says how (and never contains the key)."""


def split_folder(text: str, default_folder: str) -> tuple:
    """'a red fox in snow ~/Pictures/fox' -> ('a red fox in snow', '~/Pictures/fox').

    The LAST word is the folder when it looks like a path (starts with / ~ ./ ../); otherwise the default folder is used.
    """
    words = text.split()
    if len(words) > 1 and words[-1].startswith(("/", "~", "./", "../")):
        return " ".join(words[:-1]), words[-1]
    return text.strip(), default_folder


# slug: "A red fox, in SNOW!" -> "a-red-fox-in-snow": lower-case, every run of characters that is not a-z or 0-9 becomes ONE dash, trimmed, at most 40 characters.
def slug(prompt: str) -> str:
    """Make a short file-name piece from a prompt.

    Args:
        prompt: the text typed by you.

    Returns:
        Lower case, letters and digits only, other runs replaced by "-", cut at 40 characters; "image" when nothing is left.

    Example:
        slug("A Lamb on a Hill!") -> "a-lamb-on-a-hill"
    """
    return re.sub(r"[^a-z0-9]+", "-", prompt.lower()).strip("-")[:40] or "image"


def unique_path(folder: Path, name: str, suffix: str) -> Path:
    """Find a file name that does not exist yet (never overwrite a picture).

    Args:
        folder: where the file will be.
        name: the name without suffix.
        suffix: ".png", ".jpg"...

    Returns:
        folder/name+suffix, or name_2, name_3... until free.
    """
    path = folder / f"{name}{suffix}"
    n = 2
    while path.exists():  # never overwrite
        path = folder / f"{name}_{n}{suffix}"
        n += 1
    return path


# The key lookup order: Keychain first, then the environment variable, else a message saying how to fix it. The key is NEVER printed, logged or put in an
# error message (see ImageError's docstring): it only travels in the Authorization header.
def get_key(runner, service: str, user: str, env=None) -> str:
    """Get the OpenRouter key: Keychain first, then the environment.

    Args:
        runner: how to run commands (for `security find-generic-password`).
        service, user: the Keychain service and account names.
        env: environment dict (default: the real one) where OPENROUTER_API_KEY may be.

    Returns:
        The key. The caller must never print it.

    Raises:
        ImageError: no key anywhere (the message says how to save it).

    Note:
        Same logic as `myopenrouter.get_key`; kept separate only because the error class differs.
    """
    env = os.environ if env is None else env
    try:
        done = runner(["security", "find-generic-password", "-s", service, "-a", user, "-w"])
        if done.returncode == 0 and (done.stdout or "").strip():
            return done.stdout.strip()
    except FileNotFoundError:  # not a Mac
        pass
    key = env.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    raise ImageError("No OpenRouter key found. Save it once with:  python3 openrouter.py --set-key   (or set OPENROUTER_API_KEY)")


def error_message(error: urllib.error.HTTPError) -> str:
    """Turn an HTTP error of OpenRouter into one helpful sentence.

    Args:
        error: the HTTPError (its body is read; JSON {"error": {"message": ...}} is used when present).

    Returns:
        "OpenRouter answered HTTP 401: message (is the key valid? ...)"; hints for 401, 402 (no credits) and 429 (rate limit).
    """
    try:
        detail = json.loads(error.read().decode("utf-8", "replace")).get("error", {})
        text = detail.get("message") if isinstance(detail, dict) else str(detail)
    except Exception:  # noqa: BLE001
        text = ""
    hint = {401: " (is the key valid? python3 openrouter.py --set-key)", 402: " (no credits on the account)", 429: " (rate limit: wait a little)"}.get(error.code, "")
    return f"OpenRouter answered HTTP {error.code}" + (f": {text}" if text else "") + hint


def via_openrouter(config, prompt: str, folder: Path, runner, opener, now: float) -> list:
    """Make a picture with OpenRouter and save it.

    Args:
        config: the Config (create_image_* settings).
        prompt: what to draw.
        folder: where to save.
        runner: runs commands (Keychain lookup).
        opener: how to open the URL (default urllib's urlopen; tests pass a fake).
        now: Unix time, used for the file name (a parameter so tests get predictable names).

    Returns:
        The list of saved picture paths (usually one).

    Raises:
        ImageError: no key, HTTP error, network down, answer not JSON, no picture in the answer.

    Side effects:
        Network call (the prompt leaves your Mac); writes files into `folder` (created if needed).
    """
    key = get_key(runner, config.create_image_keychain_service, config.create_image_keychain_user)
    body = json.dumps({"model": config.create_image_openrouter_model, "prompt": prompt, "n": 1}).encode("utf-8")
    request = urllib.request.Request(API_URL, data=body, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with opener(request, timeout=config.create_image_timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise ImageError(error_message(error)) from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ImageError("Could not reach openrouter.ai (is the internet working? the model may also be slow: create_image.timeout_seconds)") from None
    except ValueError:
        raise ImageError("OpenRouter sent an answer that is not JSON") from None
    items = data.get("data") if isinstance(data, dict) else None
    if not items:
        raise ImageError("OpenRouter answered without a picture: " + json.dumps(data)[:200])
    folder.mkdir(parents=True, exist_ok=True)
    # The API returns pictures as base64 text (b64_json) inside the JSON: decode with base64.b64decode and write the bytes. `now` is a PARAMETER (not
    # time.time() inside) so a test can fix the clock and get a predictable file name.
    stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    saved = []
    for item in items:
        if not item.get("b64_json"):
            raise ImageError("the answer has no picture data (b64_json)")
        path = unique_path(folder, f"{slug(prompt)}-{stamp}", SUFFIX_OF.get(item.get("media_type", "image/png"), ".png"))
        path.write_bytes(base64.b64decode(item["b64_json"]))
        saved.append(path)
    return saved


def crop(config, path: Path, runner) -> None:
    """Models want sizes that are multiples of 16 (1080 is not: 1088 is), so the picture is made a little taller and the
    middle is cut to the exact size you asked for: create_image.crop_size "1920x1080". macOS's own `sips` does the cut."""
    size = config.create_image_crop_size
    if not size:
        return
    width, height = (int(n) for n in size.lower().split("x"))
    try:
        done = runner(["sips", "--cropToHeightWidth", str(height), str(width), str(path)])
        if done.returncode != 0:
            print(f"(could not crop to {size}: sips exit {done.returncode}; the picture keeps its own size)", file=__import__("sys").stderr)
    except FileNotFoundError:
        pass  # not a Mac: no sips


def via_mflux(config, prompt: str, folder: Path, runner, now: float, name: str = "", seed: int | None = None) -> list:
    """mflux (MLX on Apple Silicon): a Python CLI in YOUR venv; it blocks until the PNG is written. Free and local."""
    command = Path(config.create_image_mflux_command).expanduser()
    if not command.exists():
        raise ImageError(f"{command} not found. Install it in your venv:  ~/macOS/myPython/.venv/bin/pip install mflux   (or set create_image.mflux_command)")
    folder.mkdir(parents=True, exist_ok=True)
    output = unique_path(folder, name or f"{slug(prompt)}-{time.strftime('%Y%m%d-%H%M%S', time.localtime(now))}", ".png")
    # `*list` inside a list "unpacks" it: [a, *[b, c], d] is [a, b, c, d]. The seed is added only if given: `*(["--seed", "7"] if seed is not None else [])`.
    # A "seed" is the starting number of the random noise: the same prompt + the same seed = the same picture; another seed = a variation.
    full = [str(command), *config.create_image_mflux_args, *(["--seed", str(seed)] if seed is not None else []), "--prompt", prompt, "--output", str(output)]
    try:
        done = runner(full)
    except FileNotFoundError:
        raise ImageError(f"cannot run {command}") from None
    if done.returncode != 0:
        tail = " ".join(((getattr(done, "stderr", "") or getattr(done, "stdout", "") or "")).split())[-300:]
        hint = "  (a 'gated repo' error: accept the licence of the model on huggingface.co, then `hf auth login`)" if "gated" in tail.lower() else ""
        raise ImageError(f"mflux failed (exit {done.returncode}) {tail}{hint}")
    if not output.exists():
        raise ImageError(f"mflux finished but {output} was not written")
    crop(config, output, runner)
    return [output]


def via_ollama(config, prompt: str, folder: Path, runner, now: float) -> list:
    """Make a picture with a local Ollama image model.

    Args:
        config: the Config (ollama_command, create_image_ollama_model).
        prompt: what to draw.
        folder: where Ollama will write the picture (it is run inside this folder).
        runner: runs the shell command (tests pass a fake).
        now: unused here (kept for the same signature as `via_openrouter`).

    Returns:
        The new picture paths, sorted: files that did not exist before or were modified by this run.

    Raises:
        ImageError: /bin/sh missing, ollama failed (the message hints at needing a recent Ollama), or no new picture appeared.

    Side effects:
        Creates `folder`; runs `ollama run MODEL PROMPT` (can take minutes).
    """
    folder.mkdir(parents=True, exist_ok=True)
    before = {p.name: p.stat().st_mtime for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES}
    script = f"cd {shlex.quote(str(folder))} && {shlex.quote(config.ollama_command)} run {shlex.quote(config.create_image_ollama_model)} {shlex.quote(prompt)}"
    try:
        done = runner(["/bin/sh", "-c", script])
    except FileNotFoundError:
        raise ImageError("/bin/sh not found") from None
    if done.returncode != 0:
        tail = " ".join((done.stderr or done.stdout or "").split())[-200:]
        raise ImageError(f"ollama run {config.create_image_ollama_model} failed (exit {done.returncode}): {tail}. Image models need a recent Ollama on macOS (ollama pull {config.create_image_ollama_model})")
    new = [p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES and (p.name not in before or p.stat().st_mtime > before[p.name])]
    if not new:
        raise ImageError(f"ollama finished but no new picture appeared in {folder}. Its answer: " + " ".join((done.stdout or "").split())[-200:])
    return sorted(new)


def convert(path: Path, fmt: str, quality: int, runner) -> Path:
    """PNG -> JPEG with macOS's own `sips` (the models write PNG). The PNG is removed only if the JPEG exists. Any problem keeps the PNG."""
    if fmt not in ("jpg", "jpeg") or path.suffix.lower() != ".png":
        return path
    target = unique_path(path.parent, path.stem, ".jpg")
    try:
        done = runner(["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality), str(path), "--out", str(target)])
    except FileNotFoundError:
        return path  # not a Mac
    if done.returncode != 0 or not target.exists():
        print(f"(could not convert to jpg: sips exit {done.returncode}; the PNG stays)", file=__import__("sys").stderr)
        return path
    path.unlink()
    return target


def make(config, prompt: str, folder, runner, opener=urllib.request.urlopen, now: float | None = None, backend: str = "", model: str = "",
         name: str = "", seed: int | None = None, fmt: str = "png", quality: int = 95) -> tuple:
    """(paths, backend): one picture of `prompt` in `folder`. `name` = the file name without extension; `seed` (mflux) makes variations."""
    if not prompt.strip():
        raise ImageError("what should the picture show? create image a red fox in the snow [FOLDER]")
    folder = Path(folder).expanduser()
    if folder.exists() and not folder.is_dir():
        raise ImageError(f"{folder} is a file, not a folder")
    now = time.time() if now is None else now
    backend = backend or config.create_image_backend
    # (The next line builds a small stand-in for the config with another model name, using `type(...)` to make a class on the fly: it works but is the one
    # clever trick of the file. If you ever touch it, `dataclasses.replace(config, ...)` is the plainer way.)
    if model:
        config = type("C", (), {**{k: getattr(config, k) for k in dir(config) if k.startswith(("create_image", "ollama_command"))}, "create_image_ollama_model": model, "create_image_openrouter_model": model})()
    if backend == "mflux":
        paths = via_mflux(config, prompt, folder, runner, now, name, seed)
    elif backend == "ollama":
        paths = via_ollama(config, prompt, folder, runner, now)
    elif backend == "openrouter":
        paths = via_openrouter(config, prompt, folder, runner, opener, now)
    else:
        raise ImageError(f"unknown backend {backend!r}: use mflux, ollama or openrouter")
    return [convert(p, fmt, quality, runner) for p in paths], backend


def generate(config, text: str, runner, opener=urllib.request.urlopen, now: float | None = None, backend: str = "", model: str = "") -> tuple:
    """(paths, prompt, backend): split the folder off the text, make the picture(s), return where they are."""
    prompt, folder_text = split_folder(text, config.create_image_folder)
    paths, backend = make(config, prompt, folder_text, runner, opener, now, backend, model)
    return paths, prompt, backend
