"""
mycatalog.py - EVERY command of mylauncher, with its launcher word and its terminal (`ml`) twin, in one place.

`help launcher` (and `help timer`, `help explain`, ... any command word) shows these rows, so the answer to
"how do I do X, and what is the same thing in the terminal?" never needs the docs.

When you add a command: add its entry here. tests/test_step14.py fails if a launcher word or an `ml` command
has no entry (that is how the earlier ones were forgotten).

GUIDED READING: this file is DATA, not logic - which is the point. The knowledge "what commands exist and how are they used"
lives in ONE list instead of being scattered in the docs, the help and the code.
  Entry            one command: its word, a summary, how to use it in the launcher (GUI), the terminal twin (CLI), a longer
                   text and the settings section.
  entries(config)  the list of Entry objects. It is a FUNCTION taking the config (not a constant) because the words can be
                   renamed in the settings: `c.kill_word` may be "quit", and the help must then say "quit".
  EXAMPLES         a dict {word: "GUI: ... CLI: ..."}: one worked example per word, shown after "Example:" by `help <word>`.
  example_of(word) the lookup. words(config) = the words `help <word>` understands.
Who uses it: myhelp.launcher_rows (the rows of `help launcher`), tests (every command must be here AND in docs/use_cli.md).
HOW TO ADD A COMMAND to the help: add an Entry in entries() and a line in EXAMPLES.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    """One row of the command catalog: a command, how to use it in the launcher and in the terminal.

    Create it with positional arguments in the order of the fields below, e.g.
    Entry("weather", "the weather now", "weather", "ml run weather --yes", "Shown in the window.", "weather").
    It is frozen (read-only) so a help screen can never change the catalog by accident.

    Attributes:
        word: what you type in the launcher; "" when the command exists only in the terminal.
        summary: one line saying what the command does.
        launcher: how to use it in the launcher window ("GUI" text shown by `help <word>`).
        cli: the same thing in a terminal with `ml`; "" means launcher only.
        text: the longer explanation (may be empty).
        section: the part of conf/myconfiguration.json that changes this command (may be empty).

    Used by: entries() below, myhelp.launcher_rows and the tests.
    """

    # (the GUI / CLI / example lines are shown by `help <word>`; see EXAMPLES below)
    word: str  # what you type in the launcher (or "" when it is terminal only)
    summary: str  # one line
    launcher: str  # how to use it in the launcher window
    cli: str  # the same in a terminal ("" = launcher only)
    text: str = ""  # the longer explanation
    section: str = ""  # the part of conf/myconfiguration.json that changes it


def entries(config) -> list:
    """Build the full list of command Entry objects, using the (possibly renamed) words of the config.

    Args:
        config: the loaded Config (myconfig.Config). Only its *_word attributes are read, such as
            run_word, kill_word, help_word, secret_word. They are the words the user may rename in
            the settings, so the help text always shows the words that really work.

    Returns:
        list of Entry, in the order `help launcher` shows them. A new list on every call.

    Side effects:
        none (pure).
    """
    c = config
    return [
        Entry(c.run_word, "list and open applications", f"{c.run_word}   (all)   ·   {c.run_word} saf   ·   or just type part of a name",
              "ml list   ·   ml search -- saf   ·   ml run 'run Safari'", "Enter opens the app (and, with AeroSpace on, goes to its workspace).", "apps, aerospace"),
        Entry(c.kill_word, "close an application", f"{c.kill_word} <name>", "ml run 'kill <name>'",
              "Asks the app to quit, waits a few seconds, then asks before a force quit.", "search"),
        Entry(c.help_word, "this help", f"{c.help_word}   ·   {c.help_word} <topic>   ·   {c.help_word} <command>", "ml help [topic] [text] [--json]",
              "Topics: aliases, functions, aerospace, espanso, skills, keys, scripts, system, launcher (= this list), about, screenshot.", "help"),
        Entry(c.edit_word, "open a file in your editor", f"{c.edit_word} <name>", "ml run 'edit <name>'", "The files are listed in conf/edit.json.", "edit"),
        Entry(c.execute_word, "run one of your commands", f"{c.execute_word} <name>", "ml run 'execute <name>'", "The commands are listed in conf/execute.json; they run in a terminal or in the background.", "execute"),
        Entry(c.favorites_word, "your short list of commands (shutdown of the three computers, content_creation, the shutdown, content_creation...)", f"{c.favorites_word}   ·   {c.favorites_word} <name>",
              "ml run 'favorites <name>'   (the list: ml search -- favorites)", "The list is conf/favorites.json (same format as execute.json); each entry runs in a terminal or in the background, and asks first when it says confirm.", "favorites"),
        Entry(c.docker_word, "Docker and SearXNG: docker searx start / docker searx stop (stop also quits Docker Desktop)", f"{c.docker_word}   ·   {c.docker_word} searx start",
              "ml run 'docker searx start'   (the list: ml search -- docker)", "The list is conf/docker.json (same format as execute.json); the commands call ~/macOS/scripts/searx.sh. `docker quit` stops EVERY container and quits Docker Desktop.", "docker"),
        Entry("unlock", "open a password app with the secret kept in the Keychain (KeePassXC, the macOS Passwords app)", "no launcher word: use the favorites  keepassxc  and  passwords",
              "ml unlock keepassxc   ·   ml unlock Passwords", "The pairs app + key (+ the .kdbx file for KeePassXC) are in conf/myconfiguration.json, section unlock. KeePassXC gets the password through a pipe; Passwords gets it typed by AppleScript (needs the Accessibility permission).", "unlock"),
        Entry(c.secret_word, "show a secret (every pair lives in the macOS Keychain)",
              f"GUI: {c.secret_word}   (every name with its value)   ·   {c.secret_word} google   (Enter copies the value; the clipboard is emptied later)   ·   {c.secret_word} private_vault",
              "CLI: ml secret   (every pair)   ·   ml secret google   (prints only the value, e.g. PW=$(ml secret google))",
              "Values are shown as they are. Example: ml secret google -> password_of_google. Notes: ml secret-notes NAME [TEXT]; many-line private_notes are shown by `secret private_vault`.", "secret"),
        Entry("emoji", "find an emoji by category or by name, copy it (and paste it where you were typing)",
              "GUI: emoji   (the categories)   ·   emoji my_favorites   ·   emoji smileys   ·   emoji brain   (search all)   ·   emoji smileys happy   (category + words)   ·   Enter copies and pastes",
              "CLI: ml emoji   ·   ml emoji smileys   ·   ml emoji brain   ·   ml emoji brain --copy   ·   ml emoji flags spain",
              "Categories: my_favorites, smileys, people, animals, food, travel, activities, objects, symbols, flags (short forms work: emoji fav, emoji smiley, emoji sym). Shortcuts to your favorites: emoji-add and emoji-remove. Skin tones and families are not included: use the macOS picker (Control+Command+Space).", "emoji"),
        Entry("emoji-add", "add an emoji to my_favorites",
              "GUI: emoji-add 🧠   ·   emoji-add brain   (the rows show each emoji with its name: Enter on the one you want)",
              "CLI: ml emoji-add 🧠   ·   ml emoji-add brain   (if several match you choose a number)",
              "Favorites are kept in ~/.config/mylauncher/emoji-favorites.json (setting emoji.favorites_file). They show first in every search and in `emoji my_favorites`.", "emoji"),
        Entry("emoji-remove", "take an emoji out of my_favorites",
              "GUI: emoji-remove brain   (Enter on the row)", "CLI: ml emoji-remove brain",
              "Only changes your favorites file; the emoji is still found by `emoji`.", "emoji"),
        Entry("secret-set", "save a secret in the Keychain",
              "GUI: secret-set google password_of_google   (Enter saves; a value with spaces is fine: secret-set wifi my home password)",
              "CLI: ml secret-set google password_of_google   ·   ml secret-set google   (asks for the value)",
              "Creates or replaces the Keychain item (service justtothepoint-toolkit, account = name) and lists the name. Use quotes in the terminal if the value has special characters.", "secret"),
        Entry("keep_secret", "edit the secrets file (name=value pairs)",
              "GUI: keep_secret   (opens the file in your editor; launcher only)", "CLI: (none; edit ~/.config/mylauncher/secrets.env yourself, then run ml secret)",
              "The file shows google=password_of_google. Change or add lines and save: the next secret / ml secret moves the new values into the Keychain and empties them in the file. Comments and private_notes blocks are kept.", "secret"),
        Entry("shutdown", "turn the Mac off", "shutdown", "ml run 'shutdown' --yes", "Asks first, quits every app (also stubborn ones), then powers off.", "power"),
        Entry("reboot", "restart the Mac", "reboot", "ml run 'reboot' --yes", "Asks first, quits every app (also stubborn ones), then restarts.", "power"),
        Entry("screenshot", "take a screenshot", "screenshot full_screen   ·   screenshot region", "ml run 'screenshot region' --yes", "help screenshot lists the macOS shortcuts (⇧⌘3, ⇧⌘4, ⇧⌘5).", "screenshot"),
        Entry("weather", "the weather now", "weather", "ml run weather --yes   ·   curl -s \"wttr.in/?format=%c+%t\"", "Shown in the window (Enter closes it) and in a notification.", "weather"),
        Entry("timer", "a timer with a big countdown", "timer 90   ·   timer 5m   ·   timer 1h30m   ·   timer 1:30   ·   timer (the running ones; Enter cancels)",
              "ml timer 90   ·   ml timer list   ·   ml timer cancel [all|ID]",
              "A big clock counts down on the screen (and in the menu bar). At zero: confetti, a loud sound, a voice and a notification.", "timer"),
        Entry("about", "which mylauncher is this", "about", "ml about [--json]   ·   ml --version", "Version, fingerprint of the files, Python, configuration, hotkey, models. The `all` row is what to paste in a bug report.", ""),
        Entry("explain", "explain a concept to a beginner (local model)", "explain quantum entanglement", "ml explain quantum entanglement",
              "Opens a terminal where the answer is written as it is produced. The prompt is `explain` in conf/prompts.json.", "ollama"),
        Entry("deep_study", "intuition, analogies, why it works", "deep_study entropy", "ml deep-study entropy", "Same model, the `deep_study` prompt of conf/prompts.json.", "ollama"),
        Entry("describe_image", "describe a picture in detail", "describe_image ~/Pictures/a.png   ·   describe_image (no file: your newest screenshot)", "ml describe-image [FILE]", "The `describe_image` prompt of conf/prompts.json.", "ollama"),
        Entry("quotes", "propose quotes for an article, or keep a new quote in your fortunes file",
              "quotes create /path/page.md   ·   quotes add The computer was born to solve problems that did not exist before. -- Anonymous",
              "ml quotes create page.md   ·   ml quotes create   ·   ml quotes add \"text -- Author\"   ·   ml quotes add \"text\" --author Plato",
              "Your fortunes file (setting quotes.fortunes) is the only source. create writes nothing; add only appends (%, the quote, `    -- Author`, Anonymous by default) and refuses a quote that is already there. See docs/quotes.md.", "ai"),
        Entry("myollama", "apply one of your Espanso prompts (;pmath, ;pglm...) to your document (Temporal/document.md) with the local Ollama model",
              "myollama ;pmath   (type  myollama pm  to see the matching prompts; Enter runs it in a terminal)", "ml myollama pmath   ·   ml myollama --list   ·   ml myollama pmath --file ~/notes.txt   ·   ml myollama pmath --show",
              "The prompt text is read from prompt.yml / prompt2.yml (setting myollama.files); the answer streams in the terminal. In a terminal quote the ; or leave it out. See docs/myollama.md.", "ai"),
        Entry("shortcuts", "the big window with all your shortcuts, in sections (AeroSpace, launcher, functions, scripts); Esc closes it",
              "shortcuts   (a word of its own)", "ml shortcuts   ·   ml shortcuts --print",
              "The sections, shortcuts and description_action are in conf/shortcuts.json; AeroSpace bindings and shell functions can be listed automatically. See docs/shortcuts.md.", "tools"),
        Entry("prayer", "review the daily prayer before posting: edit the text, make new pictures, then post it",
              "prayer   (the four steps)   ·   prayer create   ·   prayer image a lamb on a green hill   ·   prayer website   ·   prayer facebook",
              "ml prayer create   ·   ml prayer image \"prompt\"   ·   ml prayer website   ·   ml prayer facebook",
              "create makes the prayer + pictures and YOUR editable document (opened in VS Code, text in the clipboard, image prompt shown); image makes ONE NewVersion picture per command and deletes nothing; website and facebook post YOUR document. See docs/prayer.md.", "gospel"),
        Entry("explain_openrouter", "explain a concept to a beginner (hosted model, OpenRouter)", "explain_openrouter quantum entanglement", "ml explain-openrouter quantum entanglement",
              "Same prompt as `explain` (conf/prompts.json), but answered by OpenRouter (section `openrouter`; the key is in the Keychain). A busy free model is tried again. See docs/llm.md.", "openrouter"),
        Entry("deep_study_openrouter", "intuition, analogies, why it works (OpenRouter)", "deep_study_openrouter entropy", "ml deep-study-openrouter entropy", "Same prompt as `deep_study`, hosted model.", "openrouter"),
        Entry("describe_image_openrouter", "describe a picture in detail (OpenRouter)", "describe_image_openrouter ~/Pictures/a.png   ·   describe_image_openrouter (no file: your newest screenshot)",
              "ml describe-image-openrouter [FILE] [--refresh]", "Same prompt as `describe_image`; the model is openrouter.vision_model (empty = openrouter.model). Needs a model that reads pictures (openrouter/free picks one).", "openrouter"),
        Entry("find_image", "find the pictures about a topic (terminal only)", "", "ml find-image FOLDER TOPIC [--names-only] [--limit N] [--refresh] [--json]",
              "Looks recursively; the model describes each picture once (cached), then picks those that fit the topic.", "ollama"),
        Entry("copy_image_topic", "copy the pictures about a topic to a folder", "copy_image_topic FOLDER | TOPIC | DESTINATION   ·   copy_image_topic TOPIC (uses the `images` section)",
              "ml copy-image-topic FOLDER TOPIC DESTINATION [--dry-run] [--names-only] [--limit N]", "Never overwrites: identical file = skipped, same name but different = name_2.", "images, ollama"),
        Entry("briefing", "your day: calendar + inbox + to-do", "daily briefing   (or briefing)", "ml daily-briefing [--raw] [--save]",
              "Runs gog (calendar, mail) and qmd (your to-do file) and has the local model write the briefing (prompt `daily_briefing`).", "briefing, ollama"),
        Entry("daily_gospel", "today's Gospel as a guided prayer: opening prayer, reading, reflection, closing prayer", "daily_gospel   (in the list of commands)", "ml daily-gospel [--refresh] [--no-images] [--open] [--plain] [--json]",
              "Reading = the feed, word for word. Prayers and 3 questions: Ollama, from conf/opening_prayers.md and closing_prayers.md (see docs/prayer.md). --plain = reading only.", "gospel"),
        Entry("daily_gospel_post", "post today's prayer on your website: Hugo post + pictures copied to your server", "daily_gospel_post   (in the list of commands; asks for confirmation)",
              "ml daily-gospel-post [--dry-run] [--no-upload] [--draft] [--new-title]",
              "Post: DATE.md (for example 2026-11-25.md) with Hugo front matter (title/description by Ollama), copied to content/prayer/ on your server; pictures to static/prayer/images/. Then see it at http://192.168.1.46:1313/prayer/DATE/. Order of the daily routine: daily_gospel_post, then daily_gospel_facebook (docs/post.md, section 0). Settings: section post.", "post"),
        Entry("daily_gospel_facebook", "today's prayer as a Facebook post: text in the clipboard, pasted by the browser with the three pictures; you press Post",
              "daily_gospel_facebook   (in the list of commands; a terminal asks you to sign in and press Enter)",
              "ml daily-gospel-facebook [--copy-only] [--dry-run] [--cdp]",
              "Text without Hugo front matter and without pictures. Playwright + Chrome (docs/post.md part B, docs/facebook.md). This does NOT publish on your website: run daily_gospel_post for that. Section facebook.", "facebook"),
        Entry("daily_gospel_image", "a theme name + image prompt from today's Gospel (Ollama), then three pictures named after the theme", "daily_gospel_image   (in the list of commands)",
              "ml daily-gospel-image [--count N] [--folder DIR] [--prompt-only] [--backend ...]",
              "Files like Jesus_Good_Shepherd_1.jpg in gospel.image_folder (see docs/images.md).", "gospel"),
        Entry("create_image", "make a picture from a prompt", "create image a red fox in the snow ~/Pictures/fox   (last word = folder, optional)",
              "ml create-image PROMPT [FOLDER] [--backend mflux|ollama|openrouter] [--model M] [--no-open]",
              "qwen3.8 cannot draw: it needs an image model. mflux (default) = free, local, in ~/macOS/myPython/.venv; ollama and openrouter (paid) are alternatives.", "create_image"),
        Entry("check_links", "do all the links of a page of your website work?", "check links   ·   check links calculus/lineintegralspace.md   (no page = the one you edited last; changes nothing)",
              "ml check-links [PAGE] [--hide-ok] [--toolkit FOLDER]",
              "Runs your myPython toolkit (paths.mypython): content_creation.py --only links. Needs its .venv and its .env (HUGO_ROOT, HUGO_SERVER); one page at a time (docs/check-links.md).", "check_links"),
        Entry("check_website", "ALL links and images of your site on your Hugo server + the live home page; a report in Temporal/check-website.md", "check website   ·   check website calculus   (only content/calculus)",
              "ml check-website [--section S] [--limit N] [--show-ok] [--include-drafts] [--no-online] [--online-url URL] [--report FILE] [--toolkit FOLDER]",
              "Runs extras/check_website.py with your myPython toolkit's venv: your content_links.py and content_images.py on every page (drafts skipped). Needs the Hugo server running and HUGO_ROOT / HUGO_SERVER in the toolkit's .env (docs/check-website.md).", "check_website"),
        Entry("shrink_images", "lighten the images of your site above 1 MB without visible loss (look first, then do it)", "shrink images   (row 1 looks, row 2 does it)",
              "ml shrink-images [PATH...] [--apply] [--limit-mb N] [--min-psnr DB] [--backup FOLDER] [--toolkit FOLDER]",
              "extras/shrink_images.py with your toolkit's Pillow: best quality first, accepted only under the limit AND with PSNR >= 40 dB, else the file is left alone; originals are backed up before --apply (docs/shrink-images.md).", "shrink_images"),
        Entry("fix_front", "keywords + language of every page with your Ollama model, a random weight when missing (before / after first)", "fix front   (row 1 tries 3, row 2 asks about all, row 3 does it)",
              "ml fix-front-matter [WORD...] [--apply] [--list] [--limit N] [--only keywords,language,weight] [--max-keywords N] [--weight-max N] [--model M] [--root FOLDER]",
              "cli/myfixfm.py: for every page of content/ asks the model for the language (en/es) and 12-20 keywords in that language, fills a missing weight with a random number from 1 to 1000 (same number every run), shows before / after, writes only with --apply after copying the page to the backup folder (docs/fix-front-matter.md).", "fix_front"),
        Entry("fix_description", "write the description of pages that have none or a repeated one with your Ollama model (before / after first)", "fix description   (row 1 tries 3, row 2 writes all, row 3 does it)",
              "ml fix-description [WORD...] [--apply] [--list] [--limit N] [--only missing,duplicate,short,long] [--model M] [--root FOLDER]",
              "cli/myfixdesc.py: for each page with no description or a repeated one asks the model for 120-155 characters in the page's language, never the same text twice, shows before / after, writes only with --apply after copying the page to the backup folder (docs/fix-description.md).", "fix_description"),
        Entry("fix_alt", "write real alt texts for the pictures of your pages that have none (your Ollama vision model; before / after first)", "fix alt   (row 1 tries 3, row 2 describes all, row 3 does it)",
              "ml fix-alt [WORD...] [--apply] [--list] [--limit N] [--max-chars N] [--language auto|en|es] [--model M] [--root FOLDER] [--report FILE] [--backup FOLDER]",
              "cli/myfixalt.py: finds ![](x), ![x.jpg](x.jpg), <img> without alt and figure shortcodes in content/ (code blocks skipped), asks the vision model for one sentence per picture (kept in a cache), shows before / after, writes the pages only with --apply after copying them to the backup folder (docs/fix-alt.md).", "fix_alt"),
        Entry("obsidian", "open a document in Obsidian on its workspace (Alt + O), or add a link / a note to your Temporal documents", "obsidian   ·   obsidian todo   ·   obsidian addLink https://... title   ·   obsidian addText a note",
              "ml obsidian [NAME] [--list] [--dry-run] [--no-switch]   ·   ml obsidian addLink URL [TITLE]   ·   ml obsidian addText TEXT",
              "Names and files are in conf/obsidian.json. Opening = AeroSpace workspace O, then `open obsidian://open?path=...`. addLink / addText append ONE line to Links temporal.md / temporalDocument.md (docs/obsidian.md).", "obsidian"),
        Entry("news", "the newest headlines from your RSS feeds", "news   ·   news games   ·   news technology   ·   news finance bitcoin   (Enter opens the article; the first row refreshes)",
              "ml news [CATEGORY] [words] [--limit N] [--days N] [--refresh] [--json]", "Feeds are in conf/feeds.json (categories: latest, games, finance, technology, or your own). Answers are cached for a few minutes.", "news"),
        Entry(";", "snippets (your Espanso files)", "; (the groups)   ·   ;p (the snippets of ;p.)", "", "Enter copies the text (and pastes it where you were, if expander.paste is on).", "expander"),
        Entry("links", "web searches (quicklinks)", "yt <text>   ·   g <text> ... (conf/quicklinks.json)", "ml search -- 'yt cats'", "Each keyword opens its address with your text in it.", "browser"),
        Entry("", "check everything (terminal only)", "", "ml doctor   ·   ml config   ·   ml report   ·   ml crash   ·   ml notify-test   ·   ml espanso-config",
              "doctor checks the setup, report collects facts for a bug report, crash summarises the last 'Python quit unexpectedly' report.", ""),
    ]


# A worked example for every command: what you type, what you see, what it means. `help <word>` shows it under "Example:".
# tests/test_step19.py fails when a command has none.
EXAMPLES = {
    "run": "GUI: type  run saf  -> the row 'Safari'; Enter opens it.   CLI: ml run 'run Safari'",
    "kill": "GUI: type  kill gh  -> 'Ghostty' (running); Enter asks it to quit; if it does not, the window asks 'Force quit now?'.   CLI: ml run 'kill ghostty'  then  ml run 'kill ghostty' --force",
    "help": "GUI: type  help aliases  -> every alias; Enter on one shows it in full, Enter again copies it.   CLI: ml help aliases   ·   ml help functions deploy",
    "edit": "GUI: type  edit aero  -> 'AeroSpace' (from conf/edit.json); Enter opens aerospace.toml in your editor.   CLI: ml run 'edit aero'",
    "execute": "GUI: type  execute help  -> your help script; Enter runs it (terminal or background, as conf/execute.json says).   CLI: ml run 'execute help' --dry-run  (shows what would run)",
    "favorites": "GUI: type  favorites  -> your list, the first row is the shutdown of the three computers; type  favorites content  -> 'content_creation'; Enter runs it.   CLI: ml search -- favorites  (the list)  ·  ml run 'favorites content_creation' --dry-run  (shows what would run)",
    "docker": "GUI: type  docker  -> the list; docker searx start  starts Docker and SearXNG, docker searx stop  stops SearXNG and quits Docker Desktop.   CLI: ml run 'docker searx start' --dry-run  (shows what would run)",
    "unlock": "CLI: ml unlock keepassxc   (opens passwords.kdbx with the Keychain secret keypasswd)  ·  ml unlock Passwords  (opens the Passwords app and types the secret basic).   GUI: favorites keepassxc  /  favorites passwords",
    "secret": "GUI: secret google  -> 'google  password_of_google'; Enter copies it.   CLI: ml secret google  prints  password_of_google",
    "secret-set": "GUI: secret-set google my new password  -> row 'Save google in the Keychain'; Enter saves.   CLI: ml secret-set google 'my new password'",
    "keep_secret": "GUI: keep_secret  -> your editor opens secrets.env with  google=password_of_google ; change it, save; the next  secret  moves it into the Keychain.   CLI: none (edit the file, then run ml secret)",
    "emoji": "GUI: emoji smileys sleep  -> 😴 sleeping face ...; Enter copies and pastes it.   CLI: ml emoji flags spain --copy  prints 🇪🇸 and copies it",
    "emoji-add": "GUI: emoji-add brain  -> row 'Add 🧠 brain to my_favorites'; Enter adds it.   CLI: ml emoji-add 🧠   (or  ml emoji-add earth  and choose a number)",
    "emoji-remove": "GUI: emoji-remove brain  -> row 'Remove 🧠 brain from my_favorites'; Enter removes it.   CLI: ml emoji-remove 🧠",
    "shutdown": "GUI: type  shutdown  -> Enter -> 'Are you sure?' -> Yes.   CLI: ml run shutdown --dry-run  shows the steps without doing anything",
    "reboot": "GUI: type  reboot  -> Enter -> 'Are you sure?' -> Yes.   CLI: ml run reboot --dry-run",
    "screenshot": "GUI: screenshot reg  -> 'screenshot region'; Enter, then drag over the area.   CLI: ml run 'screenshot region' --yes",
    "weather": "GUI: weather  -> one line such as '☀️ +21°C' in the window; Esc closes it.   CLI: ml run weather --yes",
    "timer": "GUI: timer 5m  -> a clock counts down (menu bar too); Enter on the row cancels it.   CLI: ml timer 5m   ·   ml timer list   ·   ml timer cancel all",
    "about": "GUI: about  -> version, fingerprint of your files; the row 'all' copies everything for a bug report.   CLI: ml about   ·   ml --version",
    "explain": "GUI: explain recursion  -> a terminal opens and the answer is written as it is produced.   CLI: ml explain recursion",
    "deep_study": "GUI: deep_study entropy  -> a terminal with the deeper explanation.   CLI: ml deep-study entropy",
    "describe_image": "GUI: describe_image ~/Pictures/a.png  (no file = your newest screenshot).   CLI: ml describe-image ~/Pictures/a.png",
    "quotes": "GUI: quotes create /path/page.md -> a terminal opens and shows quotes for that article (nothing is written).   quotes add The computer was born to solve problems that did not exist before. -- Anonymous -> it is appended to your fortunes file.   CLI: ml quotes create page.md   ·   ml quotes add \"text -- Author\"",
    "myollama": "GUI: myollama ;pmath  -> a terminal opens; the prompt and Temporal/document.md go to Ollama and the answer is written as it is produced.   CLI: ml myollama pmath   ·   ml myollama --list",
    "shortcuts": "GUI: shortcuts  -> a big window with all your shortcuts in sections; Esc closes it.   CLI: ml shortcuts   ·   ml shortcuts --print",
    "prayer": "GUI: prayer -> the four steps. prayer create (text to edit in VS Code, clipboard, image prompt); prayer image a lamb on a green hill (ONE new picture per command, nothing deleted); prayer website; prayer facebook.   CLI: ml prayer create, ml prayer image \"prompt\"",
    "explain_openrouter": "GUI: explain_openrouter recursion  -> a terminal opens; the answer comes from OpenRouter as it is produced.   CLI: ml explain-openrouter recursion",
    "deep_study_openrouter": "GUI: deep_study_openrouter entropy  -> a terminal with the deeper explanation (OpenRouter).   CLI: ml deep-study-openrouter entropy",
    "describe_image_openrouter": "GUI: describe_image_openrouter ~/Pictures/a.png  (no file = your newest screenshot).   CLI: ml describe-image-openrouter ~/Pictures/a.png",
    "find_image": "GUI: (none).   CLI: ml find-image ~/Pictures religious --names-only   prints the paths of the pictures about 'religious'",
    "copy_image_topic": "GUI: copy_image_topic ~/Pictures | religious | ~/Desktop/rel .   CLI: ml copy-image-topic ~/Pictures religious ~/Desktop/rel --dry-run",
    "briefing": "GUI: daily briefing  -> a terminal prints your day (calendar, mail, to-do).   CLI: ml daily-briefing --raw  (without the model)",
    "daily_gospel": "GUI: daily_gospel  -> the finished prayer opens in the browser (made first, about 30 minutes, if it does not exist yet).   CLI: ml daily-gospel --open",
    "daily_gospel_post": "GUI: daily_gospel_post  -> confirm; a terminal writes DATE.md and copies it to the server. Then open http://192.168.1.46:1313/prayer/DATE/.   CLI: ml daily-gospel-post --dry-run  (only prints the ssh/scp commands)",
    "daily_gospel_facebook": "GUI: daily_gospel_facebook  -> a terminal; Chrome opens Facebook; you sign in, open Create post -> Photo/video, press Enter; the text and 3 pictures appear; you press Post.   CLI: ml daily-gospel-facebook --copy-only  (only the clipboard)",
    "daily_gospel_image": "GUI: daily_gospel_image  -> three pictures from today's Gospel in ~/Pictures/daily-gospel.   CLI: ml daily-gospel-image --prompt-only  (only the prompt, no pictures)",
    "create_image": "GUI: create image a red fox in the snow ~/Pictures/fox  -> a terminal makes the picture and opens it.   CLI: ml create-image a red fox in the snow ~/Pictures/fox",
    "check_links": "GUI: check links calculus/x.md  -> a terminal shows the report (works / broken / cannot verify).   CLI: ml check-links calculus/x.md --hide-ok",
    "check_website": "GUI: check website  -> a terminal checks every page; the report is Temporal/check-website.md.   CLI: ml check-website --section calculus --show-ok",
    "shrink_images": "GUI: shrink images  -> row 1 shows what could be saved, row 2 does it (originals backed up).   CLI: ml shrink-images --apply",
    "fix_front": "GUI: fix front  -> row 1 tries 3 pages, row 2 asks about all, row 3 does it (pages backed up).   CLI: ml fix-front-matter --limit 3   ·   ml fix-front-matter --apply",
    "fix_description": "GUI: fix description  -> row 1 tries 3 pages, row 2 writes all, row 3 does it (pages backed up).   CLI: ml fix-description --limit 3   ·   ml fix-description --apply",
    "fix_alt": "GUI: fix alt  -> row 1 tries 3 pictures, row 2 describes all, row 3 does it (pages backed up).   CLI: ml fix-alt --limit 3   ·   ml fix-alt --apply",
    "obsidian": "GUI: obsidian todo  -> Obsidian opens the document on workspace O; obsidian addText a note  -> one line is added.   CLI: ml obsidian todo   ·   ml obsidian addLink https://x.org Title",
    "news": "GUI: news technology  -> the headlines; Enter opens one in Zen; the first row refreshes.   CLI: ml news technology --limit 10",
    ";": "GUI: type ;p  -> your prompt snippets; Enter on ;pexplain copies and pastes its text.   CLI: ml run ';pexplain'  (quote it: ; is special in the shell)",
    "links": "GUI: yt lofi beats  -> 'Search youtube.com for lofi beats'; Enter opens it in a new Zen tab.   CLI: ml search -- 'yt lofi beats'",
    "": "CLI: ml doctor  prints ✔ / ! lines (what works, what is missing).   ml report  prints everything to paste in a bug report.",
}


def example_of(word: str) -> str:
    """The worked example of a word, or "" when there is none (`dict.get(key, default)`)."""
    return EXAMPLES.get(word, "")


def words(config) -> list:
    """The launcher words that `help <word>` understands."""
    return [e.word for e in entries(config) if e.word and e.word not in (";", "links")] + ["daily-gospel-facebook", "gospel-facebook", "daily-gospel-post", "gospel-post", "daily-gospel", "daily-gospel-image", "gospel", "daily", "daily_briefing", "deep-study", "describe-image", "explain-openrouter", "prayer", "deep-study-openrouter", "describe-image-openrouter", "copy-image-topic", "find-image", "create-image"]
