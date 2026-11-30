# migration.md — moving your whole Mac to a brand-new Mac, step by step

Version of this text: mylauncher 0.19.28 (Step 20.25). **Status: Parts 0, 1, A, B (with the analysis of YOUR inventory, B5, and the follow-up steps B6) are complete. Parts C to O are an outline (marked DRAFT) that I will expand after you have run the inventory (Part B).** Nothing in this guide has been run on a real Mac by me: I can only test the scripts with fake folders. That is why every step has a **Check** (how you know it worked) and an **If it goes wrong** (what to do), and why the big move is rehearsed first (Part N).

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
| Things Brewfile cannot hold | `mflux` (a `uv` tool), OpenClaw.app, App Store apps (GarageBand, iMovie, Keynote/Numbers/Pages) | this Mac | a short "after brew" list (Part G) |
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
unzip -o ~/Downloads/mylauncher-step20-25.zip -x 'mylauncher/conf/*'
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
git commit -m "Brewfile: add Python 3.13, hugo, terminal-notifier...; drop Espanso agent and Raycast scripts"
git push
```
**Check:** `git status` says clean and up to date.

### B6.7. Run the inventory again
```
bash ~/macOS/mylauncher/migration/inventory.sh
```
(You must first unzip the new zip: `cd ~/macOS && unzip -o ~/Downloads/mylauncher-step20-25.zip -x 'mylauncher/conf/*'`.)
**Check:** in section 4 you read `good: a new file inside scripts/ would NOT be ignored`; in section 5 `[code] ... ignored=1` and no `MISSING`; section 2's "Installed on this Mac but NOT in the Brewfile" is empty. Send it to me again if anything differs.

---

## Part C to O — The outline (DRAFT, in the order that is fixed)

The order cannot change, each step needs the previous one: **Xcode Command Line Tools → Homebrew → Brewfile → repository → stow → Oh My Zsh → checks**, with the SSH key, Syncthing, the secrets and the permissions fitted where they have to go. Items marked ★ are things you may forget; I add them so you do not have to remember.

| Part | Title | What it will contain |
|---|---|---|
| **C** | The old Mac, last day | final Time Machine backup; `maintain-mac.sh --run`; push the repo; run `ml export`; ★ write down the Keychain secret names; ★ make sure the Google Authenticator accounts (Bankinter!) are on your phone, not only on the Mac; ★ copy the KeePassXC database *and* its key file to the external drive; ★ export Raycast settings; ★ note the Syncthing device list; ★ decide about the Ollama models (about 50 GB: download again or copy `~/.ollama/models`; `qwen3.8:27b` looks unused); ★ decide about `.config/btop`, `.claude`... (finding 11); ★ Time Machine target (finding 6) |
| **D** | The new Mac, first boot | language and region, Apple ID, ★ FileVault *on* (it is OFF today), ★ software update, ★ a clear computer name (today it is `macOS`), you sign in to GitHub in the browser |
| **E** | Xcode Command Line Tools | `xcode-select --install` (gives `git`); Check: `git --version` |
| **F** | Homebrew | the official installer (needs your password and the network); the two lines that put brew in your PATH; Check: `brew doctor` |
| **G** | The Brewfile and what it cannot hold | `brew bundle --file=Brewfile`; then an "after brew" list: `uv tool install mflux`, OpenClaw's own installer, `ChatGPT` (cask), App Store apps (GarageBand, iMovie, Keynote/Numbers/Pages) by hand; ★ the Docker Desktop/Ghostty first-run dialogs; Check: `brew bundle check` |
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
