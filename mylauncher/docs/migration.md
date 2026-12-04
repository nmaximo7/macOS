# migration.md — moving your whole Mac to a brand-new Mac, step by step

Version of this text: mylauncher 0.19.44 (Step 20.41). **Status: Parts 0, 1, A, B (with the analysis of YOUR inventory, B5, and the follow-up steps B6, B7 and B8) and Parts C to O are complete. The whole guide is written.** Nothing in this guide has been run on a real Mac by me: I can only test the scripts with fake folders. That is why every step has a **Check** (how you know it worked) and an **If it goes wrong** (what to do), and why Part O adds rules for a first run without a rehearsal (the optional rehearsal of Part N was not done).

You said you are in no hurry and want the safest road. So the rules of this guide are:

1. **One small step at a time.** Never two steps in one go. After each step, do its *Check*. If the Check does not give the expected result, STOP and tell me what you saw (copy the text).
2. **Nothing is deleted without a copy first.** Where something must disappear it is moved or the repo keeps it in a backup file (A1).
3. **The old Mac stays untouched until the new one has worked for two weeks.** Do not wipe, sell or give away the old Mac before that.
4. **Secrets never travel in a file.** Passwords stay in the macOS Keychain and in KeePassXC; this guide only lists their *names*.

---

## Part 0 — How to read this guide

### 0.1 The shape of every step
Every step has the same parts, always in this order:

| Part | Meaning |
|---|---|
| **What** | the goal in one sentence |
| **Why** | the reason (so you can decide for yourself if something changes) |
| **Do** | the exact text to type or the exact buttons to press. Text in a grey code block is typed in the terminal (Ghostty), one line at a time, then Enter |
| **Check** | what you must see afterwards. If you do not see it, stop |
| **If it goes wrong** | the usual causes and the way back |

### 0.2 Words you need (a mini-glossary)
* **Terminal / Ghostty**: the window where you type commands. `~` means your home folder (`/Users/nmaximo7`), `~/macOS` is your repository.
* **Repository (repo)**: a folder whose changes git remembers. Yours is `~/macOS`, copied to GitHub (public: **anybody can read it**).
* **Commit / push**: a *commit* is a saved snapshot in git; a *push* sends the snapshots to GitHub.
* **Stow**: a small program that creates *symbolic links* (shortcuts) from your home folder to files inside `~/macOS`. Example: `~/.zshrc` is a shortcut to `~/macOS/zsh/.zshrc`. Edit either, it is the same file. Each folder of `~/macOS` that mirrors a piece of `~` is a **package** (`zsh`, `ssh`, `git`, `ghostty`, ...).
* **Symlink**: that shortcut. `ls -l ~/.zshrc` shows `.zshrc -> macOS/zsh/.zshrc`.
* **Homebrew (brew)**: the program installer for the terminal. A **formula** is a command-line program, a **cask** is a normal Mac application, a **tap** is an extra catalogue.
* **Brewfile**: a text list of everything brew must install. `brew bundle` reads it. Yours is `~/macOS/Brewfile`.
* **Syncthing**: copies a folder between your computers. Your `~/macOS` is one of its folders (the hidden `.stfolder` is its marker).
* **Keychain**: macOS's safe for passwords. mylauncher keeps its secrets there.
* **Privacy permission (TCC)**: the "X would like to control this computer" dialogs. They cannot be copied to another Mac or granted by a script: you click them by hand (Part L).

### 0.3 How to copy a command correctly
* Copy the whole line; the Terminal runs it when you press Enter.
* Lines that start with `#` are comments; typing them does nothing.
* Never paste a command you do not understand; each command here is explained.
* If a command prints nothing and returns to the prompt, that is usually **success** (Unix is silent when things go well).

---

## Part 1 — The map: where does everything live?

This is the most important table of the guide. A migration is "just" moving each kind of thing by the right road.

| Kind of thing | Example | Where it lives today | How it will reach the new Mac |
|---|---|---|---|
| Public configuration | `.zshrc`, ghostty, aerospace, Espanso, VS Code, git, ssh *config*, Brewfile, scripts, `myPython`, `mylauncher` | `~/macOS` → GitHub (public) | `git clone` (Part H), then **stow** (Part I) |
| Private folders inside `~/macOS` | `claude/` (OpenClaw), `KeePassXC/` (the database, linked to `~/Documents/Passwords/passwords.kdbx`) | `~/macOS`, **not** in git (the new `.gitignore` guarantees it) | **Syncthing** (Part L) or a copy on your external drive |
| Programs and apps | Ghostty, Zen, Raycast, KeePassXC, Docker... | installed on this Mac | **Brewfile** (Part G) |
| Secrets | `OPENROUTER_API_KEY`, `bankinterPassword`... | macOS **Keychain** | typed again with `ml secret-set NAME` (the *names* come from `ml export`, Part M). Never copied |
| The SSH key | `~/.ssh/id_ed25519` | this Mac only | **a new key** is made on the new Mac and added to GitHub (Part K) |
| App logins and settings | Zen/Firefox account, Raycast, Tailscale, Obsidian | inside each app | log in again / the app's own export (Part L) |
| macOS settings | Dock, keyboard, trackpad | macOS | by hand with a checklist (Part M); the inventory records the main values |
| Other Syncthing folders | `justtothepoint`, `myNewPython`, `nixosDotfiles`, `myArchDotfiles`, `Redemption Church` (all on `/Volumes/MacDatosMaster/`) | the external drive `MacDatosMaster` | plug the drive into the new Mac and share the folders again (Part L) |
| Things Brewfile cannot hold | `mflux` (a `uv` tool), Ollama models, App Store apps (GarageBand, iMovie, Keynote/Numbers/Pages) | this Mac | `migration/after-brew.list` + `after-brew.sh` (B7.5, Part G) |
| OpenClaw | `~/.openclaw` (credentials!), `OpenClaw.app`, the launch agent, `~/macOS/claude` | this Mac | its own installer + `openclaw backup create/restore` (B7.6), never through git |
| Your documents and data | `/Volumes/MacDatosMaster`, Documents, Photos | external drives, iCloud, Time Machine | **not part of this guide**: Time Machine / Migration Assistant / the drives |
| The AI models | Ollama models (GBs) | `~/.ollama` | downloaded again (the inventory lists them) |

**Why not Apple's "Migration Assistant" for everything?** It copies *everything*, including years of leftovers and also the problems of the old system. Your goal (a reproducible, documented Mac) is better served by a **clean install + the repo**. Use Migration Assistant only for your personal documents if you want, never for the system or the apps.

---

## Part A — Clean the repository first (do this BEFORE anything else)

**Why first?** The inventory and the future migration trust `~/macOS`. Today its root `.gitignore` is a leftover of the testing tool pytest and contains one line: `*` ("ignore everything"). You confirmed it: `.gitignore:2:*   zz`. Consequences:

* `git add .` (which `maintain-mac.sh` runs in its git step) **silently skips every new file**. New files you create never reach GitHub, so a fresh clone would be incomplete.
* The files committed earlier stay tracked (that is why the repo looks fine).
* The `README.md` at the root of the repo is pytest's text, not yours.

> ### ⚠ THE DANGER OF THE "OBVIOUS" FIX
> The obvious fix is to delete the `*` line. **Do not.** Your `~/macOS` also holds `claude/` (the whole OpenClaw folder) and `KeePassXC/` (your password database), and the repository is **public**. Today they are protected by pure luck, by that very `*`. If you just delete the line, the next `maintain-mac.sh --run` would `git add .` and **publish them**.
> The fix below is *deny by default*: everything at the top level stays ignored unless you write an explicit `!/folder/` line for it. A new folder is therefore never published by accident.

I tested the new rules on a copy of your repository (a clone of GitHub) with fake `claude/`, `KeePassXC/`, `.env` and key files: they stay ignored, while `zsh/.zshrc`, `scripts/help.sh`, `myPython/.env.example` and the others stay tracked.

### A0. Before you start
**What:** put the new files of this step in place.
**Do:**
```
cd ~/macOS
unzip -o ~/Downloads/mylauncher-step20-27.zip -x 'mylauncher/conf/*'
```
(The first time, macOS may ask whether Ghostty can access Downloads: allow it. `-x 'mylauncher/conf/*'` keeps your own configuration untouched.)
**Check:** `ls ~/macOS/mylauncher/migration` shows `gitignore.template` and `inventory.sh`, and `ls ~/macOS/mylauncher/docs/migration.md` exists.
**If it goes wrong:** if the zip is somewhere else, give `unzip` that path.

### A1. A safety copy of the git history
**What:** one single file that holds the whole repository (every file, every snapshot).
**Why:** everything in this part changes the repo. With this file you can always go back.
**Do:**
```
cd ~/macOS
git bundle create ~/macOS-before-cleanup.bundle --all
git bundle verify ~/macOS-before-cleanup.bundle
```
**Check:** the second command ends with `... is okay`.
**Undo (later, only if needed):** `git clone ~/macOS-before-cleanup.bundle ~/macOS-restored` gives you the old state in a new folder.

### A2. Look at the current state (nothing changes)
**Do:**
```
cd ~/macOS
git status --short
git ls-files | grep -E '(^|/)\.DS_Store$|\.stfolder'
```
**Check:** `git status` should be empty or show only things you know (the new `mylauncher/...` files from A0 will not appear yet because of the `*`). The second command lists the `.DS_Store` files and `.stfolder/...` that are tracked by mistake.

### A3. Remove `install.sh`
**What / Why:** you decided to remove it. It points to `~/nixOS`, lists only four packages and one of them (`nvim`) does not exist as a package: running it would fail. The migration replaces it.
**Do:**
```
cd ~/macOS
git rm install.sh
```
**Check:** `ls install.sh` says "No such file". `git status --short` shows `D  install.sh`.
**Undo:** `git restore --staged --worktree install.sh` brings it back.

### A4. Put the new `.gitignore` in place
**What:** replace the root `.gitignore` with the deny-by-default one.
**Do:**
```
cd ~/macOS
cp mylauncher/migration/gitignore.template .gitignore
git status --short
```
**Check — READ the answer line by line.** You must see ` M .gitignore` and the `D  install.sh` from A3. You will also see `??` lines for **new files in the allowed folders** (for example `?? mylauncher/docs/migration.md`, `?? mylauncher/migration/`) and ` M mylauncher/...` lines for mylauncher files that changed since your last commit: that is normal, they are the new version of mylauncher. And you must see **no line** that mentions `claude` or `KeePassXC`. Test it:
```
git status --short | grep -E 'claude|KeePassXC' && echo "STOP: a private folder shows up" || echo "good: the private folders are invisible to git"
```
**If it goes wrong:** if you see `STOP`, do not continue and do not commit anything: run `cp` again, check the file with `cat .gitignore` (it must start with `# ====`) and tell me the output.
**What the file does:** open `~/macOS/.gitignore` and read it, it is commented. In short: `/*` ignores the top level, the `!/name/` lines allow the folders that are really configuration, and the lines at the end are a safety net everywhere: `.DS_Store`, `.venv`, `.env`, `secrets.env`, `*.kdbx`, SSH keys, `*.bak`, caches.
**New folder later?** To publish a new top-level folder on purpose add `!/name/` to the allow-list, then run `git status` and read what it will add.

### A5. Stop tracking `.DS_Store` and `.stfolder` (without deleting them from the disk)
**Why this needs care:** `.stfolder` is **Syncthing's marker**. If the folder disappears from the disk, Syncthing believes the drive is gone and **stops syncing `~/macOS`** ("folder marker missing"). So we remove it from *git* only. The tool for that is `git rm --cached`: *cached* = "only from git's list, leave the file on the disk". `.DS_Store` is Finder's view-settings file; Finder recreates it, but we keep it on disk too, there is no need to touch it.
**Do:**
```
cd ~/macOS
git ls-files -ci --exclude-standard
```
That command means: **c**ached files that are **i**gnored by the current rules = "tracked, but the rules say they should not be". Read the list. Expected: `.DS_Store` files (several, in the root and in `ghostty/...`) and `.stfolder/syncthing-folder-...txt`. **Only if the list holds just those**, continue:
```
git ls-files -ci --exclude-standard -z | xargs -0 git rm --cached --quiet --
git ls-files -ci --exclude-standard
ls -A ~/macOS/.stfolder
```
**Check:** the second command prints **nothing**; the third still lists the Syncthing file. If the first list had a file you do not recognise, do NOT run the second block; tell me the name.
**Undo:** `git restore --staged FILE` for one file.

### A6. A real README
**What:** replace pytest's README by yours.
**Do:** open it with `nvim ~/macOS/README.md` (or any editor), select everything, delete, and type or paste:

```
# macOS — my Mac, as code

Dotfiles and tools of a Mac (Apple Silicon), managed with GNU Stow.

| Folder | What |
|---|---|
| `zsh`, `git`, `ssh`, `ghostty`, `aerospace`, `Espanso`, `code`, `continue`, `launchagents` | stow packages: each mirrors a piece of the home folder |
| `Brewfile` | every program and app (`brew bundle --file=Brewfile`) |
| `scripts` | helper scripts (maintenance, help, searx, ollama) |
| `myPython` | the Hugo content toolkit |
| `mylauncher` | a Raycast-like launcher in Python, with the full migration guide in `mylauncher/docs/migration.md` |

Private things (OpenClaw, the password database) are **not** here on purpose: see `.gitignore`.
```
**Check:** `head -3 ~/macOS/README.md` shows your title.

### A7. Remove the duplicates — which copy stays
You asked for exact instructions. I compared the files in your repository:

| What | KEEP | REMOVE | Why |
|---|---|---|---|
| `maintain-mac.sh` and `maintain-mac.conf` | **`scripts/`** | `myPython/maintenance/` | the two copies are **byte-identical** (I compared), so nothing is lost |
| an older maintenance tool | — | `myPython/mac-maintain/` (`mac-maintain.sh`, its `.md`, its `.conf.example`) | different, older script under another name; its manual describes an install location (`~/macOS/bin/.local/bin`) that no longer exists |
| `searx.sh` | **`scripts/searx.sh`** | `myPython/searx.sh` | `scripts/searx.sh` is the newer one (it has `reconfigure` and `stop --all`). `myPython/mysearx.py` looks for `../scripts/searx.sh` first, so it keeps working |
| the `scripts` copy inside the mylauncher zip | — | nothing to do | the new `.gitignore` already does not publish `mylauncher/scripts/` (the copy is for people without your repo; it is identical to yours, I compared) |

**Do — first make sure nothing uses the old copies:**
```
cd ~/macOS
grep -rIn "mac-maintain\|myPython/maintenance\|myPython/searx.sh" . --exclude-dir=.git --exclude-dir=.venv --exclude-dir=claude --exclude-dir=mac-maintain --exclude-dir=maintenance
grep -l "mac-maintain\|maintenance" ~/Library/LaunchAgents/* 2>/dev/null
crontab -l 2>/dev/null | grep -i "maintain"
```
**Check:** the three commands print **nothing** (on your repo I found no reference). If something appears, tell me before deleting.
**Do — then remove:**
```
git rm -r myPython/mac-maintain myPython/maintenance
git rm myPython/searx.sh
```
**Check:** `ls ~/macOS/scripts` still shows `maintain-mac.sh`, `maintain-mac.conf`, `searx.sh`, `help.sh`... `bash ~/macOS/scripts/maintain-mac.sh --list` still lists the steps.
**Undo:** `git restore --staged --worktree PATH`, or the bundle of A1.
**About `ml adopt-scripts` (my earlier advice changes):** because your repository is the single source of truth for scripts, **do not run `ml adopt-scripts`**: it would create a second copy. With the repo, `paths.scripts` must stay `{paths.macos}/scripts` (that is what `merge_conf.py` sets when it sees your scripts there). Check: `grep -A8 '"paths"' ~/macOS/mylauncher/conf/myconfiguration.json`. `adopt-scripts` and `ml export` remain useful for people who do *not* have a dotfiles repository.

### A8. Hard-coded `/Users/nmaximo7` (and what I suggest)
**Why:** your username is the same on the new Mac, so these would still work. But a path written with `$HOME` or `~` works for any user and for the tests, costs nothing and cannot break. Five places:

| File | Line | Suggestion |
|---|---|---|
| `scripts/help_raycast.sh` | `exec /bin/sh "/Users/nmaximo7/macOS/scripts/help.sh" all` | `"$HOME/macOS/scripts/help.sh"` |
| `scripts/help.sh` | a comment, line 4 | `~/macOS/scripts/help.sh` |
| `zsh/.zshrc` | line 1 `export PATH="/Users/nmaximo7/.openclaw/bin:$PATH"` (OpenClaw's installer put it there) | remove line 1 and add `"$HOME/.openclaw/bin"` to the `path=(...)` line of section 1 |
| `git/.gitconfig` | `excludesFile = /Users/nmaximo7/.gitignore_global` | `excludesFile = ~/.gitignore_global` (git expands `~` in this setting) |
| `myPython/mac-maintain/MAINTENANCE.md` | a path | disappears with A7 |

**Do (the two scripts, one line each):**
```
cd ~/macOS
sed -i '' 's|/Users/nmaximo7/macOS|$HOME/macOS|' scripts/help_raycast.sh
sed -i '' 's|/Users/nmaximo7/macOS|~/macOS|' scripts/help.sh
grep -n "macOS" scripts/help_raycast.sh
```
(`sed -i ''` is the macOS spelling of "edit the file in place"; the `''` is required on a Mac. The text `$HOME` is typed literally inside the single quotes, which is what we want: the script itself expands it later.)
**Check:** the last command shows `exec /bin/sh "$HOME/macOS/scripts/help.sh" all`.

**Do (`.zshrc`, by hand, so you see what you change):** `nvim ~/macOS/zsh/.zshrc`
1. Delete line 1 (`dd` in nvim).
2. Find the line `path=("$HOME/bin" "$HOME/macOS/scripts" ...` and add `"$HOME/.openclaw/bin"` inside the parentheses, for example after `"$HOME/.local/bin"`.
3. Save (`:wq`).
**Check:** open a new terminal tab, then `echo $PATH | tr ':' '\n' | grep openclaw` shows one line ending in `/.openclaw/bin`, and `command -v openclaw` finds it (if OpenClaw is installed). **If it goes wrong:** `git checkout zsh/.zshrc` restores the file.
**Note:** OpenClaw's installer may add the old line again when you update OpenClaw. Harmless (a duplicate in PATH); delete it again.

**Do (`.gitconfig`, and a global ignore file that stow manages):**
```
cd ~/macOS
sed -i '' 's|/Users/nmaximo7/.gitignore_global|~/.gitignore_global|' git/.gitconfig
grep -n excludesFile git/.gitconfig
ls -l ~/.gitignore_global
```
If `~/.gitignore_global` exists as a real file, copy it into the stow package and replace the real file by the link:
```
cp ~/.gitignore_global ~/macOS/git/.gitignore_global
mv ~/.gitignore_global ~/.gitignore_global.old
stow -nv --no-folding git      # dry run: shows what it WOULD do; read it
stow -v  --no-folding git
ls -l ~/.gitignore_global
```
If it does not exist, create `~/macOS/git/.gitignore_global` with these lines (it keeps `.DS_Store` out of every repo, forever):
```
.DS_Store
*.swp
*~
.venv/
```
and run the two `stow` lines above.
**Check:** `ls -l ~/.gitignore_global` shows `-> macOS/git/.gitignore_global`; `git config --global core.excludesFile` prints `~/.gitignore_global`.
**If stow says "existing target is neither a link nor a directory":** a real file is in the way: it is the one you did not move; move it (`mv`) and run again. (More on this in Part I.)

### A9. Google Chrome (and any other program) in the Brewfile
**Why Chrome:** the `youtube` favorite of mylauncher needs the real Google Chrome, and your Brewfile does not have it, so a new Mac would not get it.
**What a Brewfile line is:** `brew "name"` = a command-line program (formula); `cask "name"` = a Mac application. A `#` line above it is only a comment (your file was made with `--describe`, so every item has one).
**How to find the right name:**
```
brew search --cask "google chrome"
brew info --cask google-chrome
```
**Do:** open the file `nvim ~/macOS/Brewfile`, and in the `cask` block (they are in alphabetical order; put it before `cask "keepassxc"`) add two lines:
```
# Web browser by Google (the mylauncher youtube favorite needs the real Chrome)
cask "google-chrome"
```
**Check:**
```
brew bundle check --file=~/macOS/Brewfile
```
prints either `The Brewfile's dependencies are satisfied.` or `brew bundle can't satisfy your Brewfile's dependencies` and the missing ones (that would be Chrome if it is not installed yet). To install what is missing: `brew bundle --file=~/macOS/Brewfile`.
**If Chrome is already installed by hand** and brew refuses ("It seems there is already an App at /Applications/Google Chrome.app"): `brew install --cask --adopt google-chrome` tells brew to take over the app that is already there (nothing is downloaded twice).

**Any other program: the same recipe.** To discover everything that is installed and not yet in the Brewfile (the inventory of Part B prints this list too):
```
brew bundle cleanup --file=~/macOS/Brewfile
```
**This only LISTS** ("Would uninstall ..."); it removes something only if you add `--force`, and **you must never add `--force` here**. Review the list: for each program you want on the new Mac, add its line as above; ignore the rest.
**Do not run** `brew bundle dump --force`: it overwrites your Brewfile, with all its comments, with whatever is installed today. To *compare* without risk:
```
brew bundle dump --file=/tmp/Brewfile.now
diff ~/macOS/Brewfile /tmp/Brewfile.now
```
Lines marked `>` exist only on this Mac. (Older guides write `dump --describe`. **Homebrew 7, the version you have, removed that switch**: it answers `Error: Calling the --describe switch is disabled!` and descriptions are now the default behaviour. Found when you ran it on 2026-11-30.)
**What the Brewfile can never contain** (so it does not make you think "this is everything"): Oh My Zsh (installed by its own installer, Part J), Mac App Store apps (a Brewfile can list them with `mas "Name", id: 123` if you install `mas`; the inventory lists yours), and the logins/settings of the apps.

### A10. Final check, commit and push
**Do:**
```
cd ~/macOS
git status --short
git ls-files -ci --exclude-standard
git diff --stat
```
**Check:**
* the second command prints **nothing**;
* `git status` shows only what you did: `.gitignore`, `README.md`, the deleted files, the edited files (`Brewfile`, `.zshrc`, `.gitconfig`, `help*.sh`), new files in `git/`, `mylauncher/...` (**the new mylauncher files appear as `??` because they are really new; that is correct**);
* **no** line with `claude`, `KeePassXC`, `.env`, `kdbx`, `id_`.
* a last word search for anything secret-looking in what is about to go public:
```
git add -A
git diff --cached | grep -nE "BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|sk-[A-Za-z0-9_-]{32,}" && echo "STOP: possible secret" || echo "good: nothing secret-looking"
```
(`git add -A` only *stages*: nothing is public until `push`.)
* then run `bash ~/macOS/mylauncher/migration/check-before-push.sh` (added in Step 20.28, see B9.4): it must say `RESULT: OK`.
**Do:**
```
git commit -m "Clean the repository: deny-by-default .gitignore, real README, no duplicates, portable paths, Chrome in the Brewfile"
git push
```
**Check:** `git status` says `nothing to commit, working tree clean` and `Your branch is up to date with 'origin/master'` (or `main`).
**If push is refused** ("rejected ... fetch first"): another device pushed; run `git pull --rebase` (your `.gitconfig` already has `pull.rebase = true`), then `git push`.

### A11. The fresh-clone test (proves the repo is complete)
**What / Why:** a clone is exactly what a new Mac will get. If it misses something, better to learn it now.
**Do:**
```
cd /tmp
rm -rf macOS-test
git clone https://github.com/nmaximo7/macOS.git macOS-test
ls -A macOS-test
grep -rIn "/Users/nmaximo7" macOS-test --exclude-dir=.git | head
rm -rf /tmp/macOS-test
```
**Check:** the list shows `.github Brewfile LICENSE README.md .gitignore Espanso aerospace code continue ghostty git launchagents mylauncher myPython scripts ssh zsh` and **no** `claude`, `KeePassXC`, `.stfolder`, `install.sh`. The `grep` prints nothing.

### A12. What Syncthing will do now (so it does not surprise you)
The files that git removed (`install.sh`, the duplicates) were deleted from the disk, and Syncthing copies deletions to your other devices: expected. Syncthing shows the **".stfolder"** as is. Syncthing may also report "out of sync" for a moment while it applies changes. In the Syncthing window (menu bar icon → Open) the folder `macOS` must turn **Up to Date**.

---

## Part B — The inventory (a read-only report of your Mac)

**What:** one command that asks your Mac what is really installed and linked, and writes a text file.
**Why:** I cannot see your Mac. A good migration is written from facts, not from guesses: it tells us which programs are missing in the Brewfile, which stow packages are really linked, what Syncthing syncs, which background jobs run, which settings matter.
**What it will never do (tested):** change anything, install, delete, move, use `sudo`, ask for a password, read a file of `~/.ssh`, read the Keychain, read `passwords.kdbx`, or read the values of your secrets (it lists their *names*). It writes one file: `~/mac-inventory-DATE-TIME.txt`.

### B1. Run it
```
bash ~/macOS/mylauncher/migration/inventory.sh
```
It takes one to three minutes. At the end it prints the file name and says whether something looked like a secret key.
**Check:** the last lines read `done: NNN lines.`, `No secret-looking text found ...`, `Report: /Users/nmaximo7/mac-inventory-....txt`.
**If it asks for permission** (a dialog "Ghostty would like to access ..."): it should not, because it avoids the protected folders; if it happens, answer *Don't allow* and tell me which dialog it was.
**If a section says `(not available: X is not installed)`:** normal; it is information.

### B2. Read it before you share it
```
less ~/mac-inventory-*.txt
```
(`space` = next page, `q` = leave). Look for anything you would not want to share (the cron lines and the list of programs are the most personal). You can open it in any editor and delete lines.

### B3. What the sections tell us
1. **The machine**: macOS version, chip, FileVault, firewall, Time Machine destination.
2. **Homebrew**: what is installed that the Brewfile does not know (and the reverse).
3. **Applications**: `/Applications`, App Store apps (`mas`), npm/uv/VS Code extensions, versions.
4. **`~/macOS`**: sizes, git state, whether a new file would be ignored (it prints `PROBLEM` before Part A, `good` after), `.stignore`.
5. **Stow state**: for each package: `linked` (good), `MISSING`, `CONFLICT`. This tells me how Part I must behave.
6. **Home folder**: names of hidden files (finds configuration that is *not* in the repo), `~/.ssh` names and permissions, GPG key IDs.
7. **Launch agents, cron.**
8. **Secrets: names only.**
9. **Syncthing folders, Ollama models, Docker images.**
10. **Dock/Finder/keyboard settings** we can read.
11. **What it did not look at.**

### B4. Send it to me
Attach the file to the chat (or paste the sections you are comfortable with). I will use it to finish Parts C to O. Run it **after** Part A (then section 4 should say `good`), and once more at the very end of the migration on the *new* Mac to compare (Part O).

---

## Part B5 — What your report says (analysis of the inventory of 2026-11-30 12:54)

First, the good news: **Part A worked.** The last commit is `a0e2871` on `main`, the repo is clean, "tracked but ignored" is empty, and every stow package is linked (ssh, zsh, git, ghostty, aerospace, Espanso, code, continue, launchagents, KeePassXC). Brewfile check: *dependencies satisfied*.

Two lines of the report were **false alarms caused by my script**, both now fixed in this version (the tests have a case for each):

| Line | What it really meant | Fix |
|---|---|---|
| `PROBLEM: a new file would be IGNORED ... .gitignore:18:/* zz-inventory-test-file` | I tested a new file at the **top level** of `~/macOS`. With *deny by default* that is ignored **on purpose**. What matters is a new file *inside an allowed folder* (`scripts/`, `zsh/`...), which is taken | the script now tests `scripts/zz-...` (must be taken) and prints the top-level result only as `info` |
| `[code] ... MISSING: vs-code-extensions.txt` | that file is listed in `code/.stow-local-ignore` so stow **deliberately** does not link it | the script now reads `.stow-local-ignore` and reports `ignored=1` |
| a last Syncthing line with `id=""` | Syncthing's *default template* for new folders, not a folder | skipped |

Now the **real findings**. Each one has an action; the steps are in B6.

| # | Finding | Why it matters | Action |
|---|---|---|---|
| 1 | `~/macOS/macOS-test` (178 MB) | the test clone of step A11 landed **inside** `~/macOS` (my commands said `/tmp`; if you were already in `~/macOS` a relative path would do that). Git ignores it, but **Syncthing syncs it** to your other devices | B6.1: delete it |
| 2 | `brew bundle cleanup` lists: `transmission`, `cowsay`, `hugo`, `terminal-notifier`, `python@3.13`, `python-tk@3.13`, `python-tk@3.15`, `tcl-tk`, `libtommath`, 2 VS Code extensions | a new Mac built from the Brewfile would **miss them**. Some are essential: `hugo` (your website), `python@3.13` + `python-tk@3.13` (mylauncher's `setup.sh` requires exactly Python 3.13 with tkinter), `terminal-notifier` (mylauncher's notifications). `tcl-tk` and `libtommath` are *dependencies*: they come by themselves | B6.2: add the lines |
| 3 | "I do not want Espanso / Raycast" | neither app is installed now (good), but their traces remain: the Espanso **launch agent** is still registered (status `-9` = it crashes at every login because the app is gone), the Espanso stow package, three `*_raycast.sh` scripts, `~/.config/raycast`. **Careful:** mylauncher's *snippets* read the Espanso `.yml` files as a **data source** (`paths.espanso`, `myespanso.py`), so the **folder** `~/macOS/Espanso` must stay even without the app | B6.3, B6.4 |
| 4 | `~/.git-credentials` exists | the file is created when git's `credential.helper` is `store`: it holds a GitHub token **in plain text**. Your `.gitconfig` says `osxkeychain`, so it may be an old leftover. It is **not** in your repo and it must **not** travel | B6.5: look at it (masked) and delete it |
| 5 | **FileVault is Off** | the disk of the Mac is not encrypted: anyone with the Mac can read it | on the NEW Mac turn it on during setup (Part D); for this one, optional (System Settings > Privacy & Security > FileVault) |
| 6 | Time Machine goes to `MacDatosMaster` | that is the **same drive that holds your data** ("Master"), so one failing drive loses both the data and its backup. `DatosSlave` (rsync) covers the data but not the system | not a migration step; decide later whether Time Machine should go to `DatosSlave` or a third disk |
| 7 | `~/macOS` has `tools` 3 GB, `myPython` 1.9 GB, `mylauncher` 224 MB, `claude` 282 MB, `docs` 110 MB, `KeePassXC` 4 MB and **no `.stignore`** | Syncthing is copying **everything**, including `.venv` folders (GBs that are only valid for one machine) and caches | Part L: I will give you a `.stignore` (`.venv`, `__pycache__`, `node_modules`, `.DS_Store`) and you decide about `tools` |
| 8 | `uv tool: mflux` (52 commands), `OpenClaw.app`, `ChatGPT.app`, GarageBand, iMovie, "Keynote/Numbers/Pages Creator Studio" | not in the Brewfile, and a Brewfile cannot hold most of them | Part G: an "after brew" list (`uv tool install mflux`, OpenClaw's own installer, App Store apps by hand; `ChatGPT` has a cask: `cask "chatgpt"`) |
| 9 | Ollama models: `x/z-image-turbo` 12 GB, `qwen3.6:27b` 18 GB, `qwen3.8:27b` 18 GB, `qwen2.5-coder:1.5b`, `nomic-embed-text` (about **50 GB**) | on the new Mac they are downloaded again (hours), or copied from `~/.ollama/models` on a drive | decide in Part C. Note: your Continue config uses `qwen3.6:27b`, `qwen2.5-coder:1.5b` and `nomic-embed-text`; **`qwen3.8:27b` is used by nothing I can see** (18 GB you may not need) |
| 10 | Launch agents: `ai.openclaw.gateway` (OpenClaw's own), `com.google.GoogleUpdater.wake` (Chrome's), `com.mylauncher.app` (made by `mlauto install`), `com.ollama.host` (stowed), `com.federicoterzi.espanso` (unwanted) | each has its own origin | the stowed one travels with stow, mylauncher's by `setup.sh`, OpenClaw's and Chrome's by their own installers |
| 11 | Configs in `~` that are in no repo: `.config/btop`, `.config/filezilla`, `.config/qmd`, `.config/cagent`, `.claude`, `.agents`, `.copilot`, `.squirrel`, `.bun`, `.docker` | they would be lost | you decide per item in Part C; the natural candidate is **btop** (a new stow package `btop`). Leftovers: `.z` and `.z.lock` (the old `z`, replaced by `zoxide`), five `.zcompdump-*` files (zsh's cache, regenerated) |
| 12 | `GPG`: not used. `cron`: empty. No `~/.zshrc.local` | nothing to migrate | none |
| 13 | `ComputerName` is `macOS` while the hostname is `Maximos-Mac-Studio` | cosmetic: a computer named "macOS" is confusing on the network and in Syncthing | choose the new Mac's name in Part D |
| 14 | `defaults`: Dock `autohide=1`, `show-recents=0`; Finder shows hidden files and path bar, list view; Dark mode; screenshots in `~/Pictures/Screenshots` | these are your *settings*; they travel only if we write them down | they go in the Part M checklist |

---

## Part B6 — Steps after the inventory

Same rules as Part A: one step at a time, do the **Check**, stop if it does not match.

### B6.1. Delete the leftover test clone
**Why:** finding 1.
**Do:**
```
ls -A ~/macOS/macOS-test | head
git -C ~/macOS/macOS-test remote -v
```
**Check:** you see `.git`, `Brewfile`... and the remote `https://github.com/nmaximo7/macOS.git`. It is only a clone of the public repo, so deleting it loses nothing. Then:
```
rm -rf ~/macOS/macOS-test
ls ~/macOS | grep -c macOS-test
```
(`rm -rf` deletes without asking: type the path exactly. A mistake here is the reason for the two commands before.)
**Check:** the last command prints `0`.
**Undo:** `git clone https://github.com/nmaximo7/macOS.git` anywhere.

### B6.2. Complete the Brewfile (finding 2)
**What / Why:** add what is installed on this Mac and missing from the Brewfile, so a new Mac gets it.
**Do — first check that Espanso and Raycast are really out of the Brewfile:**
```
grep -n -i "espanso\|raycast" ~/macOS/Brewfile
```
**Check:** it prints nothing. If it prints lines (`cask "espanso"`, `cask "raycast"` and their `#` comment line above), open the file (`nvim ~/macOS/Brewfile`), delete those lines and save. (Your `brew bundle check` already said *satisfied* while neither app is installed, so they should be gone.)
**Do — then add the missing programs.** The order of lines does not matter to brew (only the `tap` lines must come first, and they do), so we simply append:
```
cat >> ~/macOS/Brewfile <<'EOF'
# Python 3.13 and its tkinter: the mylauncher window needs exactly these (setup.sh)
brew "python@3.13"
brew "python-tk@3.13"
# tkinter for Python 3.15
brew "python-tk@3.15"
# Desktop notifications from the terminal (mylauncher)
brew "terminal-notifier"
# Static website generator (the Hugo site)
brew "hugo"
# A cow that says things
brew "cowsay"
# BitTorrent client
cask "transmission"
# VS Code: Docker and remote containers
vscode "ms-azuretools.vscode-containers"
vscode "ms-vscode-remote.remote-containers"
EOF
```
(The `<<'EOF' ... EOF` is a *here-document*: everything up to the line `EOF` is added at the end of the file. **If you do not want `cowsay`, `transmission` or the two VS Code extensions, delete those lines from the command before pressing Enter.**)
**Check:**
```
tail -22 ~/macOS/Brewfile
brew bundle check --file=~/macOS/Brewfile
brew bundle cleanup --file=~/macOS/Brewfile
```
`check` says *satisfied*; `cleanup` now lists **nothing** (or only things you choose to leave out). `tcl-tk` and `libtommath` disappear from the list by themselves because they are dependencies of `python-tk`.
**If it goes wrong:** `cd ~/macOS && git diff Brewfile` shows exactly what you changed; `git checkout Brewfile` throws the change away.

### B6.3. Espanso: remove the app's traces, KEEP your snippet files
**What:** stop the launch agent of the Espanso app (it is not installed), stop linking its folder into `~/Library`, keep the `.yml` files where mylauncher reads them.
**Why keep the folder:** `mylauncher`'s snippet search reads `~/macOS/Espanso/Library/Application Support/espanso/match/*.yml` directly (setting `paths.espanso`). The `.yml` files are your snippet database; the Espanso *program* is no longer needed to use them.
**Do (one command at a time, read each answer):**
```
launchctl list | grep espanso
launchctl bootout gui/$(id -u)/com.federicoterzi.espanso
launchctl list | grep espanso
```
**Check:** the first prints `-  -9  com.federicoterzi.espanso`; the last prints **nothing**. (`launchctl bootout` unloads a job; `gui/$(id -u)` means "in my own login session". If it answers `Boot-out failed: 3: No such process` the job was already unloaded: fine.)
```
cd ~/macOS
git rm launchagents/Library/LaunchAgents/com.federicoterzi.espanso.plist
ls -l ~/Library/LaunchAgents/com.federicoterzi.espanso.plist
```
**Check:** `ls -l` shows a link `-> ../../macOS/launchagents/...` that now points to nothing. Remove the dead link (this deletes only the link, never a file of the repo):
```
rm ~/Library/LaunchAgents/com.federicoterzi.espanso.plist
```
Now stop linking the Espanso folder into `~/Library` (dry run first):
```
stow -nv -D --no-folding Espanso
```
**Check:** it prints lines `UNLINK: ...` for your files and no `ERROR`. Then:
```
stow -v -D --no-folding Espanso
ls ~/macOS/Espanso/Library/Application\ Support/espanso/match
```
**Check:** the second command still lists `base.yml`, `emojis.yml`, `hugo.yml`... (`stow -D` removes the *links*, never the files they point to). In the launcher type `;` (the snippet list): your snippets still show. `ml doctor` may print a `!` about Espanso ("it will EXPAND triggers..."): it is the check for a program you no longer use; ignore it.
**Undo:** `cd ~/macOS && stow -v --no-folding Espanso` links the folder again.

### B6.4. Raycast: what is left (optional, your decision)
Raycast is not installed. What remains:
* `scripts/help_raycast.sh`, `weather_raycast.sh`, `mystart_raycast.sh`, `ask_duck_ai.sh`: **Raycast "script commands"** (they have `@raycast.` headers). Without Raycast they do nothing. Their jobs are covered by mylauncher (`help`, `weather`, favorites `gemini`...).
* `~/.config/raycast`: Raycast's own data. Not in any repo, not migrated.
* `scripts/help.sh` section 4 (a cheat sheet of Raycast keys): harmless; edit when you wish.
**Do (only if you want them gone):** first check that nothing else uses them:
```
cd ~/macOS
grep -rIln "_raycast.sh\|ask_duck_ai" . --exclude-dir=.git --exclude-dir=.venv --exclude-dir=claude --exclude-dir=tools --exclude-dir=docs
```
**Check:** it prints nothing (or only the files themselves). Then:
```
git rm scripts/help_raycast.sh scripts/weather_raycast.sh scripts/mystart_raycast.sh scripts/ask_duck_ai.sh
```
**Undo:** `git restore --staged --worktree scripts/NAME`. Leaving them is also fine; they cost nothing.

### B6.5. `~/.git-credentials` (finding 4)
**What it is:** a plain text file where git stores `https://USER:TOKEN@github.com` when it was told `credential.helper store`. Anyone who reads the file can use the token.
**Do — look at it WITHOUT showing the token:**
```
sed -E 's#(://[^:/]+:)[^@]+@#\1********@#' ~/.git-credentials
git config --global credential.helper
```
**Check:** the first prints lines like `https://nmaximo7:********@github.com` (the token is hidden); the second prints `osxkeychain`.
**Then:** if the lines show a token, **revoke it** in GitHub (Settings > Developer settings > Personal access tokens), then delete the file:
```
rm ~/.git-credentials
```
and check that git still works: `git -C ~/macOS fetch` (no error). If git asks for a password, that was the only login that worked: create a new token or switch the remote to SSH (Part K does it).
**Why this is safe to do before the migration:** the file is not in the repo and is **never** copied to the new Mac.

### B6.6. Commit and push (the Brewfile, Espanso, scripts)
```
cd ~/macOS
git status --short
git ls-files -ci --exclude-standard
```
**Check:** `status` lists only what you changed in B6.2 to B6.4 (`M Brewfile`, `D launchagents/.../com.federicoterzi.espanso.plist`, and the Raycast scripts if you removed them, plus the new files of this zip under `mylauncher/`); the second command prints nothing. Then:
```
git add -A
bash ~/macOS/mylauncher/migration/check-before-push.sh   # must say RESULT: OK (see B9.4)
git commit -m "Brewfile: add Python 3.13, hugo, terminal-notifier...; drop Espanso agent and Raycast scripts"
git push
```
**Check:** `git status` says clean and up to date.

### B6.7. Run the inventory again
```
bash ~/macOS/mylauncher/migration/inventory.sh
```
(You must first unzip the new zip: `cd ~/macOS && unzip -o ~/Downloads/mylauncher-step20-27.zip -x 'mylauncher/conf/*'`.)
**Check:** in section 4 you read `good: a new file inside scripts/ would NOT be ignored`; in section 5 `[code] ... ignored=1` and no `MISSING`; section 2's "Installed on this Mac but NOT in the Brewfile" is empty. Send it to me again if anything differs.

---

## Part B7 — Decisions of 30 November: SSH for git, btop, `.stignore`, the "after brew" list, OpenClaw

Your answers: *Ollama models: download again (document it). btop: a new stow package. FileVault ON in the new Mac. Time Machine stays on `MacDatosMaster`. `qwen3.8:27b` is used (keep it). Teach me how to add `mflux` and OpenClaw. Syncthing: tell me what is best.* And a blocker: `git push` failed after you revoked the two tokens.

### B7.1. Fix `git push` (switch the repository to SSH)
**What happened:** until now git talked to GitHub over HTTPS with a *personal access token* (the one stored in `~/.git-credentials` and/or in the Keychain). You revoked it (correct: B6.5), so GitHub answers `Invalid username or token` and, as the message says, **passwords are not accepted for Git any more**. You made no mistake: revoking was the right thing. Now git needs another way to prove who you are.
**Why SSH and not a new token:** you already have an SSH key (`~/.ssh/id_ed25519`, with your `~/.ssh/config` already set to use the Keychain), a key never appears in a file you could leak by accident, and it is what Part K of the migration uses anyway. A token would be one more secret to look after.
**Do:**
```
ssh -T git@github.com
```
**Check — one of three answers:**
* `Hi nmaximo7! You've successfully authenticated, but GitHub does not provide shell access.` → **good**, go to the remote switch below. (GitHub never gives a shell, so that sentence is the success message.)
* `Permission denied (publickey).` → GitHub does not know this key yet. Copy the **public** key (it is public by design, safe to paste) and add it:
```
pbcopy < ~/.ssh/id_ed25519.pub
```
then in the browser: GitHub → your picture → **Settings → SSH and GPG keys → New SSH key**, Title `Mac Studio`, Key type *Authentication Key*, paste (Cmd+V), **Add SSH key** (it may ask for your password or Touch ID). Then run `ssh -T git@github.com` again.
* `Are you sure you want to continue connecting (yes/no/[fingerprint])?` → the first time, ssh asks whether to trust GitHub's server. Compare the fingerprint with the one GitHub publishes (https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints), and if equal type `yes`. If the key has a passphrase, type it; with `UseKeychain yes` (your config) macOS remembers it.
**Do — point the repository at SSH:**
```
cd ~/macOS
git remote -v
git remote set-url origin git@github.com:nmaximo7/macOS.git
git remote -v
git push
```
**Check:** the first `git remote -v` shows `https://github.com/...`; the second shows `git@github.com:nmaximo7/macOS.git` (both lines, fetch and push); `git push` ends with `main -> main` (or `Everything up-to-date`). The commit of B6.6 is then on GitHub.
**Do — optional cleanup of an old token that git may have saved in the Keychain** (it explains why git kept sending a dead token without asking you):
```
printf 'protocol=https\nhost=github.com\n\n' | git credential-osxkeychain erase
```
It prints nothing. That is normal.
**If it goes wrong:** `git remote set-url origin https://github.com/nmaximo7/macOS.git` returns to HTTPS (then it will not work until you make a token, which I do not recommend). `ssh -vT git@github.com` prints what ssh tries; send me the last 15 lines.
**Why `maintain-mac.sh` keeps working:** its git step uses `origin`, now SSH.

### B7.2. Update the `.gitignore` (adds `btop` and `*.log`)
**What / Why:** the new zip has a template with two more lines: `!/btop/` (so the new stow package can be published) and `*.log` in the safety net (btop writes `btop.log` and we must never publish logs).
**Do — first LOOK at the difference, copy only if it is what I say:**
```
cd ~/macOS
diff .gitignore mylauncher/migration/gitignore.template
```
**Check:** the answer shows only lines with `>` (new in the template): `> !/btop/` and `> *.log`. If it shows `<` lines (things YOU added to your `.gitignore`), do **not** copy: add those two lines by hand with `nvim .gitignore` instead (`!/btop/` goes next to the other `!/...` lines, `*.log` next to `*.bak`).
**Do (only if the diff was as expected):**
```
cp mylauncher/migration/gitignore.template .gitignore
git status --short
```
**Check:** `M .gitignore` and nothing alarming (no `claude`, `KeePassXC`).

### B7.3. `btop` as a stow package
**What:** put btop's settings in the repo and link them back, like `ghostty` or `zsh`.
**Why only two files:** `~/.config/btop` holds `btop.conf` (your settings), maybe `themes/` (your colours) and `btop.log` (a log btop writes itself). We move the first two into the repo and leave the log alone: it must not be published or synced.
**Do — look first:**
```
ls -la ~/.config/btop
```
**Check:** you see `btop.conf` (and possibly `themes` and `btop.log`). If `~/.config/btop` does not exist, stop and tell me.
**Do — copy into the repo (copy, not move: your original stays until we are sure):**
```
mkdir -p ~/macOS/btop/.config/btop
cp ~/.config/btop/btop.conf ~/macOS/btop/.config/btop/btop.conf
[ -d ~/.config/btop/themes ] && cp -R ~/.config/btop/themes ~/macOS/btop/.config/btop/themes
find ~/macOS/btop -type f
```
**Check:** `find` lists `btop.conf` (and the theme files if you have them), nothing else.
**Do — make room for the links (rename, never delete):**
```
mv ~/.config/btop/btop.conf ~/.config/btop/btop.conf.old
[ -d ~/.config/btop/themes ] && mv ~/.config/btop/themes ~/.config/btop/themes.old
cd ~/macOS
stow -nv --no-folding btop
```
**Check:** the dry run prints `LINK: .config/btop/btop.conf => ../../macOS/btop/.config/btop/btop.conf` (one line per file) and **no** `ERROR` / `existing target`. (`--no-folding` = only the *files* are linked, never the whole `btop` folder, so `btop.log` stays outside the repo.) Then for real:
```
stow -v --no-folding btop
ls -l ~/.config/btop/btop.conf
btop
```
**Check:** `ls -l` shows `btop.conf -> ../../macOS/btop/.config/btop/btop.conf`; `btop` opens as always (press `q` to leave).
**Know this:** btop rewrites `btop.conf` when you change an option inside it. That now edits the file **in the repo** (good: the change is versioned). I believe btop writes *through* the link, but I have not verified it: after you change an option in btop, run `ls -l ~/.config/btop/btop.conf` once; if it is no longer a link (`->`), tell me.
**Undo:** `cd ~/macOS && stow -D --no-folding btop && mv ~/.config/btop/btop.conf.old ~/.config/btop/btop.conf`.
**After a week** of normal use, delete `~/.config/btop/btop.conf.old` and `themes.old` by hand.

### B7.4. Syncthing: a `.stignore` (what is best to do)
**The problem:** your folder `macOS dotfiles` has no `.stignore`, so Syncthing copies **everything**, including every `.venv` (Python environments built for one machine, with absolute paths inside: gigabytes of waste, and they can break on another computer), caches (`__pycache__`...) and `.DS_Store`. Your `~/macOS` is 5+ GB, most of it that.
**What I recommend (and why):**
1. Ignore the environments and caches (they are rebuilt by one command), and `.DS_Store`. This is safe and has no downside. It is the active part of `migration/stignore.template`.
2. Do **not** ignore `claude/`, `KeePassXC/`, `docs/`: they are exactly what Syncthing is for (they are not in git).
3. Two things are *your decision*, so they stay commented in the file: `.git` (ignore it only if **another computer also works inside its own copy** of this folder: two machines writing the same git database through Syncthing can corrupt it; if the other device is just a mirror, leave it synced) and `tools` (3 GB: look inside first).
**How Syncthing's file works** (from its documentation): `.stignore` sits in the root of the folder; **it is never synced itself, so every computer needs its own copy**; rules are read top to bottom and the first match wins; a pattern without `/` matches at any depth; `//` starts a comment; ignoring a folder ignores everything inside. I do not use the `(?d)` prefix because it allows Syncthing to *delete* ignored files in some cases.
**Do — look first (nothing changes):**
```
find ~/macOS -maxdepth 4 -name .venv -type d -prune -exec du -sh {} +
du -sh ~/macOS/tools/* 2>/dev/null | sort -h | tail -5
```
**Check:** the first lists your `.venv` folders with their size (mylauncher, myPython, tools...). The second shows what is big inside `tools`; tell me what it is and I will recommend.
**Do — install the file:**
```
cp ~/macOS/mylauncher/migration/stignore.template ~/macOS/.stignore
ls -l ~/macOS/.stignore
```
**Do — see it in Syncthing:** menu bar icon → **Open** (it opens the web page `http://127.0.0.1:8384`) → folder **macOS dotfiles** → **Edit** → tab **Ignore Patterns**: the text of the file is there. Close the dialog; click **Rescan** on the folder.
**Check:** the folder returns to **Up to Date**; its *Local State* (size) is now smaller; nothing says *Out of Sync*.
**Do — the other computers:** open the folder's **Sharing** tab to see which devices share it. On **each** of them put the same text in *Edit → Ignore Patterns* (the file is not synced, as said). **Tell me the names of those devices and whether anyone edits inside the folder there**: it decides the `.git` question. (**Answered on 2026-12-01: MyWindows and archlinux, both mirrors, nobody edits there. So `.git` and `tools` stay synced; see B8.1.**)
**Know this:**
* Syncthing's documentation does not spell out what happens to files that were already copied; the way Syncthing works is that ignored files are simply **left where they are**, so old `.venv` copies stay on the other computers until you delete them by hand. I have not tested it on your setup: watch that the folder stays *Up to Date*.
* **Never delete `mylauncher/.venv` or `myPython/.venv` to "save space"**: mylauncher needs them. They only disappear by your own `rm`; ignoring them does not delete anything.
* On the **new Mac** the `.stignore` must exist **before** you accept the folder (Part L). Otherwise it downloads the gigabytes you are avoiding.
**Undo:** delete `~/macOS/.stignore` (everything syncs again).

### B7.5. The "after brew" list: `mflux`, the Ollama models and what you do by hand
**What a Brewfile cannot do:** install a Python tool made with `uv` (`mflux`), download Ollama models (50 GB), or run OpenClaw's own installer. So the guide has a second list, **`migration/after-brew.list`**, and a script that reads it, **`migration/after-brew.sh`**.
**What is in the list today:**
| Line | Meaning |
|---|---|
| `uv-tool  mflux` | `uv tool install mflux` (the image generator with the 52 `mflux-*` commands) |
| `ollama  NAME  GB` | `ollama pull NAME`; the number is the size in GB, only used to check the disk. **Today these lines are comments** (your decision: models move fast, so they are documented, not backed up or downloaded automatically) |
| `manual  ...` | OpenClaw, the ChatGPT app, the App Store apps: the script only **prints** them as a checklist |
**How to ADD something** (the answer to "teach me how to add it"):
* a normal Mac app or command-line program → a line in the **Brewfile** (B6.2: `brew "name"` or `cask "name"`);
* a Python tool → one line in `after-brew.list`: `uv-tool NAME`;
* an Ollama model → one line: `ollama FULL_NAME SIZE_GB` (take the name exactly as `ollama list` writes it, tag included);
* anything else → a `manual` line, so it is on the checklist.
Then commit the file. That is all.
**The safety of the script:** without `--run` it is a *dry run* (it only prints); it asks "is it already installed?" before each item, so it is safe to run twice or after an interruption; before the downloads it adds up the missing GBs and **refuses** if the free disk space is smaller than that **plus 10 GB**; it never downloads and executes an installer from the internet; no `sudo`.
**Do — test the list on THIS Mac (this installs nothing: without `--run`):**
```
bash ~/macOS/mylauncher/migration/after-brew.sh
```
**Check:** `uv-tool mflux: already installed` and the `[ ]` by-hand item appear. (**You ran it on 2026-12-01 and it also said "already downloaded" for the five models: that proved the names in the list were exact.** Since then the model lines are comments.)
**On the new Mac** (Part G): `bash after-brew.sh` first (read what it will do), then `bash after-brew.sh --run`. **Ollama models, by hand:** open the Ollama app once, wait ten seconds, then `ollama pull NAME` for the models you want *at that time* (the reference list is in `after-brew.list`; a download of 18 GB takes long and **resumes** if interrupted: run the same command again).

### B7.6. OpenClaw: REBUILD it, do not restore it (revised on 2026-12-01)
**You said:** OpenClaw was installed with `curl -fsSL https://openclaw.ai/install.sh | bash`; after every update the CLI (`2026.11.11`) is newer than the running Gateway (`2026.11.9`); you suspect that copying the old state is not the best road, and propose to give me *how to install your skills and what can be done by script* instead. **I agree with your instinct. My reasoning:**

| | **Restore a backup** (what this step said yesterday) | **Rebuild from recipes** (your proposal) |
|---|---|---|
| What travels | the whole `~/.openclaw` state: credentials, sessions, channel logins | only **files and recipes**: install command, skills, their Python environments |
| Version trouble | state written by one version is loaded by another; OpenClaw's own docs warn that restoring older *channel* state can desynchronise logins | a clean install of the version that is current *that day* |
| Secrets | an archive full of API keys travelling on a drive | no archive; you re-enter or re-pair each login once, by hand |
| Repeatable | only as good as the archive | the same recipe works again in a year |
| What you lose | nothing | conversation history, memory not stored in your workspace files, channel logins (you link them again) |

**My recommendation: rebuild, and keep the old Mac untouched for two weeks as your "backup"** (it is one anyway). An archive is only an *emergency* option for the day you find you miss some history (commands at the end of this step).
**What is already declarative on your Mac:** the skills are plain files in `~/macOS/claude/skills/` (`openclaw-feeds`, `daily-gospel`, `mac-setup-expert`, `finance`...). They travel by Syncthing (your mirrors hold them). What does **not** travel and must be recreated: each skill's `.venv` (rebuilt by a command; they are ignored by `.stignore`), the OpenClaw program, its launch agent, and the logins.
**What I need from you to write the exact recipe:** the new inventory has a section **11. OpenClaw and its skills** (names, versions, sizes; it never reads a config or a credential). It shows, for each skill, which file lists its Python packages (`requirements.txt`, `pyproject.toml`, `uv.lock`...) and with which Python its `.venv` was made. **Send me that report** (B8.5). A skill without such a file gets one: I will ask you for `.venv/bin/python -m pip freeze` so the environment can be recreated exactly.
**The plan I will write for Part L (`migration/openclaw-rebuild.sh` plus a numbered checklist):**
1. **(Updated 2026-12-01, see B9.2: your OpenClaw is the npm one, so on the new Mac this is just `brew bundle`, because the Brewfile gets the line `npm "openclaw"`. The installer below stays as the fallback.)** install with the official installer; I recommend downloading it **to a file and reading it** instead of `curl | bash` (installer page: https://docs.openclaw.ai/install/installer):
```
curl -fsSL --proto '=https' --tlsv1.2 https://openclaw.ai/install.sh -o ~/openclaw-install.sh
less ~/openclaw-install.sh
bash ~/openclaw-install.sh --no-onboard --verify
```
   (`q` leaves `less`; `--no-onboard` skips the first-time wizard, `--verify` runs a self-test at the end);
2. one script that recreates each skill's `.venv` from its recipe (like mylauncher's `setup.sh`), dry run by default;
3. a checklist of the logins to redo (providers, channels), each with its *Check*;
4. `openclaw doctor`, `openclaw gateway restart`, `openclaw status`.
**Your update problem (CLI newer than the Gateway) is separate from the migration and you can look at it today.** OpenClaw's own documentation ([updates and rollbacks](https://docs.openclaw.ai/gateway/troubleshooting/updates-and-rollbacks)) lists checks to run *after an update*, followed by a restart of the Gateway. A community page ([OpenClaw lighthouse](https://bluebirdback.github.io/openclaw-lighthouse/fixes/gateway-version-mismatch-local-bin-copy.html), **not official**) describes a common cause: the Gateway runs a *separate copy* of the program in `~/.openclaw/bin/` which the update did not replace. The read-only commands are in B8.4.
**If one day you want the archive anyway** (emergency option; it contains credentials: never inside `~/macOS`, delete it afterwards), from OpenClaw's documentation (https://docs.openclaw.ai/install/migrating):
```
openclaw gateway stop
mkdir -p ~/Backups/openclaw
openclaw backup create --output ~/Backups/openclaw --verify
```
and on the other Mac `openclaw backup restore ARCHIVE.tar.gz --target ~/openclaw-restored`, then follow the `manifest.json` inside. **Do not run these now.**
**Check (what "done" will look like on the new Mac):** `openclaw status` shows the gateway running with the **same version as the CLI**, `openclaw doctor` reports no errors, each skill answers a test question, and the channels you use are linked again. **If it goes wrong:** the old Mac is untouched; stop and send me the output of `openclaw doctor`.

### B7.7. Commit, push, and run the inventory again
```
cd ~/macOS
git status --short
git ls-files -ci --exclude-standard
```
**Check:** `status` lists `M .gitignore`, `?? btop/...` and the files of this zip under `mylauncher/`; the second command prints nothing; **no** `.log`, `claude`, `KeePassXC`. Then:
```
git add -A
bash ~/macOS/mylauncher/migration/check-before-push.sh   # must say RESULT: OK (see B9.4)
git commit -m "btop as a stow package; .gitignore allows btop and ignores *.log; after-brew list; Syncthing .stignore template"
git push
bash ~/macOS/mylauncher/migration/inventory.sh
```
**Check:** the push works (B7.1 done); in the inventory section 5 there is a line `[btop] linked=1 missing=0 conflict=0 ...`. Send me the report again if something differs.

---

### Decisions on record (updated 2026-12-01)
* New Mac: **FileVault ON** during the first setup (it is OFF today; the new Mac must be encrypted from day one).
* **Time Machine stays on `MacDatosMaster`** (it is the big disk). Known trade-off: one disk holds both the data and its Time Machine backup; `DatosSlave` (rsync) is the second copy of the data.
* **Ollama:** the five models are downloaded again on the new Mac (`after-brew.sh`), `qwen3.8:27b` stays.
* **btop** is a stow package. **mflux** and the models are in `after-brew.list`. **OpenClaw is rebuilt, not restored** (B7.6, revised 2026-12-01): official installer + skills + environments by script + logins by hand.
* **Ollama models: documentation only**, nothing is backed up or downloaded automatically. **App Store apps: not part of the guide** (you are not interested). **ChatGPT**: a line in the Brewfile (B8.2).
* **Syncthing:** the other devices (MyWindows, archlinux) are mirrors; `.git` and `tools` stay synced.
* **Git over SSH** (B7.1), **never a token**.

## Part B8 — Steps after your answers of 1 December

### B8.1. Syncthing: the mirrors (MyWindows and archlinux)
**What:** the same `.stignore` text on the two mirrors, so they stop exchanging `.venv` and caches.
**Decisions (yours):** the mirrors are mirrors, so `.git` stays synced (nobody writes there: no risk of two machines writing the same git database); `tools` stays synced (the 2.9 GB `ggml-large-v3.bin` is a speech-recognition model for `whisper.cpp`: the mirrors keep it for you and a new Mac gets it back from them).
**Do (on the Mac):** you already have `~/macOS/.stignore` (B7.4). To copy its text:
```
cat ~/macOS/.stignore
```
select the text in the terminal and copy it (Cmd+C), or open the file in an editor.
**Do (on EACH mirror, in its own browser):** open that computer's Syncthing (`http://127.0.0.1:8384`) → folder **macOS dotfiles** → **Edit** → tab **Ignore Patterns** → paste the text → **Save**. (Windows and Linux read the same syntax; on Windows matching is case-insensitive, which does not matter here.)
**Check:** on each computer the folder says **Up to Date**; on the Mac, *Local State* is smaller than before B7.4.
**Optional cleanup on the mirrors:** each mirror already holds copies of the macOS `.venv` folders (about 2.2 GB) which are useless there. You can delete them *on the mirror* once the ignore is saved. On Arch (review the list first!):
```
find ~/macOS -name .venv -type d -prune -print
```
and only if the list is exactly the `.venv` folders: `find ~/macOS -name .venv -type d -prune -exec rm -rf {} +`. On Windows delete them from the Explorer. **Never run this on the Mac.** If you prefer, leave them: they only cost disk space.
**If it goes wrong:** I have not seen the mirrors. If one shows *Out of Sync* items after this, tell me what it says; undo = empty the *Ignore Patterns* box on that computer.

### B8.2. ChatGPT in the Brewfile
**What / Why:** you asked for it; `ChatGPT.app` is installed by hand today, so a new Mac would not get it.
**Do — first check the cask exists (nothing is installed):**
```
brew info --cask chatgpt
```
**Check:** it prints `==> chatgpt: ...` with a description and `Not installed` (or `Installed` with a path). If it answers `Error: Cask 'chatgpt' is unavailable`, stop and send me the exact text.
**Do:**
```
cat >> ~/macOS/Brewfile <<'EOF'
# ChatGPT desktop app by OpenAI
cask "chatgpt"
EOF
brew bundle check --file=~/macOS/Brewfile
```
**Check:** `check` says *satisfied*, or says the cask `chatgpt` is missing because you installed the app by hand. In that second case let brew take over the existing app (nothing is downloaded twice):
```
brew install --cask --adopt chatgpt
brew bundle check --file=~/macOS/Brewfile
```
**Check:** now *satisfied*. **If it goes wrong / undo:** `cd ~/macOS && git checkout Brewfile`.

### B8.3. What changed in the after-brew list (nothing to do, only to know)
The Ollama lines are now **comments** (documentation), and the App Store and ChatGPT lines are gone, as you decided. The list keeps `uv-tool mflux` and one `manual` line for OpenClaw. `bash ~/macOS/mylauncher/migration/after-brew.sh` still works (it prints `mflux: already installed`).

### B8.4. OpenClaw: look at the version problem (read-only)
**What:** four commands that only *look*. They tell us whether the Gateway runs an older copy of the program.
**Do (one at a time; send me the four answers):**
```
type -a openclaw
openclaw --version
ls -l ~/.openclaw/bin
openclaw gateway status --deep
```
(`gateway status --deep` is in OpenClaw's own list of post-update checks; it prints the Gateway's state and version.)
**Check:** you see (1) every place where the shell finds `openclaw`, (2) the CLI version, (3) whether `~/.openclaw/bin` holds its **own copy** (a regular file) or a link, (4) the Gateway's version. If the Gateway is older than the CLI, the first thing OpenClaw's documentation suggests is the restart: `openclaw gateway restart`; then `openclaw gateway status --deep` again.
**If it goes wrong — stop and send me the answers when:** `type -a` lists two different paths, or the Gateway is still older after the restart. The community fix (replacing the copy in `~/.openclaw/bin` by a link to the real program) depends on those paths, and I do not want you to run it blind. I would also not run `openclaw doctor --fix` before reading what it announces: it is a *fix* command and may change your configuration.

### B8.5. Run the inventory again and send the FILE
```
bash ~/macOS/mylauncher/migration/inventory.sh
```
(unzip the new zip first: `cd ~/macOS && unzip -o ~/Downloads/mylauncher-step20-27.zip -x 'mylauncher/conf/*'`). **Attach the file `~/mac-inventory-DATE.txt` to the chat** (last time only the screen output arrived, not the report).
**Check:** the new section **11. OpenClaw and its skills** lists each skill with its files and its `.venv` Python; `~/.openclaw` appears as names and sizes only, no contents. **If it goes wrong:** if the section is empty, tell me and attach the file anyway.

---

## Part B9 — Incident 2026-12-01: a browser profile in the repository, and OpenClaw twice

*Written after your report of 2026-12-01 13:10. Nothing here is a reproach: the safety net I gave you protected only the top level of the repository, and `git add -A` (my own steps A10, B6.6, B7.7) took everything inside an allowed folder. The fix is mine to provide: a second lock (`check-before-push.sh`) and wider ignore patterns.*

### B9.0. What happened, in plain words
* `myPython/` is an allowed folder (it holds real scripts). Inside it, a program (Playwright / Chromium) created `facebook-browser-profile/`: the folder where a browser stores **cookies, saved logins and site data**. Anyone who obtains it can open **your Facebook session without a password**.
* `git add -A` added it to a local commit. A local commit is **only on your Mac** until `git push` succeeds. Your `origin` still points at the **https** address with the token you revoked, so pushes were refused: very probably **nothing was published**. B9.1 proves it before you do anything else.
* Why the `.gitignore` did not stop it: `/*` + `!/myPython/` means "myPython is allowed, everything in it too". The safety net (section 4 of the template) had no browser-profile patterns. It has them now (section 5).

### B9.1. Prove it was not published, then take it out of the commits
**Why in this order:** if the profile *was* published, the cure is very different (B9.1b). Never skip the proof.

**Do (1) — the proof:**
```
cd ~/macOS
git status -sb | head -1
git log --oneline origin/main..HEAD
```
and open `https://github.com/nmaximo7/macOS/tree/main/myPython` in a browser (log out of GitHub or use a private window: this is what the world sees).
**Check:** the web page does **not** show `facebook-browser-profile`. The first command shows `## main...origin/main [ahead N]` (N local commits not on GitHub). If the web page shows the folder, stop and go to **B9.1b**.

**Do (2) — install the new tools (unzip the zip of this step):**
```
cd ~/macOS && unzip -o ~/Downloads/mylauncher-step20-28.zip -x 'mylauncher/conf/*'
bash ~/macOS/mylauncher/migration/check-before-push.sh
```
**Check:** it prints `RESULT: STOP`, lists files inside `myPython/facebook-browser-profile/` and nothing else suspicious. (It reads the commits that are not pushed, one by one. It never prints the content of a file.)

**Do (3) — make the profile impossible to add again.** Open `~/macOS/.gitignore` and append the block *"5. Browser profiles"* from `mylauncher/migration/gitignore.template` (copy these lines at the **end**, after the safety net):
```
*-browser-profile/
*-chrome-profile/
*-chromium-profile/
*-firefox-profile/
*_profile/
Cookies
Cookies-journal
Login Data
Login Data-journal
Local Storage/
Session Storage/
IndexedDB/
*.sqlite
*.sqlite3
```
**Check:** `git check-ignore -v -- "myPython/facebook-browser-profile/x"` prints a line that names `.gitignore` (it tests a name; it creates nothing).

**Do (4) — squash the local commits without the profile.** Your local commits only exist on your Mac, so we can safely rewrite them:
```
cd ~/macOS
git bundle create ~/macOS-before-fix.bundle --all
git bundle verify ~/macOS-before-fix.bundle
git reset --soft origin/main
git rm -r --cached --quiet myPython/facebook-browser-profile
git status --short | head -30
bash ~/macOS/mylauncher/migration/check-before-push.sh
```
**What each line does:** the `bundle` lines make a **backup of the whole repository** (a single file in your home folder; verify must say "okay"); `reset --soft origin/main` moves the branch back to what GitHub has **but keeps all your changes staged** (no file on disk is touched); `git rm -r --cached` removes the profile from the staging area **only** (the folder stays on disk, the program keeps working).
**Check:** the check script prints `RESULT: OK`; the folder `myPython/facebook-browser-profile` still exists (`ls myPython`).
**If it goes wrong / Undo:** `git reset --hard` is **not** the undo (it would delete work). The undo is the bundle: `git clone ~/macOS-before-fix.bundle ~/macOS-recovered` gives you the state before the fix, nothing lost.

**Do (5) — commit once, switch to SSH (B7.1) and push:**
```
git commit -m "Brewfile, btop, scripts, docs; browser profiles ignored"
ssh -T git@github.com
git remote set-url origin git@github.com:nmaximo7/macOS.git
git remote -v
bash ~/macOS/mylauncher/migration/check-before-push.sh --all-tracked
git push
```
**Check:** `ssh -T` greets you with your user name (if it says *Permission denied*, B7.1 explains how to add the key; do not push); both `remote -v` lines show `git@github.com:`; the checker says OK; the push ends with `main -> main`.

### B9.1b. If the profile WAS published (what we really did on 2026-12-01)
You were in this case: GitHub showed `myPython/facebook-browser-profile` (668 files, added by commit `a0e2871`) in a **public** repository. The sequence below worked; keep it for any future leak.
1. **Make the leaked thing useless first (credentials).** For a browser profile: find out whether it holds a login. Look for the cookie database (`find . -name Cookies -not -name "*journal"` inside the profile). **No cookie file = no saved web session.** If there is one, log out **from inside that profile** (a small Playwright script with the same `user_data_dir`, because only the browser that created the cookies can read them), and change the password. For a token or password: revoke it at the provider. Your case: no cookie file existed and Facebook opened logged out, so there was no session to steal. (Not 100% proof: site storage can hold other tokens, but a logged-out Facebook page means the web session is not valid.)
2. **Backup:** `git bundle create ~/macOS-before-purge.bundle --all` and `git bundle verify ...`.
3. **Clean a fresh clone outside the repository** (outside Syncthing): `git clone git@github.com:nmaximo7/macOS.git ~/macOS-clean`, `cd ~/macOS-clean`, `git filter-repo --path myPython/facebook-browser-profile --invert-paths` (`brew install git-filter-repo` first). Check: `git log --all --oneline -- myPython/facebook-browser-profile | wc -l` prints 0 and `check-before-push.sh --repo ~/macOS-clean --all-tracked` says OK. `filter-repo` removes `origin`: add it again.
4. **GitHub protects `main` against force pushes** (rule "Cannot force-push", error GH006). Switch it off for a few minutes (Settings, Branches or Rules), `git push --force origin main`, switch it on again.
5. **Realign the real folder:** `git fetch origin`, `git reset --mixed origin/main` (keeps the files on disk), append the browser-profile block of `gitignore.template` to `.gitignore`, check that `git status --short | grep -c browser-profile` prints 0, then the normal commit and push (with the checker).
6. **Leftover refs:** close the Dependabot pull requests and delete the Dependabot branch (they point to the old commits); Dependabot recreates them from the new `main`. The `refs/pull/N/head` lines in `git ls-remote origin` cannot be removed by you: that is for GitHub Support.
7. **GitHub Support ticket (optional when no credential leaked):** Support only helps when rotating credentials is not enough. Give: repository, commit `a0e2871`, number of affected pull requests (3, closed), no LFS, forks (none). They can drop cached views and run garbage collection.
8. **Turn on Push protection** (Settings, Code security). It catches known tokens, not browser profiles: that is the job of `check-before-push.sh`.
9. **Do not run `maintain-mac` between steps 3 and 5**: it commits and pushes by itself.
**Check:** `git ls-tree -r origin/main --name-only | grep -c facebook-browser-profile` prints 0, and the folder is gone in a private browser window on GitHub.

### B9.2. OpenClaw: keep ONE launcher in front (done on 2026-12-02; this is what really worked)
**Why:** `type -a openclaw` showed two launchers of the same program. `~/.openclaw/bin/openclaw` is a 296-byte script written by **OpenClaw.app** (it starts the app's own runtime, which was 2026.11.12). `/opt/homebrew/bin/openclaw` is the **npm** install (2026.11.13), the one the Gateway launch agent runs. Your terminal found the app's launcher first, so CLI and Gateway had different versions. We keep the npm one first in `PATH`. We never delete `~/.openclaw` (logins, runtime 1.5 GB) or the launcher itself: the app uses it.
**Lesson about my own advice:** I first told you to look in `zsh/.zshrc`. The line was not there. **A line that changes `PATH` can live in `~/.zprofile`, `~/.zshenv`, `~/.zshrc`, or in `/etc/...`**; `~/.zprofile` is not in the repository (the stow package `zsh` links only `.zshrc`, `.zsh_aliases`, `.zsh_functions` and `starship.toml`), and the OpenClaw installer wrote `export PATH="/Users/nmaximo7/.openclaw/bin:$PATH"` there as line 1. The inventory (section 11) now lists the startup files that mention openclaw, by file and line number only.

**Do (1) — find the line that adds the path** (read-only):
```
grep -n "openclaw" ~/.zprofile ~/.zlogin ~/.zshrc 2>/dev/null
```
**Check:** it prints the file and line, for example `/Users/nmaximo7/.zprofile:1:export PATH=".../.openclaw/bin:$PATH"`.

**Do (2) — remove only that line, with a backup:**
```
cp ~/.zprofile ~/.zprofile.bak-20261202
sed -i '' '\|/\.openclaw/bin|d' ~/.zprofile
exec zsh -l
type -a openclaw
openclaw --version
```
(On macOS the `''` after `-i` is required. `exec zsh -l` starts a login shell, which is the kind that reads `~/.zprofile`.)
**Check:** `/opt/homebrew/bin/openclaw` is listed first and the version is the npm one.
**Undo:** `cp ~/.zprofile.bak-20261202 ~/.zprofile && exec zsh -l`.
**If it comes back:** OpenClaw.app or an update may write the line again; repeat step (2). The inventory shows it.

**Do (3) — back up the OpenClaw state, preview, update** (`~/Backups/openclaw` holds your logins: never copy it into `~/macOS`):
```
mkdir -p ~/Backups/openclaw
openclaw backup create --output ~/Backups/openclaw --verify
openclaw update status
openclaw update --dry-run
openclaw update
```
**Check:** the backup says `Archive verification: passed`; `update status` shows the installation kind (`npm`) and the available version; the dry run changes nothing and lists "Run global package manager update"; after `openclaw update`: `openclaw gateway status --deep` shows the same version for the CLI and the Gateway and no "plugin version drift".
**About plugins:** `openclaw plugins update NAME` refuses to run while the Gateway is running ("exclusive offline state ownership"): `openclaw gateway stop`, the command, `openclaw gateway start`. A plugin may also require a newer OpenClaw than you have (`requires plugin API >=...`): then update OpenClaw first (`openclaw update` syncs the plugins itself). Do not run `openclaw doctor --fix` blindly: it changes configuration.

**Do (4) — the Brewfile knows the npm program:** append `npm "openclaw"` to `~/macOS/Brewfile` (on its own line), then `brew bundle check --verbose --file=~/macOS/Brewfile`.
**Check:** "dependencies are satisfied". If it says **"npm Package openclaw needs to be upgraded"**, it is not an error: a newer OpenClaw exists; run `openclaw update` and check again. (`brew bundle` can therefore upgrade OpenClaw; on a Mac with a running Gateway prefer `openclaw update`.) The plan of B7.6 changes accordingly: step 1 on the new Mac is `brew bundle`, no `curl | bash`.

### B9.3. Run the inventory again and send the FILE
```
bash ~/macOS/mylauncher/migration/inventory.sh
```
**Check:** section 4 no longer lists the browser profile as tracked; section 11 shows a single `openclaw` path. Attach `~/mac-inventory-DATE.txt` to the chat.

### B9.4. New habit (one line, every time)
**Before every `git commit` and every `git push`:** `bash ~/macOS/mylauncher/migration/check-before-push.sh`. It prints `RESULT: OK` or `RESULT: STOP` and the file names. A quick check by name, size and content: it is the second lock, not a guarantee, so you still read `git status`. Optional: `maintain-mac.sh` can call it; we do that after the migration works.

### B9.5. One leftover from B6.3
`launchagents/Library/LaunchAgents/com.federicoterzi.espanso.plist` is still tracked although you do not want Espanso. `git rm launchagents/Library/LaunchAgents/com.federicoterzi.espanso.plist` (it also removes the file on disk; it is only the agent of the Espanso *app*, which you do not use; the `~/macOS/Espanso` folder stays). **Check:** `git status --short` shows `D  launchagents/.../com.federicoterzi.espanso.plist`.


### B9.6. OpenClaw.app in the Brewfile (so the new Mac installs it the same way)
**What:** the menu-bar app has an official Homebrew cask (token `openclaw`, formerly `clawdbot`; source: formulae.brew.sh/cask/openclaw, checked 2026-12-03). **Why:** you do not remember how you installed it; with the cask line, the new Mac gets it from the Brewfile like the other apps. The npm line `npm "openclaw"` (B9.2) stays: that is the command-line program the Gateway runs.
**Do** (old Mac):
```
brew info --cask openclaw
brew install --cask --adopt openclaw
```
`--adopt` tells Homebrew "this app is already here, take it over" without reinstalling. **If it refuses** (for example because the app updated itself to another version), do **not** add `--force`; just go on: the new Mac will install it fresh.
Then add the line and check:
```
echo 'cask "openclaw"' >> ~/macOS/Brewfile
brew bundle check --verbose --file=~/macOS/Brewfile
```
**Check:** after a successful adopt, "dependencies are satisfied". If the adopt was refused, the check lists `openclaw` as the only missing cask: expected on this Mac, you can ignore that single line.
**Undo:** delete the line from the Brewfile (and `brew uninstall --cask --force openclaw` would remove the app: do **not** run it).

---

## Part B10 — The OpenClaw rebuild kit (Step 20.31)

*Why this exists:* in B7.6 we decided to REBUILD OpenClaw on the new Mac instead of restoring its state. The skills are plain files that travel by Syncthing; what does not travel is every skill's `.venv` / `node_modules` (built for one Mac, ignored by `.stignore`). Your `pip freeze` showed that `daily-gospel` and `openclaw-feeds` only need `feedparser`, so the recipe is small. Two files do the job, both inside `mylauncher/migration/` and both pointing at the real skills in `~/macOS/claude/skills` (no copies):

| File | What it is |
|---|---|
| `openclaw-skills.list` | The recipe: one line per skill (`pip` = packages by name, `req` = from its `requirements.txt`, `npm`), the Python version it needs, and `manual` reminders (logins) |
| `openclaw-rebuild.sh` | Reads the list and builds what is missing. **Dry run by default**, never deletes, never logs in, idempotent |

### B10.1. Look at the recipe
```
cat ~/macOS/mylauncher/migration/openclaw-skills.list
```
**Check:** you see `daily-gospel` and `openclaw-feeds` with `feedparser==6.0.14 feedparser-sgmllib==2.1.0` (Python 3.15), `finance` (3.15) and `mac-setup-expert` (3.13) from their `requirements.txt`, and `local-search` (npm). **If a skill of yours is missing** (a new skill later): add one line in the same format.

### B10.2. Try it on THIS Mac (a dry run cannot change anything)
```
bash ~/macOS/mylauncher/migration/openclaw-rebuild.sh
```
**Check:** every skill says `ok (exists)` (their environments are already here) and the summary says `already ok 5, ... failed 0`. This proves the recipe matches what works today. **If it says** `.venv exists but does not start`, the environment is broken: send me the line. **If it says** `Python 3.xx not found`, run `brew install python@3.xx` (and add it to the Brewfile).

### B10.3. One question for you (do not change anything)
`openclaw-feeds` has two environment folders, `.venv` and `venv`. The recipe rebuilds `.venv`. To see which one the skill uses:
```
grep -n "venv" ~/macOS/claude/skills/openclaw-feeds/SKILL.md | head
```
**Check:** send me the output; if the skill uses `venv`, I change one word in the list.

### B10.4. What you will do on the new Mac (Part L will repeat it with the other steps)
1. `brew bundle` (installs OpenClaw through `npm "openclaw"` and the Pythons).
2. Wait until Syncthing has delivered `~/macOS/claude` (the skills).
3. `bash ~/macOS/mylauncher/migration/openclaw-rebuild.sh` (dry run: read it), then the same with `--run`.
4. The `BY HAND` list printed at the end: `openclaw onboard`, logins, `openclaw gateway status --deep`.
**Check (on the new Mac):** the summary says `failed 0` and `skill folder missing 0`; `openclaw gateway status --deep` shows the CLI and the Gateway on the same version.

---

## Part C — The old Mac, last day

*You do Part C on the **OLD** Mac, before you touch the new one. It can be spread over several days. Nothing in it changes how the old Mac works: it only makes **copies and notes**. Each step has a **Check**; do not go to the next step until it passes. After Part C, the old Mac stays untouched for two weeks: it is your backup.*

### C1. Stop what writes files in the background
**What:** quit Docker Desktop and SearXNG (your standing rule for every maintenance run). **Why:** a backup taken while containers write gives half-written files.
**Do:** stop SearXNG the way you usually do (`searx.sh` has a stop option, or the menu); then quit **Docker Desktop** from its whale icon in the menu bar → *Quit Docker Desktop*. Leave Syncthing running.
**Check:** `pgrep -il "docker" | head -3` prints nothing (no line = nothing running).
**If it goes wrong:** if a Docker process stays, quit it from *Activity Monitor* (search "docker"). **Undo:** open Docker Desktop again.

### C2. One complete maintenance run
**What:** your own `maintain-mac.sh` does the health check, the Time Machine backup, the rsync copy of `~/macOS` and `MacDatosMaster` to `DatosSlave`, Homebrew and pip updates, and the git commit and push (now with the second safety check). **Why:** it is the cheapest way to have *everything* freshly backed up and pushed.
**Do:**
```
bash ~/macOS/scripts/maintain-mac.sh
bash ~/macOS/scripts/maintain-mac.sh --run
```
(the first line is a dry run: it only prints the plan; read it. The second asks for your password for Time Machine.)
**Check:** the SUMMARY says `Failed: 0`. A warning is not a failure, but read it.
**If it goes wrong:** the log path is printed at the end; send me the failing line. Do **not** go on with a failed `backup` or `git` step. **Undo:** nothing to undo (it only copies and updates).

### C3. The repository must be fully pushed
**What:** check that GitHub has exactly what the old Mac has. **Why:** the new Mac gets its configuration with `git clone`: whatever is not pushed does not exist there.
**Do:**
```
cd ~/macOS
git status -sb | head -3
git --no-pager log --oneline -3
bash ~/macOS/mylauncher/migration/check-before-push.sh --all-tracked
```
**Check:** the first line is `## main...origin/main` **without** `[ahead N]`; `git status` shows no changed or new file you want to keep; the checker says `RESULT: OK`.
**If it goes wrong:** `[ahead N]` → run `maintain-mac.sh --run --only git`. Files listed as changed → decide with me, do not commit blindly.

### C4. Save the final inventory of the old Mac
**What:** the read-only report, kept under a clear name. **Why:** in Part O you compare it with the new Mac's report: it is how you *prove* that nothing was forgotten.
**Do:**
```
bash ~/macOS/mylauncher/migration/inventory.sh
mkdir -p /Volumes/MacDatosMaster/_migration
cp ~/mac-inventory-*.txt /Volumes/MacDatosMaster/_migration/
ls -l /Volumes/MacDatosMaster/_migration
```
**Check:** the last line lists the report(s) on the external drive. Rename the newest one by hand to `OLD-MAC-FINAL-...txt` (Finder, or `mv`).

### C5. A mylauncher package (a second copy, cheap)
**What:** `ml export` zips mylauncher (source, settings, docs; never the `.venv`, never secret values). **Why:** the repository already has mylauncher; this is the "belt and braces" copy that also contains your local settings file.
**Do:** `ml export` (it prints where it wrote the zip; `ml export --help` shows the options), then copy that zip to `/Volumes/MacDatosMaster/_migration/`.
**Check:** `ls -l /Volumes/MacDatosMaster/_migration` shows the zip with today's date.

### C6. A fresh OpenClaw emergency backup
**What:** one more OpenClaw archive, the very last one. **Why:** the decision is to REBUILD OpenClaw on the new Mac (B7.6), so this archive is only for an emergency (you miss some conversation history). **It contains your logins:** it stays in `~/Backups/openclaw` on the old Mac; **do not copy it anywhere else**.
**Do:**
```
openclaw gateway stop
openclaw backup create --output ~/Backups/openclaw --verify
openclaw gateway start
openclaw gateway status --deep
```
**Check:** `Archive verification: passed`; the Gateway runs again with the same version as the CLI.
**If it goes wrong:** if the Gateway does not come back, `openclaw gateway restart` and send me the message. **Undo:** delete the archive when you no longer need it.

### C7. The secrets: where does every value live?
**What:** the names of your secrets (inventory section 8): `keypasswd`, `google`, `amazon`, `personal`, `facebook`, `basic`, `bankinterUsername`, `bankinterPassword`. **Why:** the values live **only in the old Mac's Keychain** (service `justtothepoint-toolkit`); the Keychain does not travel to a new Mac by itself. If a value exists only there and the old Mac is wiped, it is **lost**.
**Do:** open **Keychain Access** (Spotlight), search `justtothepoint-toolkit`, and for each name make sure the same value is also in **KeePassXC**. To see a value: double-click the entry → tick *Show password* → your Mac password. **Never paste a value in a chat, a file or a terminal.**
**Check:** for each of the 8 names you can say "the value is in KeePassXC under ...".
**If it goes wrong:** a value that is only in the Keychain → add it to KeePassXC **now**.

### C8. The KeePassXC database
**What:** your password database `~/Documents/Passwords/passwords.kdbx` (and its **key file**, if you use one). **Correction of 2026-12-02 (my mistake):** the first version of this step said the file is "in neither git nor Syncthing". Your inventory says otherwise: the stow package `KeePassXC` is linked (`[KeePassXC] linked=1`), and `du` showed `Documents` as `0B` because `~/Documents/Passwords/passwords.kdbx` is a **link** to the real file `~/macOS/KeePassXC/Documents/Passwords/passwords.kdbx`. That folder is **not in git** (ignored on purpose, a password vault does not belong in a public repository) but it **is inside the Syncthing folder `macOS dotfiles`**, so your mirrors already hold copies.
**Why still copy it:** a Syncthing mirror is not a backup (it faithfully copies a deletion or a corruption too). One more copy on the external drive costs nothing. Without the database you cannot sign in anywhere.
**Do:**
```
ls -l ~/Documents/Passwords
mkdir -p /Volumes/MacDatosMaster/_migration
cp -pL ~/Documents/Passwords/passwords.kdbx /Volumes/MacDatosMaster/_migration/
shasum -a 256 ~/Documents/Passwords/passwords.kdbx /Volumes/MacDatosMaster/_migration/passwords.kdbx
```
(`-L` copies the real file, not the link.) In KeePassXC, *Database → Database Security* shows whether a **key file** is used; if yes, copy it to a **different** place than the database (a database and its key file together are the whole key).
**Check:** `ls -l` shows `passwords.kdbx -> ../../macOS/KeePassXC/Documents/Passwords/passwords.kdbx` (or similar); the two `shasum` lines show the **same** long code; in KeePassXC, *Open database* on the copy asks for your password and shows your entries. **If `ls -l` shows a normal file, not a link:** tell me; the plan changes slightly (the file is then only in `~/Documents`).
**If it goes wrong:** different codes → copy again. **Undo:** delete the copy.

### C9. Two-factor codes (★ the most expensive thing to forget)
**What:** every account with a code from an app (Google Authenticator or similar). **Why:** if the codes live only on the Mac, the new Mac cannot log in to the bank, GitHub or Google.
**Do:** on your **phone**, check that you see a code for each: **Bankinter**, Google, GitHub, Facebook, Amazon, Apple ID. For GitHub also check that its **recovery codes** are saved in KeePassXC.
**Check:** you can read a current code for each account **on the phone**.
**If it goes wrong:** an account whose code app is only on the Mac → add 2FA on the phone **now**, with the old Mac still available.

### C10. Syncthing: write down how it is connected
**What:** a note of your devices and folders. **Why:** the new Mac is a **new device**: you will add it on the old Mac (Part L), and the folders must be accepted with the right paths.
**Do:** open Syncthing (`http://127.0.0.1:8384`); take a screenshot of the main window (folders and remote devices); save it in `/Volumes/MacDatosMaster/_migration/`. The folder IDs and paths are also in the inventory (section 9). **Do not copy** the Syncthing identity files (`~/Library/Application Support/Syncthing`): a new device is cleaner and safer.
**Check:** the screenshot shows the 6 folders and the devices (MyWindows, archlinux...).

### C11. Your personal files
**What:** the normal folders of your home. **Result of your `du` (2026-12-02):** Documents `0B` (only the link of C8), Desktop 16 KB, Downloads 79 MB, Pictures 53 MB, Movies 12 KB, Music 194 MB, about **330 MB** in all. Your Obsidian vault is `~/macOS/docs` (110 MB) and travels by Syncthing, so it is not part of this step.
**Why copy:** these folders are protected only by Time Machine, and 330 MB is nothing for the external drive.
**Do:** first the **dry run** (it only lists), then the real copy:
```
mkdir -p /Volumes/MacDatosMaster/_migration/home-files
for d in Desktop Downloads Pictures Movies Music; do rsync -a --dry-run -v --exclude .DS_Store ~/$d/ /Volumes/MacDatosMaster/_migration/home-files/$d/ | tail -3; done
for d in Desktop Downloads Pictures Movies Music; do rsync -a --exclude .DS_Store ~/$d/ /Volumes/MacDatosMaster/_migration/home-files/$d/; done
du -sh /Volumes/MacDatosMaster/_migration/home-files
```
**Check:** the last command shows about 330 MB, and running the second `for` loop again prints nothing new. (`rsync` only adds and updates: it never deletes anything on the old Mac.)
**Undo:** delete the `home-files` folder. On the new Mac you copy back what you want in Part O.

### C12. The list of apps and what each one needs
**What:** a table to tick. **Why:** apps do not remember your logins on a new Mac.

| App | What to do on the new Mac | Done on the old Mac |
|---|---|---|
| Zen, Google Chrome | log in to the browser account (sync) or export bookmarks | check that sync is **on** |
| KeePassXC | open the copied database (C8); its settings come with stow | C8 |
| Obsidian | the vault is `~/macOS/docs` (it comes with Syncthing, Part L); then *Open folder as vault* on that path | nothing: the path is noted |
| Tailscale | log in again | none |
| Syncthing | Part L | C10 |
| Docker Desktop | install from the Brewfile; images are re-downloaded | none |
| Deskflow | client of `192.168.1.12`, **TLS off** (your current setting); the server knows screens **by name** (see H4) | write down the screen name the old Mac uses (Deskflow → Settings) |
| ChatGPT, KeyClu, LocalSend, Transmission, VLC, Vorssaint | install from the Brewfile; log in / set up by hand | note any custom settings |
| Visual Studio Code | extensions from the list in the repo (`code` package); log in to GitHub / Copilot | none |
| Ghostty, AeroSpace, btop, Continue, git, ssh, zsh | **stow** brings the configuration | none |
| Ollama | models downloaded again (documented, not copied) | `ollama list` is in the inventory |
| OpenClaw | rebuilt (Part B10 and B7.6) | C6 |
| mylauncher | from the repository (Part M) | C5 |

**Also on paper (optional but kind to your future self):** Wi-Fi names (the passwords may come with iCloud Keychain if it is on; otherwise you need them), printers, Bluetooth devices, display arrangement, keyboard layout and language.
**Check:** every row has a "Done" or a note.

### C13. The very last Time Machine backup
**What:** a backup *after* everything above. **Why:** it is the recovery point if something goes wrong later.
**Do:**
```
tmutil latestbackup
tmutil listbackups | tail -2
```
**Check:** the last name contains **today's date**. If it does not: `sudo tmutil startbackup --block` (waits until it finishes), then check again.
**Known trade-off:** the Time Machine backup is on `MacDatosMaster`, the same disk as your data; `DatosSlave` (rsync) is the second copy.

### C14. From now on: freeze
Only tiny changes on the old Mac. **Do not** erase it, sign out of your Apple ID or deauthorize anything until Part O says so. If you change something important, write it down and repeat C2 and C3.
**Check:** you have the external drive folder `_migration` with: the inventory, the `ml export` zip, `passwords.kdbx` (and the key file elsewhere), the Syncthing screenshot.

---

## Part D — The new Mac, first boot

*Honest warning: your macOS (27) is newer than anything I can see. The **order and the meaning** of the screens will be the same, but a button may have another name or place. If a screen does not match, **take a screenshot and send it to me** before you click.*

### D1. Before you switch it on
**Have at hand:** the power cable, the Wi-Fi name and password (or a network cable), your **Apple ID** password, your **phone** with the 2FA codes (C9), paper and pen (FileVault key). **Do not** plug in `MacDatosMaster` yet.
**Check:** you can tick all of them.

### D2. The Setup Assistant (the first screens)
**What:** language, region, keyboard, Wi-Fi, privacy, Apple ID, your account.
**Do, in this order, and choose exactly:**
1. Language, region, keyboard: the **same as the old Mac** (System Settings → Language & Region and → Keyboard on the old Mac shows them).
2. **Transfer Your Data / Migration Assistant: choose "Not Now" / "Set up as new".** *Why:* the whole point of this guide is a **clean** Mac configured from the repository; Migration Assistant would copy years of leftovers (and the old, wrong configuration) and undo what we are building.
3. Apple ID: sign in (you need it for updates and Find My). **Do not turn on "Desktop & Documents" in iCloud Drive** unless you used it before: it changes where your files live.
4. **Create the account — the most important screen:** *Full name*: anything you like. ***Account name*: exactly `nmaximo7`** (this makes the home folder `/Users/nmaximo7`, and **every path in your repository, scripts and settings expects it**; it cannot be changed later without trouble). Password: a strong one; **it is also what unlocks FileVault**, so you must not forget it.
5. Location services, analytics, Screen Time, Siri, appearance: your taste.
**Check:** when the desktop appears, open **Terminal** (Spotlight → "Terminal") and run:
```
whoami
echo $HOME
```
It must print `nmaximo7` and `/Users/nmaximo7`.
**If it goes wrong:** the account name is different → **stop now** and erase the Mac (System Settings → General → Transfer or Reset → *Erase All Content and Settings*), then do D2 again. It costs 20 minutes now and saves days later.

### D3. FileVault on (★ it is OFF on the old Mac)
**What:** full-disk encryption. **Why:** if the Mac is stolen, nobody can read your files, your Keychain secrets or your SSH key. (Decision on record: ON.)
**Do:** if the Setup Assistant already offered it and you accepted, go to the Check. Otherwise: *System Settings → Privacy & Security → FileVault → Turn On…*. When it asks how to recover: **choose "Create a recovery key and do not use my iCloud account"**, **write the key on paper**, and keep the paper somewhere safe (not on this Mac and not only inside KeePassXC: that database is unreadable if the disk is locked).
*Why the recovery key and not iCloud:* it does not depend on your Apple account being reachable. *The alternative* (unlock with your iCloud account) is easier to use but ties your disk to the account; both are valid.
**Check:** in Terminal:
```
fdesetup status
```
prints `FileVault is On.`
**If it goes wrong:** `Off` → repeat. **Undo:** *FileVault → Turn Off* (it decrypts, slowly).
**Remember:** if you lose both your password **and** the recovery key, the data is gone for good. That is the price of the protection.

### D4. All system updates
**What:** install every macOS update **before** anything else. **Why:** Xcode Command Line Tools and Homebrew expect an up-to-date system.
**Do:** *System Settings → General → Software Update* → install everything → restart if asked → check again.
**Check:** it says the Mac is up to date; `sw_vers` shows the version. (Old Mac: 27.2.1.)

### D5. A different computer name during the overlap
**What:** call the new Mac `macOS-new` for now. **Why:** your old Mac is called `macOS`; Syncthing and Tailscale list devices **by name**, and two `macOS` entries are a recipe for sharing a folder with the wrong one. After you retire the old Mac you can rename.
**Do:**
```
sudo scutil --set ComputerName "macOS-new"
sudo scutil --set LocalHostName "macOS-new"
```
**Check:** `scutil --get ComputerName` prints `macOS-new`.
**Undo:** the same commands with the old name.

### D6. The basic security settings
**Do:** *System Settings → Network → Firewall → On* (the old Mac has it on); *Lock Screen → Require password after screen saver begins: Immediately*; *Find My Mac: On*.
**Check:**
```
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
```
prints `Firewall is enabled. (State = 1)`.

### D7. The terminal you will use for now
**What:** Apple's own **Terminal** (Spotlight → "Terminal"). **Why:** Ghostty, your real terminal, arrives with the Brewfile in Part G. Until then, Terminal is enough.
**Check:** `uname -m` prints `arm64`.

### D8. GitHub in the browser
**What:** sign in to `https://github.com` in Safari with your account and 2FA (the phone code, C9). **Why:** in Part K you add the new SSH key there. The repository is **public**, so cloning does not need a login.
**Check:** `https://github.com/nmaximo7/macOS` opens and you are signed in (your avatar is at the top right).

### D9. What NOT to do yet (the common ways to ruin a clean Mac)
* Do **not** run Migration Assistant later "just for the files".
* Do **not** download apps from websites: the Brewfile installs them in Part G.
* Do **not** copy dotfiles by hand from the old Mac: stow does it in Part I.
* Do **not** plug in `MacDatosMaster` before Part L (Syncthing would see empty folders).
**Check:** you read the four lines.

---

## Part E — Xcode Command Line Tools

*They give you `git`, `make` and the compilers Homebrew needs to build some programs. You do **not** need the full Xcode (many GB).*

### E1. Install them
**What / Why:** Homebrew needs them, and so does your first `git clone`.
**Do:**
```
xcode-select --install
```
A window appears: click **Install**, accept the license, and wait (about 5 to 15 minutes; a bar shows the estimate). Do not close it and do not let the Mac sleep.
**Check:**
```
xcode-select -p
git --version
```
The first prints `/Library/Developer/CommandLineTools`; the second prints something like `git version 2.xx (Apple Git-xxx)`.
**If it goes wrong:**
* *"The software cannot be installed because it is currently not available from the Software Update server"*: check the network, wait ten minutes and try again; `softwareupdate --list` shows whether Apple offers "Command Line Tools for Xcode".
* *"command line tools are already installed"*: good, go on.
**Undo:** you do not need to. (It would be `sudo rm -rf /Library/Developer/CommandLineTools`; do not do it unless I tell you.)

---

## Part F — Homebrew

*Homebrew is the program that installs everything else (Part G). Its installer is the official one; we **download it to a file and read it first** instead of piping it straight into the shell. Sources: brew.sh and docs.brew.sh/Installation (checked 2026-12-02).*

### F1. Download the installer and read it
**What:** the official `install.sh` as a file. **Why:** you see what will run. A script piped from the internet into a shell runs before you can look at it.
**Do:**
```
curl -fsSL -o ~/brew-install.sh https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh
less ~/brew-install.sh
```
(`q` leaves `less`.)
**Check:** the file starts with `#!/bin/bash` and speaks about Homebrew. **If it looks like a web page of errors:** the network blocked it; try again later.

### F2. Run it
**Do:**
```
/bin/bash ~/brew-install.sh
```
It lists what it will do and waits: press **RETURN**. It asks for your Mac password (it creates `/opt/homebrew`). It takes a few minutes. At the end it prints **Next steps**.
**Check:** the last screen says `Installation successful!`.
**If it goes wrong:** copy the red lines to me. **Do not** run it with `sudo` yourself.

### F3. Put brew in your PATH (★ the step everyone forgets)
**What:** two lines in `~/.zprofile`, plus the command that works in this window. **Why:** without them the terminal does not find `brew`. (`~/.zprofile` is a **local** file that is not in your repository; the old Mac has the same line.)
**Do** (exactly the lines the installer printed):
```
echo >> ~/.zprofile
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv)"
```
**Check:**
```
which brew
brew --version
```
`which brew` prints `/opt/homebrew/bin/brew`; the version is Homebrew 7.x.
**Undo:** delete that line from `~/.zprofile`.

### F4. Ask Homebrew if it is healthy
**Do:**
```
brew doctor
```
**Check:** `Your system is ready to brew.` A warning is not always a problem: send me the text before you act on it.

### F5. Clean up and stop
**Do:** `rm ~/brew-install.sh`. **Do not install anything else with brew now:** the Brewfile does it all, in the right order, in Part G.
**Check:** `ls ~/brew-install.sh` says *No such file*, and `brew --version` still works.
**Undo of the whole Part F** (only if you must start again): Homebrew's own uninstaller, `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/uninstall.sh)"` (read it first, as in F1).

---

## Part G — The repository (the clone)

*Order fix, on the record: your fixed order was "Xcode tools → Homebrew → Brewfile → repository". The Brewfile is a **file inside the repository**, so it does not exist on the new Mac until the repository is there. Therefore the clone comes first (it needs only `git`, which the Xcode tools gave you), and the Brewfile is Part H. Everything else keeps your order.*

### G1. Make sure `~/macOS` does not exist yet
**What:** an empty slate. **Why:** `git clone` refuses a folder that already has files, and Syncthing must not have touched this folder before the clone.
**Do:**
```
ls -d ~/macOS
```
**Check:** `ls: /Users/nmaximo7/macOS: No such file or directory`. **If the folder exists:** tell me what is in it (`ls -la ~/macOS | head`) before you do anything.

### G2. Clone the repository over HTTPS
**What:** download the repository. **Why:** it is **public**, so no login and no SSH key are needed yet (the key comes in Part K, and then the remote is switched to SSH).
**Do:**
```
git clone https://github.com/nmaximo7/macOS.git ~/macOS
```
**Check:**
```
git -C ~/macOS status -sb | head -2
git -C ~/macOS --no-pager log -3 --format='%h %s'
```
The first prints `## main...origin/main`; in the second, the **first hash is the same as the last commit of the old Mac** (`git --no-pager log -1 --format=%h` there). If they differ, the old Mac was not fully pushed: go back to C3.
**If it goes wrong:** *"could not resolve host"* → network. *It asks for a username* → the address is wrong or the repository became private: stop and tell me.
**Undo:** `rm -rf ~/macOS` (it only deletes the copy; GitHub keeps the original).

### G3. Tell Syncthing in advance what this Mac does NOT want
**What:** create `~/macOS/.stignore` **before** Syncthing exists on this Mac. **Why:** `.stignore` is **per device and never synced**. It must exist before the folder is shared, or Syncthing downloads gigabytes of `.venv` junk.
**Decision to take (my recommendation is on the second line):** the old Mac and the two mirrors **sync their `.git` folder** (decision of 2026-12-01: they are mirrors). The new Mac now has its **own** `.git` from the clone. Two different `.git` folders written through Syncthing would produce conflict copies *inside* the git database. So **this Mac ignores `.git`** (it keeps its own); the *working files* still sync normally. The rule that makes it safe: **the old Mac is frozen (C14) before Syncthing is started here**, so no file changes on both sides at once.
**Do:**
```
cp ~/macOS/mylauncher/migration/stignore.template ~/macOS/.stignore
printf '\n// This Mac keeps its OWN .git (decision of 2026-12-02, docs/migration.md G3)\n.git\n' >> ~/macOS/.stignore
tail -5 ~/macOS/.stignore
```
**Check:** the last lines show the comment and the line `.git`. **If you disagree with the decision:** tell me before Part L; the alternative (sync `.git`, delete the clone, let Syncthing deliver everything) is possible but needs the old Mac frozen for the whole transfer.
**Undo:** `rm ~/macOS/.stignore`.

### G4. The overlap rule
Until Part O says the old Mac is retired: **on the new Mac you only read, you do not commit or push**; on the old Mac **nothing is edited** (C14). **Check:** you read this rule.

---

## Part H — The Brewfile (programs, apps and the things a Brewfile cannot hold)

### H1. Read it before you run it
**What:** the list of everything that will be installed. **Why:** you decide, not a script.
**Do:**
```
less ~/macOS/Brewfile
```
(`q` leaves.) Lines start with `tap`, `brew` (command-line programs), `cask` (apps), `vscode` (editor extensions) and `npm` (OpenClaw).
**Check:** you see your programs (btop, eza, stow, uv, node...), your apps (Ghostty, AeroSpace, Chrome, KeePassXC, Docker...) and the line `npm "openclaw"`.

### H2. Ask what is missing (changes nothing)
**Do:**
```
brew bundle check --verbose --file=~/macOS/Brewfile
```
**Check:** it lists a long "needs to be installed" list (the Mac is new). Nothing is installed by this command.

### H3. Install everything
**What:** one command installs the whole list. **Why:** the same list is what the old Mac's `brew bundle check` says is satisfied, so the new Mac ends up with the same programs.
**Do:**
```
brew bundle install --file=~/macOS/Brewfile
```
It takes **10 to 40 minutes** (apps are big). It asks for your password for some apps. **Do not close the window and do not let the Mac sleep.** If it stops with an error on one item, run the same command again: it skips what is done.
**Check:**
```
brew bundle check --verbose --file=~/macOS/Brewfile
```
says `The Brewfile's dependencies are satisfied.`
**If it goes wrong:** copy the red lines to me. **Do not** run `brew bundle cleanup --force` (it deletes programs).
**Undo:** `brew uninstall NAME` / `brew uninstall --cask NAME` for one item.

### H4. The first start of each app (a macOS permission dialog is normal)
The apps open with dialogs asking for permissions. Say *Allow* only to what makes sense for the app:

| App | What to expect |
|---|---|
| **Ghostty** | from now on use it as your terminal (Terminal is no longer needed) |
| **AeroSpace** | asks for *Accessibility* (System Settings → Privacy & Security): needed |
| **KeyClu** | *Accessibility* |
| **Docker Desktop** | accept the license, skip the sign-in; wait until the whale says "running" |
| **Tailscale** | log in, and approve the VPN configuration / system extension; *this is a new device in your tailnet* |
| **Syncthing** | only start it in **Part L**, after you read G3 |
| **Deskflow** | client of `192.168.1.12`; **Enable TLS encryption: off** (your choice, as on the old Mac: it is more reliable for you). The server lists screens **by name**: the new Mac is called `macOS-new` (D5), so either add that screen on the server or set the client's screen name to the same one the old Mac used. **Never run both Macs against the same screen name at the same time** |
| **Ollama** | starts in the menu bar; **no models yet** (the models are documented, not copied: `ollama pull qwen3.8:27b`, later) |
| **ChatGPT, Obsidian, Chrome, Zen, LocalSend, Transmission, VLC, VS Code** | log in when you need them; Obsidian opens the folder `~/macOS/docs` as its vault **after Part L** |
| **OpenClaw.app** (the menu-bar app) | installed by the Brewfile line `cask "openclaw"` (the official Homebrew cask: it installs `/Applications/OpenClaw.app`, auto-updates, needs macOS 26 or later; see B9.6). **After its first start, run `type -a openclaw` again:** the app writes its own launcher into `~/.openclaw/bin` and may add that folder to your `PATH` in `~/.zprofile`, the problem of B9.2; the fix is the same `sed` line |

**Check:** no app is stuck on a dialog.

### H5. What a Brewfile cannot hold
**What:** `after-brew.sh` does the rest of the *programs* (not the logins). **Why:** `uv tool install mflux` is not a Brewfile line.
**Do:** first the dry run (it only prints), then the real one:
```
bash ~/macOS/mylauncher/migration/after-brew.sh
bash ~/macOS/mylauncher/migration/after-brew.sh --run
```
**Check:** `uv tool list` shows `mflux`; the script prints the `manual` reminders (OpenClaw: see Part B10). No Ollama model is downloaded by it.

---

## Part I — Stow, safely

*Stow turns the files of `~/macOS` into **links** in your home folder: `~/.zshrc` becomes a link to `~/macOS/zsh/.zshrc`, and so on. The rules, all on the record: `--no-folding` (only **files** are linked, never whole folders, so an app that writes into `~/.config` never writes into your public repository); conflicts are **moved** to a dated backup, never deleted; Never `stow --adopt` (it pulls the new Mac's file INTO your repository and overwrites yours). One package is the exception, `KeePassXC`, which is linked as a whole **folder** (I2).*

### I1. A rehearsal on the OLD Mac (recommended; it changes nothing)
**What:** run the new script in dry-run mode on the Mac where everything is already linked. **Why:** it must say "all linked, nothing to move"; if it says anything else, you find the problem **before** the big day, with the old Mac still working.
**Do:**
```
bash ~/macOS/mylauncher/migration/stow-prepare.sh
```
**Check:** the SUMMARY says `already linked 15` (your result of 2026-12-03 after the fix of Step 20.35; the exact number depends on your files), `to move 0`, `needs you (MANUAL) 0`, and the last block prints the `stow` commands to run next. **Why this step exists, on the record:** the very first version of this rehearsal (2026-12-03) said `to move 2` for `.config/ghostty/config` and `.config/aerospace/aerospace.toml`. That was a bug of mine: on your old Mac `~/.config/ghostty` and `~/.config/aerospace` are **folder links** into the repository (an earlier stow without `--no-folding`), so those files only *look* real. Run for real, the old script would have moved the repository's own files into a backup. The script now counts such links as linked and **refuses to move anything whose real place is inside the repository**. This is why the dry run on the old Mac comes first, and why **`--run` is never used on the old Mac**. **If it says** `MOVE ...` or `MANUAL ...` for a file you thought was linked, send me the lines: either the script or your links need fixing, and it is much better to know now.
**Undo:** nothing to undo (dry run).

### I2. Why KeePassXC is different
**What:** `~/Documents/Passwords` is linked as a whole **folder** (stow's normal "folding"), not file by file. **Why:** KeePassXC saves "safely": it writes a new temporary file next to the database and renames it over the old one. If the database were a link to one file, the first save would replace the link by a real file, and the copy in your repository (the one Syncthing carries) would silently stop being updated. With a **folder** link the temporary file and the rename happen inside the repository folder. (Source: KeePassXC's own documentation of safe saves.) The script handles this with `--fold-packages KeePassXC` (the default).
**Check:** on the old Mac, `readlink ~/Documents/Passwords` prints a path into `~/macOS/KeePassXC/...` (you sent me the commands to check this; if it prints nothing, tell me).

### I3. On the NEW Mac: dry run
**What:** see what is in the way, changing nothing. **Needs:** Part G (the clone) and Part H (stow is installed by the Brewfile: `which stow` prints `/opt/homebrew/bin/stow`).
**Do:**
```
bash ~/macOS/mylauncher/migration/stow-prepare.sh
```
**Check:** you read every line. `[KeePassXC] ... not a folder in the repository yet: skipped` is **normal** now: that folder arrives with Syncthing (Part L), and you repeat I3 to I6 for it then. A new Mac usually has few conflicts (maybe a `~/.zshrc` or `~/.gitconfig` created by an installer). `MANUAL` lines mean something needs you: send them to me.
**Undo:** nothing (dry run).

### I4. Move the conflicts away (nothing is deleted)
**Do:**
```
bash ~/macOS/mylauncher/migration/stow-prepare.sh --run
```
**What it does:** moves each conflicting file to `~/stow-backup-DATE/` with its folders, writes the list to `~/stow-backup-DATE/MOVED.txt`, and makes `~/.ssh` with mode 700 (ssh refuses looser permissions).
**Check:** `MANUAL 0`; `ls ~/stow-backup-*` shows the moved files (or does not exist if nothing was in the way); `ls -ld ~/.ssh` starts with `drwx------`.
**Undo:** put one file back with `mv ~/stow-backup-DATE/PATH ~/PATH`.

### I5. Stow itself, first as a rehearsal
**What:** the `-n` flag means "pretend": stow prints what it would do and changes nothing. **Why:** if stow still sees a conflict, you learn it here.
**Do** (the script printed these two lines; copy them from its output, they carry your exact paths):
```
stow --no-folding -nv -d ~/macOS -t ~ ssh zsh git ghostty aerospace btop code continue launchagents
stow -nv -d ~/macOS -t ~ KeePassXC
```
(the second one only once the `KeePassXC` folder exists).
**Check:** the lines are `LINK: ...` and no line says `CONFLICT`, `WARNING!` or `ERROR`.
**If it goes wrong:** copy the whole output to me. **Never** answer a conflict with `--adopt`.

### I6. Stow for real
**Do:** the same commands without `-n`:
```
stow --no-folding -v -d ~/macOS -t ~ ssh zsh git ghostty aerospace btop code continue launchagents
```
**Check:**
```
/bin/ls -l ~/.zshrc ~/.gitconfig ~/.ssh/config
bash ~/macOS/mylauncher/migration/stow-prepare.sh
```
(`/bin/ls` shows the `->` of links; your `ls` alias hides it.) The three files show `->` into `macOS/...`, and the script says `already linked N`, `to move 0`, `MANUAL 0`.
**Undo:** `stow -D -d ~/macOS -t ~ PACKAGE` removes only the links of that package. Then put back the files of `~/stow-backup-DATE` if you want the Mac's own versions.

### I7. What stow does NOT do (so you are not surprised)
* **Oh My Zsh is not installed yet** (Part J). Your `.zshrc` only loads it if the folder exists, so a new terminal prints **no error**; you just miss the plugin aliases (`gst`, `ga`...) until Part J. The Starship prompt, fzf and zoxide come from the Brewfile and work already.
* **`~/.zprofile`** (the `brew shellenv` line of F3) is a local file, not in the repository: leave it.
* **Launch agents:** stow puts the `.plist` in `~/Library/LaunchAgents`, but that does **not** start the job (Part M does).
* **Ghostty, AeroSpace, btop** read their configuration the next time they start.
* **`Espanso/`, `mylauncher/`, `scripts/`, `docs/`, `claude/`, `tools/`** are not stow packages; they are used from `~/macOS` directly.
**Check:** you read the five lines.

---

## Part J — Oh My Zsh

**Only on the NEW Mac, after Part I.** The old Mac already has Oh My Zsh: do nothing here on it.

Oh My Zsh is a folder of zsh helpers (`~/.oh-my-zsh`) that your `.zshrc` loads. Your `.zshrc` uses its plugins `git brew macos python pip sudo extract web-search` and an empty theme (the prompt comes from Starship). Nothing in it is personal: it is downloaded fresh, never copied from the old Mac. **Where we are:** Part I is done, so `~/.zshrc` is a stow link into `~/macOS/zsh/.zshrc`.

**The danger of this part:** Oh My Zsh's own installer, if you run it with its defaults, **moves your `.zshrc` away** (to `.zshrc.pre-oh-my-zsh`) and writes its own template, and it may run `chsh` (which asks for your password). Three variables tell it not to. I read the official installer to be sure of them (2026-12-04): `KEEP_ZSHRC=yes` keeps your `.zshrc`, `RUNZSH=no` does not open a new shell in the middle of the install, `CHSH=no` does not change your login shell (it is already zsh on a Mac).

### J1. Check that it is not there yet
**What:** make sure `~/.oh-my-zsh` does not exist. **Why:** the installer aborts if it exists (that is a safety, not a bug), so we know where we stand.
**Do:**
```
ls -d ~/.oh-my-zsh
/bin/ls -l ~/.zshrc
```
**Check:** the first command says `No such file or directory`; the second shows `~/.zshrc -> macOS/zsh/.zshrc` (a link).
**If it goes wrong:** if `~/.oh-my-zsh` exists, **stop** and tell me: do not delete it, we decide together.
**Undo:** nothing (read only).

### J2. Download the installer and read it
**What:** save the installer as a file first, do not pipe it into `sh`. **Why:** you can read what will run, and a half-finished download cannot run by accident.
**Do:**
```
curl -fsSL -o ~/omz-install.sh https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh
wc -l ~/omz-install.sh
grep -n "KEEP_ZSHRC\|RUNZSH\|CHSH" ~/omz-install.sh | head -20
```
**Check:** `wc -l` prints a few hundred lines (not 0) and `grep` shows the three variables.
**If it goes wrong:** no file or 0 lines: check the network and repeat. Do not run an empty or strange file.
**Undo:** `rm ~/omz-install.sh` (a file you created, safe).

### J3. Run it with the three protections
**Do:**
```
KEEP_ZSHRC=yes RUNZSH=no CHSH=no sh ~/omz-install.sh
```
**What happens:** it clones Oh My Zsh into `~/.oh-my-zsh` and stops. It does not touch your `.zshrc`. It must **not** ask for a password.
**Check:**
```
ls ~/.oh-my-zsh | head -5
/bin/ls -l ~/.zshrc
ls ~/.zshrc.pre-oh-my-zsh
```
The folder has files (`oh-my-zsh.sh`, `plugins`...), `~/.zshrc` is **still** the link, and the last command says `No such file or directory` (the installer did not move your file).
**If it goes wrong:** if `.zshrc.pre-oh-my-zsh` exists, the protection failed: copy the output to me; your file is in that backup and the repository copy `~/macOS/zsh/.zshrc` is untouched, so `git -C ~/macOS status` tells us at once.
**Undo:** `mv ~/.oh-my-zsh ~/.oh-my-zsh.removed` (moves it away; nothing is deleted).

### J4. Open a new terminal and check
**Do:** open a new Ghostty window (or `exec zsh -l`), then:
```
echo $ZSH
type -a openclaw
git status -sb | head -1
```
**Check:** `echo $ZSH` prints `/Users/nmaximo7/.oh-my-zsh`; `type -a openclaw` still lists `/opt/homebrew/bin/openclaw` **first** (the fix of 2026-12-04 in your `.zshrc`); the prompt is Starship; no error lines. The plugins `git brew macos python pip sudo extract web-search` come with Oh My Zsh itself: there is nothing to install.
**If it goes wrong:** copy the error lines to me. Until now, with no Oh My Zsh, only the plugin aliases were missing, nothing broke.
**Undo:** as J3.

### J5. Clean up and leave it alone
**Do:**
```
rm ~/omz-install.sh
git -C ~/macOS status -sb | head -3
```
**Check:** git shows no changes (Oh My Zsh lives outside the repository, in `~/.oh-my-zsh`, and is not committed). Do **not** run `omz update` during the migration: updating can wait until the new Mac is verified (Part O).
**Undo:** nothing.

---

## Part K — The new SSH key

**Only on the NEW Mac, after Part J.** On the old Mac you do nothing here. **Decision on record:** the old private key (`~/.ssh/id_ed25519`) is **never copied**. A private key that travels is a key that can leak; a new Mac gets a new key, and GitHub can know several keys at once, so the two Macs work side by side during the two weeks.

**Where we are:** Part I made `~/.ssh` (mode 700) and linked `~/.ssh/config` from the repository. That file has settings only (it uses the Keychain), **no key**. The clone of Part G used HTTPS, which needs no key because the repository is public; **pushing** needs the key, and that is what this part adds.

### K1. Check that there is no key yet
**What:** look before creating. **Why:** `ssh-keygen` asks before overwriting, but we avoid the question altogether.
**Do:**
```
ls -l ~/.ssh
```
**Check:** you see `config` (a link, `->` with `/bin/ls -l ~/.ssh/config`) and maybe `known_hosts`; **no** `id_ed25519`.
**If it goes wrong:** if `id_ed25519` is already there, **stop** and tell me; do not overwrite it.
**Undo:** nothing (read only).

### K2. Create the key
**What:** make an *ed25519* key pair: a **private** file (`id_ed25519`, never leaves this Mac) and a **public** file (`id_ed25519.pub`, safe to share, it is what GitHub gets). **Why a passphrase:** if someone ever copies the private file, the passphrase still protects it; the Keychain remembers it for you (K3), so you type it once.
**Do** (one line; the text after `-C` is only a label):
```
ssh-keygen -t ed25519 -C "nmaximo7 new Mac 2026" -f ~/.ssh/id_ed25519
```
It asks for a passphrase twice. Use a **new** one (you may store it in KeePassXC). Nothing is shown while you type: that is normal.
**Check:**
```
ls -l ~/.ssh/id_ed25519 ~/.ssh/id_ed25519.pub
```
The private file starts with `-rw-------` (only you can read it), the public one is `-rw-r--r--`.
**If it goes wrong:** if `ssh-keygen` says the file exists, stop (see K1). Never paste the **private** file anywhere, not even to me.
**Undo:** `mv ~/.ssh/id_ed25519 ~/.ssh/id_ed25519.removed; mv ~/.ssh/id_ed25519.pub ~/.ssh/id_ed25519.pub.removed` (moves, deletes nothing).

### K3. Give the key to the macOS Keychain
**What:** store the passphrase in the Keychain and load the key into the agent. **Why:** without this, every `git push` asks for the passphrase.
**Do:**
```
ssh-add --apple-use-keychain ~/.ssh/id_ed25519
ssh-add -l
```
**Check:** the first asks the passphrase once and says `Identity added`; `ssh-add -l` lists one line ending with `(ED25519)`.
**If it goes wrong:** `Could not open a connection to your authentication agent` → open a new Ghostty window (macOS starts the agent for you) and repeat.
**Undo:** `ssh-add -d ~/.ssh/id_ed25519`.

### K4. Give the PUBLIC key to GitHub
**Do:**
```
pbcopy < ~/.ssh/id_ed25519.pub
```
Then in the browser: GitHub → your picture → **Settings → SSH and GPG keys → New SSH key**; Title `New Mac 2026`; Key type *Authentication Key*; paste with Cmd+V; **Add SSH key** (password or Touch ID).
**Check:** the list shows **two** keys: the old one and `New Mac 2026`. The text you pasted starts with `ssh-ed25519 ` and is one line.
**If it goes wrong:** if the paste starts with `-----BEGIN`, you copied the private file: **stop**, clear the clipboard (copy any other text) and tell me.
**Undo:** in the same GitHub page, **Delete** next to `New Mac 2026`.

### K5. Test the connection
**Do:**
```
ssh -T git@github.com
```
The first time it asks `Are you sure you want to continue connecting`: compare the fingerprint with the one in https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints and, if equal, type `yes`.
**Check:** `Hi nmaximo7! You've successfully authenticated, but GitHub does not provide shell access.` (GitHub never gives a shell: that sentence is the success message). A warning about the terminal type `xterm-ghostty` is harmless.
**If it goes wrong:** `Permission denied (publickey)` → repeat K4 (wrong paste) and K3. `ssh -vT git@github.com` prints what ssh tries; send me the last 15 lines.
**Undo:** nothing.

### K6. Switch the repository to SSH and test a push
**Do:**
```
cd ~/macOS
git remote set-url origin git@github.com:nmaximo7/macOS.git
git remote -v
git push
```
**Check:** both `remote -v` lines show `git@github.com:nmaximo7/macOS.git`; `git push` says `Everything up-to-date` (nothing new yet). From now on `maintain-mac.sh --run --only git` works as on the old Mac, and its safety checker (`check-before-push.sh`) runs before every commit.
**If it goes wrong:** `git remote set-url origin https://github.com/nmaximo7/macOS.git` goes back (read-only use works; pushing will not).
**Undo:** same line as above.

### K7. Later (Part O, not now): retire the old key
**What:** when the new Mac has worked for two weeks and the old Mac is retired, delete the **old** key in GitHub (**Settings → SSH and GPG keys → Delete**). **Why:** a key of a Mac you no longer own is a door nobody watches. **Check:** the list shows only `New Mac 2026`.

---

## Part L — Syncthing, the database and the app logins

**Only on the NEW Mac, after Part K** (the old Mac only gets two clicks in L3). This is the part with most clicking; each step is small. **Rules that hold for the whole part:** the old Mac is **frozen** (C14: nothing is edited there); you never click **Revert Local Changes** in Syncthing (see L4); and you do not hurry: Syncthing may need hours for the 3 GB `tools` folder, and that is fine.

### L1. Before you start Syncthing: two checks
**What:** confirm the two things that make this part safe. **Why:** Syncthing is a *copy machine*: with a wrong ignore list it copies junk, with an unfrozen old Mac it copies two different versions of a file against each other.
**Do:**
```
tail -4 ~/macOS/.stignore
ls -a ~/macOS | head -30
```
**Check:** the last lines of `.stignore` show the comment and `.git` (G3). The list shows the **repository** folders (`Espanso scripts mylauncher myPython zsh ssh ...`) and does **not** yet show `claude`, `docs`, `KeePassXC` or `tools`: those arrive in L5. You also know that the old Mac is frozen (C14).
**If it goes wrong:** no `.git` line → repeat G3 before anything else.
**Undo:** nothing (read only).

### L2. Start Syncthing and write down this Mac's ID
**What:** start the app, set a GUI password, remove the sample folder, copy the Device ID. **Why:** the **Device ID** is how the old Mac recognises this Mac; the sample folder `Default Folder` (in `~/Sync`) would just stay there empty; the password stops another program on this Mac from changing your Syncthing.
**Do:** start the Syncthing app (the one the Brewfile installed; Spotlight → *Syncthing*), then menu bar icon → **Open** (it opens `http://127.0.0.1:8384`).
1. **Actions → Settings → GUI:** set *GUI Authentication User* and a *Password* (store it in KeePassXC), **Save**.
2. **Default Folder** → **Edit → Remove** (it is empty; nothing of yours is in it).
3. **Actions → Show ID:** the long text is the Device ID; click it to copy. Send it to yourself (e.g. LocalSend or paste it in a note on the **old** Mac): an ID is not a secret key, but it identifies this Mac, so it does not go to public places.
**Check:** the page shows **no** folder and **no** remote device. This Mac's name (top right, *This Device*) is `macOS-new`.
**If it goes wrong:** the page does not open → the app is not running: start it again; check that nothing else uses port 8384.
**Undo:** Actions → Shut down.

### L3. On the OLD Mac: add the new Mac (two clicks, no file is edited)
**What:** tell the old Mac that this new device exists and may receive **one** folder. **Why:** Syncthing never shares anything without a mutual agreement; adding a device only changes Syncthing's own settings, not your files, so the freeze of C14 is not broken.
**Do (old Mac, `http://127.0.0.1:8384`):** **Add Remote Device** → paste the Device ID → name `macOS-new` → leave *Introducer* **off** → tab **Sharing**: tick **only** the folder `macOS dotfiles` → **Save**.
**Do NOT:** share any folder of `MacDatosMaster` (L7 explains why), and do not tick *Auto Accept*.
**Check:** the old Mac shows `macOS-new` in the device list ("Disconnected" or "Connected").
**If it goes wrong:** remove the device (Edit → Remove) and repeat; nothing was copied yet.
**Undo:** on the old Mac: device → Edit → **Remove**.

### L4. On the new Mac: accept the folder, as Receive Only
**What:** accept `macOS dotfiles`, pointing it at the clone you already have in `~/macOS`, and make this Mac **only receive**. **Why:** during the overlap (G4) the new Mac must not be able to send changes to the old one; *Receive Only* guarantees it. The clone and the old Mac's files are identical, so Syncthing sees them as the same and only downloads what is missing.
**Do (new Mac):** a banner asks *macOS-old wants to share folder "macOS dotfiles"* (or the old Mac asks to add a device first: accept both) → **Add** → fill:
* **Folder Path:** `/Users/nmaximo7/macOS` (**exactly this**, the existing folder);
* tab **Ignore Patterns:** you already see the text of your `.stignore` (G3); do not change it;
* tab **Advanced → Folder Type:** **Receive Only**;
* **Save**.
**Check:** the folder appears as *Scanning*, then *Syncing*, finally **Up to Date**. Folder Type shows *Receive Only*.
**The trap (read it once):** a Receive Only folder shows a button **Revert Local Changes**. It makes the folder equal to the old Mac by **deleting** what only this Mac has. **Never click it.** If the folder says *Locally Changed Items*, tell me which files and wait; they are most likely harmless (a file Oh My Zsh, stow or an app created in `~/macOS`).
**If it goes wrong:** *Folder path is not accessible* or *Folder marker missing* → the path has a typo: Edit → fix the path. **Undo:** folder → **Edit → Remove** (removes only Syncthing's entry; no file is deleted).

### L5. Wait, and check what arrived
**What:** the private folders come now: `claude/`, `docs/` (your Obsidian vault), `KeePassXC/`, `tools/` (3 GB). **Do:** nothing, wait until the folder says **Up to Date** (the old Mac must stay on and awake, so Syncthing can send).
**Check:**
```
ls ~/macOS
du -sh ~/macOS/claude ~/macOS/docs ~/macOS/KeePassXC ~/macOS/tools
git -C ~/macOS status -sb | head -3
```
The four folders exist with sizes near the old Mac (`claude` ~ 280 MB, `docs` ~ 110 MB, `KeePassXC` ~ 4 MB, `tools` ~ 3 GB); `git status` prints only `## main...origin/main` (the four folders are not in git: the `.gitignore` of Part A guarantees it).
**If it goes wrong:** *Out of Sync Items* that do not go down in an hour → copy me the list. **Never** use `--adopt`, `rm` or *Revert* to "tidy up".
**Undo:** nothing (only copies arrived).

### L6. KeePassXC: link the database and open it
**What:** the database arrived in `~/macOS/KeePassXC` (L5); now the folder link of Part I (I2) is made for it. **Why:** KeePassXC saves by replacing the file, so `~/Documents/Passwords` must be a link to the **folder** (I2).
**Do:**
```
bash ~/macOS/mylauncher/migration/stow-prepare.sh
stow -nv -d ~/macOS -t ~ KeePassXC
```
The first must say `already linked ...`, `to move 0`, `MANUAL 0` (if it wants to move something, read the line: that is the purpose of the script, nothing is moved without `--run`). In the second, no `CONFLICT`. Then the real one:
```
stow -v -d ~/macOS -t ~ KeePassXC
/bin/ls -ld ~/Documents/Passwords
shasum -a 256 ~/Documents/Passwords/passwords.kdbx /Volumes/MacDatosMaster/_migration/passwords.kdbx
```
**Check:** `/bin/ls -ld` shows `~/Documents/Passwords -> ../macOS/KeePassXC/Documents/Passwords`; the two `shasum` lines print **the same** 64-character code (the database equals the copy of C8; if the drive is not plugged in, skip the second path and say so). Open **KeePassXC → Open existing database** → `~/Documents/Passwords/passwords.kdbx` → your master password (and key file, if you use one).
**If it goes wrong:** different `shasum` → **do not save anything in KeePassXC**; tell me. **Undo:** `stow -D -d ~/macOS -t ~ KeePassXC`.

### L7. The folders of `MacDatosMaster`: not now (decision)
**What:** `justtothepoint`, `myNewPython`, `nixosDotfiles`, `myArchDotfiles`, `Redemption Church` stay **as they are** during the overlap. **Why:** their data lives **on the drive**, and the drive is one object: if you plug it into the new Mac while the old Mac is still syncing it, two Macs would both guard the same files for the mirrors. That is the kind of double ownership this guide avoids. **When:** Part O, when the old Mac is retired: plug the drive in, share those folders from the new Mac to the mirrors, with the same folder IDs, so nothing is copied twice.
**Check:** you did not share them in L3. **Undo:** nothing.

### L8. Obsidian, Zen/Chrome, Tailscale, Deskflow
Do one at a time; each has a Check.
* **Obsidian:** *Open folder as vault* → `~/macOS/docs` (wait until L5 says Up to Date). **Check:** your notes (Agenda, ComplexAnalysis...) are listed. Plugins may ask *Trust author and enable*: answer only for plugins you know you use.
* **Zen and Chrome:** log in to the browser account; **Check:** bookmarks and extensions arrive (a login ends with sync switched on, which you verified in C12).
* **Tailscale:** log in; approve the VPN configuration. **Check:** `tailscale status` (or the menu) lists `macOS-new` and your other devices.
* **Deskflow:** client of `192.168.1.12`, TLS off, screen name as in H4. **Check:** the mouse crosses to the other screen.
**If it goes wrong:** copy me the message; none of these changes a file of `~/macOS`.

### L9. Permissions and Login Items (★ the things people forget)
**What:** macOS asks, per app, for permission to control the Mac. **Why:** a hotkey app without it silently does nothing, and that looks like a bug.
**Do:** System Settings → Privacy & Security, and tick the apps **only when they are listed or asked**:
| App | Permission |
|---|---|
| AeroSpace, KeyClu | **Accessibility** |
| Deskflow | **Accessibility** (and **Input Monitoring** if it asks) |
| Ghostty | none by default; only if a feature asks |
| mylauncher | Part M tells you |
Then **General → Login Items & Extensions:** the apps that start at login on the old Mac (compare with its list: on the old Mac, open the same page and write the names down; this is read only) are switched on here too, Syncthing included.
**Check:** after a restart, AeroSpace tiles windows and Syncthing is running without you starting it.
**If it goes wrong:** an app is listed but does not work → switch its permission off and on again, then restart the app. **Undo:** switch the permission off.

---

## Part M — mylauncher, the secrets and the login agents

**Only on the NEW Mac, after Part L.** mylauncher is already on the new Mac: it came with the clone (Part G), so there is nothing to unzip or import. What does **not** travel (see `portability.md` section 2) is rebuilt here: its Python environment (`.venv`, built for one Mac), its start-at-login agent, its privacy permissions and its secrets.

### M1. Python 3.13 with tkinter must be there
**What:** the launcher window needs Python 3.13 and `tkinter`. **Why:** `setup.sh` stops with a clear message if they are missing; checking first saves a failed run.
**Do:**
```
ls /opt/homebrew/bin/python3.13
/opt/homebrew/bin/python3.13 -c "import tkinter; print('tkinter ok')"
```
**Check:** the first prints the path; the second prints `tkinter ok`.
**If it goes wrong:** `brew install python@3.13 python-tk@3.13`, then repeat. (They should come from the Brewfile; if not, tell me and I add the lines.)
**Undo:** nothing.

### M2. Build mylauncher: one command
**What:** `setup.sh` deletes and recreates **mylauncher's own** `.venv` (inside `~/macOS/mylauncher`, nothing else), installs its libraries, makes the scripts executable, installs the start-at-login agent and runs `ml doctor`. **Why one command:** it is the way the project is meant to be rebuilt (read its first lines if you want to see each step).
**Do:**
```
bash ~/macOS/mylauncher/setup.sh
```
**Check:** the six titles `1/6` to `6/6` appear and the end is the **doctor** list (lines with ✔ and, for now, some `!` lines about permissions or secrets: expected). It opens two System Settings panes (Accessibility and Input Monitoring) and puts a path in your clipboard.
**If it goes wrong:** a line starting with `STOP:` says what is missing (Python, tkinter, internet): fix that and run it again; it is safe to repeat.
**Undo:** `bash ~/macOS/mylauncher/app/mylauncher-autostart uninstall`.

### M3. The one permission macOS needs
**What:** add the Python program that `setup.sh` printed to **Accessibility** and **Input Monitoring**. **Why:** without them the hotkey (Command+D) does nothing, and that looks like a bug.
**Do:** in the two panes: **+** → press **Cmd+Shift+G** → paste (Cmd+V; the path is already in the clipboard) → **Open** → switch it on. Then:
```
bash ~/macOS/mylauncher/app/mylauncher-autostart restart
```
**Check:** press **Command+D**: the launcher window opens.
**If it goes wrong:** no window → `bash ~/macOS/mylauncher/app/mylauncher-autostart status` and `docs/05-troubleshooting.md`. After a Homebrew upgrade of Python the path changes: run `setup.sh` again and add the new path.
**Undo:** switch the two permissions off.

### M4. The secrets (typed again, never copied)
**What:** put the eight values back in the Keychain: `keypasswd google amazon personal facebook basic bankinterUsername bankinterPassword`. **Why:** the Keychain does not travel (C7). **Where the values are:** in KeePassXC (you made sure of that in C7).
**Do (for each name, one at a time):**
```
ml secret-set google
```
It asks for the value and **hides** what you type. In KeePassXC select the entry, press **Cmd+C** on the password field (it copies the value to the clipboard for a few seconds), then in the terminal paste with **Cmd+V** and Enter. **Never** write the value in the command line (`ml secret-set google myvalue`): it would stay in your shell history.
**Check:** `ml secret` lists the **names** (never the values). All eight are there. If you want a value test, use one you can verify safely (for example launch the command that uses it), not by printing it.
**If it goes wrong:** *not a good name* → letters, digits, `_ . -` only. A wrong value → run `ml secret-set NAME` again: the old value is replaced.
**Undo:** Keychain Access → search `justtothepoint-toolkit` → delete that one entry.

### M5. Doctor
**Do:**
```
ml doctor
```
**Check:** every line is ✔. Remaining `!` lines are about **paths** (Part 1 of `portability.md`): the username is the same (`nmaximo7`), so `/Users/nmaximo7/macOS/...` are valid; a `!` for something that arrives later (Ollama, Docker) is expected until it runs.
**If it goes wrong:** copy me the `!` lines.

### M6. The other login agents (read first, then start)
**What:** the stow package `launchagents` put `.plist` files in `~/Library/LaunchAgents`; **stow does not start them** (I7). **Why read first:** a login agent runs a program on its own; you should know which ones.
**Do:**
```
ls ~/Library/LaunchAgents
launchctl list | grep -v com.apple | head -30
```
**Check:** you recognise every file (your own, e.g. the Ollama one that keeps `0.0.0.0:11434`, Syncthing or mylauncher). Send me the list: I will give you the exact `launchctl bootstrap` line for each, because the label is inside each file.
**Do (one agent, after we agree):**
```
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/FILE.plist
launchctl print gui/$(id -u)/LABEL | head -8
```
**Check:** `state = running` (or `waiting`, for scheduled jobs).
**If it goes wrong:** `Bootstrap failed: 5` usually means it is already loaded: `launchctl print` it. **Undo:** `launchctl bootout gui/$(id -u)/LABEL`.

### M7. Final check of the day
**Do:** restart the Mac once. **Check:** after login the launcher answers to Command+D, Syncthing runs, AeroSpace tiles windows. If one fails, it is the one whose permission or agent step you skipped.

---

## Part N — The rehearsal (a throw-away macOS virtual machine)

**Decision of 2026-12-04: this part is OPTIONAL and was NOT done.** On your Mac `brew info cirruslabs/cli/tart` answered *No available formula... requires the tap* (that only means the tap was not added yet, nothing is deprecated), and you judged the rehearsal not worth the time. It stays here for the day you change your mind; Part O has four compensating rules for a first run without rehearsal.

**Why this part exists:** you have **no second Mac**, and I cannot run anything on a Mac. A virtual machine (VM) is a *pretend Mac inside your real Mac*: you follow Parts E to K and M in it, **before** the real day, and every mistake of this guide (a wrong command, a missing line in the Brewfile, an unclear step) shows up where it costs nothing. You throw the VM away at the end.
**Tool:** **Tart** (free for you: its licence, FSL-1.1, allows any use except selling a competing product). It needs an **Apple-silicon** Mac (yours is). **Sources I read (2026-12-04):** a [Tart how-to by osxdaily](https://osxdaily.com/2025/10/06/create-a-macos-tahoe-vm-with-tart/) and a [Tart guide by Starry Hope](https://www.starryhope.com/mac/tart-macos-linux-vms/). **Honest warning:** image names and the Homebrew tap of Tart have changed over time (the second source says the tap moved to `openai/tools`); that is why N2 and N3 tell you how to **check** before running, instead of trusting my line.

**The five safety rules of the rehearsal (read once):**
1. **Never sign in to your real accounts in the VM** (Apple ID, GitHub in the browser with your real password, Google, Tailscale, Syncthing). The VM is for commands, not for logins.
2. **Never run Syncthing in the VM** (it would offer your real folders to a fake machine). Part L is **not** rehearsed.
3. **No real secrets:** in M4 use a dummy such as `ml secret-set rehearsal-test` with a made-up value.
4. **Never push from the VM** (G4). Reading and cloning are fine.
5. The VM's user is **`admin`** (password `admin`), not `nmaximo7`: some paths in `conf/` say `/Users/nmaximo7`, so `ml doctor` will show `!` lines about paths: **expected**, and a good test of what the real day does *not* have.

### N1. Is your Mac ready?
**What:** check chip and free disk. **Why:** a macOS image is about 30 GB and grows when you install the Brewfile; you have 172 GB free, which is enough.
**Do:**
```
uname -m
df -h ~ | tail -1
```
**Check:** `arm64`; the free space is **at least 80 GB**.
**If it goes wrong:** `x86_64` → Tart cannot run here: tell me and we rehearse differently. Less than 80 GB → free space first (`maintain-mac.sh` helps).
**Undo:** nothing (read only).

### N2. Install Tart (check before you run)
**What:** install the VM tool with Homebrew. **Why check first:** as said above, the tap name can change.
**Do:**
```
brew search tart
brew info cirruslabs/cli/tart | head -5
```
Read the lines. If `cirruslabs/cli/tart` is shown with a version, install it:
```
brew install cirruslabs/cli/tart
tart --version
```
If that tap says *No available formula* or is outdated, use the one that `brew search` shows (for example `openai/tools/tart`; Homebrew may ask you to run `brew trust` for a new tap: read what it says first).
**Check:** `tart --version` prints a version number.
**If it goes wrong:** copy me the error.
**Undo:** `brew uninstall tart`.

### N3. Create the rehearsal VM
**What:** download a clean macOS image ("vanilla": no Homebrew, no developer tools: like a new Mac), make a VM from it, and keep a **clean spare copy**. **Why a spare:** a clone is instant and costs almost no disk (it shares the unchanged data), so if the rehearsal goes wrong you start again from the spare in seconds.
**Do:** check the image name on the project's page (search the web for *cirruslabs macos-image-templates*; the *vanilla* images are listed there), then:
```
tart clone ghcr.io/cirruslabs/macos-tahoe-vanilla:latest rehearsal
tart set rehearsal --cpu 4 --memory 8192 --disk-size 100
tart clone rehearsal rehearsal-clean
tart list
```
(Replace `tahoe` by the macOS name the page shows if it is newer.) The first command downloads about 30 GB: it can take a long time; do not interrupt it.
**Check:** `tart list` shows `rehearsal` and `rehearsal-clean`.
**If it goes wrong:** *403 DENIED* or *404* → the image name is wrong or moved: try the `macos-tahoe-base` image of the first source, or send me the message. A *disk full* error → N1.
**Undo:** `tart delete rehearsal` and `tart delete rehearsal-clean`.

### N4. Start it
**Do:**
```
tart run rehearsal
```
A window opens with macOS. If the Setup Assistant appears, finish it quickly (user `admin`, password `admin`; skip Apple ID, Siri, analytics). Open **Terminal** in the VM.
**Check:** in the VM's Terminal, `whoami` prints `admin`.
**If it goes wrong:** the window stays black for a minute on the first start: wait. To stop: close the window or run `tart stop rehearsal` in a **Terminal of your real Mac**.
**Undo:** `tart stop rehearsal`.

### N5. Follow the guide inside the VM
**What:** do **Parts E, F, G, H, I, J, K, M** in the VM, in that order, **exactly as written**, and write down every place where you hesitated or a command failed. **Why:** the point is to test the *text*, not you.
**Differences you must expect (not mistakes):**
* **Part D** (Setup Assistant, FileVault, computer name): skip; the VM has none of it.
* **Part G** (clone): the clone is of the public repository, so it works; it has no `claude`, `docs`, `KeePassXC`, `tools` folders (those come from Part L, not rehearsed), so a few `ml doctor` lines say *missing*: expected.
* **Part H:** big downloads (Docker Desktop, Ollama...). If it is too slow, rehearse `brew bundle check` and a **smaller Brewfile** (copy it, remove the heavy casks) and say so.
* **Part I:** run the **dry run first**, as written; `stow-prepare.sh --run` is allowed here (it is exactly what the new Mac will do). KeePassXC is "not a folder yet: skipped": expected.
* **Part K:** you may create the key and add it to GitHub with the title **`VM rehearsal`**; then **delete that key in GitHub** in N7. Do not push.
* **Part M:** secrets only with a dummy value (rule 3).
**Check:** at the end of each part you ran its **Check** lines and they matched. Keep a plain text file `~/rehearsal-notes.txt` in the VM with one line per problem: *part and step, what the text said, what happened, the error*.
**If it goes wrong:** stop at the first failure and copy me the command and the whole output; do not "fix and continue" blindly, because then the real day inherits the problem. To start again from zero: `tart stop rehearsal`, `tart delete rehearsal`, `tart clone rehearsal-clean rehearsal`.
**Undo:** the VM is the undo.

### N6. Bring the notes out
**What:** the notes file is the product of the rehearsal. **Do:** in the VM, `cat ~/rehearsal-notes.txt`, select and copy it (Cmd+C works between VM and Mac, or use `tart run --dir` / AirDrop-free alternatives I can explain). Send it to me.
**Check:** I turn every line into a fix of the guide or a new Check, and I send you the corrected zip. A rehearsal with no notes is suspicious: tell me what went smoothly too.

### N7. Throw the VM away (and the key)
**Do:**
```
tart stop rehearsal
tart delete rehearsal
tart list
```
Keep `rehearsal-clean` only if you will rehearse again; otherwise `tart delete rehearsal-clean`. Then in GitHub: **Settings → SSH and GPG keys →** delete the key titled `VM rehearsal`.
**Check:** `tart list` shows what you meant to keep; GitHub shows only your real keys.
**If it goes wrong:** `tart prune --older-than=7` removes old downloaded images (read what it lists first).

### N8. What a VM cannot prove (so you are not falsely reassured)
* **FileVault, Touch ID, the Apple ID and iCloud**, anything about the Secure Enclave.
* **Real hardware:** AeroSpace and Deskflow on real screens, sound, the Ollama speed and GPU, Time Machine to the external drive.
* **Syncthing and the data folders (Part L), KeePassXC with your database, the real secrets (M4):** deliberately not rehearsed.
* **Two Macs side by side:** the overlap of G4 and the freeze of C14 are routines of *you*, not of the VM.
* **The Mac's own age:** the real new Mac may ship with a different macOS version than the VM image: its Setup Assistant screens can differ from Part D.
**Check:** you read the list. What the VM **does** prove: the order of the parts, every command, the Brewfile, stow on a fresh home, Oh My Zsh with your `.zshrc`, the SSH key and `maintain-mac.sh` safety checks.

---

## Part O — Verification and the two weeks

**On the NEW Mac, except O5 and O7 (old Mac).** **Decision of 2026-12-04:** the rehearsal of Part N is **not** done (the Tart tap was not installed on your Mac and you judged it not worth it; Part N stays as an optional reference). So this part is also where we **compensate**: the real day is the first run, therefore it has four extra rules.
1. **Spread it over several days** (for example: D to F one day; G to J the next; K to M the third). Nothing in the guide needs to be done in one sitting, and the old Mac stays frozen meanwhile.
2. **Stop at the first failure.** Copy me the command and the whole output; do not fix and continue.
3. **Dry runs first, always** (`stow -n`, `stow-prepare.sh` without `--run`, `brew bundle check`): they change nothing.
4. **Write down** every hesitation; I fix the text afterwards.

### O1. Compare the two inventories
**What:** run the read-only inventory on the new Mac and compare it with the old Mac's (saved in C4). **Why:** it is the objective answer to "did everything arrive?"; a missing program or an unlinked config shows up as a difference.
**Do (new Mac):**
```
bash ~/macOS/mylauncher/migration/inventory.sh
ls -t ~/mac-inventory-*.txt | head -2
```
**Check:** two files, the new one and (copied from the drive, `/Volumes/MacDatosMaster/_migration/`) the old one. **Send me both**: I read them side by side. Differences that are **expected**: computer name, dates, IP addresses, disk sizes, Ollama models (not copied), Docker images, OpenClaw state. Differences that are **bugs**: a program in the old list missing in the new one, a stow package not linked, a login agent missing.
**If it goes wrong:** the script prints something odd → send me that section.
**Undo:** nothing (read only).

### O2. The "does it work" checklist
**What:** use each thing once. **Why:** an app can be installed and still not work (a missing permission, a missing login). Tick each line; a failed line is a note for me, not a catastrophe.
| Thing | How to test | You should see |
|---|---|---|
| Terminal | open Ghostty | Starship prompt, no error lines; `type -a openclaw` lists `/opt/homebrew/bin/openclaw` first |
| mylauncher | Command+D | the window opens; `ml doctor` all ✔ |
| Secrets | `ml secret` | the 8 names |
| AeroSpace | open two windows | they tile; the shortcuts you use work |
| KeePassXC | open the database | your entries; the link `~/Documents/Passwords` is a folder link (L6) |
| Syncthing | its web page | every folder *Up to Date* |
| Git | `git -C ~/macOS status -sb` | `## main...origin/main`, clean |
| Git push (only after O3) | `~/macOS/scripts/maintain-mac.sh --run --only git` | `check-before-push.sh: OK`, push OK |
| Docker + SearXNG | start Docker Desktop, then `searx.sh` as you usually do | the search page answers (images download the first time) |
| bankinter, youtube | the launcher commands you use | they run; a login in the browser is asked once |
| OpenClaw | `openclaw --version`, `openclaw gateway status --deep`, then `bash ~/macOS/mylauncher/migration/openclaw-rebuild.sh` (dry run) | version as on the old Mac; Gateway running (after `openclaw onboard` and your logins); the rebuild list `ok` |
| Ollama | `ollama pull qwen3.8:27b`, then `curl -s http://127.0.0.1:11434` | the model downloads; `Ollama is running` |
| Tailscale, Deskflow, Obsidian | use them | as on the old Mac |
| Time Machine | System Settings → General → Time Machine: choose `MacDatosMaster` | the first backup starts (FileVault is on, D3) |
**Do NOT run** `ml daily-gospel-all` as a test: it is not a check, and you asked me never to run it.
**Check:** you ticked every row, or wrote a note for each failure. **Send me the notes.**

### O3. Make the new Mac the working one
**What:** only now, and only when O1 and O2 are good, stop being "receive only". **Why:** until now the new Mac could not send anything to the old one (L4, G4); from now on it is the Mac you work on.
**Do (in this order):**
1. **Old Mac:** Syncthing → folder `macOS dotfiles` → **Pause**. (Pausing deletes nothing: it freezes that Mac as your untouched backup, and it stops receiving what you do on the new one.)
2. **New Mac:** Syncthing → folder `macOS dotfiles` → **Edit → Advanced → Folder Type: Send & Receive** → Save. The `.git` line stays in `.stignore`.
**Check:** the folder is *Up to Date*; on the new Mac, `~/macOS/scripts/maintain-mac.sh --run --only git` works (O2 row). The overlap rule G4 is over: you may commit and push from the new Mac.
**If it goes wrong:** switch the type back to *Receive Only* and send me what Syncthing says. **Undo:** the same setting.

### O4. Give the Windows mirror (and Arch) their new source
**What:** the mirrors `MyWindows` and `archlinux` get `macOS dotfiles` from the **new** Mac; the data folders of `MacDatosMaster` too. **Why:** otherwise the mirrors stay with the old Mac's last state.
**Do:** on the new Mac, Syncthing → **Add Remote Device** for each mirror (their Device IDs are in the old Mac's Syncthing page → Edit device; they are not secret keys) → in the folder `macOS dotfiles` → **Edit → Sharing:** tick the mirrors. On **each mirror**, in its own Syncthing page: accept the new device `macOS-new`, then folder `macOS dotfiles` → **Edit → Sharing:** tick `macOS-new` (the folder already exists there, with the **same folder ID**, so Syncthing merges them: identical files are not copied again).
**For the five folders of `MacDatosMaster`** (`justtothepoint`, `myNewPython`, `nixosDotfiles`, `myArchDotfiles`, `Redemption Church`): **first** on the old Mac, for each, **Edit → Remove** (it only removes Syncthing's entry, not a file) and eject the drive; plug the drive into the new Mac; add the folders there with the **same folder IDs (copy them from the C10 screenshot)** and the same paths under `/Volumes/MacDatosMaster/`; share them with the mirrors. **Never** have both Macs guarding the same drive at the same time (L7).
**Check:** every folder is *Up to Date* on the three computers; no *Out of Sync* items that grow.
**If it goes wrong:** stop and send me a screenshot. Do not delete anything to "clean up". **Undo:** *Remove* the folder entries on the new Mac (no file is deleted); re-add the old Mac's entries.

### O5. The two weeks (on the old Mac: only read)
**What:** use the new Mac for everything; keep the old one **off** or untouched. **Why:** it is your backup. If you miss something, you can still reach it.
**Do:** every time you need something from the old Mac, write it in `~/missing-from-old-mac.txt` and tell me; I add it to the guide's lists.
**Check:** after 14 days the list is empty or fully handled. **Rule:** do not wipe, sell or give away the old Mac before that (Part 0).

### O6. What to do on the old Mac before it is erased
**Do** (one by one; each has a Check):
* **Last backup:** one more Time Machine backup, and the archive `_migration` on the drive is complete (C13). **Check:** the drive shows both. Do **not** copy `Backups.backupdb` anywhere.
* **Nothing unpushed:** `git -C ~/macOS status -sb` and `git -C ~/macOS log origin/main..HEAD` show nothing (C3). **Check:** both empty.
* **Two-factor codes** work on the new Mac and the phone (C9). **Check:** you logged in once to your three most important accounts.
* **Sign out:** System Settings → your name → **Sign Out** (iCloud), switch **Find My Mac** off, sign out of the App Store and Messages. **Check:** the Mac no longer appears under your devices on iCloud.
* **Erase:** System Settings → General → **Transfer or Reset → Erase All Content and Settings**. **Check:** it restarts at the Hello screen.
**If it goes wrong:** do not erase until every Check above is green. There is no undo for the erase: that is why it is the **last** step.

### O7. Close the loose ends
**Do:**
1. GitHub → Settings → SSH and GPG keys → **delete the old Mac's key** (K7). **Check:** only the new key is listed.
2. In Syncthing on the mirrors, **Remove** the old Mac as a device; in Tailscale remove the old device from the admin page. **Check:** the lists show only current devices.
3. Rename the new Mac to the name you want (System Settings → General → About → Name; D5), then restart Syncthing and Tailscale and check the names.
4. Tell me: I mark the guide **finished** and store the final inventories as the new reference.
**Undo:** keys and devices can be re-added at any time.

---

## The map of the parts (all written)

The order cannot change, each step needs the previous one: **Xcode Command Line Tools → Homebrew → repository → Brewfile → stow → Oh My Zsh → checks**, with the SSH key, Syncthing, the secrets and the permissions fitted where they have to go. Items marked ★ are things you may forget; they are in the steps so you do not have to remember them.

| Part | Title |
|---|---|
| **C** | The old Mac, last day |
| **D** | The new Mac, first boot |
| **E** | Xcode Command Line Tools |
| **F** | Homebrew |
| **G** | The repository (the clone) |
| **H** | The Brewfile |
| **I** | Stow, safely |
| **J** | Oh My Zsh |
| **K** | The new SSH key |
| **L** | Syncthing, the database and the app logins |
| **M** | mylauncher, the secrets and the login agents |
| **N** | The rehearsal (optional; **not done**, decision of 2026-12-04) |
| **O** | Verification and the two weeks |

Every part uses the *What / Why / Do / Check / If it goes wrong / Undo* format of Part A.

### Decisions already taken (so they are on record)
* Same username (`nmaximo7`) on the new Mac.
* A **new** SSH key on the new Mac (the old private key is never copied).
* **Manifest instead of copies**: `mylauncher/migration/` will hold lists and scripts that *point at* the real files of `~/macOS`; it will not hold a second copy of your Ghostty/Espanso/ssh configuration (two copies drift apart).
* `~/macOS/scripts` is the single place of the scripts.
* The Ollama agent keeps listening on `0.0.0.0:11434` (your decision; keep in mind that any device on your network can use it; Tailscale's private network is a safer alternative if you ever want to change it).
* `~/macOS` is also a Syncthing folder; `claude/` and `KeePassXC/` are not in git and travel by Syncthing.
* **2026-12-02:** the clone (Part G) comes **before** the Brewfile (Part H): the Brewfile is inside the repository. The new Mac ignores `.git` in its own `.stignore` (G3) and keeps its own clone; the old Mac is frozen before Syncthing starts there.
* **2026-12-03:** the new Mac ignores `.git` (accepted); OpenClaw.app is used and comes from the Homebrew cask (B9.6); Deskflow stays with TLS off (your choice, not to be raised again); `KeePassXC` is stowed as a folder link (Part I2).
* **2026-12-04:** the rehearsal (Part N) is **not** done; Part O adds four compensating rules. The `MacDatosMaster` Syncthing folders are shared from the new Mac only in Part O (O4).
* **2026-12-02:** your Obsidian vault is `~/macOS/docs` (Syncthing); Deskflow is a client of `192.168.1.12` with TLS off; the personal folders (about 330 MB) are copied to `_migration/home-files` on the external drive (C11).

### A note on what I could not verify
I cannot run anything on a Mac. The inventory and the `.gitignore` were tested with a scratch copy of your repository on Linux (bash and git behave the same for these commands). Not tested: `brew`, `mas`, `defaults`, `launchctl`, Syncthing's real config. If the inventory prints something odd, send me the section: it helps me fix it.
