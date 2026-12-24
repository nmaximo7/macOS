"""
mymanual_engine.py - the manuals (`ml COMMAND -h`) of the engine commands, secrets and emoji. See myclihelp.py for how they are used.

One register(...) call per command. Every option and positional word of the command MUST have an entry in `args`
(tests/test_clihelp.py fails otherwise). `gui` says what to type in the launcher window for the same thing.
"""

from myclihelp import register

register(
    "search",
    summary="the suggestions the launcher window shows for what you typed",
    what="""
    Prints the list of suggestions (rows) that the launcher window would show for the text you typed, best match first, plus the
    text that the Tab key would autocomplete. It is called on EVERY keystroke by the window, so it is fast and it changes nothing.

    Why use it in a terminal: to see what the launcher would do before pressing Enter, to find the exact item id for `ml run --id`,
    and to test a new setting (quicklinks, favorites, snippets) without opening the window.

    The words you type are exactly the words of the window: `obs` finds Obsidian, `kill ghostty` finds the running Ghostty,
    `yt cats` is a web search, `;bsite` is a snippet, `check website` is the website check.
    """,
    args={
        "query": """What you typed, as separate words (quotes are optional). Nothing = every item the launcher knows, in the order of your history.
        Careful: a word that starts with a dash is read as an option, so write `ml search -- -x` (the two dashes mean "no more options").
        A `;` must be quoted in a terminal, because the shell treats it as the end of a command: `ml search ';bsite'`.""",
        "--limit": """At most N rows (a whole number). Default: the setting search.max_results of conf/myconfiguration.json (8 in the window).
        Use a bigger number to see more of a long list, e.g. all your apps: `ml search --limit 200`.""",
    },
    gui={"query": "type the same words in the window.", "--limit": "setting search.max_results (and search.max_browse_results when you browse a list)."},
    gui_note="Open the window (Command+D), type the words; the rows you see are what this command prints. Enter does the first row (see `ml run`).",
    examples=[
        ("ml search obs", "the rows for `obs` (Obsidian and anything else that matches), best first, then the autocompletion."),
        ("ml search --limit 3 check website", "only the three best rows for `check website`."),
        ("ml search --json yt cats", "the same rows as JSON, for a script."),
    ],
    exits="0 there are matches; 1 no match for what you typed (it prints `no match for ...`); 2 wrong use (the manual is printed).",
    touches="Reads the configuration, your history (to rank favourites first) and the list of installed apps. Writes nothing.",
    see="docs/use_cli.md (section 3), docs/use_gui.md.",
)

register(
    "complete",
    summary="only the text the Tab key would write",
    what="""
    Prints ONLY the autocompletion: the text that pressing Tab in the launcher window would put in the search box.
    `ml complete obs` prints `run obsidian`. It exists so that shells and scripts can reuse the window's logic.
    """,
    args={"query": "What you typed (separate words). Nothing prints nothing. A leading dash needs `--` first: `ml complete -- -x`."},
    gui={"query": "press Tab in the window."},
    gui_note="Type the beginning of a word in the window and press Tab.",
    examples=[("ml complete obs", "prints `run obsidian`.")],
    exits="0 always; 2 wrong use.",
    touches="Reads the configuration and the app list. Writes nothing.",
    see="docs/use_cli.md.",
)

register(
    "run",
    summary="do the best match (the Enter key), or one exact item",
    what="""
    Does what pressing Enter does in the window: finds the best match for your words and runs it (opens an app, starts a command,
    opens a web search, copies a snippet...). Or, with --id, runs exactly one item you name.

    Dangerous commands are protected: `shutdown` and `reboot` ask "Are you sure? [y/N]" and only `y` or `yes` continues.
    In --json mode nothing is ever asked, so a protected command does nothing unless you also give --yes (by design).
    Use --dry-run the first time you try anything that changes the Mac: it prints the steps and does none of them.
    """,
    args={
        "query": """Words to search; the BEST match is run. Quote anything with a `;` (the shell would cut the line): `ml run ';bsite'`.
        If you are not sure what would run, add --dry-run, or look first with `ml search`.""",
        "--id": """Run exactly this item instead of searching. Ids come from `ml list` and `ml search --json`, for example app:Obsidian,
        cmd:shutdown or ai:check_website. Needed by scripts that must not depend on the ranking.""",
        "--dry-run": "Show what would happen and do nothing: no app is opened, nothing is shut down, no file is written. The safe way to learn a command.",
        "--yes": "Do not ask for confirmation. Use it in scripts, or when you are sure. Without it, protected items (shutdown, reboot, force quit...) ask first.",
        "--text": """What was typed in the search box. Only needed together with --id, for items whose action depends on the words,
        such as quicklinks (`yt cats`) and `kill gh`: `ml run --id link:yt --text 'yt cats'`.""",
        "--force": "Only for `kill`: force quit at once, without first asking the application to quit politely (the app may lose unsaved work).",
    },
    gui={"query": "type the words and press Enter.", "--id": "arrow keys to the row, Enter.", "--dry-run": "none: the window always really does it (it asks when it is dangerous).",
         "--yes": "the window shows its own confirmation dialog.", "--text": "the text in the search box.", "--force": "type `kill NAME`, Enter; if the app does not quit the window asks `Force quit now?`."},
    gui_note="Type the words, press Enter. Dangerous items show a confirmation window.",
    examples=[
        ("ml run 'run Safari'", "opens Safari (and, with AeroSpace on, goes to its workspace)."),
        ("ml run shutdown --dry-run", "prints the shutdown steps, shuts nothing down."),
        ("ml run 'kill ghostty' --force", "force quits Ghostty immediately."),
        ("ml run --id app:Obsidian", "runs exactly Obsidian, whatever the ranking says."),
        ("ml run 'docker searx start' --dry-run", "shows the commands of that docker entry without starting Docker."),
    ],
    exits="0 it was done (or --dry-run); 1 it failed, nothing matched, or you answered no; 2 wrong use, for example no words (the manual is printed). An item that needs confirmation and gets no terminal says `needs confirmation: run again with --yes` and exits 1.",
    touches="Whatever the item does: opens apps and web pages, runs the commands of conf/execute.json, favorites.json or docker.json, copies to the clipboard, shuts the Mac down. Updates your history (which makes frequently used items rise).",
    see="docs/use_cli.md (section 3), docs/use_gui.md, docs/settings.md.",
)

register(
    "list",
    summary="every item the launcher knows",
    what="""
    Prints every static item the launcher knows, one per line: commands, hints, applications, snippets and quicklinks, with their ids.
    With --json it is a list of objects. It is the complete catalogue behind the window, useful to find the id for `ml run --id`.
    """,
    args={},
    gui_note="Open the window and type nothing: the first rows are the same list in your order of use.",
    examples=[("ml list", "one item per line."), ("ml list --json", "the same, for a script.")],
    exits="0 always; 2 wrong use.",
    touches="Reads the configuration and scans the application folders. Writes nothing.",
    see="docs/use_cli.md.",
)

register(
    "history",
    summary="what you use most (what makes items rise in the list)",
    what="""
    The launcher counts how many times you use each item, so your favourites come first. This command prints that table, or forgets it.
    A missing or damaged history file simply means "no history": the launcher never refuses to work because of it.
    """,
    args={"--clear": "Forget everything: deletes the history file. The ranking goes back to alphabetical order of relevance. Cannot be undone.",
          "--limit": "How many items to print (default 20). The list is sorted by number of uses, most used first."},
    gui={"--clear": "none (terminal only).", "--limit": "none (terminal only); the window just uses the order."},
    gui_note="No window equivalent: the window uses the history silently to order the rows.",
    examples=[("ml history --limit 5", "your five most used items."), ("ml history --clear", "starts counting from zero.")],
    exits="0 always; 2 wrong use.",
    touches="Reads (and with --clear deletes) the usage file named by usage_file in your settings (`ml config` shows it). If usage.enabled is off in the settings it only says that history is switched off.",
    see="docs/use_cli.md.",
)

register(
    "secret",
    summary="print a secret (its value as it is) from the Keychain",
    what="""
    Prints the value of a secret kept in the macOS Keychain, as it is and nothing else, so that `PW=$(ml secret google)` works inside
    other shell commands. Without a name it prints every `name = value` pair. The Keychain is the ONLY place where secrets live: never in
    a file of the project, never in a chat.

    The name is looked up in your secrets file (the list of names, see `keep_secret`) and directly in the Keychain.
    Warning: a value printed in a terminal stays in the scrollback; a value typed on a command line stays in your shell history.
    """,
    args={"name": "The secret name, for example `google`. Without it, every `name = value` pair is printed (so look around you first)."},
    gui={"name": "type `secret google` (Enter copies the value; the clipboard is emptied after secret.clear_seconds, 30 s). `secret` alone lists every name with its value."},
    gui_note="`secret` shows the names; `secret google` shows the value and Enter copies it; `keep_secret` opens the secrets file in your editor.",
    examples=[("ml secret google", "prints only the value."), ("ml secret", "every pair.")],
    exits="0 found; 1 the name does not exist (the error lists the names you have) or there are no secrets yet; 2 wrong use.",
    touches="Reads the macOS Keychain (service from secret.keychain_service, `justtothepoint-toolkit`) and the secrets file (secret.file). Moves new name=value lines from the file into the Keychain. Never writes a value to a project file.",
    see="docs/secrets.md.",
)

register(
    "secret-set",
    summary="save a secret in the Keychain",
    what="""
    Creates or replaces a secret in the macOS Keychain and adds its NAME to your secrets file (the value is never written to a file).
    Without a value you are asked for it, which is better: a value typed on the command line stays in your shell history and is
    visible in `ps` for a moment (fine on a private Mac, but not ideal).
    """,
    args={
        "name": "The secret name, for example `google` or `OPENROUTER_API_KEY`. It becomes the Keychain account.",
        "value": "The value (optional; several words are joined with spaces, so `secret-set wifi my home password` works). Without it you are asked, and what you type is shown or hidden as secret.input_echo says. Use quotes if the value has special characters.",
        "--notes": "Also write the private_notes of the entry (extra text kept with the secret). `\\n` means a new line: `--notes 'line one\\nline two'`.",
    },
    gui={"name": "type `secret-set google VALUE` and press Enter on the row `Save google in the Keychain`.", "value": "the rest of the words you typed.", "--notes": "none here: use `secret-notes` in a terminal."},
    gui_note="`secret-set google my new password`, then Enter on the row that offers to save it.",
    examples=[("ml secret-set google", "asks for the value, so it is not left in your history."), ("ml secret-set wifi my home password", "a value with spaces."), ("ml secret-set bank --notes 'PIN 1234\\nbranch 5'", "value asked; two note lines.")],
    exits="0 saved; 1 cancelled, empty value, or the Keychain refused (see the message); 2 the name is not good (only letters, digits, _ . - are allowed) or wrong use.",
    touches="Writes one item in the macOS Keychain (service justtothepoint-toolkit) and the name in secret.file.",
    see="docs/secrets.md.",
)

register(
    "secret-notes",
    summary="write the private_notes (many lines) of a secret",
    what="""
    Edits the private_notes of an existing secret: free text kept with it in the Keychain (recovery codes, security questions, PINs...).
    Without TEXT you type the lines in the terminal and finish with Ctrl-D; an empty text removes the notes.
    """,
    args={"name": "The secret whose notes you edit.", "text": "The notes in one go; `\\n` means a new line. Without it, lines are read from the terminal until Ctrl-D (nothing typed = remove the notes)."},
    gui={"name": "to READ many-line notes type `secret private_vault`.", "text": "none (terminal only)."},
    gui_note="Reading: `secret NAME` shows the notes block. Writing is terminal only.",
    examples=[("ml secret-notes google 'code 1\\ncode 2'", "two lines."), ("ml secret-notes google", "type the lines, Ctrl-D to finish (empty = remove).")],
    exits="0 saved (or removed); 2 the name is not good (letters, digits, _ . -) or wrong use.",
    touches="Writes the notes block of one Keychain item.",
    see="docs/secrets.md.",
)

register(
    "copy-secrets",
    summary="Keychain secrets joined by a separator into the clipboard",
    what="""
    Reads several secrets from the Keychain, joins their VALUES with a separator and puts the result in the clipboard, never on the screen.
    It is meant for login forms: `ml copy-secrets --sep ';' userName password` copies `user;password`, which an Espanso or favorites entry
    can then paste and split. After some seconds the clipboard is emptied if you have not changed it.
    """,
    args={
        "names": "The Keychain secret names, in the order their values are joined.",
        "--sep": "The text between the values (default `;`). In a terminal quote it: the shell reads a bare `;` as the end of the command.",
        "--clear-after": "Seconds until the clipboard is emptied, but only if you did not copy something else meanwhile (default 30; 0 = never).",
        "--lengths": "Also print how many characters each secret has (never the secret itself): a safe way to check you copied the right ones.",
    },
    gui={"names": "the favorites entry (for example `favorites bankinter`) calls this command for you.", "--sep": "set inside the favorites entry.", "--clear-after": "set inside the favorites entry.", "--lengths": "none."},
    gui_note="Use a favorites entry (conf/favorites.json) that runs this command; the window shows it under `favorites`.",
    examples=[("ml copy-secrets --sep ';' userName password", "clipboard = user;password, emptied after 30 s."), ("ml copy-secrets --lengths userName password", "also prints `userName: 12 characters`.")],
    exits="0 copied; 1 a secret cannot be read from the Keychain (nothing is copied); 2 no names given or wrong use.",
    touches="Reads the Keychain, writes the clipboard (pbcopy) and empties it later. Prints no secret.",
    see="docs/secrets.md (section 9).",
)

register(
    "unlock",
    summary="open a password app with the secret kept in the Keychain",
    what="""
    Opens a password manager and unlocks it with the master password kept in the Keychain, so you never type or paste it.
    The apps and their Keychain keys are listed in conf/myconfiguration.json, section unlock.apps. KeePassXC receives the password through
    a pipe (it never appears on the command line). The macOS Passwords app gets it typed by AppleScript, which needs the Accessibility
    permission for your terminal.
    """,
    args={"app": "The app name as written in unlock.apps, for example `keepassxc` or `Passwords`. Without a name it prints the configured names and exits with 2."},
    gui={"app": "no launcher word of its own: use the favorites `keepassxc` and `passwords` (type `favorites keepassxc`)."},
    gui_note="Type `favorites keepassxc` (or `favorites passwords`) and press Enter.",
    examples=[("ml unlock keepassxc", "opens passwords.kdbx and unlocks it."), ("ml unlock Passwords", "opens the Passwords app and types the secret.")],
    exits="0 opened; 1 the secret cannot be read or the app did not open; 2 no name, or a name that is not in unlock.apps (the message lists the configured ones).",
    touches="Reads one Keychain secret, starts the app; for Passwords it sends keystrokes through System Events.",
    needs="The app installed; for Passwords the Accessibility permission for your terminal (System Settings > Privacy & Security).",
    see="docs/secrets.md.",
)

register(
    "emoji",
    summary="find an emoji by category or name and copy it",
    what="""
    Lists emoji by category or by name, like the launcher's `emoji` word. Categories: my_favorites, smileys, people, animals, food, travel,
    activities, objects, symbols, flags (short forms such as `fav`, `smiley`, `sym` work). Words search by name: `brain`, `flags spain`.
    Skin tones and families are not included: use the macOS picker (Control+Command+Space).
    """,
    args={"query": "A category and/or words: `smileys happy`, `brain`, `flags spain`. Nothing = the list of categories.",
          "--copy": "Copy the FIRST emoji of the list to the clipboard (the window does this and pastes it where you were typing).",
          "--limit": "How many to show (default 50; 0 = all of them)."},
    gui={"query": "type `emoji smileys happy`.", "--copy": "Enter on a row copies and pastes it.", "--limit": "none (the window scrolls)."},
    gui_note="`emoji` shows the categories, `emoji brain` searches, Enter copies (and pastes where you were typing, setting emoji.paste).",
    examples=[("ml emoji", "the categories."), ("ml emoji flags spain --copy", "prints the Spanish flag and copies it."), ("ml emoji smileys --limit 0", "every smiley.")],
    exits="0 shown (or copied); 1 nothing matched, or --copy could not reach the clipboard; 2 wrong use.",
    touches="Reads your favorites file (emoji.favorites_file); with --copy writes the clipboard.",
    see="docs/emoji.md.",
)

register(
    "emoji-add",
    summary="add an emoji to my_favorites",
    what="""
    Adds an emoji to your favorites list, which shows first in every search and in `emoji my_favorites`. Give the emoji itself or words;
    when several match you choose a number.
    """,
    args={"query": "The emoji itself (🧠) or words that find it (`brain`)."},
    gui={"query": "type `emoji-add brain`, then Enter on the row `Add 🧠 brain to my_favorites`."},
    gui_note="`emoji-add brain`, Enter on the row you want.",
    examples=[("ml emoji-add 🧠", "added at once."), ("ml emoji-add earth", "several matches: you choose a number.")],
    exits="0 added (or it was already there: it says so); 1 nothing matched; 2 you gave no emoji or words.",
    touches="Writes your favorites file (emoji.favorites_file, ~/.config/mylauncher/emoji-favorites.json).",
    see="docs/emoji.md.",
)

register(
    "emoji-remove",
    summary="take an emoji out of my_favorites",
    what="Removes an emoji from your favorites list only; the emoji is still found by `emoji`.",
    args={"query": "The emoji itself (🧠) or words that identify it among your favorites (`brain`)."},
    gui={"query": "type `emoji-remove brain`, Enter on the row `Remove 🧠 brain from my_favorites`."},
    gui_note="`emoji-remove brain`, Enter.",
    examples=[("ml emoji-remove 🧠", "removes it from your favorites.")],
    exits="0 removed (or it was not there: it says so); 1 nothing in my_favorites matches; 2 wrong use.",
    touches="Writes your favorites file.",
    see="docs/emoji.md.",
)
