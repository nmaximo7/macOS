# docs/ — where to read what

All of this is written for a novice programmer. If you only read one thing: **`use_gui.md`** (the window) and **`use_cli.md`** (the terminal).

| I want to… | Read |
|---|---|
| install it, or fix the install | `01-installation.md`, then `05-troubleshooting.md` |
| **use the launcher window** (every word, with examples) | **`use_gui.md`** |
| **use the terminal command `ml`** (every command, with examples) | **`use_cli.md`** |
| change a setting | `settings.md` |
| manage passwords (Keychain), open KeePassXC / Passwords with a secret | `secrets.md` |
| my YouTube numbers (views, subscribers, comments) | `youtube.md` |
| move the whole folder to another Mac (what is and is not self-contained) | **`portability.md`** |
| check ALL links, images, front matter, duplicates and the Hugo build of the whole website + the live home page (`ml check-website`, launcher `check website`) | **`check-website.md`** |
| read the full manual of any command (`ml COMMAND -h`) | **`cli-help.md`** |
| keywords, language and weight of every page (`ml fix-front-matter`, launcher `fix front`) | **`fix-front-matter.md`** |
| a description for pages that have none or a repeated one (`ml fix-description`, launcher `fix description`) | **`fix-description.md`** |
| real alt texts for pictures without one (`ml fix-alt`, launcher `fix alt`) | **`fix-alt.md`** |
| lighten the images above 1 MB without visible loss (`ml shrink-images`, launcher `shrink images`) | **`shrink-images.md`** |
| open a note in Obsidian with one word, add a link or a note, where the reports and pictures live (`ml obsidian`, launcher `obsidian`) | **`obsidian.md`** |
| check the links of a page of my website (`ml check-links`, launcher `check links`) | **`check-links.md`** |
| build ONE portable folder (private Python, source, docs, settings, a snapshot of ~/macOS) and install it on another Mac | **`app.md`** (the story) and **`app-options.md`** (create, zip, install, refresh, every option) |
| move your WHOLE Mac to a new Mac, step by step for a novice (repo cleanup, inventory, Homebrew, stow, SSH...) | **`migration.md`** |
| The AI commands: `explain`, `deep_study`, `describe_image` with Ollama **and** OpenRouter (`explain_openrouter`...), prompts, API keys | **`llm.md`** |
| Docker, Tor, SearXNG, the polite web search (`docker searx start`, `docker tor start`, `docker search_searx`) | **`docker.md`** |
| find emoji, keep favorites | `emoji.md` |
| where the project is and where it goes next (read first in a new session) | **`roadmap.md`** |
| how the tests work, how to run and add one | **`testing.md`** |
| settings, `.env` files, environment variables, where secrets live | **`environment.md`** |
| how docstrings are written (and the test that checks them) | `docstrings.md` |
| Quotes for an article and a new quote in your fortunes file (`ml quotes`) | `quotes.md` |
| Espanso prompts on a document with Ollama (`ml myollama`) | `myollama.md` |
| the shortcuts window (`ml shortcuts`, `shortcuts.json`) | `shortcuts.md` |
| the prayer of the day (guided prayer, pictures) and reviewing it before posting (`ml prayer`) | `prayer.md`, `images.md` |
| publish the prayer on my website and on Facebook (the daily routine, in order) | **`post.md`** (section 0), `facebook.md` |
| understand how the code is built | `03-implementation.md` (a guided tour, file by file; old per-step notes in `03b-implementation-notes.md`) (and the first lines of each file in `cli/` and `app/`: every file starts with an explanation) |
| look up a word (process, signal, launchd, closure…) or learn to read a traceback and a log | `06-glossary.md` |
| see what changed and why, step by step | `04-journal.md` |
| something broke | `05-troubleshooting.md`, then `ml doctor` and `ml report` |

`02-use.md` was split into `use_gui.md`, `use_cli.md` and `settings.md` (it remains only as a signpost so old links still work).

**Inside the program:** `help launcher` (in the window) or `ml help launcher` lists every command with its launcher form, its terminal twin and an example; `help <word>` shows one (for example `help secret`).
