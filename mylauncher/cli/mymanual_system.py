"""
mymanual_system.py - manuals of the small tools (timer, news, shortcuts, searx), Docker/Tor/containers, moving the project and keeping it healthy.
See myclihelp.py.
"""

from myclihelp import register

register(
    "timer",
    summary="a timer: notification and sound at the end",
    what="""
    Starts a timer in the background and returns at once. At zero you get a notification, a loud sound, a spoken message and, if the launcher window is
    running, a big clock and confetti. Several timers can run at the same time.

    Times: 90 (seconds), 90s, 5m, 1h30m, 1:30 (= 1 minute 30 seconds), at most 24 hours. Two special words: `list` shows the running timers,
    `cancel` stops one (`cancel ID`) or all of them (`cancel all`).
    """,
    args={"time": "A duration (90, 5m, 1h30m, 1:30), or the word `list`, or `cancel [all|ID]`. Anything that is not a time gives exit code 2 and a list of valid forms.",
          "--dry-run": "Show what would happen (the timer that would start) and start nothing."},
    gui={"time": "type `timer 5m` (the clock counts down on screen and in the menu bar); `timer` alone lists the running ones and Enter cancels.", "--dry-run": "none."},
    gui_note="`timer 90`, `timer 5m`, `timer 1h30m`, `timer 1:30`. A big clock counts down in the last 30 seconds (timer.big_clock_seconds).",
    examples=[("ml timer 5m", "rings in five minutes."), ("ml timer 1h30m", "an hour and a half."), ("ml timer list", "the running timers with their ids."), ("ml timer cancel all", "stop every timer.")],
    exits="0 started / listed / cancelled; 1 it could not be started; 2 the text is not a time.",
    touches="Writes a small file per timer in timer.folder (~/.config/mylauncher/timers) and starts a background process; plays timer.sound, speaks timer.speak, sends a notification.",
    see="docs/use_cli.md (section 4.4), docs/settings.md (section timer).",
)

register(
    "news",
    summary="the newest headlines of your RSS feeds",
    what="""
    Prints the newest headlines of the feeds in conf/feeds.json, newest first, with their age and source. The feeds are grouped in categories
    (latest, games, finance, technology, or your own). Answers are cached for a few minutes (news.cache_minutes) so repeating the command is instant.
    """,
    args={"words": "A category (news, games, finance, technology...) and/or words that must appear in the headline: `finance bitcoin`. Nothing = the default category (news.default_category).",
          "--refresh": "Download the feeds now, whatever the cache says.",
          "--limit": "At most N headlines (default 20; 0 = all).",
          "--days": "Only the last N days (default news.days, 7).",
          "--summary": "Also print each headline's summary under it.",
          "--list": "List the categories (with how many feeds each has) and stop."},
    gui={"words": "type `news`, `news games`, `news finance bitcoin` (Enter opens the article).", "--refresh": "the first row of the window refreshes.", "--limit": "none.", "--days": "setting news.days.", "--summary": "none.", "--list": "type `news` for the categories."},
    gui_note="`news` shows the latest headlines in the window; Enter opens an article; the first row refreshes the feeds.",
    examples=[("ml news", "the default category, 20 headlines."), ("ml news technology --limit 10 --days 2", "ten tech headlines of the last two days."), ("ml news finance bitcoin --summary", "finance headlines containing bitcoin, with summaries."), ("ml news --list", "the categories.")],
    exits="0 headlines shown (or categories listed); 1 no headline found (try --refresh or --days 30) or the feeds file is wrong.",
    touches="Fetches the feeds over the internet (a failing feed is reported, the others still work); keeps a cache in news.cache_folder (~/Library/Caches/mylauncher).",
    see="docs/use_cli.md (section 4.3), conf/feeds.json.",
)

register(
    "shortcuts",
    summary="the big shortcuts window",
    what="""
    Opens a big window with all your shortcuts in sections (AeroSpace keys, launcher words, shell functions, scripts); Esc closes it. With --print
    the same list is printed as text in the terminal instead. The sections come from conf/shortcuts.json; AeroSpace bindings and shell functions can be listed automatically.
    """,
    args={"--print": "Print the shortcuts as text in the terminal instead of opening the window (useful over ssh or in a script)."},
    gui={"--print": "none: type `shortcuts` for the window."},
    gui_note="Type `shortcuts`. Esc closes the window.",
    examples=[("ml shortcuts", "opens the window."), ("ml shortcuts --print", "the same list as text.")],
    exits="0 shown; 1 the shortcuts file has a problem (the message says which).",
    touches="Reads conf/shortcuts.json (and aerospace.toml / your shell files for the automatic sections). Writes nothing.",
    see="docs/shortcuts.md.",
)

register(
    "searx",
    summary="one polite search in your own SearXNG (Docker)",
    what="""
    Asks your private SearXNG search engine ONE question and prints the answers. SearXNG runs in Docker, so start it first (launcher: `docker searx start`)
    and, because Docker Desktop is heavy, STOP it when you are done (`docker searx stop` also quits Docker Desktop). The search is deliberately polite: one request, no hammering of the engines.
    """,
    args={"query": "What to search for, plain words (`properties of groups`). Nothing gives exit code 2."},
    gui={"query": "type `docker search_searx properties of groups`; the answer is printed in a terminal."},
    gui_note="`docker searx start`, then `docker search_searx YOUR QUESTION`, then `docker searx stop`.",
    examples=[("ml searx properties of groups", "the merged results from your SearXNG.")],
    exits="0 results found; 1 nothing found or SearXNG is not running; 2 no question given.",
    touches="Sends one request to your SearXNG at http://localhost:8080; the engines it asks see the question.",
    needs="Docker Desktop running with the SearXNG container (`docker searx start`).",
    see="docs/docker.md.",
)

register(
    "tor",
    summary="Tor in Docker: start, stop, monitoring",
    what="""
    Runs a Tor proxy in a Docker container, and monitors through it. `monitoring` shows your public IP as the Tor network sees it and checks that
    your website answers through Tor (tor.monitor_urls). Remember the rule for Docker: start it only when needed and stop it afterwards.
    """,
    args={"action": "start = start the Tor container; stop = stop it; monitoring = check your public IP and the addresses through Tor.",
          "urls": "monitoring only: the addresses to check (default: tor.monitor_urls, https://justtothepoint.com)."},
    gui={"action": "type `docker tor start`, `docker tor stop`, `docker tor monitoring`.", "urls": "setting tor.monitor_urls."},
    gui_note="`docker tor start | stop | monitoring`.",
    examples=[("ml tor start", "starts Docker (if needed) and the Tor container."), ("ml tor monitoring https://justtothepoint.com", "is my site reachable through Tor?"), ("ml tor stop", "stops the Tor container.")],
    exits="0 fine; 1 a problem or a site is DOWN; 2 wrong use.",
    touches="Starts or stops a Docker container; for monitoring sends requests through the proxy on tor.port (9050) and to tor.ip_check_url.",
    needs="Docker Desktop (the command starts it if needed; stop it afterwards).",
    see="docs/docker.md (section 11).",
)

register(
    "container",
    summary="throw-away Docker containers (kasm, tor-browser, gimp, ubuntu, hollywood)",
    what="""
    Starts and stops throw-away Docker containers: kasm, tor-browser, gimp, ubuntu, hollywood. They are ALWAYS REMOVED when stopped, so nothing stays on the Mac.
    `delete-all` removes EVERY container on the Mac (running or not), including ones that are not yours: use it with care.
    """,
    args={"action": "start = start the container NAME; stop = stop AND remove it; delete-all = remove EVERY container (no NAME needed).",
          "name": "Which container: kasm, tor-browser, gimp, ubuntu or hollywood. Not needed for delete-all."},
    gui={"action": "type `docker kasm start`, `docker gimp stop`, `docker delete containers`...", "name": "the word before start/stop in the launcher."},
    gui_note="`docker NAME start|stop` and `docker delete containers`.",
    examples=[("ml container start gimp", "starts GIMP in a container."), ("ml container stop gimp", "stops and removes it."), ("ml container delete-all", "removes every container.")],
    exits="0 fine; 1 a problem; 2 wrong use (for example start with no name).",
    touches="Starts, stops and removes Docker containers.",
    needs="Docker Desktop.",
    see="docs/docker.md (section 12).",
)

register(
    "export",
    summary="pack the whole project into one zip to move it to another Mac",
    what="""
    Packs the whole mylauncher folder (code, docs, your conf/) into ONE zip with a PORTABLE-CHECKLIST.md that says what to redo on the other Mac.
    It leaves out the .venv, caches and every secret VALUE (only the secret NAMES are listed: the values stay in the Keychain of this Mac).
    """,
    args={"file": "The zip to write (default ~/Downloads/mylauncher-export-DATE.zip).", "--without-conf": "Leave conf/ out: the other Mac starts from defaults/ (use it when your settings are Mac-specific)."},
    gui={"file": "none (terminal only).", "--without-conf": "none."},
    gui_note="Terminal only. To move to another Mac use this, or the portable app (appbuild/).",
    examples=[("ml export", "the zip in ~/Downloads."), ("ml export ~/Desktop/ml.zip --without-conf", "without your settings.")],
    exits="0 packed; 1 the zip could not be written.",
    touches="Reads the project folder; writes the zip. Never includes secrets, .venv or caches.",
    see="docs/portability.md, docs/migration.md.",
)

register(
    "import",
    summary="unpack a package made by `ml export`",
    what="""
    Unpacks a zip made by `ml export`, safely: it never overwrites an existing folder (unless --force) and refuses paths that try to escape the destination. Afterwards
    follow the printed next step (`bash setup.sh` and PORTABLE-CHECKLIST.md).
    """,
    args={"file": "The zip to unpack (made by `ml export`; anything else is refused with an explanation).", "--to": "The folder to unpack into (default: next to the current mylauncher folder).", "--force": "Write over an existing folder. Its .venv is never touched."},
    gui={"file": "none (terminal only).", "--to": "none.", "--force": "none."},
    gui_note="Terminal only.",
    examples=[("ml import ~/Downloads/mylauncher-export-2026-12-22.zip", "unpacks next to this folder."), ("ml import ml.zip --to ~/macOS --force", "into ~/macOS, over an existing copy.")],
    exits="0 unpacked; 1 a problem (not a valid package, the destination exists, a dangerous path).",
    touches="Writes files into the destination folder.",
    see="docs/portability.md, docs/migration.md.",
)

register(
    "adopt-scripts",
    summary="copy your helper scripts INTO the mylauncher folder",
    what="""
    Copies your helper scripts (*.sh and *.conf) into the scripts/ folder inside mylauncher and switches the setting paths.scripts to it, so the project is
    self-contained and moves with one zip. By default it does not overwrite files that are already inside.
    """,
    args={"--from": "The folder that holds your scripts now (default paths.macos/scripts). The command says where to look when it is wrong (exit 2).", "--force": "Overwrite files that are already inside scripts/."},
    gui={"--from": "none (terminal only).", "--force": "none."},
    gui_note="Terminal only.",
    examples=[("ml adopt-scripts --from ~/macOS/scripts", "copy them in."), ("ml adopt-scripts --from ~/macOS/scripts --force", "also replace the copies already inside.")],
    exits="0 copied; 1 a problem; 2 no folder given.",
    touches="Reads your scripts folder; writes into mylauncher/scripts and the paths.scripts setting.",
    see="docs/portability.md.",
)

register("config", summary="where the settings are and what they say",
         what="Prints the path of the configuration file in use (conf/myconfiguration.json, or the one named by --config) and its content; with --json, as JSON with its path. Use it to see which file really counts and the values that are in force.",
         args={}, gui_note="Terminal only (the window uses the same file; `edit` opens it in your editor).", examples=[("ml config", "the file and its content."), ("ml config --json", "the same as JSON.")],
         exits="0 printed.", touches="Reads the settings. Writes nothing.", see="docs/settings.md.")

register("about", summary="which mylauncher is this",
         what="Prints the version, the fingerprint of the files you really run (so you can tell a half-copied zip), the number of files, Python, the configuration used, the hotkey and the models. The `all` row in the window is what to paste in a bug report.",
         args={}, gui_note="Type `about`.", examples=[("ml about", "version, fingerprint, Python, settings."), ("ml about --json", "the same as JSON for a script (`ml --version` prints just the version line).")],
         exits="0 printed (it never fails).", touches="Reads the project files and settings. Writes nothing.", see="docs/use_cli.md.")

register("doctor", summary="check the installation",
         what="Checks the installation and prints one line per check: ✔ fine, ! worth a look, ✘ broken. It looks at the settings, the files, the scripts, the programs the launcher needs (open, osascript, ps) and more. Run it after installing, after moving to another Mac, and when something misbehaves.",
         args={}, gui_note="Terminal only.", examples=[("ml doctor", "the checks, one per line."), ("ml doctor --json", "as JSON for a script.")],
         exits="0 nothing is broken (✔ and ! only); 1 at least one ✘.", touches="Reads the installation. Writes nothing. (Some checks expect a Mac and say so on Linux.)", see="docs/05-troubleshooting.md.")

register("report", summary="everything to paste in a problem report",
         what="Prints, in one go, everything worth pasting into a bug report: version, Python, platform, installed packages, the launch agent state and more. It contains no secrets (no file contents except logs). Paste the whole output in the chat when something is wrong.",
         args={}, gui_note="Type `about`, then the `all` row.", examples=[("ml report", "everything, to paste.")],
         exits="0 printed.", touches="Reads the installation, `launchctl`, and the logs. Writes nothing.", see="docs/05-troubleshooting.md.")

register("crash", summary="summarise the newest 'Python quit unexpectedly' report",
         what="Finds the newest macOS crash report of Python, prints it summarised, and the end of the launcher's log. Paste it in the chat to diagnose a crash.",
         args={}, gui_note="Terminal only.", examples=[("ml crash", "the newest crash report and the end of the app log.")],
         exits="0 always (it says when there is no crash report).", touches="Reads ~/Library/Logs/DiagnosticReports and the app log. Writes nothing.", see="docs/05-troubleshooting.md.")

register("notify-test", summary="send a test notification",
         what="Sends one test notification with the method chosen in notifications.method and prints what to check if you do not see it (Focus / Do Not Disturb, System Settings > Notifications, terminal-notifier). osascript can say `ok` even when macOS hides the banner.",
         args={}, gui_note="Terminal only; the window also shows its own toast after actions.", examples=[("ml notify-test", "sends one notification.")],
         exits="0 sent (see the screen!); 1 it could not be sent.", touches="Sends one notification (osascript or terminal-notifier).", see="docs/05-troubleshooting.md.")

register("espanso-config", summary="keep Espanso from expanding triggers typed into the launcher",
         what="Espanso expands triggers such as ;pmath everywhere you type, including inside the launcher's own search box, which is not what you want there. This command prints (or with --install writes) a small Espanso config file that switches expansion off for the launcher window.",
         args={"--install": "Write the file into Espanso's config folder (otherwise it only prints the text and where to put it)."},
         gui={"--install": "none (terminal only)."}, gui_note="Terminal only.", examples=[("ml espanso-config", "prints the file and where it goes."), ("ml espanso-config --install", "writes it for you.")],
         exits="0 printed or installed; 1 --install could not write the file.", touches="With --install writes one file into Espanso's config folder.", see="docs/settings.md (section expander).")

register("help", summary="aliases, functions, AeroSpace keys, snippets, scripts...",
         what="Prints the same lists the launcher shows when you type `help`: topics aliases, functions, aerospace, espanso, skills, keys, scripts, system and launcher (every command with its launcher word and its terminal twin), plus any command word (`help timer`, `help prayer`). This is DIFFERENT from `ml COMMAND -h`, which is the full manual of one command.",
         args={"query": "A topic and words to filter: `aliases`, `functions deploy`, `launcher`, `timer`. Nothing lists the topics.", "--refresh": "Ignore the remembered answer of slow topics (aliases, system) and compute them again."},
         gui={"query": "type `help`, `help aliases`, `help timer`...", "--refresh": "none."}, gui_note="Type `help` in the window.",
         examples=[("ml help launcher", "every command with its launcher word and its ml twin."), ("ml help functions deploy", "the shell functions that match deploy.")],
         exits="0 shown; 1 nothing matches (the topics are listed).", touches="Reads your shell files, aerospace.toml, Espanso files and the command catalog. Writes a small cache.", see="docs/use_cli.md.")

register("obsidian", summary="open a document in Obsidian (workspace O), or add a link / a note to your Temporal documents",
         what="""
    Obsidian is where you READ your notes, reports and pictures. This command gets them in front of you with one word.

    * `ml obsidian todo` goes to the AeroSpace workspace of Obsidian (Alt + O) and asks Obsidian to open the document called "todo". The names and
      their files are in conf/obsidian.json (todo, agenda, daily, recipes, temporal, links, document, website, squirrel...). Add your own: one {name, path} line.
    * `ml obsidian addLink URL [TITLE]` adds ONE line to the document named by add_link_to (default "links" = Temporal/Links temporal.md):
      `- [Title](URL) - date`. The same URL is never added twice.
    * `ml obsidian addText the note` adds ONE line to the document named by add_text_to (default "temporal" = Temporal/temporalDocument.md):
      `- date time - the note`.
    * `ml obsidian` alone (or --list) lists the names and whether each file exists.

    The documents must live inside a vault that Obsidian already knows (a folder you opened once in Obsidian; your docs folder). Obsidian opens .md, not .txt.
    When the file for addLink / addText does not exist yet, it is created with a heading.
    """,
         args={"name": "A document name from conf/obsidian.json (capitals and dashes do not matter), or addLink, or addText (also add-link, add-text). No name = the list.",
               "words": "addLink: the URL (https://..., http://..., mailto:...) and then an optional title. addText: the note. Put `--` before them when the text starts with a dash.",
               "--list": "List the documents and whether their files exist (the same as giving no name).",
               "--dry-run": "Show what would be opened or added. Opens and writes nothing.",
               "--no-switch": "Do not go to Obsidian's AeroSpace workspace first (stay where you are).",
               "--open": "addLink / addText only: after adding the line, also open the document in Obsidian."},
         gui={"name": "type `obsidian todo` (the rows show every document; Enter opens it).", "words": "type `obsidian addLink https://... title` or `obsidian addText the note`.",
              "--list": "type `obsidian` alone: one row per document.", "--dry-run": "none (terminal only).", "--no-switch": "none (set workspace to \"\" in conf/obsidian.json to never switch).",
              "--open": "none."},
         gui_note="Type `obsidian` for all the documents, `obsidian to` to filter, `obsidian addLink URL title` or `obsidian addText note` to add a line. It runs in the background and notifies when done.",
         examples=[("ml obsidian todo", "open the to-do document on workspace O."), ("ml obsidian", "list the documents."),
                   ("ml obsidian addLink https://justtothepoint.com My site", "add a link line to Temporal/Links temporal.md."),
                   ("ml obsidian addText call the dentist on Monday", "add a dated note to Temporal/temporalDocument.md."),
                   ("ml obsidian website --no-switch", "open the check-website report without changing workspace."),
                   ("ml obsidian todo --dry-run", "show what would happen.")],
         exits="0 opened or added (or listed); 1 unknown name, the file does not exist, or `open` failed; 2 bad addLink / addText words or a broken conf/obsidian.json.",
         touches="Reads conf/obsidian.json. addLink / addText APPEND one line to a Markdown file (creating it and its folders if missing). Opening runs `open obsidian://...` and, if AeroSpace is on, `aerospace workspace O`.",
         needs="Obsidian installed, with the folder of the document opened once as a vault; AeroSpace only for the workspace switch (optional).",
         see="docs/obsidian.md.")
