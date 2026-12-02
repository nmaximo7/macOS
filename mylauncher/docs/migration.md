# migration.md — moving your whole Mac to a brand-new Mac, step by step

Version of this text: mylauncher 0.19.34 (Step 20.31). **Status: Parts 0, 1, A, B (with the analysis of YOUR inventory, B5, and the follow-up steps B6, B7 and B8) are complete. Parts C to O are an outline (marked DRAFT) that I will expand after you have run the inventory (Part B).** Nothing in this guide has been run on a real Mac by me: I can only test the scripts with fake folders. That is why every step has a **Check** (how you know it worked) and an **If it goes wrong** (what to do), and why the big move is rehearsed first (Part N).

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

## Part C to O — The outline (DRAFT, in the order that is fixed)

The order cannot change, each step needs the previous one: **Xcode Command Line Tools → Homebrew → Brewfile → repository → stow → Oh My Zsh → checks**, with the SSH key, Syncthing, the secrets and the permissions fitted where they have to go. Items marked ★ are things you may forget; I add them so you do not have to remember.

| Part | Title | What it will contain |
|---|---|---|
| **C** | The old Mac, last day | final Time Machine backup; ★ **OpenClaw**: `openclaw gateway stop` then `openclaw backup create --verify` (B7.6; the archive holds credentials: not in `~/macOS`); `maintain-mac.sh --run`; push the repo; run `ml export`; ★ write down the Keychain secret names; ★ make sure the Google Authenticator accounts (Bankinter!) are on your phone, not only on the Mac; ★ copy the KeePassXC database *and* its key file to the external drive; ★ export Raycast settings; ★ note the Syncthing device list; ★ decide about the Ollama models (about 50 GB: download again or copy `~/.ollama/models`; `qwen3.8:27b` looks unused); ★ decide about `.config/btop`, `.claude`... (finding 11); ★ Time Machine target (finding 6) |
| **D** | The new Mac, first boot | language and region, Apple ID, ★ FileVault *on* (it is OFF today), ★ software update, ★ a clear computer name (today it is `macOS`), you sign in to GitHub in the browser |
| **E** | Xcode Command Line Tools | `xcode-select --install` (gives `git`); Check: `git --version` |
| **F** | Homebrew | the official installer (needs your password and the network); the two lines that put brew in your PATH; Check: `brew doctor` |
| **G** | The Brewfile and what it cannot hold | `brew bundle --file=Brewfile`; then `bash migration/after-brew.sh --run` (B7.5), which covers: `uv tool install mflux`, OpenClaw's own installer, `ChatGPT` (cask), App Store apps (GarageBand, iMovie, Keynote/Numbers/Pages) by hand; ★ the Docker Desktop/Ghostty first-run dialogs; Check: `brew bundle check` |
| **H** | The repository | `git clone` over HTTPS **first** (no key exists yet), into `~/macOS`; later the remote is switched to SSH |
| **I** | Stow, safely | `stow --no-folding` (only files are linked, never whole folders, so an app that writes into `~/.config` never writes into your public repo); **conflicts**: a script moves the Mac's default files (`~/.zshrc`, `~/.gitconfig`...) to a dated backup folder **instead of deleting them**, then dry run (`stow -n`), then the real run. Never `stow --adopt` (it overwrites your repo with the new Mac's files) |
| **J** | Oh My Zsh | installed with `RUNZSH=no KEEP_ZSHRC=yes` so its installer does **not** overwrite the `.zshrc` you just linked |
| **K** | The new SSH key | `ssh-keygen -t ed25519`, `ssh-add --apple-use-keychain`, add the public key to GitHub, `ssh -T git@github.com`, switch the repo remote to SSH, then delete the old key in GitHub |
| **L** | Syncthing and the app logins | the new Mac is a *new device*: accept it on the old Mac; share `macOS` **with a `.stignore`** (`.venv`, caches) and the folders of `MacDatosMaster`; log in to Zen, Raycast, Tailscale, KeePassXC (open the database), Obsidian; the ★ privacy permissions (Accessibility, Input Monitoring, Screen Recording, Automation) for Ghostty, Raycast, AeroSpace, Espanso, mylauncher; ★ Login Items |
| **M** | Secrets and mylauncher | `ml import`/`setup.sh`; `ml secret-set` for each name; `ml doctor` |
| **N** | The rehearsal | the whole thing first in a free macOS virtual machine (Tart) or a fresh Mac user, to find mistakes before the real day |
| **O** | Verification and the two weeks | compare inventories (old/new), a checklist of "does it work" (hotkey, Espanso, AeroSpace, docker searx, bankinter, youtube...), what to do before you wipe the old Mac |

I will write each part with the *What / Why / Do / Check / If it goes wrong / Undo* format of Part A. Tell me which part you want first after the inventory; my suggestion is to go in the alphabetical order.

### Decisions already taken (so they are on record)
* Same username (`nmaximo7`) on the new Mac.
* A **new** SSH key on the new Mac (the old private key is never copied).
* **Manifest instead of copies**: `mylauncher/migration/` will hold lists and scripts that *point at* the real files of `~/macOS`; it will not hold a second copy of your Ghostty/Espanso/ssh configuration (two copies drift apart).
* `~/macOS/scripts` is the single place of the scripts.
* The Ollama agent keeps listening on `0.0.0.0:11434` (your decision; keep in mind that any device on your network can use it; Tailscale's private network is a safer alternative if you ever want to change it).
* `~/macOS` is also a Syncthing folder; `claude/` and `KeePassXC/` are not in git and travel by Syncthing.

### A note on what I could not verify
I cannot run anything on a Mac. The inventory and the `.gitignore` were tested with a scratch copy of your repository on Linux (bash and git behave the same for these commands). Not tested: `brew`, `mas`, `defaults`, `launchctl`, Syncthing's real config. If the inventory prints something odd, send me the section: it helps me fix it.
