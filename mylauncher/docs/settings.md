# settings.md — every setting of `conf/myconfiguration.json`

JSON cannot hold comments, so this page is the commented version. Open `~/macOS/mylauncher/conf/myconfiguration.json` in your editor (type `edit` in the launcher if it is listed in `conf/edit.json`), save, then `mlauto restart`. A mistake gives a message naming the exact setting, for example `search.max_results must be a number`; `ml config` shows the file in use; `.venv/bin/python merge_conf.py` adds the settings you lack after an update (it never changes the values you chose, except the few it lists, and keeps a `.bak`). Version of this text: mylauncher 0.19.38.

Not here: the lists in their own files (`conf/edit.json`, `conf/execute.json`, `conf/favorites.json`, `conf/quicklinks.json`, `conf/feeds.json`, `conf/prompts.json`, `conf/opening_prayers.md`, `conf/closing_prayers.md`).

## Window, hotkey, search
| Setting | Meaning |
|---|---|
| `hotkey.modifiers` | `command`, `shift`, `option`, `control` (a list) |
| `hotkey.key` | one character, e.g. `"d"` (restart `mlapp` after changing it) |
| `hotkey.swallow` | `true`: the application in front does not receive the hotkey |
| `window.title` / `width` / `font_size` / `top_offset` | window title, width in pixels, letter size, pixels from the top (the whole section is optional) |
| `window.style` / `font` / `colors` | `borderless` or `standard`; font; colours `background`, `input_background`, `text`, `muted`, `selection`, `command` as `#rrggbb` |
| `search.max_results` | maximum suggestions (at least 1) |
| `search.max_browse_results` | rows of the long lists `run`, `kill`, `;`, `emoji` (default 100) |
| `search.ignore_accents` / `fuzzy` | `true`/`false`; fuzzy = letters-in-order matches |
| `usage.enabled` / `file` / `boost_per_use` / `max_boost` | most-used-first: on/off, where the counts are saved, points per use, cap (0-19) |
| `menubar.enabled` / `title` / `hide_dock_icon` | menu bar icon on/off, its text, no Dock icon |
| `autostart.label` / `log_dir` / `keep_alive` | name of the launch agent, folder of the log, restart after a crash (changes need `mlauto install` or `mlauto restart`) |

## `paths` — where YOUR data lives (Step 20.23)
Every folder or file that is outside the project folder is written ONCE here, and the other files (`favorites.json`, `docker.json`, `execute.json`, `edit.json`, the other sections) refer to it as `{paths.NAME}`. On a new Mac you edit only this block. A value may use `~`, `{mylauncher}` (the folder with `cli/`, `app/`, `conf/`) and other names (`{paths.macos}`); cycles and unknown names are reported by name. `ml doctor` checks that each one exists.
| Setting | Meaning |
|---|---|
| `paths` | the whole section (optional: missing names fall back to the defaults) |
| `paths.macos` | your stow repository (`~/macOS`) |
| `paths.scripts` | your helper scripts (`searx.sh`, `help.sh`, `maintain-mac.sh`); `{mylauncher}/scripts` after `ml adopt-scripts` |
| `paths.espanso` | Espanso library folder |
| `paths.skills` | Claude skills folder |
| `paths.prayer_assets` | assets of the daily-gospel skill |
| `paths.keepassxc_database` | the `.kdbx` file opened by `ml unlock keepassxc` |
| `paths.mflux` | the `mflux-generate-flux2` program |
| `paths.mypython` | your Hugo toolkit folder (`check links` runs `content_creation.py` from it); default `{paths.macos}/myPython` |

## Applications and system
| Setting | Meaning |
|---|---|
| `apps.folders` | folders searched (not recursively) for `*.app`; `~` works; earlier folders win |
| `apps.exclude` | app names to hide |
| `apps.word` | the word that lists all applications (default `run`) |
| `kill.word` / `grace_seconds` / `auto_force` / `protected` | the word, seconds to wait, force quit without asking, names never listed |
| `aerospace.enabled` / `command` / `config` / `workspaces` | AeroSpace: apps open on their workspace; `workspaces` = your app → workspace choices |
| `power.force` / `grace_seconds` / `lock_file` | shutdown/reboot: force quit stubborn apps after N seconds (true, 8); the marker that refuses a second request within 2 minutes |
| `screenshot.directory` / `clipboard` / `delay_seconds` | where pictures go (`"auto"` = macOS setting), clipboard instead of file, delay before full-screen capture |
| `notifications.method` / `toast` / `toast_seconds` | `auto`, `osascript`, `terminal-notifier`, `none`; the on-screen toast |
| `browser.command` | how to open a web address, `{url}` replaced: `["/Applications/Zen.app/Contents/MacOS/zen","-new-tab","{url}"]`; empty = plain `open` |
| `quicklinks.file` | the web-searches file (default `quicklinks.json`) |

## Words and files
| Setting | Meaning |
|---|---|
| `edit.word` / `file` / `editor` / `workspace` | the word, the file (`edit.json`), the editor (an application name or a command with `{path}`), the AeroSpace workspace to go to before the editor opens (`"C"`; `""` = stay where you are; needs `aerospace.enabled`) |
| `execute.word` / `file` / `shell` / `source` / `terminal` / `terminal_command` / `log_dir` / `notify` | the word, the file, how commands run |
| `quotes.fortunes` / `site_folder` / `count` / `topic` | `ml quotes`: your fortunes file (`{paths.macos}/docs/assets/fortunes`; a folder also works); the folder of your articles, so that a quote already used there is never proposed (`""` = no check); how many quotes `create` proposes (3); the topic (`auto` = guessed from the page, or technology, maths, humor, science, wisdom, education; `""` = any) |
| `myollama.document` / `response` / `files` / `model` / `num_ctx` | `ml myollama`: the document the prompt is applied to (`Temporal/document.md`); the file where the answer of Ollama is saved (`Temporal/document.md` since Step 20.58, the same as the document so that you can iterate; the replaced text goes to `Temporal/document.previous.md`); the Espanso files that hold the prompts (`prompt.yml`, `prompt2.yml`, searched below `expander.folder`); a model other than `ollama.model` (`""` = the same); the context size in tokens (`0` = Ollama's default; raise it for a long document, e.g. 16384) |
| `shortcuts.float` / `workspace_apps` | `true`: the shortcuts window asks AeroSpace to make it a floating window (`aerospace layout floating`); the app shown in brackets after each `Go to workspace X` (`{"T": "Ghostty", ...}`, your entries replace the shipped ones) |
| `shortcuts.file` / `columns` / `screen_percent` | the file of the shortcuts window (`shortcuts.json`, see `shortcuts.md`); how many columns (0 = as many as fit); how much of the screen it covers (50..100, default 94) |
| `favorites.word` / `file` | the word (`favorites`) and the file (`favorites.json`, same format as `execute.json`): your short list of commands |
| `docker.word` / `file` | the word (`docker`) and the file (`docker.json`, same format as `execute.json`): Docker and SearXNG commands |
| `searx.url` / `results` / `timeout` / `exclude` / `wait_seconds` / `max_denials` / `browser` | `ml searx` (see `docker.md` 4): the SearXNG address, how many results to show, seconds to wait for it, sites never shown, the first wait after a denial (then x2, x4, x8), how many denials before it stops (4), the browser opened for a CAPTCHA (`Zen`) |
| `tor.compose_file` / `port` / `monitor_urls` / `ip_check_url` / `timeout` / `start_wait` / `docker_wait` | `ml tor` (see `docker.md` 11): the compose file (empty = `docker/tor/compose.yaml` inside the mylauncher folder), the local SOCKS5 port (9050), the websites `monitoring` checks, the service that tells your public IP, seconds for each curl (30), seconds to wait for the Tor port (90) and for Docker Desktop to start (240) |
| `unlock.apps` / `keepassxc_program` | pairs `app` + `key` (the name of the Keychain secret) for `ml unlock`; KeePassXC also needs `database` (the .kdbx file); a Mac app may have `mode` (`clipboard` = copy the password, you paste it, the default; `type` = AppleScript types it, macOS often refuses), `clear_after` (seconds until the clipboard is emptied, 30) and `wait` (type mode); `keepassxc_program` is the program inside KeePassXC.app |
| `help.word` / `aliases_file` / `functions_file` / `aerospace_config` / `skills_folder` / `help_script` / `scripts_folder` | the help word and the files each topic reads |
| `help.cache_seconds` / `cache_file` | how long slow answers are remembered (0 = never) |
| `expander.folder` / `enabled` / `strip_cursor_marker` / `notification` / `paste` / `paste_delay_ms` / `copy_log` | the Espanso files (empty = off), on/off, remove `$|$`, notification, press Command+V after copying, delay, log |
| `expander.group_length` / `groups` | characters that make a group (2: `;p`); `{";p": {"name": "prompts", "icon": "🧠"}}` |
| `secret.word` / `edit_word` / `file` / `keychain_service` / `clear_seconds` / `notify_value` / `input_echo` / `reveal_chars` | see `secrets.md` (`reveal_chars` is no longer used) |
| `emoji.favorites_file` / `paste` | see `emoji.md` |
| `commands[]` | `id`, `title`, `action`, `keywords`, `confirm`, `icon`, `description` (the last four optional): the list of commands such as `shutdown`, `reboot`, `daily_gospel_post` |

## Local AI and content
### `ollama`
| Key | Meaning |
|---|---|
| `command` | the program (`ollama`) |
| `host` | the server address (default `http://localhost:11434`) |
| `model` | the local model (`qwen3.8:27b`) |
| `vision_model` | model that reads pictures (empty = the same model) |
| `think` | `false` = no long "thinking" before the answer; `null` = do not send the option |
| `keep_alive` | how long the model stays loaded after an answer |
| `timeout_seconds` | the first answer waits for the model to load |
| `autostart` | start `ollama serve` if it is not running |
| `prompts_file` | the prompts (`prompts.json`, next to this file) |
| `cache_file` | old image cache, no longer used (the `README.md` memory replaced it) |
| `readme_file` | name of the memory file written in a scanned folder (`README.md`) |

### `openrouter` (Step 20.45: `explain_openrouter`, `deep_study_openrouter`, `describe_image_openrouter`; see `llm.md`)
| Key | Meaning |
|---|---|
| `model` | the OpenRouter model id. `openrouter/free` = OpenRouter picks a **free** model that fits the request (also for pictures); or a fixed one such as `vendor/model` or `vendor/model:free` |
| `vision_model` | the model for `describe_image_openrouter` (empty = `model`) |
| `timeout_seconds` | how long to wait for the answer (default 300) |
| `max_tokens` | cap on the length of the answer; `0` = the model's own default |
| `temperature` | 0 (precise) to 2 (creative); `null` = leave it to the model (default 0.7) |
| `retries` | how many times a busy model (free models often are) is asked again, 3 s, 6 s... (default 2) |
| `prompts_file` | empty = **the same file as** `ollama.prompts_file` (`prompts.json`); set a name to give the OpenRouter commands their own prompts |
| `keychain_service`, `keychain_user` | where the API key is (default `justtothepoint-toolkit`, `OPENROUTER_API_KEY`: the item `python3 openrouter.py --set-key` and `ml secret-set OPENROUTER_API_KEY` write). **The key is never in this file.** |

### `check_website` (see `check-website.md`, `obsidian.md`)
| Key | Meaning |
|---|---|
| `report` | where `ml check-website` writes its Markdown report (default `docs/Temporal/check-website.md`; the squirrel report goes next to it) |

### `shrink_images` (see `shrink-images.md`)
| Key | Meaning |
|---|---|
| `backup` | where `ml shrink-images --apply` copies the originals first (default `docs/Temporal/originals`) |

### `create_image` (see `images.md`)
| Key | Meaning |
|---|---|
| `backend` | `mflux` (default, free, local), `ollama`, `openrouter` (paid) |
| `ollama_model`, `openrouter_model` | the model of those two backends |
| `keychain_service`, `keychain_user` | where the OpenRouter key is in the Keychain |
| `mflux_command`, `mflux_args` | the mflux program (in `~/macOS/myPython/.venv`) and its options (model, steps, size) |
| `crop_size` | final size after cropping (`1920x1080`) |
| `folder` | where pictures go (default `docs/Temporal/images`, so Obsidian shows them) |
| `timeout_seconds` | give up after this long |
| `open_after` | open the picture/folder when done |

### `images`, `news`, `timer`, `weather`, `briefing`
| Key | Meaning |
|---|---|
| `images.folder`, `images.destination` | defaults of `copy_image_topic TOPIC` |
| `news.feeds_file` | `feeds.json` (categories and addresses) |
| `news.default_category` | what `news` alone shows (`latest`) |
| `news.cache_minutes`, `news.cache_folder` | how long headlines are reused, and where they are kept |
| `news.days`, `news.timeout_seconds` | only the last N days; seconds per feed |
| `timer.folder` | one small file per running timer |
| `timer.sound`, `repeat`, `volume`, `speak`, `system_volume` | the ring: sound file, times, loudness (afplay gain), spoken words, Mac volume (0 = untouched) |
| `timer.big_clock`, `big_clock_seconds`, `confetti` | the big clock in the last seconds, how many, the confetti |
| `weather.location`, `format`, `timeout_seconds` | place (`""` = guessed), wttr.in format (`%c+%t`), timeout |
| `briefing.gog`, `qmd` | the programs for calendar/mail and the to-do file |
| `briefing.calendar_days`, `mail_query`, `mail_limit`, `todo_file`, `max_chars`, `save_folder` | what is read and how much (0 days or 0 mails leaves that source out) |

### `gospel` (see `prayer.md`)
| Key | Meaning |
|---|---|
| `feed_url`, `timeout_seconds` | the Evangelizo feed and its timeout |
| `image_count`, `image_folder`, `image_format`, `image_quality` | number of pictures, where files go (`~/Pictures/daily-gospel`), `jpg`/`png`, JPEG quality |
| `opening_prayers_file`, `closing_prayers_file` | the prayers the model learns from (`conf/opening_prayers.md`, `closing_prayers.md`) |
| `sources` | the links of the last line: `[["title","url"], ...]` (now four, including Vatican News) |

### `post` (the Hugo website, see `post.md`)
| Key | Meaning |
|---|---|
| `author`, `language`, `categories`, `weight`, `draft` | front matter of the post |
| `featured_image_number` | which of the pictures is `featured_image` |
| `image_url_prefix` | address of the pictures on the site (`/prayer/images`) |
| `remote_host` | the `Host` alias of `~/.ssh/config` (`myserver`) |
| `remote_images_dir` | `/mnt/data/justtothepoint/static/prayer/images/` |
| `remote_post_dir` | `/mnt/data/justtothepoint/content/prayer/` |
| `ssh_timeout_seconds` | connection timeout |

### `facebook` (see `post.md` part B)
| Key | Meaning |
|---|---|
| `mode` | `persistent` (Playwright starts Chrome) or `cdp` (you start it) |
| `profile_dir` | profile folder of the Playwright Chrome (`~/playwright-fb-profile`) |
| `channel` | installed browser: `chrome`, `msedge`, `chromium` |
| `cdp_port` | port for `cdp` mode (`9222`) |
| `url` | page opened first |

## Tip
When unsure which sections your file has, `ml config` prints it; when a setting is missing the program uses its default, so a short file is fine.
