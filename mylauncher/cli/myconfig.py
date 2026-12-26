"""
myconfig.py - read and CHECK conf/myconfiguration.json.

Rule of the project: every setting lives in ONE file, conf/myconfiguration.json. Nothing is
hidden in the code. This module is the only one that opens that file; everybody else receives a
ready-made `Config` object.

"Checking" matters: if you make a typo in the JSON (a missing comma, "comand" instead of
"command"), you get a message that says WHICH setting is wrong, instead of a mysterious crash
later.

Where is the file looked for? In this order (first hit wins):
  1. the option  --config /some/file.json        (given on the command line)
  2. the environment variable  MYLAUNCHER_CONF   (handy for experiments and tests)
  3. conf/myconfiguration.json next to the cli/ folder  (the normal case)

GUIDED TOUR (for someone who is just starting to program) ------------------------------------
This file has four parts, in the order you meet them when you read from the top:

  PART 1 - constants and small "shapes"  (DEFAULT_COLORS, VALID_MODIFIERS, CommandDef, BRIEFING_DEFAULTS)
  PART 2 - the `Config` class: ONE object that holds every setting, already checked.
  PART 3 - find_config_path() and load_config(): "which file?" and "read it".
  PART 4 - parse_config(): the long function that CHECKS every section of the JSON and builds Config.

The idea in one picture:

      conf/myconfiguration.json  --json.loads-->  dict  --parse_config-->  Config (frozen)
         (text on disk)                        (plain Python)     (checked)    (read-only object)

Why so much checking? JSON is just text; Python does not know that "max_results" must be a whole
number >= 1. If we did not check here, a typo would explode far away (in the search code) with an
unreadable error. Here the message is: `setting "search.max_results" must be a whole number`.

HOW TO ADD A NEW SETTING (the recipe you will use again and again) ---------------------------
  1. Add a field to the `Config` dataclass, WITH a default:        my_thing: int = 5
  2. In parse_config(), read it with _check() and validate it:     my_thing = _check(sec.get("my_thing", 5), int, "sec.my_thing")
  3. Pass it in the `return Config(...)` at the end:               my_thing=my_thing,
  4. Add it to conf/myconfiguration.json AND defaults/myconfiguration.json (and to docs/settings.md:
     the test-suite fails if a documented key is missing - that is on purpose).
Forget step 3 and the setting is silently ignored: the value is read, checked, then thrown away.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from myactions import COMMAND_ACTIONS
from myedit import load_edit
from myexecute import DEFAULT_SHELL, DEFAULT_SOURCE, DEFAULT_TERMINAL_COMMAND, load_execute
from mynotify import METHODS as NOTIFY_METHODS
from myquicklinks import load_quicklinks
from myunlock import UnlockApp
from mysearxsearch import EXCLUDE_DEFAULT, SearxSettings
from mytor import TorSettings
import mypaths
from mytypes import ConfigError  # defined in mytypes.py; imported here so "from myconfig import ConfigError" keeps working

# ---------------------------------------------------------------------------
# PART 1 - constants and small shapes
# ---------------------------------------------------------------------------
# An UPPER_CASE name is a Python convention for "constant: do not change me while the program runs".
ENV_VAR = "MYLAUNCHER_CONF"  # name of the environment variable that can point to another config file
# The colours of the window (any #rrggbb). The names are the only ones allowed in window.colors.
DEFAULT_COLORS = {
    "background": "#1c1c1f",  # the window
    "input_background": "#26262b",  # the line where you type
    "text": "#f5f5f7",  # titles
    "muted": "#8e8e93",  # grey information (subtitles, labels)
    "selection": "#34343c",  # the highlighted row
    "command": "#ff9f0a",  # the word the launcher recognised (kill, yt, ;p ...)
}
# A "regular expression": ^ = start, # = a literal #, [0-9a-fA-F]{6} = exactly six hexadecimal
# digits, $ = end. So "#ff9f0a" matches, "ff9f0a", "#ff9f0" and "#gg0000" do not.
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
# Keys that can be held while pressing the global hotkey. A tuple (round brackets) = a list that
# cannot be changed.
VALID_MODIFIERS = ("command", "shift", "control", "option")


@dataclass(frozen=True)
class CommandDef:
    """A command written in the "commands" list of the configuration file.

    `@dataclass` writes the boring parts of a class for us (__init__, __repr__, ==). `frozen=True`
    makes the object READ-ONLY: `cmd.title = "x"` raises an error. Read-only data cannot be
    changed by accident by some distant function, which is the root of many bugs.

    Example (one entry of "commands" in the JSON)  ->  one CommandDef:
        {"id": "restart", "title": "Restart", "action": "reboot", "keywords": ["restart"], "confirm": true}
    """

    id: str
    title: str
    action: str
    keywords: tuple
    confirm: bool
    icon: str = ""  # emoji shown in the list
    description: str = ""  # grey text under/after the title


# Default values of the "briefing" section. Kept as a dict because the section is a bag of
# unrelated small options; parse_config() checks each value has the SAME TYPE as its default here.
BRIEFING_DEFAULTS = {
    "gog": "gog",
    "qmd": "qmd",
    "calendar_days": 8,
    "mail_query": "in:inbox",
    "mail_limit": 8,
    "todo_file": "$HOME/macOS/docs/assets/Todo.md",
    "max_chars": 20000,
    "save_folder": "",
}


@dataclass(frozen=True)
class Config:
    """All the settings, checked and with the right types.

    This is the ONLY object the rest of the program asks for settings. Typical use anywhere else:

        config = load_config(find_config_path())
        config.max_results        # -> 8
        config.window_width       # -> 640

    Reading guide for the fields below:
      * The first nine fields have NO default: they are REQUIRED in the JSON. Python insists that
        fields without a default come first.
      * Every other field has a default (`= value`), used when the JSON does not mention it. That is
        how a brand-new setting can be added without breaking an older configuration file.
      * Names are `section_key`: JSON  "kill": {"grace_seconds": 5}  ->  `config.kill_grace_seconds`.
      * Paths are `Path` objects, already expanded (~ -> /Users/you); lists became TUPLES.
      * The comment after each field is its meaning. docs/settings.md explains every JSON key.
    """

    path: Path  # which file they came from
    hotkey_modifiers: tuple  # ("command",)   (used by the window, app/)
    hotkey_key: str  # "d"
    app_folders: tuple  # folders searched for *.app (already expanded: ~ becomes /Users/you)
    app_exclude: tuple  # app names to hide (lower case)
    max_results: int  # how many suggestions to show
    ignore_accents: bool  # True: "cafe" finds "Café"
    fuzzy: bool  # True: letters in order also match ("sfr" finds "Safari")
    commands: tuple  # tuple of CommandDef
    window_title: str = "mylauncher"  # title of the window
    window_width: int = 640  # width in pixels
    window_font_size: int = 20  # size of the letters
    window_top_offset: int = 160  # pixels between the top of the screen and the window
    autostart_label: str = "com.mylauncher.app"  # name of the launchd agent (and of its .plist file)
    autostart_log_dir: Path = Path("~/Library/Logs/mylauncher").expanduser()  # where the app writes its log
    autostart_keep_alive: bool = True  # launchd restarts the app if it crashes
    quicklinks_path: Path = Path("quicklinks.json")  # the web searches file (relative paths: next to this file)
    quicklinks: tuple = ()  # tuple of Quicklink, read from that file by load_config
    usage_enabled: bool = True  # remember how often each item is used
    usage_file: Path = Path("~/Library/Application Support/mylauncher/usage.json").expanduser()
    usage_boost_per_use: int = 2  # score points per use...
    usage_max_boost: int = 10  # ...but never more than this (must stay below 20: a better match always wins)
    kill_word: str = "kill"  # the word that starts the "close an app" mode
    kill_grace_seconds: int = 5  # how long to wait for an app to quit by itself
    kill_auto_force: bool = False  # True: force quit without asking when it did not quit
    kill_protected: tuple = ("python",)  # app names (lower case) that kill never lists
    menubar_enabled: bool = True  # show the icon in the menu bar
    menubar_title: str = "⌘"  # the text (or emoji) of that icon
    menubar_hide_dock: bool = False  # True: no Dock icon, menu bar only
    expander_enabled: bool = False  # True when expander.folder is set (and expander.enabled is not false)
    expander_folder: Path = Path("")  # where the Espanso .yml files are (searched in all subfolders)
    expander_strip_cursor: bool = True  # remove Espanso's cursor marker $|$ from the copied text
    expander_paste: bool = True  # after copying a snippet, press Command+V in the application you came from (what Espanso did)
    expander_paste_delay_ms: int = 250
    expander_notify: bool = True  # show a macOS notification when a snippet is copied
    expander_copy_log: Path | None = Path("~/Library/Logs/mylauncher/copy.log").expanduser()  # one line per copy ("" = no log)
    expander_group_length: int = 2  # ";pclarify" belongs to the group ";p" (this many first characters)
    expander_groups: dict = field(default_factory=dict)  # {";p": ("bookmark", "🔖")} names/icons of the groups
    hotkey_swallow: bool = True  # True: the application in front does not receive the hotkey
    run_word: str = "run"  # the word that lists all the applications
    max_browse_results: int = 100  # how many rows "run", "kill" and ";" lists may have (the window scrolls)
    window_font: str = "Helvetica Neue"
    window_style: str = "borderless"  # "borderless": no title bar buttons; "standard": a normal window
    window_colors: dict = field(default_factory=lambda: dict(DEFAULT_COLORS))
    help_word: str = "help"  # the word that opens the help topics
    help_aliases_file: Path = Path("~/.zsh_aliases").expanduser()  # comments above each alias are read from here
    help_functions_file: Path = Path("~/.zsh_functions").expanduser()
    help_aerospace_config: Path = Path("~/.config/aerospace/aerospace.toml").expanduser()
    help_skills_folder: Path = Path("~/macOS/claude/skills").expanduser()
    help_script: Path = Path("~/macOS/scripts/help.sh").expanduser()  # holds the sec_<name>() cheat sheets
    help_scripts_folder: Path = Path("~/macOS/scripts").expanduser()
    help_cache_seconds: int = 600  # how long the slow answers (aliases, system) are remembered; 0 = never
    help_cache_file: Path = Path("~/Library/Application Support/mylauncher/help-cache.json").expanduser()
    edit_word: str = "edit"  # the word that lists the files of edit.json
    edit_path: Path = Path("edit.json")  # relative paths: next to myconfiguration.json
    edit_entries: tuple = ()  # tuple of EditEntry, read from that file by load_config
    edit_editor: tuple = ("open", "-a", "Visual Studio Code", "{path}")  # {path} is replaced by the file
    edit_workspace: str = "C"  # Step 20.50: before opening the editor, go to this AeroSpace workspace ("" = stay where you are)
    execute_word: str = "execute"
    execute_path: Path = Path("execute.json")
    execute_entries: tuple = ()  # tuple of ExecEntry
    execute_shell: tuple = DEFAULT_SHELL  # runs "<shell> <script>"
    execute_source: tuple = DEFAULT_SOURCE  # files loaded before every command (your zsh functions)
    execute_terminal: bool = False  # default for entries that do not say "terminal": true/false
    execute_terminal_command: tuple = DEFAULT_TERMINAL_COMMAND  # {command} is replaced by the script
    execute_log_dir: Path = Path("~/Library/Logs/mylauncher/execute").expanduser()
    execute_notify: bool = True  # background commands: a notification says how they ended
    favorites_word: str = "favorites"  # Step 20.17: your short list of commands, same format and same behaviour as `execute`
    favorites_path: Path = Path("favorites.json")
    favorites_entries: tuple = ()  # tuple of ExecEntry (parse_execute: the same checks as execute.json)
    quotes_fortunes: Path = Path("~/macOS/docs/assets/fortunes").expanduser()  # Step 20.51: your quotes (fortunes format); `ml quotes add` appends here
    quotes_site_folder: Path | None = Path("/Volumes/MacDatosMaster/justtothepoint/content")  # quotes already in these articles are never proposed (None = no check)
    quotes_count: int = 3
    quotes_topic: str = "auto"
    myollama_document: Path = Path("~/macOS/docs/Temporal/document.md")  # Step 20.49: `ml myollama TRIGGER`: the text that an Espanso prompt is applied to
    myollama_files: tuple = ("prompt.yml", "prompt2.yml")  # the Espanso files (in expander.folder, any subfolder) whose triggers are prompts
    myollama_response: Path = Path("~/macOS/docs/Temporal/document.md")  # Step 20.58: the answer of Ollama is saved here, in the document, so you can iterate (before: ~/documentResponse.txt)
    myollama_model: str = ""  # "" = ollama.model
    myollama_num_ctx: int = 0  # 0 = leave Ollama's default; a long document may need 8192 or more
    shortcuts_path: Path = Path("shortcuts.json")  # Step 20.48: the shortcuts window (ml shortcuts): sections -> shortcut + description_action
    shortcuts_columns: int = 0  # 0 = as many columns as fit the screen
    shortcuts_screen_percent: int = 94  # the window covers this much of the screen (50..100)
    shortcuts_float: bool = True  # Step 20.50: ask AeroSpace to make the shortcuts window a FLOATING window (no change to aerospace.toml needed)
    shortcuts_workspace_apps: tuple = (("T", "Ghostty"), ("O", "Obsidian"), ("Z", "Zen"), ("C", "VSCode"), ("D", "Deskflow"), ("F", "Finder"),
                                       ("G", "Gemini"), ("S", "Safari"), ("V", "OpenClaw"))  # Step 20.50: which app lives in which workspace (only for the words in the window)
    docker_word: str = "docker"  # Step 20.20: Docker commands (docker searx start / stop...), same format and behaviour as `execute`
    docker_path: Path = Path("docker.json")
    docker_entries: tuple = ()  # tuple of ExecEntry
    paths: dict = field(default_factory=dict)  # Step 20.23: the finished folders of the section "paths" (see mypaths.py)
    tor: TorSettings = TorSettings()  # Step 20.22: `ml tor start|stop|monitoring` / `docker tor ...`
    searx: SearxSettings = SearxSettings()  # Step 20.21: `ml searx QUESTION` / `docker search_searx QUESTION`
    unlock_apps: tuple = ()  # Step 20.20: tuple of myunlock.UnlockApp (app + the Keychain secret that opens it)
    unlock_keepassxc_program: str = "/Applications/KeePassXC.app/Contents/MacOS/keepassxc"
    secret_word: str = "secret"  # lists the secrets (values hidden)
    secret_edit_word: str = "keep_secret"  # opens the secret file in the editor
    secret_file: Path = Path("~/.config/mylauncher/secrets.env").expanduser()  # outside the repository!
    secret_clear_seconds: int = 30  # the clipboard is emptied this long after copying a secret (0 = never)
    secret_service: str = "justtothepoint-toolkit"  # Keychain service name (the one openrouter.py --set-key uses)
    secret_input_echo: str = "hidden"  # ml secret-set: "hidden" (nothing shown), "asterisks" (*****) or "visible" (the characters)
    secret_notify_value: bool = True  # the notification after copying a secret shows the value
    emoji_favorites_file: Path = Path("~/.config/mylauncher/emoji-favorites.json").expanduser()  # your favorite emoji (the category my_favorites)
    emoji_paste: bool = True  # after copying an emoji, press Command+V where you were typing
    secret_reveal: int = 4  # how many last characters of a value stay visible in the list (0 = none)
    aerospace_enabled: bool = False  # is AeroSpace on this Mac? then opening an app also goes to its workspace
    aerospace_command: str = "aerospace"
    aerospace_config: Path = Path("~/.config/aerospace/aerospace.toml").expanduser()
    aerospace_workspaces: tuple = ()  # (("Visual Studio Code", "C"), ...)
    screenshot_dir: str = "auto"
    screenshot_clipboard: bool = False
    screenshot_delay: int = 1
    ollama_command: str = "ollama"
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3.8:27b"
    ollama_vision_model: str = ""  # describe_image: "" = the same model
    ollama_readme: str = "README.md"  # image tools: the file in the scanned folder where the descriptions are kept
    ollama_cache: str = "~/Library/Caches/mylauncher/image-captions.json"  # find_image: what the model saw in each picture
    ollama_think: object = None  # True / False / None (None = do not send the option)
    ollama_keep_alive: str = ""  # e.g. "10m": how long the model stays in memory
    ollama_timeout: int = 600
    ollama_autostart: bool = True
    ollama_prompts: Path = Path("prompts.json")  # relative paths: next to myconfiguration.json
    # explain_openrouter / deep_study_openrouter / describe_image_openrouter (Step 20.45, see myopenrouter.py and docs/llm.md)
    openrouter_model: str = "openrouter/free"  # "openrouter/free" = OpenRouter picks a free model that fits the request (also for pictures)
    openrouter_vision_model: str = ""  # describe_image_openrouter: "" = the same model
    openrouter_timeout: int = 300
    openrouter_max_tokens: int = 0  # 0 = the model's own default
    openrouter_temperature: object = 0.7  # 0 ... 2, or None = do not send it
    openrouter_retries: int = 2  # a busy free model is asked again this many times
    openrouter_keychain_service: str = "justtothepoint-toolkit"
    openrouter_keychain_user: str = "OPENROUTER_API_KEY"
    openrouter_prompts: Path = Path("prompts.json")  # default: the SAME file as ollama.prompts_file
    timer_folder: str = "~/.config/mylauncher/timers"  # one small file per running timer (the window counts down from them)
    images_folder: str = ""  # copy_image_topic: where to look when you type only the topic
    images_destination: str = ""  # copy_image_topic: where to copy to when you type only the topic
    briefing: dict = field(default_factory=lambda: dict(BRIEFING_DEFAULTS))
    timer_sound: str = "/System/Library/Sounds/Hero.aiff"
    timer_repeat: int = 4
    timer_volume: float = 3.0
    timer_speak: str = "Time is up"
    timer_system_volume: int = 0
    timer_big_clock: bool = True
    timer_confetti: bool = True
    timer_big_clock_seconds: int = 30
    gospel_feed_url: str = "https://rss.evangelizo.org/rss/v2/evangelizo_rss-am.xml"
    gospel_timeout: int = 20
    gospel_image_count: int = 2
    gospel_image_folder: str = "~/Pictures/daily-gospel"
    gospel_opening_prayers: Path = Path("opening_prayers.md")
    gospel_closing_prayers: Path = Path("closing_prayers.md")
    gospel_image_format: str = "jpg"
    gospel_image_quality: int = 95
    facebook_mode: str = "persistent"
    facebook_profile: str = "~/playwright-fb-profile"
    facebook_channel: str = "chrome"
    facebook_cdp_port: int = 9222
    facebook_url: str = "https://www.facebook.com"
    post_author: str = "Máximo Núñez Alarcón"
    post_language: str = "en"
    post_weight: int = 1
    post_categories: tuple = ("spirituality", "prayer")
    post_draft: bool = False
    post_featured_number: int = 1
    post_image_prefix: str = "/prayer/images"
    post_remote_host: str = "myserver"
    post_remote_images_dir: str = "/mnt/data/justtothepoint/static/prayer/images/"
    post_remote_post_dir: str = "/mnt/data/justtothepoint/content/prayer/"
    post_ssh_timeout: int = 15
    gospel_sources: tuple = ()  # ((title, url), ...) shown in the last line of the prayer; empty = the built-in three
    create_image_backend: str = "mflux"
    create_image_mflux_command: str = "~/macOS/myPython/.venv/bin/mflux-generate-flux2"
    create_image_mflux_args: tuple = ("--model", "flux2-klein-base-9b", "--quantize", "8", "--low-ram", "--steps", "50", "--guidance", "3.5", "--width", "1920", "--height", "1088")
    create_image_crop_size: str = "1920x1080"
    create_image_ollama_model: str = "x/z-image-turbo"
    create_image_openrouter_model: str = "bytedance-seed/seedream-4.5"
    create_image_folder: str = "~/macOS/docs/Temporal/images"  # Step 20.65: was Temporal/images
    shrink_images_backup: str = "~/macOS/docs/Temporal/originals"  # Step 20.66: `ml shrink-images --apply` copies the originals here first
    check_website_report: str = "~/macOS/docs/Temporal/check-website.md"  # Step 20.65: where `ml check-website` writes its report (was Temporal/check-website.md)
    create_image_timeout: int = 180
    create_image_open_after: bool = True
    create_image_keychain_service: str = "justtothepoint-toolkit"
    create_image_keychain_user: str = "OPENROUTER_API_KEY"
    news_feeds_file: Path = Path("feeds.json")
    news_default: str = "news"
    news_cache_minutes: int = 15
    news_days: int = 7
    news_timeout: int = 8
    news_cache_folder: str = "~/Library/Caches/mylauncher"
    weather_location: str = ""
    weather_format: str = "%c+%t"
    weather_timeout: int = 6
    power_force: bool = True
    power_grace: int = 8
    power_lock: Path | None = Path("~/Library/Application Support/mylauncher/power.lock").expanduser()
    notify_method: str = "auto"  # auto, osascript, terminal-notifier, none
    toast: bool = False  # OFF by default (step 9f): an extra Cocoa window; the macOS notification is the reliable message. The launcher's own little message after an action (works without any macOS permission)
    toast_seconds: float = 2.0
    browser_command: tuple = ()  # how to open a web address, with {url}; empty = the macOS default (open)


# --------------------------------------------------------------------------- #
# Finding and reading the file                                                #
# --------------------------------------------------------------------------- #


def find_config_path(explicit: str | None = None, environ: dict | None = None) -> Path:
    """Decide which file to read (see the three rules in the module docstring).

    `explicit` is what came from --config (or None). `environ` is normally the real environment;
    the tests pass a small fake dict instead, so they never depend on the machine they run on.
    This "give the function what it needs as a parameter" habit is called dependency injection
    and you will see it in every module of this project.
    """
    environ = os.environ if environ is None else environ
    if explicit:
        return Path(explicit).expanduser()
    if environ.get(ENV_VAR):
        return Path(environ[ENV_VAR]).expanduser()
    # __file__ is this file (cli/myconfig.py); .parent is cli/; .parent again is mylauncher/
    return Path(__file__).resolve().parent.parent / "conf" / "myconfiguration.json"


def load_config(path: Path) -> Config:
    """Read the JSON file, check every setting and return a Config. Raises ConfigError."""
    # Step 1: read the text. Step 2: turn text into Python data (json.loads). Step 3: check it.
    # Every failure becomes a ConfigError with a human sentence; the caller prints it, no traceback.
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError(f"configuration file not found: {path}") from None
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        # JSON is strict: no comments, no trailing commas. The line number helps a lot.
        raise ConfigError(f"{path} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}") from None
    # Step 20.23: {mylauncher} and {paths.NAME} are replaced in every text of the file BEFORE the checking, so the rest of the program only ever sees real paths.
    paths = mypaths.resolve(data.get("paths", {}) if isinstance(data, dict) else {})
    if isinstance(data, dict):
        data = mypaths.expand_tree(data, paths, skip=("paths",))
        data["paths"] = paths
    config = parse_config(data, path)  # PART 4: all the checking happens in here
    # The quicklinks live in their own file (conf/quicklinks.json); the keyword of the "kill" mode is reserved.
    reserved = (config.kill_word, config.run_word, config.help_word, config.edit_word, config.execute_word, config.favorites_word, config.docker_word, config.secret_word, config.secret_edit_word, "emoji")
    links = load_quicklinks(config.quicklinks_path, reserved=reserved)
    # `replace` builds a COPY of the frozen Config with some fields changed (we cannot assign to it).
    return replace(
        config, quicklinks=links, edit_entries=load_edit(config.edit_path, paths), execute_entries=load_execute(config.execute_path, paths),
        favorites_entries=load_execute(config.favorites_path, paths), docker_entries=load_execute(config.docker_path, paths), paths=paths,
    )


# --------------------------------------------------------------------------- #
# Checking the content                                                        #
# --------------------------------------------------------------------------- #


def _section(data: dict, name: str) -> dict:
    """The REQUIRED sections (hotkey, apps, search): return data[name] or fail with a clear message.

    The optional sections use `data.get("name", {})` instead: missing -> an empty dict -> defaults.
    """
    value = data.get(name)
    if not isinstance(value, dict):
        raise ConfigError(f'setting "{name}" must be an object {{ ... }}')
    return value


def _check(value, kind: type, where: str):
    """Return `value` if it has the right type, otherwise raise a clear error."""
    # bool is a kind of int in Python, so True would pass as a number: reject that explicitly.
    if kind is int and isinstance(value, bool):
        raise ConfigError(f'setting "{where}" must be a number')
    if not isinstance(value, kind):
        names = {str: "text", int: "a whole number", bool: "true or false", list: "a list [ ... ]"}
        raise ConfigError(f'setting "{where}" must be {names.get(kind, kind.__name__)}')
    return value


# NOTE on the pattern used 150 times below:  _check(section.get("key", DEFAULT), TYPE, "section.key")
#   - section.get("key", DEFAULT)  -> the value in the file, or DEFAULT when the key is missing
#   - TYPE                          -> str, int, bool, list or dict
#   - "section.key"                 -> the text used in the error message, so you know what to fix
# `where` is that text in all the helpers.


def _text_list(value, where: str) -> tuple:
    """A JSON list of texts -> a tuple of texts."""
    items = _check(value, list, where)
    for number, entry in enumerate(items):
        _check(entry, str, f"{where}[{number}]")
    return tuple(items)


def parse_unlock_apps(items) -> tuple:
    """unlock.apps: a list of {"app", "key", "database"?, "wait"?, "mode"?, "clear_after"?} -> a tuple of UnlockApp (Step 20.20). A function of its own so that its
    variables (app, key...) cannot collide with the ones of parse_config, which is long."""
    found = []
    for number, raw in enumerate(_check(items, list, "unlock.apps")):
        where = f"unlock.apps[{number}]"
        _check(raw, dict, where)
        app = _check(raw.get("app", ""), str, f"{where}.app").strip()
        key = _check(raw.get("key", ""), str, f"{where}.key").strip()
        if not app:
            raise ConfigError(f'setting "{where}.app" must be the name of the app, for example "keepassxc" or "Passwords"')
        if not key:
            raise ConfigError(f'setting "{where}.key" must be the NAME of a secret in the Keychain, for example "keypasswd" (see: ml secret)')
        database = _check(raw.get("database", ""), str, f"{where}.database").strip()
        if app.lower() == "keepassxc" and not database:
            raise ConfigError(f'setting "{where}.database" is needed for keepassxc: the path of your .kdbx file')
        wait = raw.get("wait", 2.0)
        if isinstance(wait, bool) or not isinstance(wait, (int, float)) or not 0 <= wait <= 60:
            raise ConfigError(f'setting "{where}.wait" must be a number of seconds between 0 and 60')
        mode = _check(raw.get("mode", "clipboard"), str, f"{where}.mode").strip().lower()
        if mode not in ("clipboard", "type"):
            raise ConfigError(f'setting "{where}.mode" must be "clipboard" (copy the password, you paste it) or "type" (AppleScript types it)')
        clear_after = raw.get("clear_after", 30)
        if isinstance(clear_after, bool) or not isinstance(clear_after, int) or not 0 <= clear_after <= 600:
            raise ConfigError(f'setting "{where}.clear_after" must be a whole number of seconds between 0 and 600 (0 = never empty the clipboard)')
        if any(other.app.lower() == app.lower() for other in found):
            raise ConfigError(f'setting "{where}.app": {app!r} is listed twice')
        found.append(UnlockApp(app=app, key=key, database=database, wait=float(wait), mode=mode, clear_after=clear_after))
    return tuple(found)


def parse_searx(section) -> SearxSettings:
    """The "searx" section (Step 20.21) -> SearxSettings. A function of its own, like parse_unlock_apps."""
    _check(section, dict, "searx")
    url = _check(section.get("url", "http://localhost:8080"), str, "searx.url").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise ConfigError('setting "searx.url" must start with http:// or https://, for example "http://localhost:8080"')

    def number(name, default, low, high, whole=False):
        """Read one numeric setting of the section `searx`.

        Args:
            name: the key. default: used when absent. low, high: allowed range. whole: True = must be a whole number.

        Returns:
            int if `whole`, else float.

        Raises:
            ConfigError: not a number (booleans are refused), outside the range, or not whole when required.
        """
        value = section.get(name, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high or (whole and int(value) != value):
            raise ConfigError(f'setting "searx.{name}" must be {"a whole number" if whole else "a number"} between {low} and {high}')
        return int(value) if whole else float(value)

    exclude = _check(section.get("exclude", list(EXCLUDE_DEFAULT)), list, "searx.exclude")
    if not all(isinstance(d, str) and d.strip() for d in exclude):
        raise ConfigError('setting "searx.exclude" must be a list of site names, for example ["youtube.com", "facebook.com"]')
    return SearxSettings(
        url=url, results=number("results", 8, 1, 50, True), timeout=number("timeout", 30, 1, 300),
        exclude=tuple(d.strip().lower().lstrip(".") for d in exclude), wait_seconds=number("wait_seconds", 30, 1, 3600),
        max_denials=number("max_denials", 4, 1, 10, True), browser=_check(section.get("browser", "Zen"), str, "searx.browser").strip())


def parse_tor(section) -> TorSettings:
    """The "tor" section (Step 20.22) -> TorSettings. Every key is optional; a wrong value names the setting."""
    _check(section, dict, "tor")
    compose_file = _check(section.get("compose_file", ""), str, "tor.compose_file").strip()

    def number(name, default, low, high, whole=False):
        """Read one numeric setting of the section `tor` (same rules as the `number` of the section `searx`).

        Returns:
            int if `whole`, else float.

        Raises:
            ConfigError: wrong type or outside [low, high].
        """
        value = section.get(name, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high or (whole and int(value) != value):
            raise ConfigError(f'setting "tor.{name}" must be {"a whole number" if whole else "a number"} between {low} and {high}')
        return int(value) if whole else float(value)

    urls = _check(section.get("monitor_urls", list(TorSettings.monitor_urls)), list, "tor.monitor_urls")
    if not urls or not all(isinstance(u, str) and u.startswith(("http://", "https://")) for u in urls):
        raise ConfigError('setting "tor.monitor_urls" must be a list of addresses that start with http:// or https://, for example ["https://justtothepoint.com"]')
    check = _check(section.get("ip_check_url", TorSettings.ip_check_url), str, "tor.ip_check_url").strip()
    if not check.startswith(("http://", "https://")):
        raise ConfigError('setting "tor.ip_check_url" must start with http:// or https://')
    return TorSettings(compose_file=compose_file, port=number("port", 9050, 1, 65535, True), monitor_urls=tuple(u.strip() for u in urls), ip_check_url=check,
                       timeout=number("timeout", 30, 1, 300), start_wait=number("start_wait", 90, 5, 900), docker_wait=number("docker_wait", 240, 10, 1800))


def parse_config(data, path: Path) -> Config:
    """Turn the dictionary read from JSON into a checked Config.

    Read it as a long form with many boxes. For each section of the JSON we (1) fetch the section,
    (2) check each value's type, (3) check its meaning (range, allowed words, ...), (4) keep it in
    a local variable. At the very end `return Config(...)` puts all the variables in one object.
    The function is long on purpose: it is boring, linear, and easy to follow with your finger.
    """
    if not isinstance(data, dict):
        raise ConfigError("the configuration must be a JSON object { ... }")

    # ---- hotkey -------------------------------------------------------------
    # Example JSON:  "hotkey": {"modifiers": ["option"], "key": "d", "swallow": true}
    # `m.lower() for m in ...` is a generator expression: lower-case every modifier ("Option" -> "option").
    hotkey = _section(data, "hotkey")
    modifiers = tuple(m.lower() for m in _text_list(hotkey.get("modifiers"), "hotkey.modifiers"))
    for modifier in modifiers:
        if modifier not in VALID_MODIFIERS:
            raise ConfigError(f'hotkey.modifiers: "{modifier}" is not valid; use {", ".join(VALID_MODIFIERS)}')
    key = _check(hotkey.get("key"), str, "hotkey.key").lower()
    if len(key) != 1:
        raise ConfigError('hotkey.key must be ONE character, for example "d"')

    hotkey_swallow = _check(hotkey.get("swallow", True), bool, "hotkey.swallow")

    # ---- apps ---------------------------------------------------------------
    # "folders" are where .app bundles live. Path(f).expanduser() turns "~/Applications" into
    # "/Users/you/Applications" (Python does NOT expand ~ by itself).
    apps = _section(data, "apps")
    run_word = _check(apps.get("word", "run"), str, "apps.word").lower()
    if not run_word or len(run_word.split()) != 1:
        raise ConfigError('apps.word must be ONE word, for example "run"')
    folders = tuple(Path(f).expanduser() for f in _text_list(apps.get("folders"), "apps.folders"))
    exclude = tuple(name.lower() for name in _text_list(apps.get("exclude", []), "apps.exclude"))

    # ---- search -------------------------------------------------------------
    search = _section(data, "search")
    max_results = _check(search.get("max_results"), int, "search.max_results")
    if max_results < 1:
        raise ConfigError('search.max_results must be at least 1')
    ignore_accents = _check(search.get("ignore_accents"), bool, "search.ignore_accents")
    fuzzy = _check(search.get("fuzzy"), bool, "search.fuzzy")
    max_browse = _check(search.get("max_browse_results", 100), int, "search.max_browse_results")
    if max_browse < 1:
        raise ConfigError("search.max_browse_results must be at least 1")

    # ---- commands -----------------------------------------------------------
    # Each entry must have a unique id and an `action` that exists in COMMAND_ACTIONS (myactions.py).
    # That is the link between the JSON ("action": "lock_screen") and the Python function that runs.
    raw_commands = _check(data.get("commands"), list, "commands")
    commands, seen = [], set()
    for number, entry in enumerate(raw_commands):
        where = f"commands[{number}]"
        _check(entry, dict, where)
        command_id = _check(entry.get("id"), str, f"{where}.id")
        if command_id in seen:
            raise ConfigError(f'{where}.id: "{command_id}" is used twice; every id must be unique')
        seen.add(command_id)
        action = _check(entry.get("action"), str, f"{where}.action")
        if action not in COMMAND_ACTIONS:
            raise ConfigError(f'{where}.action: "{action}" is unknown; use one of: {", ".join(COMMAND_ACTIONS)}')
        commands.append(
            CommandDef(
                id=command_id,
                title=_check(entry.get("title"), str, f"{where}.title"),
                action=action,
                keywords=_text_list(entry.get("keywords", []), f"{where}.keywords"),
                confirm=_check(entry.get("confirm", False), bool, f"{where}.confirm"),
                icon=_check(entry.get("icon", ""), str, f"{where}.icon").strip(),
                description=_check(entry.get("description", ""), str, f"{where}.description").strip(),
            )
        )

    # ---- the "optional" sections from here on ---------------------------------
    # (aerospace, power, ollama, timer, images, briefing, create_image, gospel, facebook, post, news,
    # weather, screenshot). They all follow the same pattern: missing section -> {} -> defaults.
    # Each block is independent: you can read any one of them alone, in any order.
    aero = _check(data.get("aerospace", {}), dict, "aerospace")
    aero_enabled = _check(aero.get("enabled", False), bool, "aerospace.enabled")
    aero_command = _check(aero.get("command", "aerospace"), str, "aerospace.command").strip() or "aerospace"
    aero_config = Path(_check(aero.get("config", ""), str, "aerospace.config").strip() or _check(data.get("help", {}), dict, "help").get("aerospace_config", "~/.config/aerospace/aerospace.toml")).expanduser()
    raw_workspaces = _check(aero.get("workspaces", {}), dict, "aerospace.workspaces")
    aero_workspaces = tuple((str(app), _check(ws, str, f"aerospace.workspaces.{app}").strip()) for app, ws in raw_workspaces.items())
    power = _check(data.get("power", {}), dict, "power")
    power_force = _check(power.get("force", True), bool, "power.force")
    power_grace = _check(power.get("grace_seconds", 8), int, "power.grace_seconds")
    if not 0 <= power_grace <= 60:
        raise ConfigError("power.grace_seconds must be between 0 and 60")
    lock_text = _check(power.get("lock_file", "~/Library/Application Support/mylauncher/power.lock"), str, "power.lock_file")
    power_lock = Path(lock_text).expanduser() if lock_text.strip() else None
    ollama_section = _check(data.get("ollama", {}), dict, "ollama")
    ollama_model = _check(ollama_section.get("model", "qwen3.8:27b"), str, "ollama.model").strip()
    if not ollama_model:
        raise ConfigError('ollama.model must be a model name, for example "qwen3.8:27b"')
    ollama_vision = _check(ollama_section.get("vision_model", ""), str, "ollama.vision_model").strip()
    ollama_host = _check(ollama_section.get("host", "http://127.0.0.1:11434"), str, "ollama.host").strip()
    if not ollama_host.startswith(("http://", "https://")):
        raise ConfigError('ollama.host must start with http://, for example "http://127.0.0.1:11434"')
    ollama_think = ollama_section.get("think", False)
    if ollama_think is not None and not isinstance(ollama_think, bool):
        raise ConfigError("ollama.think must be true, false or null")
    ollama_timeout = _check(ollama_section.get("timeout_seconds", 600), int, "ollama.timeout_seconds")
    if ollama_timeout < 5:
        raise ConfigError("ollama.timeout_seconds must be at least 5")
    ollama_prompts = Path(_check(ollama_section.get("prompts_file", "prompts.json"), str, "ollama.prompts_file")).expanduser()
    if not ollama_prompts.is_absolute():
        ollama_prompts = Path(path).parent / ollama_prompts
    or_section = _check(data.get("openrouter", {}), dict, "openrouter")
    or_model = _check(or_section.get("model", "openrouter/free"), str, "openrouter.model").strip()
    if not or_model:
        raise ConfigError('openrouter.model must be a model id, for example "openrouter/free"')
    or_timeout = _check(or_section.get("timeout_seconds", 300), int, "openrouter.timeout_seconds")
    if or_timeout < 5:
        raise ConfigError("openrouter.timeout_seconds must be at least 5")
    or_max_tokens = _check(or_section.get("max_tokens", 0), int, "openrouter.max_tokens")
    if or_max_tokens < 0:
        raise ConfigError("openrouter.max_tokens must be 0 (the model's default) or more")
    or_temperature = or_section.get("temperature", 0.7)
    if or_temperature is not None and (isinstance(or_temperature, bool) or not isinstance(or_temperature, (int, float)) or not 0 <= or_temperature <= 2):
        raise ConfigError("openrouter.temperature must be a number between 0 and 2 (or null to leave it to the model)")
    or_retries = _check(or_section.get("retries", 2), int, "openrouter.retries")
    if not 0 <= or_retries <= 10:
        raise ConfigError("openrouter.retries must be between 0 and 10")
    or_prompts_name = _check(or_section.get("prompts_file", ""), str, "openrouter.prompts_file").strip()
    or_prompts = Path(or_prompts_name).expanduser() if or_prompts_name else ollama_prompts  # "" = the same file as ollama.prompts_file
    if or_prompts_name and not or_prompts.is_absolute():
        or_prompts = Path(path).parent / or_prompts
    ollama_readme = _check(ollama_section.get("readme_file", "README.md"), str, "ollama.readme_file").strip() or "README.md"
    if "/" in ollama_readme:
        raise ConfigError("ollama.readme_file is a file NAME (README.md), not a path: it lives in the folder that is scanned")
    ollama_cache = _check(ollama_section.get("cache_file", "~/Library/Caches/mylauncher/image-captions.json"), str, "ollama.cache_file").strip()
    timer_section = _check(data.get("timer", {}), dict, "timer")
    timer_folder = _check(timer_section.get("folder", "~/.config/mylauncher/timers"), str, "timer.folder").strip() or "~/.config/mylauncher/timers"
    images_section = _check(data.get("images", {}), dict, "images")
    images_folder = _check(images_section.get("folder", ""), str, "images.folder").strip()
    images_destination = _check(images_section.get("destination", ""), str, "images.destination").strip()
    briefing_section = _check(data.get("briefing", {}), dict, "briefing")
    briefing = dict(BRIEFING_DEFAULTS)
    for b_name, b_default in BRIEFING_DEFAULTS.items():  # (b_ names: `key` is the hotkey's, used further down)
        briefing[b_name] = _check(briefing_section.get(b_name, b_default), type(b_default), f"briefing.{b_name}")
    if not 0 <= briefing["calendar_days"] <= 60 or not 0 <= briefing["mail_limit"] <= 100:
        raise ConfigError("briefing.calendar_days must be 0-60 and briefing.mail_limit 0-100 (0 = leave that source out)")
    timer_sound = _check(timer_section.get("sound", "/System/Library/Sounds/Hero.aiff"), str, "timer.sound").strip()
    timer_repeat = _check(timer_section.get("repeat", 4), int, "timer.repeat")
    if not 0 <= timer_repeat <= 20:
        raise ConfigError("timer.repeat must be between 0 and 20")
    timer_volume = timer_section.get("volume", 3.0)
    if isinstance(timer_volume, bool) or not isinstance(timer_volume, (int, float)) or not 0 < timer_volume <= 20:
        raise ConfigError("timer.volume must be a number above 0 and up to 20 (1 = as recorded)")
    timer_speak = _check(timer_section.get("speak", "Time is up"), str, "timer.speak")
    timer_system_volume = _check(timer_section.get("system_volume", 0), int, "timer.system_volume")
    if not 0 <= timer_system_volume <= 100:
        raise ConfigError("timer.system_volume must be 0 (do not touch) to 100")
    timer_big_clock = _check(timer_section.get("big_clock", True), bool, "timer.big_clock")
    timer_confetti = _check(timer_section.get("confetti", True), bool, "timer.confetti")
    timer_big_clock_seconds = _check(timer_section.get("big_clock_seconds", 30), int, "timer.big_clock_seconds")
    if timer_big_clock_seconds < 1:
        raise ConfigError("timer.big_clock_seconds must be 1 or more (the big clock appears when this many seconds are left)")
    ci = _check(data.get("create_image", {}), dict, "create_image")
    ci_backend = _check(ci.get("backend", "mflux"), str, "create_image.backend").strip().lower()
    if ci_backend not in ("mflux", "ollama", "openrouter"):
        raise ConfigError("create_image.backend must be \"mflux\" (local, free), \"ollama\" or \"openrouter\" (paid)")
    _crop = _check(ci.get("crop_size", "1920x1080"), str, "create_image.crop_size").strip().lower()
    if _crop and not re.fullmatch(r"\d{2,5}x\d{2,5}", _crop):
        raise ConfigError("create_image.crop_size is WIDTHxHEIGHT, for example 1920x1080 (empty = no cut)")
    ci_args = ci.get("mflux_args", ["--model", "flux2-klein-base-9b", "--quantize", "8", "--low-ram", "--steps", "50", "--guidance", "3.5", "--width", "1920", "--height", "1088"])
    if not isinstance(ci_args, list) or not all(isinstance(a, (str, int, float)) and not isinstance(a, bool) for a in ci_args):
        raise ConfigError("create_image.mflux_args must be a list of words, e.g. [\"--steps\", \"9\"]")
    ci_timeout = _check(ci.get("timeout_seconds", 180), int, "create_image.timeout_seconds")
    if ci_timeout < 5:
        raise ConfigError("create_image.timeout_seconds must be 5 or more")
    gs = _check(data.get("gospel", {}), dict, "gospel")
    gospel_url = _check(gs.get("feed_url", "https://rss.evangelizo.org/rss/v2/evangelizo_rss-am.xml"), str, "gospel.feed_url").strip()
    if not gospel_url.startswith(("http://", "https://")):
        raise ConfigError("gospel.feed_url must be an http(s) address")
    gospel_timeout = _check(gs.get("timeout_seconds", 20), int, "gospel.timeout_seconds")
    gospel_count = _check(gs.get("image_count", 2), int, "gospel.image_count")
    if gospel_timeout < 1 or not 1 <= gospel_count <= 12:
        raise ConfigError("gospel: timeout_seconds >= 1 and image_count between 1 and 12")
    def _beside(value, label):  # a file next to the configuration unless it is an absolute path
        """Resolve a file named in the settings.

        Args:
            value: the text in the JSON. label: its setting name for error messages.

        Returns:
            The path with "~" expanded; a relative path means "next to myconfiguration.json".

        Raises:
            ConfigError: the value is not text.
        """
        file = Path(_check(value, str, label)).expanduser()
        return file if file.is_absolute() else Path(path).parent / file
    gospel_image_format = _check(gs.get("image_format", "jpg"), str, "gospel.image_format").strip().lower().lstrip(".")
    gospel_image_quality = _check(gs.get("image_quality", 95), int, "gospel.image_quality")
    gospel_sources_raw = gs.get("sources", [])
    if not isinstance(gospel_sources_raw, list) or not all(isinstance(x, dict) and isinstance(x.get("title"), str) and str(x.get("url", "")).startswith(("http://", "https://")) for x in gospel_sources_raw):
        raise ConfigError('gospel.sources must be a list like [{"title": "Pray As You Go", "url": "https://prayasyougo.org/"}]')
    fb = _check(data.get("facebook", {}), dict, "facebook")
    fb_mode = _check(fb.get("mode", "persistent"), str, "facebook.mode").strip().lower()
    fb_port = _check(fb.get("cdp_port", 9222), int, "facebook.cdp_port")
    if fb_mode not in ("persistent", "cdp") or not 1024 <= fb_port <= 65535:
        raise ConfigError('facebook.mode is "persistent" or "cdp"; facebook.cdp_port is a port number (9222)')
    ps = _check(data.get("post", {}), dict, "post")
    post_categories = ps.get("categories", ["spirituality", "prayer"])
    if not isinstance(post_categories, list) or not all(isinstance(c, str) and c.strip() for c in post_categories):
        raise ConfigError('post.categories must be a list of words, like ["spirituality", "prayer"]')
    post_weight = _check(ps.get("weight", 1), int, "post.weight")
    post_featured = _check(ps.get("featured_image_number", 1), int, "post.featured_image_number")
    post_timeout = _check(ps.get("ssh_timeout_seconds", 15), int, "post.ssh_timeout_seconds")
    post_prefix = _check(ps.get("image_url_prefix", "/prayer/images"), str, "post.image_url_prefix").strip()
    post_host = _check(ps.get("remote_host", "myserver"), str, "post.remote_host").strip()
    if post_featured < 1 or post_timeout < 1:
        raise ConfigError("post.featured_image_number and post.ssh_timeout_seconds must be 1 or more")
    if not post_host or post_host.startswith("-") or any(ch.isspace() for ch in post_host):
        raise ConfigError("post.remote_host is the Host alias of ~/.ssh/config (no spaces, not starting with -)")
    if not post_prefix.startswith("/"):
        raise ConfigError("post.image_url_prefix is the address of the pictures on the site, starting with /  (for example /prayer/images)")
    post_dirs = [_check(ps.get(k, d), str, f"post.{k}").strip() for k, d in (("remote_images_dir", "/mnt/data/justtothepoint/static/prayer/images/"), ("remote_post_dir", "/mnt/data/justtothepoint/content/prayer/"))]
    if not all(d.startswith("/") and len(d.strip("/")) > 3 for d in post_dirs):
        raise ConfigError("post.remote_images_dir and post.remote_post_dir are absolute folders on the server (like /mnt/data/justtothepoint/prayer/)")
    if gospel_image_format not in ("jpg", "jpeg", "png") or not 1 <= gospel_image_quality <= 100:
        raise ConfigError("gospel.image_format is jpg or png and image_quality 1-100")
    news_section = _check(data.get("news", {}), dict, "news")
    news_feeds = Path(_check(news_section.get("feeds_file", "feeds.json"), str, "news.feeds_file")).expanduser()
    if not news_feeds.is_absolute():
        news_feeds = Path(path).parent / news_feeds
    news_cache_minutes = _check(news_section.get("cache_minutes", 15), int, "news.cache_minutes")
    news_days = _check(news_section.get("days", 7), int, "news.days")
    news_timeout = _check(news_section.get("timeout_seconds", 8), int, "news.timeout_seconds")
    if news_cache_minutes < 0 or news_days < 1 or not 1 <= news_timeout <= 12:
        raise ConfigError("news: cache_minutes >= 0, days >= 1, timeout_seconds between 1 and 12 (a refresh from the window must end in 15 s)")
    weather_section = _check(data.get("weather", {}), dict, "weather")
    weather_location = _check(weather_section.get("location", ""), str, "weather.location").strip()
    weather_format = _check(weather_section.get("format", "%c+%t"), str, "weather.format").strip() or "%c+%t"
    weather_timeout = _check(weather_section.get("timeout_seconds", 6), int, "weather.timeout_seconds")
    if not 1 <= weather_timeout <= 30:
        raise ConfigError("weather.timeout_seconds must be between 1 and 30")
    shot = _check(data.get("screenshot", {}), dict, "screenshot")
    shot_dir = _check(shot.get("directory", "auto"), str, "screenshot.directory").strip() or "auto"
    shot_clip = _check(shot.get("clipboard", False), bool, "screenshot.clipboard")
    shot_delay = _check(shot.get("delay_seconds", 1), int, "screenshot.delay_seconds")
    if not 0 <= shot_delay <= 30:
        raise ConfigError("screenshot.delay_seconds must be between 0 and 30")

    # ---- window (optional: every value has a default) -----------------------
    # Drawn by the tkinter GUI (app/). Colours are validated with HEX_COLOR above.
    window = data.get("window", {})
    _check(window, dict, "window")
    window_title = _check(window.get("title", "mylauncher"), str, "window.title")
    sizes = {}
    for name, default in (("width", 640), ("font_size", 20), ("top_offset", 160)):
        value = _check(window.get(name, default), int, f"window.{name}")
        if value < (0 if name == "top_offset" else 1):
            raise ConfigError(f"window.{name} is too small")
        sizes[name] = value
    font = _check(window.get("font", "Helvetica Neue"), str, "window.font")
    style = _check(window.get("style", "borderless"), str, "window.style")
    if style not in ("borderless", "standard"):
        raise ConfigError('window.style must be "borderless" or "standard"')
    colors = dict(DEFAULT_COLORS)
    given = _check(window.get("colors", {}), dict, "window.colors")
    for name, value in given.items():
        if name not in DEFAULT_COLORS:
            raise ConfigError(f'window.colors.{name} is not a colour of the window; use: {", ".join(DEFAULT_COLORS)}')
        if not isinstance(value, str) or not HEX_COLOR.match(value):
            raise ConfigError(f'window.colors.{name} must look like "#ff9f0a" (a # and six hexadecimal digits)')
        colors[name] = value

    # ---- autostart (optional: every value has a default) ---------------------
    autostart = data.get("autostart", {})
    _check(autostart, dict, "autostart")
    label = _check(autostart.get("label", "com.mylauncher.app"), str, "autostart.label")
    if not label or any(c in label for c in " /\\"):
        raise ConfigError('autostart.label must be a name without spaces or slashes, e.g. "com.mylauncher.app"')
    log_dir = Path(_check(autostart.get("log_dir", "~/Library/Logs/mylauncher"), str, "autostart.log_dir")).expanduser()
    keep_alive = _check(autostart.get("keep_alive", True), bool, "autostart.keep_alive")

    # ---- quicklinks, usage, kill, menubar (all optional: every value has a default) --
    quick = data.get("quicklinks", {})
    _check(quick, dict, "quicklinks")
    quick_file = Path(_check(quick.get("file", "quicklinks.json"), str, "quicklinks.file")).expanduser()
    if not quick_file.is_absolute():
        quick_file = Path(path).parent / quick_file  # relative: next to myconfiguration.json

    usage = data.get("usage", {})
    _check(usage, dict, "usage")
    usage_enabled = _check(usage.get("enabled", True), bool, "usage.enabled")
    usage_file = Path(_check(usage.get("file", "~/Library/Application Support/mylauncher/usage.json"), str, "usage.file")).expanduser()
    boost = _check(usage.get("boost_per_use", 2), int, "usage.boost_per_use")
    max_boost = _check(usage.get("max_boost", 10), int, "usage.max_boost")
    if boost < 0 or not 0 <= max_boost < 20:
        raise ConfigError("usage.boost_per_use must be 0 or more and usage.max_boost between 0 and 19 (a better match must always win)")

    kill = data.get("kill", {})
    _check(kill, dict, "kill")
    kill_word = _check(kill.get("word", "kill"), str, "kill.word").lower()
    if not kill_word or len(kill_word.split()) != 1:
        raise ConfigError('kill.word must be ONE word, for example "kill"')
    grace = _check(kill.get("grace_seconds", 5), int, "kill.grace_seconds")
    if grace < 0:
        raise ConfigError("kill.grace_seconds cannot be negative")
    auto_force = _check(kill.get("auto_force", False), bool, "kill.auto_force")
    protected = tuple(name.lower() for name in _text_list(kill.get("protected", ["python"]), "kill.protected"))

    menubar = data.get("menubar", {})
    _check(menubar, dict, "menubar")
    menubar_enabled = _check(menubar.get("enabled", True), bool, "menubar.enabled")
    menubar_title = _check(menubar.get("title", "⌘"), str, "menubar.title")
    menubar_hide_dock = _check(menubar.get("hide_dock_icon", False), bool, "menubar.hide_dock_icon")

    expander = data.get("expander", {})
    _check(expander, dict, "expander")
    folder_text = _check(expander.get("folder", ""), str, "expander.folder")
    expander_folder = Path(folder_text).expanduser() if folder_text.strip() else Path("")
    expander_enabled = _check(expander.get("enabled", True), bool, "expander.enabled") and bool(folder_text.strip())
    strip_cursor = _check(expander.get("strip_cursor_marker", True), bool, "expander.strip_cursor_marker")
    notify = _check(expander.get("notification", True), bool, "expander.notification")
    paste = _check(expander.get("paste", True), bool, "expander.paste")
    paste_delay = _check(expander.get("paste_delay_ms", 250), int, "expander.paste_delay_ms")
    if paste_delay < 0:
        raise ConfigError("expander.paste_delay_ms cannot be negative")
    copy_log_text = _check(expander.get("copy_log", "~/Library/Logs/mylauncher/copy.log"), str, "expander.copy_log")
    copy_log = Path(copy_log_text).expanduser() if copy_log_text.strip() else None

    group_length = _check(expander.get("group_length", 2), int, "expander.group_length")
    if group_length < 2:
        raise ConfigError("expander.group_length must be at least 2 (the prefix character and one letter)")
    groups = {}
    for prefix, value in _check(expander.get("groups", {}), dict, "expander.groups").items():
        where = f"expander.groups[{prefix!r}]"
        if not prefix.strip() or any(c.isspace() for c in prefix):
            raise ConfigError(f"{where}: the group must be a trigger prefix without spaces, for example \";p\"")
        if isinstance(value, str):
            value = {"name": value}
        _check(value, dict, where)
        groups[prefix] = (_check(value.get("name", ""), str, f"{where}.name").strip(), _check(value.get("icon", ""), str, f"{where}.icon").strip())

    browser = data.get("browser", {})
    _check(browser, dict, "browser")
    browser_command = tuple(_text_list(browser.get("command", []), "browser.command"))
    if browser_command and not any("{url}" in part for part in browser_command):
        raise ConfigError('browser.command must contain "{url}" where the web address goes')

    help_section = data.get("help", {})
    _check(help_section, dict, "help")
    help_word = _check(help_section.get("word", "help"), str, "help.word").lower()
    if not help_word or len(help_word.split()) != 1:
        raise ConfigError('help.word must be ONE word, for example "help"')
    edit_section = data.get("edit", {})
    _check(edit_section, dict, "edit")
    edit_word = _check(edit_section.get("word", "edit"), str, "edit.word").lower()
    edit_file = Path(_check(edit_section.get("file", "edit.json"), str, "edit.file")).expanduser()
    if not edit_file.is_absolute():
        edit_file = Path(path).parent / edit_file
    edit_workspace = _check(edit_section.get("workspace", "C"), str, "edit.workspace").strip()
    editor = edit_section.get("editor", "Visual Studio Code")
    if isinstance(editor, str) and editor.strip():  # an application name: opened with `open -a`
        editor_command = ("open", "-a", editor.strip(), "{path}")
    else:
        editor_command = tuple(_text_list(editor, "edit.editor"))
        if not editor_command or not any("{path}" in part for part in editor_command):
            raise ConfigError('edit.editor must be an application name ("TextEdit") or a command list containing "{path}", for example ["nvim", "{path}"]')

    exec_section = data.get("execute", {})
    _check(exec_section, dict, "execute")
    execute_word = _check(exec_section.get("word", "execute"), str, "execute.word").lower()
    exec_file = Path(_check(exec_section.get("file", "execute.json"), str, "execute.file")).expanduser()
    if not exec_file.is_absolute():
        exec_file = Path(path).parent / exec_file
    exec_shell = tuple(_text_list(exec_section.get("shell", list(DEFAULT_SHELL)), "execute.shell"))
    if not exec_shell:
        raise ConfigError('execute.shell cannot be empty, for example ["/bin/zsh", "-lc"]')
    exec_source = tuple(_text_list(exec_section.get("source", list(DEFAULT_SOURCE)), "execute.source"))
    exec_terminal = _check(exec_section.get("terminal", False), bool, "execute.terminal")
    terminal_command = tuple(_text_list(exec_section.get("terminal_command", list(DEFAULT_TERMINAL_COMMAND)), "execute.terminal_command"))
    if not any("{command}" in part for part in terminal_command):
        raise ConfigError('execute.terminal_command must contain "{command}" where the script goes')
    exec_log_dir = Path(_check(exec_section.get("log_dir", "~/Library/Logs/mylauncher/execute"), str, "execute.log_dir")).expanduser()
    exec_notify = _check(exec_section.get("notify", True), bool, "execute.notify")

    fav_section = data.get("favorites", {})
    _check(fav_section, dict, "favorites")
    favorites_word = _check(fav_section.get("word", "favorites"), str, "favorites.word").lower()
    fav_file = Path(_check(fav_section.get("file", "favorites.json"), str, "favorites.file")).expanduser()
    if not fav_file.is_absolute():
        fav_file = Path(path).parent / fav_file

    my_section = data.get("myollama", {})
    _check(my_section, dict, "myollama")
    my_document = Path(_check(my_section.get("document", "~/macOS/docs/Temporal/document.md"), str, "myollama.document")).expanduser()
    my_files = _check(my_section.get("files", ["prompt.yml", "prompt2.yml"]), list, "myollama.files")
    if not my_files or not all(isinstance(f, str) and f.strip() for f in my_files):
        raise ConfigError("myollama.files must be a list of file names such as [\"prompt.yml\", \"prompt2.yml\"]")
    my_response = Path(_check(my_section.get("response", "~/macOS/docs/Temporal/document.md"), str, "myollama.response")).expanduser()
    my_model = _check(my_section.get("model", ""), str, "myollama.model")
    my_ctx = _check(my_section.get("num_ctx", 0), int, "myollama.num_ctx")
    if my_ctx < 0:
        raise ConfigError("myollama.num_ctx must be 0 (Ollama's default) or a positive number of tokens")

    q_section = data.get("quotes", {})
    _check(q_section, dict, "quotes")
    q_fortunes = Path(_check(q_section.get("fortunes", "~/macOS/docs/assets/fortunes"), str, "quotes.fortunes")).expanduser()
    q_site_text = _check(q_section.get("site_folder", "/Volumes/MacDatosMaster/justtothepoint/content"), str, "quotes.site_folder").strip()
    q_count = _check(q_section.get("count", 3), int, "quotes.count")
    if not 1 <= q_count <= 20:
        raise ConfigError("quotes.count must be between 1 and 20")
    q_topic = _check(q_section.get("topic", "auto"), str, "quotes.topic").strip()

    sc_section = data.get("shortcuts", {})
    _check(sc_section, dict, "shortcuts")
    sc_file = Path(_check(sc_section.get("file", "shortcuts.json"), str, "shortcuts.file")).expanduser()
    if not sc_file.is_absolute():
        sc_file = Path(path).parent / sc_file
    sc_columns = _check(sc_section.get("columns", 0), int, "shortcuts.columns")
    sc_percent = _check(sc_section.get("screen_percent", 94), int, "shortcuts.screen_percent")
    sc_float = _check(sc_section.get("float", True), bool, "shortcuts.float")
    sc_apps_raw = _check(sc_section.get("workspace_apps", {}), dict, "shortcuts.workspace_apps")
    sc_apps = dict(Config.shortcuts_workspace_apps)
    sc_apps.update({str(k).strip().upper(): _check(v, str, f"shortcuts.workspace_apps.{k}").strip() for k, v in sc_apps_raw.items()})
    if not 0 <= sc_columns <= 6:
        raise ConfigError("shortcuts.columns must be 0 (automatic) or 1..6")
    if not 50 <= sc_percent <= 100:
        raise ConfigError("shortcuts.screen_percent must be between 50 and 100")

    docker_section = data.get("docker", {})
    _check(docker_section, dict, "docker")
    docker_word = _check(docker_section.get("word", "docker"), str, "docker.word").lower()
    docker_file = Path(_check(docker_section.get("file", "docker.json"), str, "docker.file")).expanduser()
    if not docker_file.is_absolute():
        docker_file = Path(path).parent / docker_file

    searx_settings = parse_searx(data.get("searx", {}))
    tor_settings = parse_tor(data.get("tor", {}))
    unlock_section = data.get("unlock", {})
    _check(unlock_section, dict, "unlock")
    unlock_keepassxc_program = _check(unlock_section.get("keepassxc_program", "/Applications/KeePassXC.app/Contents/MacOS/keepassxc"), str, "unlock.keepassxc_program")
    unlock_apps = parse_unlock_apps(unlock_section.get("apps", []))

    emoji_section = data.get("emoji", {})
    _check(emoji_section, dict, "emoji")
    emoji_favorites = Path(_check(emoji_section.get("favorites_file", "~/.config/mylauncher/emoji-favorites.json"), str, "emoji.favorites_file")).expanduser()
    emoji_paste = _check(emoji_section.get("paste", True), bool, "emoji.paste")
    secret_section = data.get("secret", {})
    _check(secret_section, dict, "secret")
    secret_word = _check(secret_section.get("word", "secret"), str, "secret.word").lower()
    secret_edit_word = _check(secret_section.get("edit_word", "keep_secret"), str, "secret.edit_word").lower()
    secret_file = Path(_check(secret_section.get("file", "~/.config/mylauncher/secrets.env"), str, "secret.file")).expanduser()
    clear_seconds = _check(secret_section.get("clear_seconds", 30), int, "secret.clear_seconds")
    secret_service = _check(secret_section.get("keychain_service", "justtothepoint-toolkit"), str, "secret.keychain_service")
    reveal = _check(secret_section.get("reveal_chars", 4), int, "secret.reveal_chars")
    input_echo = _check(secret_section.get("input_echo", "hidden"), str, "secret.input_echo").lower()
    if input_echo not in ("hidden", "asterisks", "visible"):
        raise ConfigError('secret.input_echo must be "hidden", "asterisks" or "visible"')
    notify_value = _check(secret_section.get("notify_value", True), bool, "secret.notify_value")
    if clear_seconds < 0 or reveal < 0:
        raise ConfigError("secret.clear_seconds and secret.reveal_chars cannot be negative (0 = off)")

    notifications = data.get("notifications", {})
    _check(notifications, dict, "notifications")
    notify_method = _check(notifications.get("method", "auto"), str, "notifications.method")
    if notify_method not in NOTIFY_METHODS:
        raise ConfigError(f'notifications.method must be one of: {", ".join(NOTIFY_METHODS)}')
    toast = _check(notifications.get("toast", False), bool, "notifications.toast")
    toast_seconds = notifications.get("toast_seconds", 2.0)
    if isinstance(toast_seconds, bool) or not isinstance(toast_seconds, (int, float)) or toast_seconds <= 0:
        raise ConfigError("notifications.toast_seconds must be a number of seconds above 0")

    # ---- cross-checks: rules that involve SEVERAL sections ---------------------
    # The "magic words" of the launcher window (run, kill, help, edit, execute, secret, ...) must all
    # differ, otherwise typing one of them would be ambiguous. `set(words)` drops duplicates, so if
    # it is shorter than the list, two words were equal.
    words = [run_word, kill_word, help_word, edit_word, execute_word, favorites_word, docker_word, secret_word, secret_edit_word]
    for word_name, word in (("edit.word", edit_word), ("execute.word", execute_word), ("favorites.word", favorites_word), ("docker.word", docker_word), ("secret.word", secret_word), ("secret.edit_word", secret_edit_word)):
        if not word or len(word.split()) != 1:
            raise ConfigError(f"{word_name} must be ONE word")
    if len(set(words)) != len(words):
        raise ConfigError("apps.word, kill.word, help.word, edit.word, execute.word, favorites.word, docker.word, secret.word and secret.edit_word must all be different words")
    defaults = Config.__dataclass_fields__
    help_paths = {}
    for setting, field_name in (("aliases_file", "help_aliases_file"), ("functions_file", "help_functions_file"),
                            ("aerospace_config", "help_aerospace_config"), ("skills_folder", "help_skills_folder"),
                            ("help_script", "help_script"), ("scripts_folder", "help_scripts_folder"),
                            ("cache_file", "help_cache_file")):
        text = _check(help_section.get(setting, str(defaults[field_name].default)), str, f"help.{setting}")
        help_paths[field_name] = Path(text).expanduser()
    cache_seconds = _check(help_section.get("cache_seconds", 600), int, "help.cache_seconds")
    if cache_seconds < 0:
        raise ConfigError("help.cache_seconds cannot be negative (0 = do not remember)")

    # ---- build the final object ------------------------------------------------
    # `name=value` are KEYWORD arguments: the order does not matter, and a missing one stops with
    # a TypeError during development (good: it means you forgot step 3 of the recipe).
    # `**help_paths` unpacks a dict into more keyword arguments (the seven "help.*" paths).
    return Config(
        path=Path(path),
        hotkey_modifiers=modifiers,
        hotkey_key=key,
        app_folders=folders,
        app_exclude=exclude,
        max_results=max_results,
        ignore_accents=ignore_accents,
        fuzzy=fuzzy,
        commands=tuple(commands),
        window_title=window_title,
        window_width=sizes["width"],
        window_font_size=sizes["font_size"],
        window_top_offset=sizes["top_offset"],
        autostart_label=label,
        autostart_log_dir=log_dir,
        autostart_keep_alive=keep_alive,
        quicklinks_path=quick_file,
        usage_enabled=usage_enabled,
        usage_file=usage_file,
        usage_boost_per_use=boost,
        usage_max_boost=max_boost,
        kill_word=kill_word,
        kill_grace_seconds=grace,
        kill_auto_force=auto_force,
        kill_protected=protected,
        menubar_enabled=menubar_enabled,
        menubar_title=menubar_title,
        menubar_hide_dock=menubar_hide_dock,
        expander_enabled=expander_enabled,
        expander_folder=expander_folder,
        expander_strip_cursor=strip_cursor,
        aerospace_enabled=aero_enabled,
        aerospace_command=aero_command,
        aerospace_config=aero_config,
        aerospace_workspaces=aero_workspaces,
        power_force=power_force,
        power_grace=power_grace,
        power_lock=power_lock,
        screenshot_dir=shot_dir,
        screenshot_clipboard=shot_clip,
        screenshot_delay=shot_delay,
        ollama_command=_check(ollama_section.get("command", "ollama"), str, "ollama.command").strip() or "ollama",
        ollama_host=ollama_host,
        ollama_model=ollama_model,
        ollama_vision_model=ollama_vision,
        ollama_think=ollama_think,
        ollama_readme=ollama_readme,
        ollama_cache=ollama_cache,
        ollama_keep_alive=_check(ollama_section.get("keep_alive", ""), str, "ollama.keep_alive").strip(),
        ollama_timeout=ollama_timeout,
        ollama_autostart=_check(ollama_section.get("autostart", True), bool, "ollama.autostart"),
        ollama_prompts=ollama_prompts,
        openrouter_model=or_model,
        openrouter_vision_model=_check(or_section.get("vision_model", ""), str, "openrouter.vision_model").strip(),
        openrouter_timeout=or_timeout,
        openrouter_max_tokens=or_max_tokens,
        openrouter_temperature=or_temperature,
        openrouter_retries=or_retries,
        openrouter_keychain_service=_check(or_section.get("keychain_service", "justtothepoint-toolkit"), str, "openrouter.keychain_service").strip() or "justtothepoint-toolkit",
        openrouter_keychain_user=_check(or_section.get("keychain_user", "OPENROUTER_API_KEY"), str, "openrouter.keychain_user").strip() or "OPENROUTER_API_KEY",
        openrouter_prompts=or_prompts,
        timer_folder=timer_folder,
        images_folder=images_folder,
        images_destination=images_destination,
        briefing=briefing,
        timer_sound=timer_sound,
        timer_repeat=timer_repeat,
        timer_volume=float(timer_volume),
        timer_speak=timer_speak,
        timer_system_volume=timer_system_volume,
        timer_big_clock=timer_big_clock,
        timer_confetti=timer_confetti,
        timer_big_clock_seconds=timer_big_clock_seconds,
        gospel_feed_url=gospel_url,
        gospel_timeout=gospel_timeout,
        gospel_opening_prayers=_beside(gs.get("opening_prayers_file", "opening_prayers.md"), "gospel.opening_prayers_file"),
        gospel_closing_prayers=_beside(gs.get("closing_prayers_file", "closing_prayers.md"), "gospel.closing_prayers_file"),
        gospel_image_format="jpg" if gospel_image_format == "jpeg" else gospel_image_format,
        gospel_image_quality=gospel_image_quality,
        facebook_mode=fb_mode,
        facebook_profile=_check(fb.get("profile_dir", "~/playwright-fb-profile"), str, "facebook.profile_dir").strip(),
        facebook_channel=_check(fb.get("channel", "chrome"), str, "facebook.channel").strip(),
        facebook_cdp_port=fb_port,
        facebook_url=_check(fb.get("url", "https://www.facebook.com"), str, "facebook.url").strip(),
        post_author=_check(ps.get("author", "Máximo Núñez Alarcón"), str, "post.author"),
        post_language=_check(ps.get("language", "en"), str, "post.language"),
        post_weight=post_weight,
        post_categories=tuple(post_categories),
        post_draft=_check(ps.get("draft", False), bool, "post.draft"),
        post_featured_number=post_featured,
        post_image_prefix=post_prefix,
        post_remote_host=post_host,
        post_remote_images_dir=post_dirs[0],
        post_remote_post_dir=post_dirs[1],
        post_ssh_timeout=post_timeout,
        gospel_sources=tuple((x["title"], x["url"]) for x in gospel_sources_raw),
        gospel_image_count=gospel_count,
        gospel_image_folder=_check(gs.get("image_folder", "~/Pictures/daily-gospel"), str, "gospel.image_folder").strip() or "~/Pictures/daily-gospel",
        create_image_backend=ci_backend,
        create_image_mflux_command=_check(ci.get("mflux_command", "~/macOS/myPython/.venv/bin/mflux-generate-flux2"), str, "create_image.mflux_command").strip(),
        create_image_mflux_args=tuple(str(a) for a in ci_args),
        create_image_crop_size=_crop,
        create_image_ollama_model=_check(ci.get("ollama_model", "x/z-image-turbo"), str, "create_image.ollama_model").strip(),
        create_image_openrouter_model=_check(ci.get("openrouter_model", "bytedance-seed/seedream-4.5"), str, "create_image.openrouter_model").strip(),
        create_image_folder=_check(ci.get("folder", "~/macOS/docs/Temporal/images"), str, "create_image.folder").strip() or "~/macOS/docs/Temporal/images",
        shrink_images_backup=_check((data.get("shrink_images") or {}).get("backup", "~/macOS/docs/Temporal/originals"), str, "shrink_images.backup").strip() or "~/macOS/docs/Temporal/originals",
        check_website_report=_check(data.get("check_website", {}).get("report", "~/macOS/docs/Temporal/check-website.md"), str, "check_website.report").strip() or "~/macOS/docs/Temporal/check-website.md",
        create_image_timeout=ci_timeout,
        create_image_open_after=_check(ci.get("open_after", True), bool, "create_image.open_after"),
        create_image_keychain_service=_check(ci.get("keychain_service", "justtothepoint-toolkit"), str, "create_image.keychain_service"),
        create_image_keychain_user=_check(ci.get("keychain_user", "OPENROUTER_API_KEY"), str, "create_image.keychain_user"),
        news_feeds_file=news_feeds,
        news_default=_check(news_section.get("default_category", "latest"), str, "news.default_category").strip() or "news",
        news_cache_minutes=news_cache_minutes,
        news_days=news_days,
        news_timeout=news_timeout,
        news_cache_folder=_check(news_section.get("cache_folder", "~/Library/Caches/mylauncher"), str, "news.cache_folder"),
        weather_location=weather_location,
        weather_format=weather_format,
        weather_timeout=weather_timeout,
        expander_notify=notify,
        expander_paste=paste,
        expander_paste_delay_ms=paste_delay,
        expander_copy_log=copy_log,
        expander_group_length=group_length,
        expander_groups=groups,
        hotkey_swallow=hotkey_swallow,
        run_word=run_word,
        max_browse_results=max_browse,
        window_font=font,
        window_style=style,
        window_colors=colors,
        browser_command=browser_command,
        help_word=help_word,
        emoji_favorites_file=emoji_favorites,
        emoji_paste=emoji_paste,
        secret_word=secret_word,
        secret_edit_word=secret_edit_word,
        secret_file=secret_file,
        secret_clear_seconds=clear_seconds,
        secret_reveal=reveal,
        secret_input_echo=input_echo,
        secret_notify_value=notify_value,
        secret_service=secret_service,
        notify_method=notify_method,
        toast=toast,
        toast_seconds=float(toast_seconds),
        edit_word=edit_word,
        edit_path=edit_file,
        edit_editor=editor_command,
        edit_workspace=edit_workspace,
        execute_word=execute_word,
        execute_path=exec_file,
        execute_shell=exec_shell,
        execute_source=exec_source,
        execute_terminal=exec_terminal,
        execute_terminal_command=terminal_command,
        execute_log_dir=exec_log_dir,
        execute_notify=exec_notify,
        favorites_word=favorites_word,
        favorites_path=fav_file,
        quotes_fortunes=q_fortunes,
        quotes_site_folder=Path(q_site_text).expanduser() if q_site_text else None,
        quotes_count=q_count,
        quotes_topic=q_topic,
        myollama_document=my_document,
        myollama_files=tuple(f.strip() for f in my_files),
        myollama_response=my_response,
        myollama_model=my_model.strip(),
        myollama_num_ctx=my_ctx,
        shortcuts_path=sc_file,
        shortcuts_columns=sc_columns,
        shortcuts_screen_percent=sc_percent,
        shortcuts_float=sc_float,
        shortcuts_workspace_apps=tuple(sc_apps.items()),
        docker_word=docker_word,
        docker_path=docker_file,
        tor=tor_settings,
        searx=searx_settings,
        unlock_apps=tuple(unlock_apps),
        unlock_keepassxc_program=unlock_keepassxc_program,
        help_cache_seconds=cache_seconds,
        **help_paths,
    )
