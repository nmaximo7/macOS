#!/usr/bin/env bash
# =============================================================================
# inventory.sh - a READ-ONLY report of how this Mac is set up (Step 20.24)
# =============================================================================
#
# WHY IT EXISTS
#   Before we can write a safe migration we must know what the old Mac REALLY
#   has: which programs are installed (and which of them are not in your
#   Brewfile), which stow packages are really linked, what lives in ~/macOS
#   outside git, what Syncthing syncs, which launch agents run... You cannot
#   remember all of it, and neither can I guess it. This script asks the Mac.
#
# WHAT IT NEVER DOES (these rules are tested: tests/test_migration.py)
#   * It changes NOTHING: no install, no delete, no move, no sudo, no
#     `defaults write`, no git commit/add/push, no launchctl load/unload.
#   * It never reads a SECRET: not the contents of ~/.ssh files (only their
#     NAMES and permissions), not the Keychain, not passwords.kdbx, not the
#     values in secrets.env (only the NAMES of the secrets).
#   * It writes ONE file: the report (default ~/mac-inventory-DATE.txt).
#   * It never asks a question and never needs a password.
#
# USAGE
#   bash ~/macOS/mylauncher/migration/inventory.sh            # report in your home folder
#   bash inventory.sh --out /some/file.txt                    # choose the file
#   bash inventory.sh --help
#   It takes 1-3 minutes (brew and du are slow). READ the report before you
#   share it: it lists your program names, folder names and some settings.
#
# WHY THE REPORT GOES TO YOUR HOME FOLDER AND NOT TO Desktop/Documents/Downloads
#   Since macOS 10.15 those three folders are "protected": the first write from
#   a terminal pops up a permission dialog. ~ itself is not protected.
#
# DESIGN NOTES (for the novice who reads the code)
#   * No `set -e`: a report must go on when one section fails (a missing
#     program is information, not an error). `set -u` stays (typos are bugs).
#   * Works with the bash 3.2 that macOS ships as /bin/bash (no arrays tricks,
#     no `mapfile`, no `${var,,}`).
#   * Every command goes through `show`, which prints the command, its output
#     and, when the program does not exist, "(not available)" instead of failing.
#   * Some programs create folders just by being asked for a list (uv, pipx, gpg).
#     tests/test_migration.py caught it: the report must leave the home folder as it found it.
#   * Homebrew is told NOT to update itself (HOMEBREW_NO_AUTO_UPDATE=1): asking
#     for a list must not download anything.
# =============================================================================

if [ -z "${BASH_VERSION:-}" ]; then exec /bin/bash "$0" "$@"; fi
set -u
umask 077   # the report is created readable only by you

VERSION="1.0.0"
OUT=""
STAMP="$(date +%Y%m%d-%H%M)"
DOTFILES="${DOTFILES:-$HOME/macOS}"
# Folders of ~/macOS that are "stow packages" (each one mirrors a piece of $HOME).
# Override with:  STOW_PACKAGES="ssh zsh" bash inventory.sh
STOW_PACKAGES="${STOW_PACKAGES:-ssh zsh git ghostty aerospace btop code continue launchagents KeePassXC}"

export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ANALYTICS=1 HOMEBREW_NO_ENV_HINTS=1

while [ $# -gt 0 ]; do
  case "$1" in
    --out)  [ $# -ge 2 ] || { echo "--out needs a file name" >&2; exit 2; }; OUT="$2"; shift 2 ;;
    -h|--help) sed -n '2,40p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done
[ -n "$OUT" ] || OUT="$HOME/mac-inventory-$STAMP.txt"

have() { command -v "$1" >/dev/null 2>&1; }

# ---- output helpers ---------------------------------------------------------
section() { printf '\n==============================================================\n## %s\n==============================================================\n' "$1"; }
note()    { printf '   %s\n' "$*"; }
# show CMD ARGS...: print "$ cmd", then its output (or why there is none).
show() {
  printf '$ %s\n' "$*"
  if ! have "$1"; then note "(not available: $1 is not installed)"; return 0; fi
  "$@" 2>&1 | sed 's/^/   /'
  return 0
}
# names_only: print the NAME before "=" of secrets.env-like lines; never the value.
names_only() { sed -n 's/^[[:space:]]*\(export[[:space:]]\{1,\}\)\{0,1\}\([A-Za-z_][A-Za-z0-9_]*\)[[:space:]]*=.*/   \2/p' "$1"; }

# stow_ignored PACKAGE_DIR RELATIVE_PATH: is the file listed in the package's .stow-local-ignore?
# Stow's rule: a pattern that contains "/" is a regular expression tested against "/relative/path";
# a pattern without "/" must match the whole file NAME. Such files are deliberately NOT linked.
stow_ignored() {
  il="$1/.stow-local-ignore"
  [ -f "$il" ] || return 1
  base="$(basename "$2")"
  while IFS= read -r line; do
    case "$line" in ''|'#'*) continue ;; esac
    case "$line" in
      */*) printf '/%s\n' "$2" | grep -Eq -- "$line" && return 0 ;;
      *)   printf '%s\n' "$base" | grep -Eq -- "^($line)\$" && return 0 ;;
    esac
  done < "$il"
  return 1
}

# =============================================================================
report() {
  echo "mac-inventory $VERSION   made on $(date '+%Y-%m-%d %H:%M')   by $(id -un)"
  note "READ-ONLY report. Contains names of programs/folders/settings; no passwords, no file contents of ~/.ssh."

  section "1. The machine"
  show sw_vers
  show uname -m
  note "user: $(id -un)   home: $HOME   login shell: ${SHELL:-?}"
  show scutil --get ComputerName
  show xcode-select -p
  show fdesetup status
  show csrutil status
  show spctl --status
  note "firewall:"; show /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
  show tmutil destinationinfo

  section "2. Homebrew"
  if have brew; then
    show brew --version
    show brew --prefix
    show brew tap
    note "Programs you asked for (brew leaves) - the short list:"
    show brew leaves
    note "Applications installed as casks:"
    show brew list --cask
    if [ -f "$DOTFILES/Brewfile" ]; then
      note "In the Brewfile but NOT installed on this Mac (brew bundle check lists what is missing):"
      show brew bundle check --verbose --file="$DOTFILES/Brewfile"
      note "Installed on this Mac but NOT in the Brewfile (this only LISTS; without --force it removes nothing):"
      show brew bundle cleanup --file="$DOTFILES/Brewfile"
    else
      note "No Brewfile at $DOTFILES/Brewfile"
    fi
  else
    note "(Homebrew is not installed)"
  fi

  section "3. Applications"
  note "/Applications:";   ls -1 /Applications 2>/dev/null | sed 's/^/   /'
  note "~/Applications:";  ls -1 "$HOME/Applications" 2>/dev/null | sed 's/^/   /'
  show mas list
  note "Other package managers:"
  show npm ls -g --depth=0
  # Some programs CREATE folders even when you only ask for a list (uv, pipx, gpg do). A read-only
  # report must not, so we ask only when their folder already exists (= you really use them).
  if [ -d "$HOME/.local/share/uv/tools" ]; then show uv tool list; else note "(uv tool list skipped: no uv tools installed)"; fi
  if [ -d "$HOME/.local/share/pipx" ] || [ -d "$HOME/.local/pipx" ]; then show pipx list --short; else note "(pipx list skipped: pipx not used)"; fi
  show code --list-extensions
  show python3 --version
  show uv --version
  show node --version

  section "4. ~/macOS (the dotfiles repository)"
  if [ -d "$DOTFILES" ]; then
    note "top level (name, size in KB; this can take a minute):"
    for d in "$DOTFILES"/* "$DOTFILES"/.[!.]*; do
      [ -e "$d" ] || continue
      case "$(basename "$d")" in .git|.DS_Store) continue ;; esac
      kb="$(du -sk "$d" 2>/dev/null | cut -f1)"
      printf '   %-28s %10s KB\n' "$(basename "$d")" "${kb:-?}"
    done
    if [ -d "$DOTFILES/.git" ] || git -C "$DOTFILES" rev-parse >/dev/null 2>&1; then
      note "git:"
      show git -C "$DOTFILES" remote -v
      show git -C "$DOTFILES" branch --show-current
      show git -C "$DOTFILES" log -1 --format=%h\ %ad\ %s --date=short
      note "git status (first 40 lines; a clean repo prints nothing):"
      git -C "$DOTFILES" status --short 2>&1 | head -40 | sed 's/^/   /'
      note "Tracked files that the .gitignore now ignores (should be EMPTY after the cleanup):"
      git -C "$DOTFILES" ls-files -ci --exclude-standard 2>&1 | head -40 | sed 's/^/   /'
      note "Would a brand-new file be ignored? (check-ignore tests a NAME, it creates nothing)"
      # The rule of the repository is DENY BY DEFAULT: a new file at the TOP level is ignored ON PURPOSE.
      # What must work is a new file INSIDE an allowed folder (scripts/ here).
      verdict="$(git -C "$DOTFILES" check-ignore -v -- scripts/zz-inventory-test-file 2>&1)"
      if [ -n "$verdict" ]; then
        note "PROBLEM: a new file inside scripts/ would be IGNORED by this rule: $verdict"
        note "          Consequence: the command  git add .  would skip new files. See docs/migration.md, step A4."
      else
        note "good: a new file inside scripts/ would NOT be ignored: the command  git add .  will take it."
      fi
      verdict="$(git -C "$DOTFILES" check-ignore -v -- zz-inventory-test-file 2>&1)"
      if [ -n "$verdict" ]; then
        note "info: a new TOP-LEVEL name is ignored (deny by default, on purpose): $verdict"
      else
        note "info: a new top-level name would NOT be ignored: the repository is NOT deny-by-default (old .gitignore?)"
      fi
    else
      note "($DOTFILES is not a git repository)"
    fi
    note ".stignore (Syncthing's ignore list, if any):"
    [ -f "$DOTFILES/.stignore" ] && sed 's/^/   /' "$DOTFILES/.stignore" || note "(no .stignore)"
    note "Brewfile lines: $(grep -c . "$DOTFILES/Brewfile" 2>/dev/null || echo 0)"
  else
    note "(no $DOTFILES)"
  fi

  section "5. Stow state: is each package really linked into your home folder?"
  note "For every file of a package we look at the same path under $HOME."
  note "  linked  = a symlink that points into $DOTFILES   (what we want)"
  note "  MISSING = nothing there yet"
  note "  CONFLICT= a real file or a symlink to somewhere else - the tool stow would refuse"
  note "  ignored = listed in the package's .stow-local-ignore - stow deliberately does not link it"
  for pkg in $STOW_PACKAGES; do
    pdir="$DOTFILES/$pkg"
    if [ ! -d "$pdir" ]; then note "[$pkg] (not a folder in $DOTFILES)"; continue; fi
    linked=0; missing=0; conflict=0; ignored=0; detail=""
    # find prints one file per line; `read -r` keeps spaces ("Application Support")
    while IFS= read -r f; do
      rel="${f#$pdir/}"
      target="$HOME/$rel"
      if stow_ignored "$pdir" "$rel"; then ignored=$((ignored+1)); continue; fi
      # A directory of the target may itself be a symlink into the repo (stow "folds" folders):
      # then the file is reachable through it. We resolve with `cd -P` + basename.
      if [ -L "$target" ]; then
        dest="$(readlink "$target")"
        case "$dest" in *"$DOTFILES"*|*macOS/*) linked=$((linked+1)) ;; *) conflict=$((conflict+1)); detail="$detail
      CONFLICT (symlink elsewhere): $rel -> $dest" ;; esac
      elif [ -e "$target" ]; then
        real="$(cd -P "$(dirname "$target")" 2>/dev/null && pwd -P)/$(basename "$target")"
        case "$real" in "$DOTFILES"/*) linked=$((linked+1)) ;; *) conflict=$((conflict+1)); detail="$detail
      CONFLICT (real file): $rel" ;; esac
      else
        missing=$((missing+1)); detail="$detail
      MISSING: $rel"
      fi
    done <<LIST
$(find "$pdir" -type f ! -name .DS_Store ! -name .stow-local-ignore 2>/dev/null)
LIST
    note "[$pkg] linked=$linked missing=$missing conflict=$conflict ignored=$ignored   (tracked by git: $(git -C "$DOTFILES" ls-files "$pkg" 2>/dev/null | wc -l | tr -d ' ') file(s))"
    [ -n "$detail" ] && printf '%s\n' "$detail"
  done
  note "Folders of $DOTFILES that are NOT in STOW_PACKAGES (the script does not look inside them):"
  for d in "$DOTFILES"/*/; do
    n="$(basename "$d")"
    case " $STOW_PACKAGES " in *" $n "*) ;; *) printf '   %s\n' "$n" ;; esac
  done

  section "6. Home folder: names of dotfiles (not their contents)"
  ls -A "$HOME" 2>/dev/null | grep '^\.' | sed 's/^/   /'
  note "~/.config:";  ls -1 "$HOME/.config" 2>/dev/null | sed 's/^/   /'
  note "~/.ssh (NAMES and permissions only, never the contents):"
  ls -l "$HOME/.ssh" 2>/dev/null | sed 's/^/   /'
  note "GPG secret keys (key IDs and names only; no key material):"
  if [ -d "$HOME/.gnupg" ]; then show gpg --list-secret-keys --keyid-format long; else note "(no ~/.gnupg: gpg not used; asking would create it)"; fi
  if [ -e "$HOME/.git-credentials" ]; then
    note "~/.git-credentials EXISTS (not read). It can hold a GitHub token in PLAIN TEXT: see docs/migration.md, step B6.5"
  fi
  show git config --global credential.helper
  note "~/.zshrc.local exists? (this Mac only, may hold secrets: NOT read) -> $([ -e "$HOME/.zshrc.local" ] && echo yes || echo no)"
  note "~/.gitignore_global exists? -> $([ -e "$HOME/.gitignore_global" ] && echo yes || echo no)"
  note "Oh My Zsh installed? -> $([ -d "$HOME/.oh-my-zsh" ] && echo yes || echo no)"

  section "7. Launch agents, background jobs, schedules"
  note "~/Library/LaunchAgents:"; ls -1 "$HOME/Library/LaunchAgents" 2>/dev/null | sed 's/^/   /'
  note "Loaded user jobs that are not Apple's (name, last exit status):"
  launchctl list 2>/dev/null | grep -v 'com\.apple\.' | sed 's/^/   /'
  note "crontab (check before sharing: a cron line can contain a password):"
  show crontab -l
  note "Login items are NOT read here (reading them pops a permission dialog). Look at:"
  note "System Settings > General > Login Items & Extensions"

  section "8. Secrets: only the NAMES"
  note "mylauncher secrets file ~/.config/mylauncher/secrets.env (names only):"
  if [ -f "$HOME/.config/mylauncher/secrets.env" ]; then names_only "$HOME/.config/mylauncher/secrets.env"; else note "(no such file)"; fi
  note "The values live in the macOS Keychain; they are NOT exported. In Keychain Access, service 'justtothepoint-toolkit'."

  section "9. Syncthing, Ollama, Docker (names only)"
  sconf="$HOME/Library/Application Support/Syncthing/config.xml"
  if [ -f "$sconf" ]; then
    note "Syncthing folders (id, label, path; device IDs are NOT printed):"
    grep -o '<folder id="[^"]*"[^>]*' "$sconf" | grep -v '<folder id=""' | sed 's/^/   /'
  else
    note "(no Syncthing config at $sconf)"
  fi
  note "Ollama models (to download again on the new Mac):"; show ollama list
  note "Docker is NOT started by this script. If it is running, its images:"
  if have docker && docker info >/dev/null 2>&1; then docker images --format '   {{.Repository}}:{{.Tag}}' 2>&1; else note "(docker not running)"; fi

  section "10. Visible settings (read with 'defaults read'; a missing key means the macOS default)"
  for pair in "com.apple.dock autohide" "com.apple.dock orientation" "com.apple.dock tilesize" "com.apple.dock show-recents" \
              "com.apple.finder AppleShowAllFiles" "com.apple.finder ShowPathbar" "com.apple.finder FXPreferredViewStyle" \
              "NSGlobalDomain KeyRepeat" "NSGlobalDomain InitialKeyRepeat" "NSGlobalDomain AppleInterfaceStyle" \
              "NSGlobalDomain AppleShowAllExtensions" "com.apple.screencapture location"; do
    set -- $pair
    val="$(defaults read "$1" "$2" 2>/dev/null)" || val="(not set)"
    printf '   %-45s %s\n' "$1 $2" "$val"
  done

  section "11. OpenClaw and its skills (names, versions and sizes only: never the contents of any config or credential)"
  note "Which openclaw programs does the shell find (the first one wins)?"
  type -a openclaw 2>&1 | sed 's/^/   /'
  show openclaw --version
  note "Which startup files mention openclaw? (file and LINE NUMBER only, never the text: a line could hold a token). A line that adds ~/.openclaw/bin to PATH makes the app's launcher win over the npm one (docs/migration.md, B9.2):"
  for f in "$HOME/.zprofile" "$HOME/.zshenv" "$HOME/.zshrc" "$HOME/.zlogin" "$HOME/.profile" "$HOME/.bash_profile" "$HOME/.bashrc"; do
    [ -f "$f" ] || continue
    lines="$(grep -n -i 'openclaw' "$f" 2>/dev/null | cut -d: -f1 | tr '\n' ' ')"
    [ -n "$lines" ] && echo "   $f: line(s) $lines"
  done
  note "~/.openclaw/bin (names, to spot a second copy of the program):"
  ls -l "$HOME/.openclaw/bin" 2>/dev/null | sed 's/^/   /'
  note "~/.openclaw top level (NAMES and sizes only; nothing inside is read, it holds credentials):"
  if [ -d "$HOME/.openclaw" ]; then
    for d in "$HOME/.openclaw"/* "$HOME/.openclaw"/.[!.]*; do
      [ -e "$d" ] || continue
      kb="$(du -sk "$d" 2>/dev/null | cut -f1)"
      printf '   %-34s %10s KB\n' "$(basename "$d")" "${kb:-?}"
    done
  else
    note "(no ~/.openclaw)"
  fi
  skills="$DOTFILES/claude/skills"
  note "Skills in $skills (for each: files that say how to rebuild it, and the Python of its .venv):"
  if [ -d "$skills" ]; then
    for sk in "$skills"/*/; do
      [ -d "$sk" ] || continue
      found=""
      for f in SKILL.md requirements.txt requirements.in pyproject.toml uv.lock package.json setup.sh Makefile; do
        [ -e "$sk$f" ] && found="$found $f"
      done
      kb="$(du -sk "$sk" 2>/dev/null | cut -f1)"
      printf '   [%s] %s KB; files:%s\n' "$(basename "$sk")" "${kb:-?}" "${found:- (none of the usual ones)}"
      if [ -f "$sk.venv/pyvenv.cfg" ]; then
        grep -E '^(version|version_info|uv|home) *=' "$sk.venv/pyvenv.cfg" 2>/dev/null | sed 's/^/        venv: /'
        n="$(ls -1 "$sk.venv/lib"/python*/site-packages 2>/dev/null | grep -vc -e '\.dist-info$' -e '^__pycache__$' -e '^_')"
        printf '        venv: about %s top-level packages installed\n' "${n:-?}"
      fi
      first="$(grep -m1 '^name:' "$sk/SKILL.md" 2>/dev/null)"
      [ -n "$first" ] && printf '        SKILL.md %s\n' "$first"
    done
  else
    note "(no skills folder)"
  fi
  note "claude/ top level (names):"
  ls -1 "$DOTFILES/claude" 2>/dev/null | sed 's/^/   /'

  section "12. What this report did NOT look at (do it by hand, see docs/migration.md)"
  note "Apple ID, iCloud settings, Wi-Fi passwords, privacy permissions (Accessibility, Input Monitoring...),"
  note "Raycast / Zen / Tailscale / KeePassXC / Obsidian settings and logins, printers, Bluetooth devices, display layout."
  echo
  echo "end of report"
}

# ---- run: write to the file and also show on screen, then scan for secrets ----
echo "inventory.sh $VERSION: writing $OUT (1-3 minutes) ..."
report > "$OUT" 2>&1
echo "done: $(wc -l < "$OUT" | tr -d ' ') lines."
# A last safety net: warn when the report contains something that looks like a key.
if grep -Eq -e '-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{32,}|AIza[0-9A-Za-z_-]{35}' "$OUT"; then
  echo "WARNING: the report contains something that looks like a secret key. Open it and remove that line before sharing."
else
  echo "No secret-looking text found (a quick check, not a guarantee: read the report before sharing it)."
fi
echo "Report: $OUT"
