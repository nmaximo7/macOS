"""
mybriefing.py - `daily-briefing`: your day on one page, written by the local model from three sources you already have.

    gog cal list --days 8 --json                      the calendar (next 8 days)
    gog gmail search 'in:inbox' --limit 8 --json      the newest mail in the inbox
    qmd get "$HOME/macOS/docs/assets/Todo.md" --full-path --no-line-numbers      your to-do file

Each source is optional: if a program is missing or fails, the briefing says so and goes on with the others.
The model gets the raw answers (we do not need to know their exact JSON shape) and the `daily_briefing` prompt of
conf/prompts.json. `--raw` skips the model and prints the three answers.

GUIDED TOUR: a small "gather, then ask the model" pipeline. It is the pattern behind many AI features, so learn it here where it is short.
  commands()      which programs to run, as lists of words, built from the `briefing` section of the settings (a source with 0 days / 0 mails is not run).
  gather()        run each one; the result for each is (ok, text). A missing program or a failure is RECORDED as text, not raised: one broken source
                  never stops the others. The text is cut to briefing.max_chars so a huge inbox cannot overflow the model.
  build_prompt()  fill the holes {today}, {calendar}, {mail}, {todo} of the `daily_briefing` template.
  run()           print a header -> gather -> (--raw: print and stop) -> build prompt -> stream the model's answer (myassistant.generate) -> optionally save a
                  .md file. Exit code 1 if NO source answered (nothing to write about).
Notice what is NOT here: parsing of the calendar or mail JSON. We give the model the raw answers. Less code, and nothing breaks when a tool changes its format.
The price: the model may misread. For a daily summary that is an acceptable trade; for money or dates you would parse.
"""

from __future__ import annotations

import os
import sys
import time
import urllib.request
from pathlib import Path

import myassistant


def commands(config) -> list:
    """[(name, command list)] exactly as you would type them."""
    # config.briefing is a plain dict (see BRIEFING_DEFAULTS in myconfig.py), so we read it with b["key"].
    # os.path.expandvars turns $HOME into /Users/you and expanduser turns ~ into the same: both, because the setting may use either.
    b = config.briefing
    todo = os.path.expandvars(os.path.expanduser(b["todo_file"]))
    result = []
    if b["calendar_days"] > 0:
        result.append(("calendar", [b["gog"], "cal", "list", "--days", str(b["calendar_days"]), "--json"]))
    if b["mail_limit"] > 0:
        result.append(("mail", [b["gog"], "gmail", "search", b["mail_query"], "--limit", str(b["mail_limit"]), "--json"]))
    if todo.strip():
        result.append(("todo", [b["qmd"], "get", todo, "--full-path", "--no-line-numbers"]))
    return result


def gather(config, runner) -> dict:
    """{name: (ok, text)}: the answer of every source, shortened to briefing.max_chars."""
    limit = config.briefing["max_chars"]
    answers = {}
    for name, command in commands(config):
        try:
            done = runner(command)
        except FileNotFoundError:
            answers[name] = (False, f"({command[0]} was not found: is it installed and in the PATH?)")
            continue
        text = (done.stdout or "").strip()
        if done.returncode != 0 or not text:
            problem = (done.stderr or "").strip().splitlines()[-1:] or ["no output"]
            answers[name] = (False, f"({command[0]} failed, exit code {done.returncode}: {problem[0][:200]})")
            continue
        answers[name] = (True, text if len(text) <= limit else text[:limit] + f"\n... (cut: {len(text) - limit} more characters)")
    return answers


def build_prompt(prompts: dict, answers: dict, today: str) -> str:
    """Fill the briefing prompt with the date and the answers of the sources.

    Args:
        prompts: the dict of prompts.json (needs "daily_briefing").
        answers: {"calendar"|"mail"|"todo": (ok, text)}; a missing source becomes "(not requested)".
        today: the date text replacing {today}.

    Returns:
        The prompt ready for the model.

    Raises:
        myassistant.AssistantError: the prompts file has no "daily_briefing" entry.
    """
    if "daily_briefing" not in prompts:
        raise myassistant.AssistantError("the prompts file has no 'daily_briefing' entry (see conf/prompts.json of this version)")
    prompt = prompts["daily_briefing"].replace("{today}", today)
    for name in ("calendar", "mail", "todo"):
        prompt = prompt.replace("{" + name + "}", answers.get(name, (False, "(not requested)"))[1])
    return prompt


def run(config, runner, raw: bool = False, save: bool = False, out=None, opener=urllib.request.urlopen, spawn=None, sleep=time.sleep, now=None) -> int:
    """Run `ml daily-briefing`: gather your sources, ask the local model for a briefing, print (and maybe save) it.

    Args:
        config: the Config (briefing section, Ollama settings).
        runner: runs the source commands.
        raw: True = print what the sources returned, without the model.
        save: True = also save the briefing even if briefing.save_folder is empty (then in the current folder).
        out: where to print (default stdout).
        opener, spawn, sleep: as in `myassistant.generate`.
        now: Unix time (tests fix it).

    Returns:
        0 on success; 1 when no source answered or the model failed (messages on stderr).

    Side effects:
        Runs the source commands, calls Ollama (may start it), writes DATE-briefing.md when saving.
    """
    out = out or sys.stdout
    now = now or time.time()
    today = time.strftime("%A %Y-%m-%d, %H:%M", time.localtime(now))
    print(f"📋 daily briefing, {today}", file=out, flush=True)
    answers = gather(config, runner)
    if not answers or not any(ok for ok, _ in answers.values()):
        for name, (_, text) in answers.items():
            print(f"{name}: {text}", file=sys.stderr)
        print("error: no source answered, nothing to write about", file=sys.stderr)
        return 1
    text = ""
    if raw:
        for name, (_, body) in answers.items():
            print(f"\n=== {name} ===\n{body}", file=out)
        return 0
    try:
        prompts = myassistant.load_prompts(config.ollama_prompts)
        prompt = build_prompt(prompts, answers, today)
        for name, (ok, body) in answers.items():
            if not ok:
                print(f"note: {name}: {body}", file=out, flush=True)
        print(f"(model {config.ollama_model}; sources: {', '.join(n for n, (ok, _) in answers.items() if ok)})\n", file=out, flush=True)
        text = myassistant.generate(config, myassistant.payload(config, prompt), out, opener, spawn, sleep)
        print(file=out)
    except (myassistant.AssistantError, myassistant.ConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    folder = config.briefing["save_folder"].strip()
    if (save or folder) and text.strip():
        target = Path(folder or ".").expanduser() / f"{time.strftime('%Y-%m-%d', time.localtime(now))}-briefing.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# Daily briefing, {today}\n\n{text.strip()}\n", encoding="utf-8")
        print(f"saved: {target}", file=sys.stderr)
    return 0
