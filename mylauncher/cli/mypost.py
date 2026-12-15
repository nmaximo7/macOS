"""daily-gospel-post: turn today's prayer into a Hugo post for your website and put it on your server.

What happens (one run, once a day; every step can be repeated safely):
  1. today's prayer and pictures must exist (if not, `ml daily-gospel` makes them first);
  2. Ollama writes a TITLE and a DESCRIPTION for the post from the reading (prompt `gospel_post_meta`); they are saved in the
     day's .json, so the second run the same day does not ask the model again;
  3. DATE.md (2026-11-24.md) is written: the Hugo front matter + the same prayer as the .md, but the pictures point to
     /prayer/images/NAME.jpg (the address they will have on the site);
  4. the pictures go to the server FIRST (ssh mkdir -p, scp, then a check that the files are there), the post LAST, so the
     site never shows a post with missing pictures.

Everything that touches the network or the model is a parameter (runner, opener...), so the tests need neither.

GUIDED TOUR: four steps, in the order the code is written.
  1. TITLE AND DESCRIPTION   first_sentence, parse_meta, make_meta       the model writes them; if it fails we FALL BACK to the feed's title and
                                                                       the first sentence of the reading (a post is always possible).
  2. THE POST FILE           yaml_scalar, frontmatter, image_url, build_post       front matter (the header Hugo reads) + the prayer in Markdown.
  3. THE UPLOAD PLAN         Plan, ssh_options, plan_upload             a LIST of commands, built but not run.
  4. RUNNING THE PLAN        upload                                     run them in order, stop at the first failure, or just print them (--dry-run).
WHAT IS FRONT MATTER? Hugo (a static site generator) reads a block between two --- lines at the top of a Markdown file: title, date, draft, description...
It is YAML, a plain "key: value" format. The only tricky part is when a value needs quotes, which `yaml_scalar` decides.
WHY PICTURES FIRST? If the post arrived before its pictures the site would show broken images for a while. So: pictures, a check that they are there, THEN the
post, then a check again. Every step is checked with `test -s FILE` on the server (exists and is not empty).
Try it:   ml daily-gospel-post --dry-run     (prints the six commands; sends nothing)
"""
from __future__ import annotations

import re
import shlex
import time
from dataclasses import dataclass, field
from pathlib import Path

import myassistant
import myprayer


class PostError(Exception):
    """Something the person can fix; the message says what and where."""


# ---- title and description -------------------------------------------------------------------------------------------

def first_sentence(text: str, limit: int = 220) -> str:
    """The beginning of the reading as ONE sentence of at most `limit` characters (the fallback when the model is down)."""
    # `.+?[.!?]` = the shortest run of characters ending in . ! or ? followed by a space or the end: the first sentence. re.match anchors at the START.
    text = " ".join(text.split())
    cut = re.match(r"(.+?[.!?])(\s|$)", text)
    sentence = cut.group(1) if cut else text
    if len(sentence) > limit:
        # Too long: cut to limit-1 characters, then rsplit(" ", 1)[0] drops the last (possibly half) word, so we never end in the middle of a word.
        sentence = sentence[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return sentence


def parse_meta(answer: str) -> tuple:
    """(title, description) from 'TITLE: ...' and 'DESCRIPTION: ...' lines; '' for what is missing."""
    title = re.search(r"^\W*TITLE\s*:\s*(.+)$", answer, re.IGNORECASE | re.MULTILINE)
    description = re.search(r"^\W*DESCRIPTION\s*:\s*(.+)$", answer, re.IGNORECASE | re.MULTILINE)
    # `clean` is a one-line function (lambda): given a regex match (or None) it returns the text tidied up, or "" when there was no match.
    clean = lambda m: " ".join(m.group(1).split()).strip("\"'“”`* ") if m else ""
    return clean(title).rstrip("."), clean(description)


def make_meta(config, g: dict, opener, spawn, sleep) -> dict:
    """{"title", "description", "notes": [...]}: the model's, or the feed title and the first sentence if the model fails."""
    # Pattern of the whole file: try the model; on ANY expected failure append a sentence to `notes` and go on with a fallback. The user always gets a post.
    notes = []
    title = description = ""
    try:
        prompts = myassistant.load_prompts(config.ollama_prompts)
        template = myprayer.prompt_for(prompts, "gospel_post_meta")
        answer = myprayer.ask_model(config, myprayer.fill(myprayer._text(template), title=g["title"], reading=g["reading"]), opener, spawn, sleep)
        title, description = parse_meta(answer)
        if not title or not description:
            notes.append("the model's answer had no TITLE/DESCRIPTION lines: the missing one was made from the reading")
    except (myprayer.PrayerError, myassistant.AssistantError) as error:
        notes.append(f"title/description: {error}")
    title = title or g["title"]
    description = (description or first_sentence(g["reading"]))[:300]
    return {"title": title, "description": description, "notes": notes}


# ---- the post ---------------------------------------------------------------------------------------------------------

def yaml_scalar(value) -> str:
    """A value for the front matter: plain when it is safe, otherwise a double-quoted string (JSON quoting is valid YAML)."""
    # YAML reads  yes / no / on / off / null / 123  as booleans or numbers, not text. So plain text is written bare only if it is "safe" (starts with a
    # letter or digit, only letters, digits and a few signs) AND is not one of those special words; everything else is double-quoted with json.dumps
    # (JSON quoting is valid YAML). Note: bool is tested BEFORE int because in Python True is also an int.
    import json
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    text = str(value)
    if re.fullmatch(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9 ._'-]*", text) and not re.fullmatch(r"(true|false|null|yes|no|on|off|~|[0-9.]+)", text, re.IGNORECASE):
        return text
    return json.dumps(text, ensure_ascii=False)


def frontmatter(config, meta: dict, today, featured: str) -> str:
    """Build the front matter (the `---` block) of the Hugo post.

    Args:
        config: the Config (post_draft, post_author, post_language, post_weight, post_categories).
        meta: {"title", "description"} (JSON-quoted so quotes and accents are safe).
        today: a date, written as YYYY-MM-DD.
        featured: the featured image URL, or "" for none.

    Returns:
        The block from the first `---` to the last, ending with a newline.
    """
    import json
    lines = ["---",
             f"title: {json.dumps(meta['title'], ensure_ascii=False)}",
             f"date: {today:%Y-%m-%d}",
             f"draft: {yaml_scalar(config.post_draft)}",
             f"description: {json.dumps(meta['description'], ensure_ascii=False)}",
             f"author: {yaml_scalar(config.post_author)}",
             f"language: {yaml_scalar(config.post_language)}",
             f"weight: {yaml_scalar(config.post_weight)}"]
    if featured:
        lines.append(f"featured_image: {featured}")
    if config.post_categories:
        lines.append("categories:")
        lines += [f"  - {json.dumps(c, ensure_ascii=False)}" for c in config.post_categories]
    lines.append("---")
    return "\n".join(lines) + "\n"


def image_url(config, name: str) -> str:
    """Make the public address of a picture.

    Args:
        config: the Config (post_image_prefix, e.g. "/img/prayer/").
        name: the picture file name.

    Returns:
        prefix (without a trailing slash) + "/" + name.
    """
    return config.post_image_prefix.rstrip("/") + "/" + name


def build_post(config, g: dict, meta: dict, today) -> str:
    """Front matter + the prayer; the pictures have their SITE addresses (/prayer/images/NAME.jpg)."""
    # featured image = the Nth picture; min(max(n, 1), len(names)) keeps n between 1 and the number of pictures, so a wrong setting cannot crash.
    names = [Path(i).name for i in g.get("images") or []]
    featured = image_url(config, names[min(max(config.post_featured_number, 1), len(names)) - 1]) if names else ""
    body = myprayer.render(g, image_prefix=config.post_image_prefix)
    return frontmatter(config, meta, today, featured) + "\n" + body


# ---- the server -------------------------------------------------------------------------------------------------------

# A "plan" is data: a list of (what it does, the command as a list of words, what to say if it fails). Building the plan and running it are separate
# functions (the same plan-vs-do idea as mypower in chapter 11): so --dry-run prints exactly what would run, and a test can check the plan without any server.
@dataclass
class Plan:
    """The commands of an upload, in order: (what it does, command, what to say when it fails)."""
    steps: list = field(default_factory=list)


def ssh_options(config) -> list:
    """Return the ssh/scp options used for every remote command.

    Args:
        config: the Config (post_ssh_timeout).

    Returns:
        ["-o", "BatchMode=yes", "-o", "ConnectTimeout=N"]: BatchMode makes ssh fail at once instead of waiting for a password nobody can see.
    """
    # BatchMode: never wait for a password in a window that nobody sees; the key (or ssh-agent) must be set up
    # ssh may ask for a password and WAIT. Nobody sees that in a background run, so BatchMode=yes makes it fail at once instead; ConnectTimeout bounds the wait.
    return ["-o", "BatchMode=yes", "-o", f"ConnectTimeout={config.post_ssh_timeout}"]


def plan_upload(config, images: list, post: Path) -> Plan:
    """Plan the upload of pictures and post to the server (nothing is executed here).

    Args:
        config: the Config (post_remote_host, post_remote_images_dir, post_remote_post_dir, ssh timeout).
        images: local picture paths.
        post: the local post file.

    Returns:
        A `Plan` whose steps are (description, command list, error message): mkdir, copy, check, mkdir, copy, check. Remote paths are
        quoted with shlex so spaces or `;` in names cannot run anything.
    """
    host = config.post_remote_host
    img_dir, post_dir = config.post_remote_images_dir.rstrip("/"), config.post_remote_post_dir.rstrip("/")
    names = [Path(i).name for i in images]
    opts = ssh_options(config)
    plan = Plan()
    plan.steps = [
        # shlex.quote protects every path that goes to the REMOTE shell (it re-reads the text as commands): a space or `;` in a name cannot do harm.
        # `--` means "what follows is a name, not an option". `" && ".join(...)` chains the checks: the whole line succeeds only if EVERY picture is there.
        ("make sure the pictures folder exists on the server", ["ssh", *opts, host, f"mkdir -p -- {shlex.quote(img_dir)}"], f"cannot reach {host} (ssh key? `ssh {host}` must work without a password)"),
        (f"copy {len(names)} picture(s)", ["scp", *opts, "-q", "--", *[str(Path(i)) for i in images], f"{host}:{img_dir}/"], "scp of the pictures failed"),
        ("check the pictures are there", ["ssh", *opts, host, " && ".join(f"test -s {shlex.quote(img_dir + '/' + n)}" for n in names)], "the pictures are not on the server after the copy"),
        ("make sure the posts folder exists", ["ssh", *opts, host, f"mkdir -p -- {shlex.quote(post_dir)}"], "cannot create the posts folder on the server"),
        ("copy the post", ["scp", *opts, "-q", "--", str(post), f"{host}:{post_dir}/"], "scp of the post failed"),
        ("check the post is there", ["ssh", *opts, host, f"test -s {shlex.quote(post_dir + '/' + post.name)}"], "the post is not on the server after the copy"),
    ]
    return plan


def upload(plan: Plan, runner, out, dry_run: bool = False) -> None:
    """Run the plan; stop at the first failure with a message that says what to do. Pictures are always before the post."""
    for number, (what, command, hint) in enumerate(plan.steps, 1):
        shown = " ".join(shlex.quote(c) for c in command)
        if dry_run:
            print(f"  [{number}/{len(plan.steps)}] {what}\n      {shown}", file=out, flush=True)
            continue
        print(f"  [{number}/{len(plan.steps)}] {what} ...", file=out, flush=True)
        # `runner` is injected (a fake in tests). It returns an object with .returncode (0 = success) and maybe .stderr; the last 240 characters of stderr
        # are added to the message, because the END of an error text is usually the useful part.
        try:
            done = runner(command)
        except FileNotFoundError:
            raise PostError(f"{command[0]} not found: ssh and scp come with macOS") from None
        if done.returncode != 0:
            detail = " ".join((getattr(done, "stderr", "") or "").split())[-240:]
            raise PostError(f"{hint}" + (f"\n  ({command[0]} said: {detail})" if detail else "") + f"\n  command: {shown}")
