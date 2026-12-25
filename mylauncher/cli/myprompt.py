"""myprompt.py - `ml myollama TRIGGER`: apply one of your Espanso PROMPTS to a document with the local Ollama model.

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
You already keep long prompts as Espanso snippets, for example in prompt.yml:

    matches:
      - trigger: ";pmath"
        replace: "Explain the following mathematics step by step, ..."

`ml myollama pmath` takes the text of that snippet, adds your document (Temporal/document.md) under it, sends both to Ollama and prints the answer.
Espanso is NOT involved: we only read its files (with the reader of myexpander.py), so the prompts stay written in ONE place.

THE PIECES
  scan          read only the Espanso files named in `myollama.files` (prompt.yml, prompt2.yml...) wherever they are below expander.folder.
                Returns the usable prompts and a list of the ones that exist but cannot be used (they use Espanso variables such as {{clipboard}}).
  normalize     ";pmath" and "pmath" and "PMATH" are the same trigger. Why: in a terminal an unquoted ;pmath is cut at the ; by the shell
                (`myollama ;pmath` would run `myollama` and then try to run `pmath`), so the ; may be left out.
  find          exact trigger first, then the same ignoring case; nothing found = the prompts that START like it (or contain it), as suggestions.
  compose       prompt + blank line + document. The prompt comes FIRST because models follow the instruction best when they read it before the text.
  read_document the document, or a MyollamaError with a sentence that says what to do (missing, empty, not text).
  save_response the answer of Ollama is written to Temporal/document.md (setting myollama.response) so that you can iterate; the text it replaces is kept in
                Temporal/document.previous.md (one step back). `prayer create` writes its prayer to the same file the same way (Step 20.58).
  body          the JSON for Ollama's /api/generate (the same one `explain` sends, plus `options.num_ctx` when you set myollama.num_ctx).
Try it:   python3 -c "import sys; sys.path.insert(0,'cli'); import myprompt as p; print(p.normalize('pmath'), p.normalize(';PMATH '))"
"""
from __future__ import annotations

import shutil
from pathlib import Path

import myexpander


class MyollamaError(Exception):
    """A problem with a sentence that says what to do."""


def normalize(trigger: str) -> str:
    """';pmath', 'pmath', ' PMATH ' -> ';pmath' (lower case, one leading ;)."""
    text = (trigger or "").strip().lower()
    return text if text.startswith(";") else ";" + text if text else ""


def scan(folder, files, strip_cursor: bool = True, loader="default") -> tuple:
    """(prompts, unusable, problems): the Snippets of the named files; 'file ;trigger: why' notes for entries that cannot be used; file problems.

    A trigger found in two of the files: the first file in the order of `files` wins (like Espanso's own order, the first definition is the one you see)."""
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise MyollamaError(f"the Espanso folder was not found: {folder} (setting expander.folder). Check the path with  ls '{folder}'")
    load = myexpander.yaml_loader() if loader == "default" else loader
    if load is None:
        raise MyollamaError("PyYAML is missing, so Espanso files cannot be read: run  .venv/bin/pip install pyyaml  (it is in app/requirements.txt)")
    wanted = [f.lower() for f in files]
    paths = sorted((p for p in myexpander.find_yaml_files(folder) if p.name.lower() in wanted), key=lambda p: wanted.index(p.name.lower()))
    if not paths:
        raise MyollamaError(f"none of {', '.join(files)} was found below {folder}. Name your files in  myollama.files  (settings.md)")
    prompts, seen, notes, problems = [], set(), [], []
    for path in paths:
        try:
            data = load(path.read_text(encoding="utf-8"))
        except Exception as error:  # noqa: BLE001 - a YAML mistake or bad encoding: report it, keep reading the other file
            problems.append(f"{path.name}: {(str(error).strip().splitlines() or [type(error).__name__])[0]}")
            continue
        found, _skipped = myexpander.parse_matches(data, path.name, strip_cursor, notes)
        for snippet in found:
            if snippet.trigger not in seen:
                seen.add(snippet.trigger)
                prompts.append(snippet)
    return prompts, notes, problems


def find(prompts: list, trigger: str) -> tuple:
    """(snippet or None, suggestions): the exact trigger (also ignoring case and the leading ;), else the ones that start like it or contain it."""
    wanted = normalize(trigger)
    for snippet in prompts:
        if snippet.trigger == wanted:
            return snippet, []
    for snippet in prompts:
        if snippet.trigger.lower() == wanted:
            return snippet, []
    starts = [s for s in prompts if s.trigger.lower().startswith(wanted)] if wanted else list(prompts)
    inside = [s for s in prompts if wanted and wanted.lstrip(";") in s.trigger.lower() and s not in starts]
    return None, starts + inside


def compose(prompt: str, document: str) -> str:
    """The text sent to the model: the prompt, an empty line, the document."""
    return f"{prompt.strip()}\n\n{document.strip()}\n"


def read_document(path) -> str:
    r"""Read the document that a prompt is applied to.

    Args:
        path: the file (str or Path; "~" is expanded), normally `myollama.document` or `--file`.

    Returns:
        The whole text of the file (UTF-8), unchanged.

    Raises:
        MyollamaError: the file does not exist, is not UTF-8 text (a Word/PDF file), cannot be read, or contains only blanks.
        The message says what to do.

    Side effects:
        Reads one file.

    Example:
        read_document("Temporal/document.md") -> "My text.\n"
    """
    path = Path(path).expanduser()
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise MyollamaError(f"the document was not found: {path}. Put your text there, or name another file:  ml myollama TRIGGER --file ~/notes.txt") from None
    except UnicodeDecodeError:
        raise MyollamaError(f"{path} is not plain UTF-8 text (a Word or PDF file?). Save it as text first.") from None
    except OSError as error:
        raise MyollamaError(f"cannot read {path}: {error}") from None
    if not text.strip():
        raise MyollamaError(f"{path} is empty: write or paste the text there first")
    return text


def previous_path(path) -> Path:
    """Where the text that is about to be replaced is kept: Temporal/document.md -> Temporal/document.previous.md (Step 20.58)."""
    path = Path(path).expanduser()
    return path.with_name(f"{path.stem}.previous{path.suffix}")


def save_response(path, answer: str, label: str = "answer") -> str:
    """Write `answer` to `path` and return a line that says where. Never raises: a file that cannot be written is a warning, the text was already shown.

    Step 20.58: the file is how you ITERATE (the answer of Ollama becomes the document of the next run, `prayer create` fills it with the prayer), so what
    was there before is first copied to `previous_path(path)` (Temporal/document.previous.md): ONE step back, replaced at the next run. `label` only changes the words
    of the returned line ("answer", "prayer")."""
    path = Path(path).expanduser()
    if not (answer or "").strip():
        return f"(no {label} to save in {path})"
    kept = ""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_file() and path.read_text(encoding="utf-8", errors="replace").strip():
            shutil.copyfile(path, previous_path(path))
            kept = f"   (the text that was there before is kept in {previous_path(path)})"
        path.write_text(answer.strip() + "\n", encoding="utf-8")
    except OSError as error:
        return f"warning: could not save the {label} in {path}: {error}"
    return f"📄 {label} saved in {path}{kept}"


def body(config, text: str, model: str = "") -> dict:
    """The Ollama request: the one of `explain` (myassistant.payload), plus the context size when the setting is not 0."""
    import myassistant
    data = myassistant.payload(config, text, model=model or config.myollama_model)
    if config.myollama_num_ctx:
        data["options"] = {"num_ctx": config.myollama_num_ctx}
    return data
