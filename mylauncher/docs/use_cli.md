# use_cli.md — using mylauncher from a terminal (`ml`)

Written for a novice. `ml` is the **command line** of mylauncher: the same engine that the window uses, but you type commands in a terminal (Ghostty). The window is described in `use_gui.md`; settings in `settings.md`. Version of this text: mylauncher 0.19.38.

Contents: 1 The idea · 2 Options every command has · 3 The basic commands · 4 Every command by topic (with examples) · 5 Exit codes and scripts · 6 Quoting, a beginner's trap

---

## 1. The idea
`ml` is a tiny shell script (`cli/ml`) that starts the Python program `cli/mylauncher.py` with the Python of the launcher's `.venv`. Everything has the form

```
ml COMMAND [words and options]
```
Examples: `ml search obs`, `ml secret google`, `ml emoji brain`, `ml daily-gospel-post --dry-run`.
Why a command line at all? (1) You can try something without opening the window; (2) it is how I (and the tests) check that things work; (3) you can use it in your own scripts: `PW=$(ml secret google)`.
`ml COMMAND -h` prints the FULL manual of any command (every option explained, the launcher equivalent, examples, exit codes; see cli-help.md), and `ml --help` lists the commands. `ml --version` prints the version.
`ml fix-description [--limit 3] [--apply]` writes the description of pages that have none or a repeated one (fix-description.md). `ml fix-front-matter [--limit 3] [--apply]` fills keywords, language and weight with your Ollama model (fix-front-matter.md). `ml fix-alt [--limit 3] [--apply]` writes real alt texts with your Ollama vision model (fix-alt.md). `ml shrink-images [--apply]` lightens images above 1 MB without visible loss (shrink-images.md). `ml obsidian NAME` opens a document in Obsidian (workspace O); `ml obsidian addLink URL [TITLE]` / `addText TEXT` add a line to your Temporal notes (obsidian.md).

## 2. Options every command has
| Option | Meaning |
|---|---|
| `--config FILE` | use another configuration file (default `conf/myconfiguration.json`) |
| `--json` | write the answer as JSON, for programs (the window uses it) |
| `-h`, `--help` | show the options of the command |

Many commands also have `--dry-run` (show what would happen, do nothing) — use it the first time you try something that changes things.

## 3. The basic commands

| Command | What it does |
|---|---|
| `ml search obs` | the suggestions for `obs`, best first, plus the autocompletion (`--limit N`) |
| `ml complete obs` | only the autocompletion: `run obsidian` |
| `ml run obs` | run the best match |
| `ml run --id app:Obsidian` | run one exact item (ids come from `list` / `search`) |
| `ml run 'kill ghostty' --force` | force quit (see `kill`) |
| `ml list` | everything the launcher knows: commands and apps |
| `ml history` | the items you use most (`--clear` forgets them, `--limit N`) |
| `ml config` | which configuration file is used, and its content |
| `ml doctor` | health check: ✔ works, ! missing |
| `ml report` | everything to paste in a problem report |

`ml run` options: `--id ID` (exact item), `--dry-run`, `--yes` (do not ask for confirmation), `--text TEXT` (what was typed, needed with `--id` for quicklinks and `kill`), `--force` (kill: no polite quit first).
**Shutdown is protected:** `ml run shutdown` asks `Are you sure? [y/N]`; only `y` / `yes` continues. Test safely with `ml run shutdown --dry-run`. In `--json` mode nothing is asked, so it does nothing unless `--yes` is given (by design).
`ml search` and `ml run` take the same text as the window. A `;` is special in the shell, so quote snippets: `ml run ';bsite'`. A search that starts with a dash needs `--`: `ml search -- -x`.

## 4. Every command by topic

### 4.1 Secrets (`secrets.md`)
```
ml secret                      every name = value (as it is)
ml secret google               prints only the value:  password_of_google
ml unlock keepassxc            opens passwords.kdbx with the Keychain secret of unlock.apps (also: ml unlock Passwords)
ml tor start|stop|monitoring   Tor in Docker (see docker.md 11); `monitoring` checks your public IP and tor.monitor_urls through Tor
ml container delete-all       remove EVERY Docker container (docker delete containers)
ml container start|stop NAME   throw-away containers kasm, tor-browser, gimp, ubuntu, hollywood; stop always REMOVES them (see docker.md 12)
ml adopt-scripts [--from DIR] [--force]  copy your *.sh/*.conf into scripts/ inside the folder and use them from there (portability.md)
ml export [FILE] [--without-conf]  one zip of the whole folder + PORTABLE-CHECKLIST.md (secret NAMES only)
ml import FILE [--to DIR] [--force]  unpack such a zip safely (no overwrite, no path tricks)
ml copy-secrets --sep ';' A B  put the Keychain secrets A and B in the clipboard, joined by ';' (--lengths: also say how many characters each has) (the favorite bankinter; see secrets.md 9)
ml searx QUESTION              one polite search in your SearXNG (docker searx start first); see docker.md
ml docker ...                  not a command: use  ml run 'docker searx start'  (the list: ml search -- docker)
ml secret-set google 'my new password'    saves it in the Keychain (several words are fine)
ml secret-set google           asks for the value (shown as secret.input_echo says)
ml secret-set google VALUE --notes "line one\nline two"     also writes private_notes
ml secret-notes google "line one\nline two"     the private_notes of an entry
ml secret-notes google         type many lines, finish with Ctrl-D (empty = remove)
```
`ml secret NAME` finds the name in the secrets file, or directly in the Keychain. The value on a command line stays in your shell history and is visible in `ps` for a moment: fine on a private Mac.

### 4.2 Emoji (`emoji.md`)
```
ml emoji                       the categories
ml emoji smileys               a category (50 shown; --limit 0 = all)
ml emoji brain                 search all emoji by name
ml emoji flags spain --copy    search in a category, copy the first one to the clipboard
ml emoji brain --json
ml emoji-add 🧠                add to my_favorites (the emoji itself)
ml emoji-add earth             words: several match, you choose a number
ml emoji-remove 🧠
```

### 4.3 News (`news` section, `conf/feeds.json`)
```
ml news                        the default category (latest), 20 headlines
ml news technology --limit 10
ml news finance bitcoin        words that must appear in the headline
ml news --list                 the categories of your feeds file
ml news games --refresh        download the feeds now (otherwise the cache of a few minutes is used)
ml news technology --days 2 --summary
```
Options: `--refresh`, `--limit N` (0 = all), `--days N`, `--summary` (print each summary), `--list`, `--json`.

### 4.4 Timer
```
ml timer 90        ml timer 5m        ml timer 1h30m        ml timer 1:30
ml timer list                  the running timers
ml timer cancel all            or  ml timer cancel ID
```
It starts a background timer and returns at once; a notification and sound (and the big clock and confetti if the launcher window is running) at the end. `--dry-run` shows what would happen.

### 4.5 Local AI with Ollama (`ollama` section, prompts in `conf/prompts.json`)
```
ml explain quantum entanglement
ml deep-study entropy
ml describe-image ~/Pictures/a.png         (no file = your newest screenshot; --refresh asks again)
ml find-image ~/Pictures religious         the pictures about "religious", one path per line
ml find-image ~/Pictures religious --names-only     no model: only words of the file names
ml copy-image-topic ~/Pictures religious ~/Desktop/rel --dry-run
ml daily-briefing --raw                    what gog and qmd answered, without the model
ml daily-briefing --save                   also writes DATE-briefing.md
```
Hosted versions: `ml explain-openrouter TOPIC`, `ml deep-study-openrouter TOPIC`, `ml describe-image-openrouter [FILE] [--refresh]` (underscore spellings work too). Same prompts as the Ollama commands, answered by OpenRouter; see [llm.md](llm.md).

`find-image` options: `--names-only`, `--refresh`, `--limit N` (look at N pictures per run; Ctrl-C keeps what was learned), `--json`. Exit code 1 if nothing matched. `copy-image-topic` never overwrites: the same file = skipped, a different file with the same name gets `_2`. Underscore forms (`find_image`, `deep_study`...) also work.

### 4.6 Pictures
```
ml check-website [--section S] [--limit N] [--show-ok] [--include-drafts] [--no-online] [--online-url URL] [--report FILE] [--no-frontmatter] [--no-build] [--hugo PATH] [--squirrel] [--squirrel-pages N]   ALL links and images + front matter + duplicates + Hugo build of every page of your Hugo site (local server) + one check of the live site; terminal + Temporal/check-website.md (docs/check-website.md)
ml check-links [PAGE] [--hide-ok]                        do all the links of a page of your website work? (your myPython toolkit; no page = the one you edited last; changes nothing; docs/check-links.md)
ml create-image                                          NO prompt: the text of Temporal/document.md is the prompt (Step 20.60; --folder, --backend, --no-open work too)
ml create-image a red fox in the snow ~/Pictures/fox       (the last word is the folder if it starts with / or ~)
ml create-image a red fox --folder ~/Pictures/fox --backend mflux --no-open
```
Options: `--folder`, `--backend mflux|ollama|openrouter`, `--model M`, `--no-open`. See `images.md`.

### 4.7 The prayer of the day (`prayer.md`, `post.md`, `facebook.md`)
```
ml daily-gospel                      the guided prayer + pictures (made once a day), page opens in the browser
ml daily-gospel --plain              only the reading of the feed
ml daily-gospel --no-images          prayer only (no pictures)
ml daily-gospel --refresh            make it all again
ml daily-gospel --count 1 --folder ~/Pictures/test
ml daily-gospel-image --prompt-only  only the image prompt
ml daily-gospel-post --dry-run       write DATE.md, only PRINT the ssh/scp commands
ml daily-gospel-post                 write DATE.md and copy post + pictures to the server
ml daily-gospel-post --draft         front matter draft: true
ml daily-gospel-post --new-title     ask the model for another title
ml daily-gospel-post --no-upload     only write the file
ml daily-gospel-facebook --copy-only text to the clipboard, no browser
ml daily-gospel-facebook             clipboard + Chrome/Playwright; you press Post
ml daily-gospel-facebook --cdp       use a Chrome you started with --remote-debugging-port=9222
```
```
ml quotes create page.md             propose quotes for an article (writes nothing); without a page: general quotes   (quotes.md)
ml quotes add "text -- Author"       append a quote to your fortunes file (Anonymous without author; refuses duplicates)
ml myollama pmath                    the Espanso prompt ;pmath applied to Temporal/document.md by Ollama (myollama.md); --list, --file F, --model M, --show
ml shortcuts                         the big window with all your shortcuts in sections (Esc closes it): shortcuts.md
ml shortcuts --print                 the same list as text in the terminal
```

**The same, with a review step in between (Step 20.46, `prayer.md`):**
```
ml prayer create                     prayer + pictures + YOUR editable DATE-prayer-revised.md (opened in VS Code, text in the clipboard, image prompt shown)
ml prayer create --refresh           make everything again (the old files are MOVED to an old/ folder, never deleted)
ml prayer create --no-edit           do not open the editor
ml prayer image "prompt"             (older; the launcher uses `create image`) ONE new picture: ..._1NewVersion.jpg, then _2, _3... at each call; nothing old is replaced
ml prayer website                    (makes NOTHING: needs prayer create first) the Hugo post built from YOUR document and the pictures named in it (--dry-run, --no-upload, --draft, --new-title)
ml prayer facebook                   (makes NOTHING: needs prayer create first) the Facebook text from YOUR document (--copy-only, --dry-run, --cdp)
```

**Order of the routine:** `ml daily-gospel-post` first (the website: http://192.168.1.46:1313/prayer/DATE/), then `ml daily-gospel-facebook`. Facebook does not publish on your website. Both make the prayer first if it does not exist. Dashed and underscore spellings (`daily_gospel_post`) both work.

### 4.8 Checking and repairing
| Command | What it does |
|---|---|
| `ml about` (`--json`), `ml --version` | version, fingerprint of the files, Python, configuration |
| `ml doctor` | checks apps, snippets, quicklinks, Espanso, notifications, secrets (permissions), AeroSpace, missing files |
| `ml report` | one block to paste in a bug report (no secrets) |
| `ml crash` | summary of the newest "Python quit unexpectedly" report and the end of the app log |
| `ml notify-test` | sends a test notification and says which method was used |
| `ml espanso-config --install` | keeps Espanso from expanding triggers typed into the launcher |
| `ml help aliases`, `ml help functions deploy`, `ml help launcher`, `ml help timer` | the same help as the window (`--json`, `--refresh`) |

### 4.9 Other launcher words through `ml run`
Every launcher word works through `ml run 'WORD ...'`: `ml run 'edit aero' --dry-run`, `ml run 'execute help'`, `ml run 'favorites content_creation' --dry-run` (the list: `ml search -- favorites`; `ml run favorites` alone is refused, so it can never run the first entry by accident), `ml run weather --yes`, `ml run 'screenshot region' --yes`, `ml run reboot --dry-run`. Words that open a terminal window (`explain`, `create image`, `daily_gospel`…) have their own command above, which is the better way to use them from a terminal.

## 5. Exit codes and scripts
* `0` = done, `1` = nothing matched / cancelled / failed, `2` = wrong use or bad configuration.
* In a script: `ml secret google > /dev/null && echo "it exists"`; `ml find-image ~/Pictures x --names-only || echo "none"`.
* Output goes to the screen; messages and progress go to the error stream, so `ml emoji brain --copy > list.txt` keeps the list clean.

## 6. Quoting: a beginner's trap
The shell (zsh) reads your line before `ml` sees it. Things that are special: `;`, `&`, `|`, `$`, `*`, `?`, spaces, quotes and `!`. Rules of thumb: put the text in single quotes `'...'` (the shell touches nothing inside); inside single quotes you cannot write a single quote: use double quotes then; if a name or value has spaces, quote it: `ml secret-set wifi 'my home password'`; `\n` inside quotes is just two characters that `--notes` and `secret-notes` turn into a new line.
