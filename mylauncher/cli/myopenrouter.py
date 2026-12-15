"""
myopenrouter.py - `explain_openrouter`, `deep_study_openrouter` and `describe_image_openrouter`: the same three jobs as myassistant.py, but the model
is a HOSTED one reached through OpenRouter (https://openrouter.ai) instead of your local Ollama (Step 20.45).

    ml explain-openrouter entropy          launcher:  explain_openrouter entropy
    ml deep-study-openrouter entropy       launcher:  deep_study_openrouter entropy
    ml describe-image-openrouter [FILE]    launcher:  describe_image_openrouter [FILE]      (no file = your newest screenshot)

WHAT IS THE SAME AS THE OLLAMA VERSION: the prompts (conf/prompts.json, the `explain`, `deep_study` and `describe_image` entries, {topic} filled in), the way the
answer is written on the screen AS IT ARRIVES, the README cache of describe-image (a picture already described is not asked again; --refresh asks again),
the exit codes (0 fine, 1 a problem, one line on stderr, no traceback).
WHAT IS DIFFERENT: the address (https://openrouter.ai/api/v1/chat/completions, the OpenAI "chat" format), the key (a Keychain item, see below), a few
settings (the `openrouter` section of conf/myconfiguration.json) and one more behaviour: a free model that is busy is TRIED AGAIN (openrouter.retries).

THE KEY is never in a file, never printed, never in an error message. Order of lookup (the same as openrouter.py and create-image):
    1. the macOS Keychain, service "justtothepoint-toolkit", account "OPENROUTER_API_KEY"   (save it once with  ml secret-set OPENROUTER_API_KEY  or
       python3 openrouter.py --set-key : both write the SAME Keychain item)
    2. the environment variable OPENROUTER_API_KEY   (handy on a server)

WHY NOT JUST IMPORT openrouter.py? It lives in another project and needs two packages (`requests`, `keyring`) that mylauncher's .venv does not have. The
rule of this project is "everything self-contained inside mylauncher": so this file uses only the standard library (urllib) and the `security` command of
macOS, like myimage.py does. The behaviour (key lookup, error texts, retry of busy free models, the thinking block removed) follows openrouter.py.

GUIDED TOUR (for someone who is just starting to program):
  settings        the `openrouter` section -> config.openrouter_* (model, vision_model, timeout_seconds, max_tokens, temperature, retries...)
  get_key         Keychain first, then the environment; the message that explains how to save it
  payload         the JSON BODY: {"model", "messages": [{"role": "user", "content": ...}], "stream": true}. For a picture `content` is a LIST of parts:
                  [{"type": "text", ...}, {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}]  (the picture travels inside the request)
  stream          POST it and print the answer while it arrives. The answer comes as "server-sent events": lines `data: {json}`, comment lines that start
                  with ":" (": OPENROUTER PROCESSING", keep-alive: skipped) and a last `data: [DONE]`. The text is in choices[0].delta.content.
  attempt / ask   retry a busy model, then the whole job of the three commands, returning an exit code.
Try it (a real Mac, key saved):   ml explain-openrouter "entropy"        ml describe-image-openrouter ~/Pictures/some.png
"""

from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import myassistant
import myreadme
from mytypes import ConfigError

API_URL = "https://openrouter.ai/api/v1/chat/completions"
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}  # what OpenRouter accepts
# HTTP statuses worth trying again: the request was fine, the service was not (same list as openrouter.py).
RETRYABLE = frozenset({408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529})
LABEL = {"explain": "explain", "deep_study": "deep study", "describe_image": "describe image"}


class RouterError(Exception):
    """One line for the user (no traceback). The message NEVER contains the key. `retryable`: waiting and asking again can work."""

    def __init__(self, message: str, retryable: bool = False):
        """Create the error.

        Args:
            message: the sentence shown to you.
            retryable: True when trying again (or another free model) may work: busy model, rate limit, 5xx.
        """
        super().__init__(message)
        self.retryable = retryable


def get_key(runner, service: str, user: str, env=None) -> str:
    """Keychain first, then OPENROUTER_API_KEY. The key is only ever returned to the caller, never printed."""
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
    raise RouterError(f"No OpenRouter key found. Save it once (the prompt hides what you type):  ml secret-set {user}   (or: python3 openrouter.py --set-key)")


def error_text(error: urllib.error.HTTPError) -> str:
    """Turn an HTTP error of OpenRouter into one helpful sentence.

    Args:
        error: the HTTPError (JSON body {"error": {"message": ...}} is read when present).

    Returns:
        "OpenRouter answered HTTP N: message" plus a hint: 401/403 invalid key (ml secret-set OPENROUTER_API_KEY), 402 no credits,
        429 rate limit.
    """
    try:
        detail = json.loads(error.read().decode("utf-8", "replace")).get("error", {})
        text = detail.get("message") if isinstance(detail, dict) else str(detail)
    except Exception:  # noqa: BLE001 - any odd body: just no detail
        text = ""
    hint = {401: "\n(is the API key valid? replace it with:  ml secret-set OPENROUTER_API_KEY)", 403: "\n(is the API key valid? replace it with:  ml secret-set OPENROUTER_API_KEY)",
            402: "\n(the account has no credits for this model; try openrouter.model = \"openrouter/free\")", 429: "\n(rate limit: wait a little and try again)"}.get(error.code, "")
    return f"OpenRouter answered HTTP {error.code}" + (f": {text}" if text else "") + hint


def image_part(path) -> dict:
    """The picture as a base64 `data:` URL inside the request (no trouble with spaces in paths)."""
    path = Path(str(path).strip().strip("'\"")).expanduser()
    if not path.is_file():
        raise RouterError(f"no image at {path}")
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if mime is None:
        raise RouterError(f"{path.name}: OpenRouter reads {', '.join(IMAGE_TYPES)} (convert a HEIC with: sips -s format png file.heic --out file.png)")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")}}


def payload(config, prompt: str, image=None, model: str = "") -> dict:
    """The JSON body. Optional fields are added only when set (0 / empty = leave it to the model)."""
    content = prompt if image is None else [{"type": "text", "text": prompt}, image]
    body = {"model": model or config.openrouter_model, "messages": [{"role": "user", "content": content}], "stream": True}
    if config.openrouter_temperature is not None:
        body["temperature"] = config.openrouter_temperature
    if config.openrouter_max_tokens:
        body["max_tokens"] = config.openrouter_max_tokens
    return body


def strip_thinking(text: str) -> str:
    """Remove a <think>...</think> block that some reasoning models write at the start."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def stream(config, key: str, body: dict, out, opener=urllib.request.urlopen) -> tuple:
    """POST and print the answer while it arrives. Returns (the whole answer, the model that really answered)."""
    request = urllib.request.Request(API_URL, data=json.dumps(body).encode("utf-8"),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "X-Title": "mylauncher"})
    answer, used = [], body["model"]
    try:
        with opener(request, timeout=config.openrouter_timeout) as response:
            for raw in response:
                line = raw.decode("utf-8", "replace").strip() if isinstance(raw, bytes) else str(raw).strip()
                if not line or line.startswith(":"):  # blank line / comment (": OPENROUTER PROCESSING" keeps the connection alive)
                    continue
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except ValueError:
                    continue
                if chunk.get("error"):  # an error in the MIDDLE of the stream: HTTP stayed 200
                    error = chunk["error"]
                    message = error.get("message") if isinstance(error, dict) else str(error)
                    raise RouterError(f"OpenRouter returned an error: {message or error}", retryable=not answer)
                used = chunk.get("model") or used
                for choice in chunk.get("choices") or []:
                    text = (choice.get("delta") or {}).get("content") or ""
                    if text:
                        answer.append(text)
                        out.write(text)
                        out.flush()
    except urllib.error.HTTPError as exc:
        raise RouterError(error_text(exc), retryable=exc.code in RETRYABLE) from None
    except TimeoutError:
        raise RouterError(f"OpenRouter did not answer within {config.openrouter_timeout} s (openrouter.timeout_seconds)", retryable=True) from None
    except urllib.error.URLError as exc:
        raise RouterError("Could not reach openrouter.ai (is the internet working?)" if not isinstance(exc.reason, TimeoutError) else f"OpenRouter did not answer within {config.openrouter_timeout} s", retryable=True) from None
    text = "".join(answer)
    if not text.strip():
        raise RouterError("OpenRouter sent an EMPTY answer (a busy free model does this).", retryable=True)
    return text, used


def attempt(config, key: str, body: dict, out, opener, sleep) -> tuple:
    """stream(), and when the model is busy (retryable error BEFORE anything was printed) wait and ask again, up to openrouter.retries times."""
    tries = 0
    while True:
        try:
            return stream(config, key, body, out, opener)
        except RouterError as exc:
            if not exc.retryable or tries >= config.openrouter_retries:
                raise
            tries += 1
            wait = 3 * tries
            print(f"({str(exc).splitlines()[0]}  -> trying again in {wait} s, {tries}/{config.openrouter_retries})", file=out, flush=True)
            sleep(wait)


def ask(config, kind: str, text: str, prompts_path=None, out=None, opener=urllib.request.urlopen, runner=None, sleep=time.sleep, refresh: bool = False, env=None) -> int:
    """The whole job of explain / deep_study / describe_image through OpenRouter. Returns an exit code (0 fine, 1 a problem)."""
    out = out or sys.stdout
    if runner is None:
        import subprocess
        runner = lambda cmd: subprocess.run(cmd, capture_output=True, text=True)  # noqa: E731
    try:
        prompts = myassistant.load_prompts(prompts_path or config.openrouter_prompts)
        image, model, label_model = None, "", config.openrouter_model
        if kind == "describe_image":
            model = config.openrouter_vision_model or config.openrouter_model
            label_model = "openrouter:" + model  # the README remembers WHO described the picture; Ollama's descriptions do not mix with these
            prompt = myassistant.build_prompt(prompts, kind)
            file = Path(text.strip().strip("'\"")).expanduser().absolute()
            updated, readme_model, entries = (None, "", {}) if refresh else myreadme.read(file.parent, config.ollama_readme)
            if readme_model == label_model and myreadme.is_fresh(file, file.name, updated, entries):
                print(f"🖼️ {file.name}   (from {config.ollama_readme} of its folder, written {time.strftime(myreadme.STAMP, time.localtime(updated))}; --refresh asks the model again)\n\n{entries[file.name]}", file=out, flush=True)
                return 0
            image = image_part(text)
            shown = file.name
        else:
            if not text.strip():
                raise myassistant.AssistantError(f"say what to explain, for example:  ml {kind.replace('_', '-')}-openrouter 'quantum entanglement'")
            prompt, shown = myassistant.build_prompt(prompts, kind, text), text.strip()
        key = get_key(runner, config.openrouter_keychain_service, config.openrouter_keychain_user, env)
        body = payload(config, prompt, image, model)
        print(f"☁️ {LABEL[kind]} (OpenRouter): {shown}   (model {body['model']})\n", file=out, flush=True)
        started = time.time()
        answer, used = attempt(config, key, body, out, opener, sleep)
        print(f"\n\n— {time.time() - started:.0f} s  ·  answered by {used}", file=out, flush=True)
        if kind == "describe_image":  # remember it in the README of the picture's folder, like the Ollama version
            clean = strip_thinking(answer)
            _updated, _m, entries = myreadme.read(file.parent, config.ollama_readme)
            entries[file.name] = myreadme.one_line(clean)
            kept = {k: v for k, v in entries.items() if (file.parent / k).exists()}
            path = myreadme.write(file.parent, config.ollama_readme, kept, label_model, time.time())
            print(f"(saved in {path})", file=out, flush=True)
        return 0
    except (RouterError, myassistant.AssistantError, ConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
