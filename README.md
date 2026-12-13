# macOS — my Mac, as code

Dotfiles and tools of a Mac (Apple Silicon), managed with GNU Stow.

| Folder | What |
|---|---|
| `zsh`, `git`, `ssh`, `ghostty`, `aerospace`, `Espanso`, `code`, `continue`, `launchagents` | stow packages: each mirrors a piece of the home folder |
| `Brewfile` | every program and app (`brew bundle --file=Brewfile`) |
| `scripts` | helper scripts (maintenance, help, searx, ollama) |
| `myPython` | the Hugo content toolkit |
| `mylauncher` | a Raycast-like launcher in Python, with the full migration guide in `mylauncher/docs/migration.md` |
| `docs` | My basic documents |

Private things (OpenClaw, the password database) are **not** here on purpose: see `.gitignore`.
