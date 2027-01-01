# use_gui.md — using mylauncher from its window (the launcher)

Written for a novice. This page is about the **window** that you open with **Command+D**. The same functions in a terminal are in `use_cli.md`; every setting is in `settings.md`. Version of this text: mylauncher 0.19.38.

Contents: 1 Start and keys · 2 Reading the window · 3 All the launcher words (table) · 4 Each word with examples · 5 Behaviours that surprise people · 6 Notifications · 7 If something does not work

---

## 1. Start and keys

1. Start it once: `mlapp` (an alias; keep that Terminal open). Or install it at login with `mlauto install` (then it is always there).
2. Press **Command+D** in any application. The window appears at the top-centre of the screen. Press it again to hide it.
3. Type. Suggestions appear while you type. Upper or lower case is the same, accents are ignored (`cafe` finds `Café`). With nothing typed you see your most used items.

| Key | What it does |
|-----|--------------|
| letters | new suggestions |
| ↓ / ↑ | move the selection (after the last comes the first) |
| Tab | autocomplete: writes the first suggestion, for example `obs` → `run obsidian`; `sec` → `secret ` |
| Enter | do the selected row (the window hides first, then the action runs) |
| Esc | hide the window (or go back from a detail view) |
| Command+D | show / hide |

`shutdown` and `reboot` ask "are you sure?" first: nothing happens unless you answer Yes. If something fails, the window comes back with your text and `error: …` under the list.

**Command+D no longer reaches Ghostty.** With `hotkey.swallow` (default `true`) the launcher takes the key away from the application in front, so Ghostty does not split or open a tab. Check: `mlapp --hotkey-test` must say `swallowing: yes`. If it says `NO`: `pip install -U pynput`. If the window opens as a tile beside Ghostty, tell AeroSpace to leave it floating (installation guide, section 6b).

## 2. Reading the window

A dark rounded window with no title-bar buttons (drag it from anywhere). Each row has:

```
😀  title                                          label
    grey information (a folder, a text, an address)
```
* **icon** (an emoji) · **title** · **grey information** · a small **label** at the right (Application, Command, Quicklink, Snippet, Hint, Group, Running app, Secret, Emoji, Category…).
* The window is as tall as its rows. Long lists (`run`, `kill`, `;`, `emoji`) show 8 rows and scroll with ↓/↑ or the mouse (up to `search.max_browse_results`, 100).
* **The word the launcher recognised is painted in colour** (orange by default) while you type: `kill`, `run`, `yt`, `;p`, `emoji`. A small label at the right of the text box says what it understood (🚀 Applications, 💀 Close an app, 🔎 Web search, ✂️ Snippets, 😀 Emoji, 🔑 Secrets…). No colour = a normal search.
* Rows of kind **Hint** do nothing by themselves: Enter writes the hint in the text box so you can continue typing.
* Matching, from best to worst: exact (100) > starts with (80) > a word starts with it (60) > appears inside (40) > letters in order, e.g. `sfr` → Safari (20). Commands also match their keywords (`power` finds Shutdown). A tie: commands first, then alphabetical. The more you use an item, the higher it goes (bonus of at most 10 points; a better match always wins).

## 3. All the launcher words

Every word, what it does, a first example and where it is explained. `help <word>` in the launcher shows the same with the terminal twin.

| Word | What it does | Example | More |
|---|---|---|---|
| *(just type)* | open an application | `saf` ↵ | 4.1 |
| `run` | list every application | `run saf` | 4.1 |
| `kill` | close a running application | `kill gh` | 4.2 |
| `;` | your Espanso snippets | `;p`, `;pexplain` | 4.3 |
| `yt`, `google`, `jttp`… | web searches (quicklinks) | `yt lofi beats` | 4.4 |
| `edit` | open one of your config files | `edit aero` | 4.5 |
| `execute` | run one of your commands | `execute help` | 4.6 |
| `favorites` | your short list: shut down the three computers, content_creation, publish the prayer | `favorites` | 4.6b |
| `help` | your aliases, functions, keys, scripts, this launcher | `help aliases` | 4.7 |
| `secret`, `secret-set`, `keep_secret` | passwords in the Keychain | `secret google` | 4.8, `secrets.md` |
| `emoji`, `emoji-add`, `emoji-remove` | emoji by category, favorites | `emoji smileys` | 4.9, `emoji.md` |
| `timer` | countdown timer | `timer 5m` | 4.10 |
| `weather` | the weather now | `weather` | 4.10 |
| `news` | headlines from your RSS feeds | `news technology` | 4.11 |
| `explain`, `deep_study`, `describe_image` | local AI (Ollama) | `explain recursion` | 4.12 |
| `explain_openrouter`, `deep_study_openrouter`, `describe_image_openrouter` | the same, answered by OpenRouter | `explain_openrouter recursion` | 4.12 |
| `check website` | check ALL links, images, front matter, duplicates and the Hugo build of the whole site and the live home page; report in Temporal/check-website.md (`check website SECTION` = one folder) | `check website calculus` | check-website.md |
| `fix description` | a description for pages that have none or a repeated one (Ollama): row 1 tries 3, row 2 writes all, row 3 does it (pages backed up first) | `fix description` | fix-description.md |
| `fix front` | keywords + language of every page (Ollama), a random weight when missing: row 1 tries 3, row 2 asks about all, row 3 does it (pages backed up first) | `fix front` | fix-front-matter.md |
| `fix alt` | real alt texts for pictures that have none (Ollama vision model): row 1 tries 3, row 2 describes all, row 3 does it (pages backed up first) | `fix alt` | fix-alt.md |
| `shrink images` | lighten the site's images above 1 MB without visible loss: row 1 only looks, row 2 does it (originals backed up first) | `shrink images` | shrink-images.md |
| `obsidian` | open a document in Obsidian on workspace O (`obsidian todo`), or add a line (`obsidian addLink URL title`, `obsidian addText note`) | `obsidian todo` | obsidian.md |
| `check links` | check the links of a page of your website (no page = the one edited last) | `check links calculus/x.md` | check-links.md |
| `create image` | make a picture (mflux): from Temporal/document.md, or from a prompt | `create image a red fox` | 4.12 |
| `copy_image_topic` | copy the pictures about a topic | `copy_image_topic religious` | 4.12 |
| `briefing` | your day: calendar, mail, to-do | `daily briefing` | 4.12 |
| `daily_gospel`, `daily_gospel_image` | the prayer of the day and its pictures | `daily_gospel` | 4.13, `prayer.md` |
| `daily_gospel_post` | prayer → your website (Hugo) | `daily_gospel_post` | 4.13, `post.md` |
| `daily_gospel_facebook` | prayer → Facebook | `daily_gospel_facebook` | 4.13, `post.md` |
| `quotes` | quotes for an article; add a quote to your fortunes file | `quotes add ... -- Author` | 4.13d, `quotes.md` |
| `myollama` | an Espanso prompt applied to your document by Ollama | `myollama ;pmath` | 4.13c, `myollama.md` |
| `shortcuts` | the big shortcuts window, Esc closes it | `shortcuts` | 4.13a, `shortcuts.md` |
| `prayer` | review the prayer first: `create`, `image`, `website`, `facebook` | `prayer create` | 4.13b, `prayer.md` |
| `screenshot` | full screen or region | `screenshot region` | 4.14 |
| `shutdown`, `reboot` | turn off / restart the Mac, also when apps refuse | `reboot` | 4.14 |
| `about` | which version is this | `about` | 4.15 |

## 4. Each word, with examples

### 4.1 Opening applications: just type, or `run`
| You type | You see |
|---|---|
| `saf` | `Safari` first; Enter opens it |
| `run` | every application of the Mac; keep typing to filter: `run saf` |

With **AeroSpace** (the tiling window manager) the app can open on *its* workspace: the launcher reads your `aerospace.toml` rules (`[[on-window-detected]]` … `move-node-to-workspace C`), runs `aerospace workspace C`, then opens the app. Your own exceptions: `aerospace.workspaces` (`{"Visual Studio Code": "C"}`). If AeroSpace is not running, the app still opens and the message says why. Check: `ml run "run code" --dry-run` prints `aerospace workspace C` first; `ml doctor` shows how many rules were read.

### 4.2 `kill`: close an application
`kill gh` → `Ghostty` (only apps running *now*). Enter:
1. asks the app to quit, like Cmd+Q (it can ask "save your changes?");
2. waits `kill.grace_seconds` (5);
3. if it is still there, the window asks **"Force quit now?"**. Yes = `kill -KILL`: immediate, **unsaved work is lost**. `kill.auto_force: true` skips the question.
Not listed on purpose: system programs (Dock, Finder, loginwindow…), helper processes, and `kill.protected` (default `python`: the launcher itself). `kill` closes the whole *application*, not one window.

### 4.3 Snippets: `;` and your Espanso files
| You type | You see |
|---|---|
| `;` | the snippet **groups**: `;p prompts`, `;e emoji`, `;b bookmarks`… with how many each has |
| `;p` | the snippets of that group: `;pclarify`, `;pexplain`… (`;pex` narrows them) |
| Enter on a snippet | copies its text, shows a notification and **pastes it** (Command+V) where you were typing |

* A group = the first characters of the trigger (`expander.group_length`, 2); its name comes from `expander.groups`, else from the file where most of its snippets live.
* Where they come from: every `.yml` / `.yaml` below `expander.folder`; entries under `matches:` with `trigger` (or `triggers: [...]`) and a text `replace`. Nothing is written back: Espanso owns the files.
* The list stays empty until you type something (there can be hundreds). The trigger and the `label` are searched; the text is only shown.
* `$|$` (Espanso's cursor mark) is removed. **Hugo shortcodes work** (`{{% pborder %}}`, `{{< figure >}}`); only real Espanso variables (`{{today}}`), `vars`, `form` and `regex` entries are skipped because they need Espanso itself (`ml doctor` counts and names them).
* Two files with the same trigger: the first one (alphabetical path) wins.
* This is **not** "type `;bsite` anywhere and it expands": that is Espanso. Here you search, press Enter, and the text is pasted.
* **Espanso must stay out of the launcher window** (do it once): `ml espanso-config --install`, then `ml doctor | grep -i espanso` must say ✔. Otherwise Espanso expands the trigger you type to *find* it, breaks long snippets and macOS switches the hotkey off. If it still expands, replace the `filter_title` line of that file with `filter_exec: "(?i)python"`.
* Pasting needs the same Accessibility permission as the hotkey. If it fails the text is still on the clipboard (`[run] could not paste` in the log). `"paste": false` = copy only.
* Each copy is **verified** (`pbpaste` read back, one retry) and logged in `~/Library/Logs/mylauncher/copy.log`.

### 4.4 Quicklinks: web searches from the keyboard
Type a keyword, **Space**, what to look for, **Enter**:
```
yt   lofi beats       → YouTube
google   python venv  → Google
jttp   stow           → the search of justtothepoint.com
```
* While you type the keyword the list shows `Search youtube.com (yt <text>)`; **Tab** writes `yt ` for you. After the space: `Search youtube.com for lofi beats`; Enter opens it **in a new Zen tab** (`browser.command`).
* Keywords live in `conf/quicklinks.json`: `{ "keyword": ..., "url": ... }` (optional `"title"`, `"icon"`). `{query}` marks where your text goes (without it the text is added at the end). The text is URL-encoded (`c++` → `c%2B%2B`).
* To add one: edit the file, then `mlauto restart`. A mistake names the entry: `quicklinks.json[2].url must be text starting with http://`.
* Reserved words (cannot be a keyword): `kill`, `run`, `help`, `edit`, `execute`, `secret`, `keep_secret`, `emoji`.

### 4.5 `edit`: your configuration files
(Step 20.50: with AeroSpace on, the editor opens in workspace C, where you edit; setting `edit.workspace`, `""` = stay where you are.)

`edit` lists the files of `conf/edit.json` (an emoji, a name, a grey description, the path). Type to filter; Enter opens the file in your editor.
```json
[
  {"description": "AeroSpace, an i3-like tiling window manager", "emoji": "🪟", "path": "~/macOS/aerospace/.config/aerospace/aerospace.toml"},
  {"description": "skills, OpenClaw skills (SKILL.md)",           "emoji": "🧠", "path": "~/macOS/claude/skills/**/SKILL.md"}
]
```
| Field | Meaning |
|---|---|
| `description` | free text; the words **before the first comma** are the name you search for; the rest is the grey text |
| `name` | optional: set the name explicitly |
| `emoji` | optional, default 📝 |
| `path` | the file or folder (`~` works). A wildcard (`*`, `?`, `[ ]`, `**`) gives one row for each existing file (`espanso · base.yml`, `skills · <folder>`). Dot files are skipped |

A missing file is shown with **Missing** (and `ml doctor` lists it). Which editor: `edit.editor`: `"Visual Studio Code"` (an application name: `open -a`), or a command `["code", "{path}"]`, or `["open", "-na", "Ghostty", "--args", "-e", "nvim", "{path}"]` for a terminal editor. If it cannot start, `open -t` is used.

### 4.6 `execute`: your own commands
`execute` lists `conf/execute.json`; Enter runs the one you chose.
```json
[
  {"description": "help, my help script", "emoji": "📚", "command": "sh ~/macOS/scripts/help.sh -all", "terminal": true},
  {"description": "shutdown my computer", "emoji": "🔌", "command": "shutdown mac --now", "confirm": true}
]
```
| Field | Meaning |
|---|---|
| `description`, `name`, `emoji` | like `edit.json` |
| `command` | run by **zsh** (`~`, `;`, `&&` and your zsh **functions** work; **aliases do not**: write the real command) |
| `terminal` | `true`: a terminal window opens and shows the output, waits for Enter. `false`: background, a notification says ✔ / ✘, output in `~/Library/Logs/mylauncher/execute/<name>.log` |
| `confirm` | `true`: asks "are you sure?" first |

The badge says **Terminal** or **Background**. Section `execute`: `shell` (default `["/bin/zsh","-lc"]`), `source` (files loaded first, default `["~/.zsh_functions"]`), `terminal_command` (default opens Ghostty), `log_dir`, `notify`. Safe test: `ml run "execute shutdown" --dry-run`.

*Since Step 20.18 an entry may also have `"workspace": "O"` (an AeroSpace workspace to go to once the command worked): see 4.6b.*

### 4.6b `favorites`: your short list
`favorites` is `execute` with a **second, shorter list** (`conf/favorites.json`): the few things you do again and again. Type `favorites` and you see them in the order of the file (the first row is the shutdown); type `favorites obsidian` or `favorites prayer` to filter; **Enter** runs the highlighted one.

| Favorite | What it does | Asks first? | Where it runs |
|---|---|---|---|
| `shutdown` | `shutdownmac --now`: the server, the Windows PC, then this Mac | yes | terminal |
| `content_creation` | your zsh function: check and improve a Hugo page | no | terminal |
| `todo obsidian` | opens `Todo.md` in Obsidian, then goes to AeroSpace workspace **O** | no | background |
| `daily obsidian` | opens *Daily Tasks, Basic recipes* (vault `docs`), then workspace **O** | no | background |
| `maintain_mac` | `maintain-mac.sh --run --yes` (the script of `execute`) | yes | terminal |
| `gemini` | opens Gemini in Zen, then workspace **Z** (your router puts it in the AI space) | no | background |
| `google flow` | opens flowmusic.app in Zen, then workspace **Z** | no | background |
| `webserver` | your function `start_remote_webserver` (`ssh -t server -- zsh -lic 'webserver'`) | no | terminal |
| `arch_maintain` | `ssh -t myserver '…'`: cd to `/mnt/data/justtothepoint/mypython`, activate `./venv`, run `weekly-tasks.py` | yes | terminal |

The file, exactly as shipped:
```json
[
  {"description": "shutdown, switch off the server, the Windows PC and this Mac (my shutdownmac function)", "emoji": "🔌", "command": "shutdownmac --now", "terminal": true, "confirm": true},
  {"description": "content_creation, check and improve a Hugo page", "emoji": "✍️", "command": "content_creation", "terminal": true},
  {"description": "todo obsidian, my to-do list (Todo.md) in Obsidian", "emoji": "✅", "command": "open 'obsidian://open?path=%2FUsers%2Fnmaximo7%2FmacOS%2Fdocs%2Fassets%2FTodo.md'", "terminal": false, "workspace": "O"},
  {"description": "daily obsidian, Daily Tasks, Basic recipes in Obsidian", "emoji": "📅", "command": "open 'obsidian://open?vault=docs&file=assets%2FDaily%20Tasks%2C%20Basic%20recipes'", "terminal": false, "workspace": "O"},
  {"description": "maintain_mac, maintain the Mac (maintain-mac.sh --run --yes)", "emoji": "🧹", "command": "sh ~/macOS/scripts/maintain-mac.sh --run --yes", "terminal": true, "confirm": true},
  {"description": "gemini, Gemini in Zen", "emoji": "✨", "command": "open -a Zen https://gemini.google.com", "terminal": false, "workspace": "Z"},
  {"description": "google flow, Flow Music in Zen", "emoji": "🎵", "command": "open -a Zen https://www.flowmusic.app/", "terminal": false, "workspace": "Z"},
  {"description": "webserver, start the web server on the server (start_remote_webserver)", "emoji": "🕸️", "command": "start_remote_webserver", "terminal": true},
  {"description": "arch_maintain, weekly maintenance of the Arch server (weekly-tasks.py)", "emoji": "🐧", "command": "ssh -t myserver 'cd /mnt/data/justtothepoint/mypython && . ./venv/bin/activate && python weekly-tasks.py'", "terminal": true, "confirm": true}
]
```
The fields are those of `execute.json` (4.6): `description` (the words before the first comma are the name), `emoji`, `command`, `terminal`, `confirm`, plus one more, **`workspace`**. Things to know:
* **`workspace`** (optional, one word): after the command **worked** (`&&`), the launcher runs `aerospace workspace O`. It uses the real path of the `aerospace` program (a program started at login has a short PATH), and it does nothing when `aerospace.enabled` is false or the program is not found: the page still opens. The page is opened first and the switch comes right after, so you end up on that workspace with the page in front.
* **Your zsh functions work** (`shutdownmac`, `content_creation`, `start_remote_webserver`), because `~/.zsh_functions` is loaded first (`execute.source`). **Aliases do not**, so `ml` is written as the real command: `bash ~/macOS/mylauncher/cli/ml …` (what your `alias ml=` stands for).
* **`confirm: true` replaces the question of the script.** The launcher asks "are you sure?" **before** anything starts, so `shutdownmac` and `maintain-mac.sh` run with `--now` / `--yes` (they would otherwise ask again).
* **Why terminal or background.** A terminal is for what needs a keyboard or shows output you want to read (`ssh -t` with a sudo password, the Facebook *Press Post*, the maintenance logs). The four "open this page" ones are **background**: no window, but macOS shows a *finished* notification each time; if that bothers you, set `execute.notify` to `false` (it applies to every background command).
* **The prayer posts are no longer favorites (Step 20.46):** they are `prayer website` and `prayer facebook`, see 4.13b and `prayer.md`. `python merge_conf.py` removes the two old rows from your `favorites.json` when you did not change them.
* The real subcommands are `daily-gospel-post` and `daily-gospel-facebook` (with hyphens); the words typed in the launcher use underscores (`daily_gospel_post`).
* **From a terminal:** `ml search -- favorites` shows the list; `ml run 'favorites gemini' --dry-run` shows what would run; `ml run 'favorites shutdown'` asks first. `ml run favorites` alone is refused ("say which one"): the list word alone would otherwise run the *first* entry, the shutdown.
* To add a favorite: add one `{…}` to `conf/favorites.json` (no restart needed: it is read at every search). A mistake is reported with its position (`favorites.json[2].command must be text`), and `ml doctor` says how many entries it found.

#### Favorites that are words of their own: `direct` (Step 20.47)
A favorite normally needs the list word: `favorites gemini`. Add `"direct": true` to its entry in `conf/favorites.json` and it is ALSO a word of its own: type just `bankinter`, `facebook`, `gmail`, `antigravity` or `openclaw`, press Enter. (It still works as `favorites facebook` too; Tab writes the short word.) Shipped like this:

| Word | What it does | Workspace |
|---|---|---|
| `bankinter` | opens the Bankinter login in Zen and copies `bankinterUsername;bankinterPassword` (`secrets.md` section 9) | Z |
| `facebook` | `open -a Zen 'https://www.facebook.com/'` | Z |
| `gmail` | `open -a Zen 'https://mail.google.com/mail/u/0/#inbox'`. Why that address: `/u/0/` means *your first signed-in Google account* (`/u/1/` is the second), `#inbox` is the folder. The quotes matter: in zsh an unquoted `#` starts a comment and the address would be cut. | Z |
| `antigravity` | `open -a Gemini` (the Gemini.app desktop app, Google Antigravity) | G |
| `openclaw` | `open -a OpenClaw` (the OpenClaw desktop app) | V |

The workspace switch is the field `workspace` (needs `aerospace.enabled`). **If an app does not open:** `open -a NAME` needs the name exactly as in `/Applications`; check with `/bin/ls /Applications | grep -i -E "antigrav|openclaw"` and fix `command` in your `conf/favorites.json` (no restart needed). `python merge_conf.py` adds the new rows to your file and puts `"direct": true` on your existing `bankinter` row (only when it has no `direct` key; `"direct": false` is respected).

#### Open KeePassXC with the password from the Keychain
Yes, it is possible, and without the password ever being typed, shown or put on a command line. KeePassXC's own manual says: `--pw-stdin` *"Reads password of the database from stdin"*, and the files to open are given after the options (`keepassxc [options] [filename(s)]`). `ml secret keypasswd` prints **only the value** of the Keychain secret `keypasswd` (see 4.8), so a pipe connects them:
```json
{
  "description": "keepassxc, open my password database (the password comes from the Keychain secret keypasswd)",
  "emoji": "🔐",
  "command": "bash ~/macOS/mylauncher/cli/ml secret keypasswd | /Applications/KeePassXC.app/Contents/MacOS/keepassxc --pw-stdin /Users/nmaximo7/macOS/KeePassXC/Documents/Passwords/passwords.kdbx >/dev/null 2>&1 &",
  "terminal": false
}
```
**Since Step 20.19 this is a real entry (`keepassxc`, the 12th) with your database path.** Why each piece: the program is started **directly** (`open -a KeePassXC` cannot receive a pipe); the pipe `|` carries the password in memory (it never appears in `ps`, in the log or in the shell history); `>/dev/null 2>&1 &` lets the launcher finish at once instead of waiting until you quit KeePassXC. The first time, macOS asks whether `security` may read the Keychain item: choose *Always Allow*. Your database has no key file; if one ever has, add `--keyfile /path/key.keyx`. *Not tested on a Mac: the flags are from the manual page, and the pipe was not run against a real KeePassXC.*

### 4.6c `docker`: Docker and SearXNG (Steps 20.20 / 20.21)
Type `docker` for the list (`conf/docker.json`, the same format as `execute`): **`docker searx start`** (Docker Desktop + SearXNG, waits, tests, then **opens Zen at `http://localhost:8080/`** in workspace Z), **`docker searx stop`** (stops SearXNG, stops **every other container** and **always quits Docker Desktop**), `docker searx restart`, `docker searx status`, `docker quit`, `docker open`, and **`docker search_searx YOUR QUESTION`**: one polite search in your SearXNG, in a terminal window (it waits 30/60/120 s when the engines refuse, stops after 4 denials, calls you for a CAPTCHA, hides YouTube/Facebook...). Terminal: `ml searx YOUR QUESTION`. **Everything is explained, with the reasons and the limits, in `docker.md`.**

**Tor:** `docker tor start`, `docker tor stop`, `docker tor monitoring` (your public IP with and without Tor, and your website through Tor): `docker.md` section 11. **Favorites added in Step 20.22:** `bankinter` (opens the login in Zen, goes to workspace Z and copies `user;password` from two Keychain secrets: `secrets.md` 9) and `youtube` (views, subscribers and latest comments of your Studio, through your own Google Chrome: `youtube.md`). **New in commands:** `{mylauncher}` stands for the folder of the program (`portability.md`).

### 4.6d `unlock`: open KeePassXC or Passwords with a Keychain secret (Steps 20.20 / 20.21)
`conf/myconfiguration.json` -> `unlock` has the **pairs** `app` + `key` (+ `database` for KeePassXC): `{"app": "keepassxc", "key": "keypasswd", "database": "…/passwords.kdbx"}` and `{"app": "Passwords", "key": "basic", "mode": "clipboard"}`. `key` is the **name** of the Keychain secret; the value is never in a setting. The favorites `keepassxc` and `passwords` run `ml unlock keepassxc` / `ml unlock Passwords`. KeePassXC gets the password through a pipe. **Passwords:** macOS does not let a program type into its lock screen (tested: it failed even with Accessibility and Input Monitoring), so the secret `basic` is **copied to the clipboard**, a notification says so, you press Command+V and Enter, and the clipboard is emptied after 30 s. Details and safety notes: `secrets.md` section 8.

### 4.7 `help`: remember your own Mac
| You type | You see |
|---|---|
| `help` | the topics: aliases, functions, aerospace, espanso, skills, keys, scripts, system, launcher |
| `help aliases` | every active alias with its command (and the comment above it in `~/.zsh_aliases`) |
| `help functions deploy` | the functions of `~/.zsh_functions` whose name, comment or code has "deploy" |
| `help aerospace` | key bindings and window rules of `aerospace.toml` |
| `help espanso` | your snippets and the file of each |
| `help skills` / `help keys` / `help scripts` / `help system` | Claude skills / your cheat sheets (`sec_<name>()` in `help.sh`) / `~/macOS/scripts` / macOS, chip, memory, disk |
| `help launcher` | **every command of mylauncher**, with its launcher form, its terminal twin and an example |
| `help timer`, `help news`, `help secret`, `help emoji`… | the same for one command |
| `help screenshot` | the macOS keyboard shortcuts |

**Enter** on a row opens its full text (the source of a function, an alias with its comment): ↑ ↓ scroll, **Enter again copies** it (an alias or function copies its name), **Esc** goes back. Every command's help has the parts *In the launcher window (GUI)*, *In a terminal (CLI)* and *Example*. Slow answers (aliases, system) are remembered `help.cache_seconds` (600); `ml help aliases --refresh` asks again. Everything is read-only.

### 4.8 Secrets: `secret`, `secret-set`, `keep_secret`
Every name + value pair lives in the macOS Keychain. Full guide: `secrets.md`.
```
secret            → every name with its value (as it is)
secret google     → google  password_of_google      Enter copies it; the clipboard is emptied after 30 s
secret-set google my new password   → Enter saves it in the Keychain
keep_secret       → your editor opens the file with  google=password_of_google ; save; the next secret moves changes into the Keychain
```
`secret private_vault` shows the many-line `private_notes` of every entry. The notification after copying shows the value (`secret.notify_value`).

### 4.9 Emoji: `emoji`, `emoji-add`, `emoji-remove`
```
emoji                 → the categories (My favorites, Smileys & Emotion, People & Body, ...); Enter opens one
emoji smileys sleep   → 😴 sleeping face ... ; Enter copies and pastes it
emoji pray            → 🙏 (found by the everyday word "pray")
emoji-add brain       → 'Add 🧠 brain to my_favorites'; Enter adds it
emoji my_favorites    → your favorites (⭐ marks them everywhere)
```
Full guide: `emoji.md`.

### 4.10 `timer` and `weather`
| You type | Result |
|---|---|
| `timer 90`, `timer 5m`, `timer 1h30m`, `timer 1:30` | starts a background timer; the window stays open on the **running timers** (`00:03:00`, `00:02:59`…); Enter on a row cancels it; the menu bar also shows `⏱ 00:02:59`. In the last 30 s a **big clock** fills the screen; at zero: confetti, a loud sound repeated, a voice ("Time is up") and a notification |
| `timer` | the running timers |
| `weather` | one line (`☀️ +21°C`) in the window; Enter / Esc closes it; also a notification. It runs `curl wttr.in`; place and format in the `weather` section |
A timer survives a launcher restart (each is a small file in `timer.folder`; deleting it cancels the timer) and rings at once if the Mac slept. 24 h at most. Test the screen effects: `mlapp --timer-test`.

### 4.11 `news`
`news` (category `latest`), `news games`, `news technology`, `news finance bitcoin` (a category and/or words). The first row **refreshes** (downloads the feeds); Enter on a headline opens the article in Zen. The window never uses the network while you type: it shows the cache (a few minutes old). Categories and addresses: `conf/feeds.json` (add your own; a dead address is skipped). Settings: `news`.

### 4.12 Local AI: `explain`, `deep_study`, `describe_image`, `create image`, `copy_image_topic`, `briefing`
They use your local Ollama model (`ollama.model`, default `qwen3.8:27b`); the prompts are in `conf/prompts.json` (`edit prompts` opens it).
| You type | What happens |
|---|---|
| `explain quantum entanglement` | a terminal opens; the beginner explanation is written as it is produced |
| `deep_study entropy` | the deeper version: intuition, analogies, why it works |
| `describe_image ~/Pictures/a.png` | detailed description; **no file = your newest screenshot** |
| `create image` (alone) | two rows: **Create image from Temporal/document.md (no prompt)** and **Create image from a prompt: type it** (Step 20.60) |
| `create image a red fox in the snow ~/Pictures/fox` | a terminal makes a 1920×1080 picture (mflux, FLUX.2 Klein; slow, best quality) and opens it. The last word is the folder if it starts with `/` or `~` |
| `copy_image_topic ~/Pictures \| religious \| ~/Desktop/rel` | copies the pictures about a topic to a folder (the three parts separated by `\|`); or `copy_image_topic religious` with the `images` section |
| `daily briefing` | a terminal prints your day: calendar and mail (gog) and to-do (qmd), written by the model |
**Hosted versions (Step 20.45):** `explain_openrouter recursion`, `deep_study_openrouter entropy`, `describe_image_openrouter ~/Pictures/a.png` (no file = your newest screenshot; `explain-openrouter` with a dash works too). Same prompts, same terminal, but the answer comes from OpenRouter (section `openrouter` of the configuration; the key is in the Keychain). Everything is in [llm.md](llm.md).

`find_image` has no launcher form (terminal only: `ml find-image`). `describe_image`, `find-image` and `copy_image_topic` keep what the model saw in a `README.md` in the scanned folder (date + one description per picture) and reuse it. If the model is missing the message gives the `ollama pull` line.

### 4.13 The prayer of the day: `daily_gospel`, `daily_gospel_image`, `daily_gospel_post`, `daily_gospel_facebook`
**The daily routine** (details and failures: `post.md`):
1. `daily_gospel` (optional: the next two make it if it is missing): the guided prayer + three pictures; opens `DATE-gospel-prayer.html` in the browser. About 30 minutes the first time; instant the rest of the day.
2. `daily_gospel_post` (asks first): writes the Hugo post `DATE.md` and copies post and pictures to your server. Then open **http://192.168.1.46:1313/prayer/DATE/** (for example `.../prayer/2026-11-25/`).
3. `daily_gospel_facebook`: clipboard + Chrome (Playwright): you sign in, open *Create post → Photo/video*, press Enter in the terminal; the text and three pictures are added; **you press Post**.
**Step 3 does not publish on your website**: only step 2 does. `daily_gospel_image` makes only the pictures.

### 4.13d `quotes`: quotes for your articles (Step 20.51)
`quotes create /path/page.md` + Enter: a terminal opens with quotes that fit that article. `quotes add The computer was born to solve problems that did not exist before. -- Anonymous` + Enter: the quote is added to your fortunes file (Anonymous if you write no `-- Author`). Details in `quotes.md`.

### 4.13c `myollama`: your Espanso prompts on your document (Step 20.49)
Type `myollama ;pmath` (or just `myollama pm` and pick the row) and Enter: a terminal opens, your prompt `;pmath` (from `prompt.yml` / `prompt2.yml`) and the text of `Temporal/document.md` go to Ollama, and the answer is written as it is produced. Details in `myollama.md`.

### 4.13a `shortcuts`: the shortcuts window (Step 20.48)
Type `shortcuts` and Enter: a big window with your shortcuts in sections (AeroSpace, launcher, favorites, functions, scripts) stays open until you press **Esc**. The sections and rows are in `conf/shortcuts.json`; see `shortcuts.md`.

### 4.13b `prayer`: review and change the prayer before it is posted (Step 20.46)
Type `prayer` and you see three rows (each runs `ml prayer ...` in a terminal). Only `prayer create` makes anything; `website` and `facebook` only post what it made (Step 20.60):
* **`prayer create`**: makes today's prayer and pictures (like `daily_gospel`) **and** your own editable copy, `DATE-prayer-revised.md`. It opens that file in VS Code, puts the text in the clipboard, and shows the prompt that made the pictures. Run it again and your edits are kept.
* Pictures are `create image` (see 4.12): no prompt = the text of `Temporal/document.md`; with words = your prompt. (`prayer image` is no longer in the launcher.)
* **`prayer website`** (asks first) and **`prayer facebook`**: post **your revised document** and the pictures named in it.
Everything, with an example day, is in `prayer.md`.

### 4.14 `screenshot`, `shutdown`, `reboot`
> *Writing your own shutdown script (for example one that also switches off other computers over ssh)? Do **not** end it with `pkill -9 python`: macOS restarts the launcher at once and the shutdown stops at "Python failed to quit". Use `app/mylauncher-autostart stop` (or `launchctl bootout`) first. A complete, explained script is in `05-troubleshooting.md`, section "Python multiplies when I shut down my own way".*
* `screenshot` → two rows: `screenshot full_screen` (waits `screenshot.delay_seconds`, then captures everything) and `screenshot region` (crosshair: drag; Esc cancels). The file goes where macOS puts screenshots (normally the Desktop) or to the clipboard (`screenshot.clipboard`); a notification says where. First time macOS may ask for *Screen & System Audio Recording* for the launcher's python; without it the picture has only the wallpaper. macOS's own shortcuts: ⇧⌘3 whole screen, ⇧⌘4 region (Space = one window), ⇧⌘5 toolbar; add ⌃ to send to the clipboard (`help screenshot`).
* `shutdown` / `reboot` ask "are you sure?". Plain restart waits for every app to say yes (Ghostty with btop running, a document asking to save…). These do it in a background script: (1) stop the other copies of the launcher, (2) ask every app to quit (Cmd+Q), (3) after `power.grace_seconds` (8) force quit the stubborn ones (**their unsaved work is lost**; the question warns you), (4) only then ask macOS to restart / shut down. A second request within 2 minutes is refused. `power.force: false` = polite only. Test: `ml run shutdown --dry-run`.

### 4.15 `about`
`about` shows the version, the **fingerprint of your Python files** (the same number = the same files; after copying only part of a zip it changes), git commit, Python, configuration file, hotkey, notification program, model. The first row `all` copies everything: paste it in a bug report.

## 5. Behaviours that surprise people
* **After Enter the window is already gone.** It hides first (the previous app gets the focus back), then the launcher copies, notifies and pastes. If it fails the window comes back with your text and the error. Exceptions: `kill` (may ask), `timer`, `news` refresh and `weather` (they stay to show their answer).
* **Tab completes command words:** `exe` → `execute `, `ed` → `edit `, `sec` → `secret `, `ke` → `keep_secret`, `hel` → `help `, `ki` → `kill `, `emo` → `emoji `.
* **Only one launcher runs.** Starting a new one stops the older ones (`mlapp --keep-old` for the old behaviour); the launcher leaves by itself when macOS powers off.
* **The menu bar icon ⌘:** click it for *Show / hide launcher* or *Quit mylauncher*. `menubar.title` changes the symbol, `menubar.enabled` turns it off, `menubar.hide_dock_icon` hides the Dock icon (untested).
* **Most used first:** every successful use is counted (`ml history` shows the ranking, `ml history --clear` forgets it, `usage.enabled: false` turns it off). Secrets and emoji are not counted.
* **Start at login:** `mlauto install` once; then `mlauto status`, `mlauto logs`, `mlauto restart` (after changing a JSON file), `mlauto uninstall`.
* **A watchdog** checks every 2 s that the hotkey still works and restarts the keyboard listener if macOS switched it off (log line `[hotkey] … restarting`).

## 6. Notifications
Set up once:
1. `brew install terminal-notifier`
2. Trigger the permission prompt and click Allow:
   `open -n "$(brew --prefix terminal-notifier)/terminal-notifier.app" --args -title "Permission test" -message "Allow notifications for terminal-notifier"`
   (nothing appears? System Settings → Notifications → terminal-notifier → Allow, style Banners or Alerts)
3. `ml notify-test` must say ok and show a banner.
`notifications.method`: `auto` (terminal-notifier if installed, else `osascript`), `osascript`, `terminal-notifier`, `none`. macOS often hides `osascript` notifications silently, hence terminal-notifier. The **toast** (a small message at the top of the screen after a copy) is off by default (`notifications.toast`); test with `mlapp --toast-test` (needs `pip install pyobjc-framework-Cocoa`).

## 7. If something does not work
Short list; the long one is `05-troubleshooting.md`, and `ml report` prints what to send me.
* Hotkey does nothing: permissions (installation guide, section 4); `mlapp --hotkey-test`, `mlapp --keys`.
* An app is missing: add its folder to `apps.folders`; `ml doctor`.
* Snippets do not show: `ml doctor` prints the `snippets:` line (folder? PyYAML? how many triggers?) and which were skipped.
* `yt lofi` shows nothing: is `yt` in `conf/quicklinks.json`? Did you `mlauto restart`?
* `kill` lists nothing: no app is running, or it is protected. `ps -axo pid=,command= | grep -i name` shows what the launcher sees.
* No ⌘ in the menu bar: `mlauto logs` for `no menu bar icon`; `.venv/bin/pip install pyobjc-framework-Cocoa`.
* Works by hand but not at login: `mlauto logs`; the agent needs its own permissions for the real Python.
* The window appears but typing goes elsewhere: click the window once and report it.
* `tkinter is missing`: `brew install python-tk`.


#### Getting new favorites after an update
`conf/` is yours, so unzipping with `-x 'mylauncher/conf/*'` never touches `favorites.json`. Since Step 20.19, `.venv/bin/python merge_conf.py` **adds the shipped favorites you do not have, matched by name** (your own entries, even with a shipped name, are never changed; a `.bak` is kept; `--dry-run` shows what it would do). No restart is needed: favorites are read at every search. The other way: `cp defaults/favorites.json conf/favorites.json` (replaces your list with the shipped one).
