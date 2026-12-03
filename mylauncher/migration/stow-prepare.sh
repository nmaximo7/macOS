#!/usr/bin/env bash
# =============================================================================
# stow-prepare.sh - clear the way for stow WITHOUT deleting anything (Step 20.34)
# =============================================================================
# THE PROBLEM. `stow` links your dotfiles from ~/macOS into your home folder. It refuses (a
# "conflict") when a REAL file already sits where a link must go, for example the ~/.zshrc or
# ~/.gitconfig that a new Mac or an installer created. The dangerous "fix" is `stow --adopt`:
# it pulls the Mac's file INTO your repository and overwrites yours. We never do that.
#
# WHAT THIS SCRIPT DOES. For every file of every package it looks at the same path under your
# home folder:
#   * nothing there                  -> fine, stow will create the link
#   * already a link into the repo   -> fine, nothing to do
#   * a real file / a link elsewhere -> it is MOVED (never deleted) to a dated folder
#                                       ~/stow-backup-DATE/, keeping its sub-folders, and listed in
#                                       ~/stow-backup-DATE/MOVED.txt so you can put it back
#   * a FOLDER where a file must go  -> NOT touched: reported as "MANUAL", exit status 1
#   Also: if a package holds ~/.ssh files, ~/.ssh is created/fixed with mode 700 (ssh insists).
# FOLD PACKAGES (default: KeePassXC) are linked as whole FOLDERS (stow's normal "folding"), not
# file by file: a password manager saves by writing a new file and renaming it over the old
# one, which would silently replace a link to a single file by a real file.
#
# SAFE BY DESIGN: DRY RUN by default (it only prints). --run does the moves. No sudo, no delete,
# idempotent (a second run finds nothing to move). It never runs stow: it prints the stow
# commands to run next (first with -n, which changes nothing).
#
# USAGE
#   bash stow-prepare.sh                   dry run
#   bash stow-prepare.sh --run             move the conflicts away
#   --repo DIR            the dotfiles repository (default ~/macOS, or $DOTFILES)
#   --home DIR            the target home (default $HOME)
#   --packages "a b c"    file-by-file packages (default: ssh zsh git ghostty aerospace btop code continue launchagents)
#   --fold-packages "x"   folder-link packages (default: KeePassXC)
#   --backup-dir DIR      where moved files go (default ~/stow-backup-DATE)
# Exit status: 0 = ready for stow, 1 = something needs you (MANUAL), 2 = usage problem.
# Works with the bash 3.2 of macOS. No `set -e`: one problem must not hide the others.
# =============================================================================

if [ -z "${BASH_VERSION:-}" ]; then exec /bin/bash "$0" "$@"; fi
set -u
umask 077

REPO="${DOTFILES:-$HOME/macOS}"
HOME_DIR="$HOME"
PACKAGES="ssh zsh git ghostty aerospace btop code continue launchagents"
FOLD_PACKAGES="KeePassXC"
BACKUP=""
RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --run) RUN=1; shift ;;
    --repo) [ $# -ge 2 ] || { echo "--repo needs a folder" >&2; exit 2; }; REPO="$2"; shift 2 ;;
    --home) [ $# -ge 2 ] || { echo "--home needs a folder" >&2; exit 2; }; HOME_DIR="$2"; shift 2 ;;
    --packages) [ $# -ge 2 ] || { echo "--packages needs a list" >&2; exit 2; }; PACKAGES="$2"; shift 2 ;;
    --fold-packages) [ $# -ge 2 ] || { echo "--fold-packages needs a list" >&2; exit 2; }; FOLD_PACKAGES="$2"; shift 2 ;;
    --backup-dir) [ $# -ge 2 ] || { echo "--backup-dir needs a folder" >&2; exit 2; }; BACKUP="$2"; shift 2 ;;
    -h|--help) sed -n '2,36p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done
[ -d "$REPO" ] || { echo "repository not found: $REPO" >&2; exit 2; }
[ -d "$HOME_DIR" ] || { echo "home not found: $HOME_DIR" >&2; exit 2; }
REPO="$(cd "$REPO" && pwd -P)"
[ -n "$BACKUP" ] || BACKUP="$HOME_DIR/stow-backup-$(date +%Y%m%d-%H%M%S)"

PRESENT=""; PRESENT_FOLD=""
N_OK=0; N_NEW=0; N_MOVE=0; N_MANUAL=0; N_SKIP=0; WANT_SSH=0
say() { printf '%s\n' "$*"; }

# Same rules as stow's .stow-local-ignore (and as inventory.sh): a pattern with "/" is a regex on
# "/relative/path", a pattern without "/" must match the whole file name.
stow_ignored() {
  local il="$1/.stow-local-ignore" base line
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

realpath_of() {   # real path of an existing file or folder (follows links), or nothing
  local p="$1"
  if [ -d "$p" ]; then (cd -P "$p" 2>/dev/null && pwd -P)
  else local d; d="$(cd -P "$(dirname "$p")" 2>/dev/null && pwd -P)" && printf '%s/%s\n' "$d" "$(basename "$p")"; fi
}

link_points_to() {  # $1 = a symlink, $2 = the repo path it should point to -> 0 if it does
  local dest base
  dest="$(readlink "$1")"
  case "$dest" in /*) ;; *) dest="$(dirname "$1")/$dest" ;; esac
  [ "$(realpath_of "$dest")" = "$(realpath_of "$2")" ]
}

move_away() {     # $1 = relative path under home, $2 = reason
  local rel="$1" why="$2"
  # SAFETY NET: a real file whose true location is INSIDE the repository (reached through a folder link)
  # is the repository's own file: moving it would take it out of the repository. Never.
  if [ ! -L "$HOME_DIR/$rel" ]; then
    case "$(realpath_of "$HOME_DIR/$rel")" in
      "$REPO"/*) say "    MANUAL $rel   (this is the repository's own file, reached through a folder link: never moved)"; N_MANUAL=$((N_MANUAL+1)); return 1 ;;
    esac
  fi
  say "    MOVE   $rel   ($why)"
  N_MOVE=$((N_MOVE+1))
  [ "$RUN" = 1 ] || return 0
  mkdir -p "$BACKUP/$(dirname "$rel")" || { say "    FAIL: cannot create $BACKUP"; N_MANUAL=$((N_MANUAL+1)); return 1; }
  if mv "$HOME_DIR/$rel" "$BACKUP/$rel"; then printf '%s\n' "$rel" >> "$BACKUP/MOVED.txt"
  else say "    FAIL: could not move $rel"; N_MANUAL=$((N_MANUAL+1)); fi
}

check_target() {  # $1 = relative path, $2 = repo path it should link to, $3 = file|dir
  local rel="$1" src="$2" kind="$3" t="$HOME_DIR/$1" anc a folded=0
  # a parent folder that is a FILE or a link to somewhere else would break stow (or write through)
  anc="$(dirname "$rel")"
  while [ "$anc" != "." ] && [ "$anc" != "/" ]; do
    a="$HOME_DIR/$anc"
    if [ -L "$a" ]; then
      case "$(realpath_of "$a")" in
        "$REPO"/*) folded=1 ;;   # a folder link into the repository (made by an earlier stow): the file is reached through it
        *) say "    MANUAL $rel   (the folder ~/$anc is a link to somewhere else: stow would write THROUGH it; look at it by hand)"; N_MANUAL=$((N_MANUAL+1)); return ;;
      esac
    elif [ -e "$a" ] && [ ! -d "$a" ]; then
      say "    MANUAL $rel   (~/$anc is a FILE, a folder is needed there)"; N_MANUAL=$((N_MANUAL+1)); return
    fi
    anc="$(dirname "$anc")"
  done
  if [ "$folded" = 1 ]; then
    if [ "$(realpath_of "$t")" = "$(realpath_of "$src")" ]; then N_OK=$((N_OK+1)); return; fi
    say "    MANUAL $rel   (a folder link into the repository leads to a DIFFERENT file than $src: look at it by hand)"; N_MANUAL=$((N_MANUAL+1)); return
  fi
  if [ -L "$t" ]; then
    if link_points_to "$t" "$src"; then N_OK=$((N_OK+1)); return; fi
    move_away "$rel" "a link that points somewhere else"
  elif [ ! -e "$t" ]; then
    N_NEW=$((N_NEW+1))
  elif [ "$kind" = file ]; then
    if [ -d "$t" ]; then say "    MANUAL $rel   (a FOLDER is in the way of a file; not moved automatically)"; N_MANUAL=$((N_MANUAL+1))
    elif cmp -s "$t" "$src" 2>/dev/null; then move_away "$rel" "a real file, identical to the repository's"
    else move_away "$rel" "a real file, DIFFERENT from the repository's"; fi
  else
    if [ -d "$t" ]; then
      move_away "$rel" "a real FOLDER with $(find "$t" -type f 2>/dev/null | wc -l | tr -d ' ') file(s); the whole folder goes to the backup"
    else say "    MANUAL $rel   (a FILE is in the way of a folder; not moved automatically)"; N_MANUAL=$((N_MANUAL+1)); fi
  fi
}

say "stow-prepare: repository $REPO   home $HOME_DIR   mode: $([ "$RUN" = 1 ] && echo RUN || echo 'DRY RUN (nothing is changed; add --run)')"
say "moved files $([ "$RUN" = 1 ] && echo go || echo "would go") to: $BACKUP"

for pkg in $PACKAGES; do
  pdir="$REPO/$pkg"
  if [ ! -d "$pdir" ]; then say "[$pkg] not a folder in the repository: skipped"; N_SKIP=$((N_SKIP+1)); continue; fi
  say "[$pkg]"; PRESENT="$PRESENT $pkg"
  while IFS= read -r f; do
    rel="${f#$pdir/}"
    stow_ignored "$pdir" "$rel" && continue
    case "$rel" in .ssh/*) WANT_SSH=1 ;; esac
    check_target "$rel" "$f" file
  done <<LIST
$(find "$pdir" -type f ! -name .DS_Store ! -name .stow-local-ignore 2>/dev/null | sort)
LIST
done

for pkg in $FOLD_PACKAGES; do
  pdir="$REPO/$pkg"
  if [ ! -d "$pdir" ]; then say "[$pkg] (folder link) not a folder in the repository yet (Syncthing has not delivered it?): skipped"; N_SKIP=$((N_SKIP+1)); continue; fi
  say "[$pkg] (linked as whole folders)"; PRESENT_FOLD="$PRESENT_FOLD $pkg"
  while IFS= read -r d; do
    [ -n "$d" ] || continue
    rel="${d#$pdir/}"
    check_target "$rel" "$d" dir
  done <<LIST
$(find "$pdir" -type f ! -name .DS_Store ! -name .stow-local-ignore -exec dirname {} \; 2>/dev/null | sort -u)
LIST
done

if [ "$WANT_SSH" = 1 ]; then
  if [ -d "$HOME_DIR/.ssh" ]; then
    perm="$(stat -f '%Lp' "$HOME_DIR/.ssh" 2>/dev/null || stat -c '%a' "$HOME_DIR/.ssh" 2>/dev/null)"
    if [ "$perm" = 700 ]; then say "[.ssh] exists with mode 700: fine"
    else say "[.ssh] has mode $perm: $([ "$RUN" = 1 ] && echo 'set to 700' || echo 'would be set to 700')"; [ "$RUN" = 1 ] && chmod 700 "$HOME_DIR/.ssh"; fi
  else
    say "[.ssh] $([ "$RUN" = 1 ] && echo 'created' || echo 'would be created') with mode 700 (ssh refuses looser permissions)"
    [ "$RUN" = 1 ] && mkdir -p "$HOME_DIR/.ssh" && chmod 700 "$HOME_DIR/.ssh"
  fi
fi

say ""
say "SUMMARY: already linked $N_OK, free (stow will create) $N_NEW, $([ "$RUN" = 1 ] && echo moved || echo 'to move') $N_MOVE, needs you (MANUAL) $N_MANUAL, packages skipped $N_SKIP"
if [ "$RUN" = 1 ] && [ "$N_MOVE" -gt 0 ]; then
  say "Moved files are in $BACKUP (list: $BACKUP/MOVED.txt). Put one back with:  mv \"$BACKUP/PATH\" \"$HOME_DIR/PATH\""
fi
if [ "$N_MANUAL" -gt 0 ]; then
  say "STOP: $N_MANUAL item(s) need you. Look at the MANUAL lines above (send them to me), then run this script again."
  exit 1
fi
say ""
say "NEXT (stow itself; the -n commands change nothing):"
[ -n "$PRESENT" ] && say "  stow --no-folding -nv -d \"$REPO\" -t \"$HOME_DIR\"$PRESENT"
[ -n "$PRESENT_FOLD" ] && say "  stow -nv -d \"$REPO\" -t \"$HOME_DIR\"$PRESENT_FOLD"
say "  ...and when they print no CONFLICT, the same commands without -n."
[ "$RUN" = 1 ] || say "(This was a dry run. Add --run to move the conflicts away first.)"
exit 0
