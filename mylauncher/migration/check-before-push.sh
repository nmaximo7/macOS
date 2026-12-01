#!/usr/bin/env bash
# =============================================================================
# check-before-push.sh - look for files that must never be published (Step 20.28)
# =============================================================================
#
# WHY IT EXISTS. On 2026-12-01 a folder with a Facebook browser profile (cookies, login sessions)
# was committed to the PUBLIC repository by `git add -A`. The .gitignore only protected the top
# level, and the folder was inside an allowed one (myPython/). Nobody noticed because the list
# of changes was long. This script is the second lock: it READS the files that are about to be
# (or have been) committed and shouts when one looks private. Run it before every push.
#
# WHAT IT CHECKS (three sets of files)
#   1. the files staged for the next commit            (git diff --cached)
#   2. the files of the commits that are NOT PUSHED yet (every commit, one by one: a file added in
#      one commit and deleted in the next is still inside the history that a push would publish)
#   3. with --all-tracked: every file git tracks right now
#
# WHAT MAKES A FILE SUSPICIOUS
#   * its NAME: browser profiles (Cookies, Login Data, Local Storage, IndexedDB, *-browser-profile/...),
#     key and vault files (*.kdbx, *.pem, id_ed25519, .env, secrets.env, .git-credentials ...), shell
#     histories, databases (*.sqlite, *.db), Time Machine data;
#   * its SIZE: more than 5 MB;
#   * its CONTENT (only small text files): a private key header, an AWS / GitHub / Slack / OpenAI-style
#     token. The script reports the FILE and the LINE NUMBER, never the text of the line.
#
# SAFE: it only reads. It never changes the repository, never fetches, never asks anything.
# Exit status: 0 = nothing suspicious, 1 = STOP (do not push), 2 = usage problem / not a repository.
#
# USAGE
#   bash check-before-push.sh                  check the repository ~/macOS
#   bash check-before-push.sh --repo DIR       another repository
#   bash check-before-push.sh --all-tracked    also look at everything already tracked
#   bash check-before-push.sh --quiet          print only the final line
#
# Works with the bash 3.2 of macOS. No `set -e`: a failing check must not hide the others.
# =============================================================================

if [ -z "${BASH_VERSION:-}" ]; then exec /bin/bash "$0" "$@"; fi
set -u
VERSION="1.0.0"
REPO="${DOTFILES:-$HOME/macOS}"
ALL=0
QUIET=0
MAX_MB=5

while [ $# -gt 0 ]; do
  case "$1" in
    --repo) [ $# -ge 2 ] || { echo "--repo needs a folder" >&2; exit 2; }; REPO="$2"; shift 2 ;;
    --all-tracked) ALL=1; shift ;;
    --quiet) QUIET=1; shift ;;
    -h|--help) sed -n '2,36p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done

git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1 || { echo "$REPO is not a git repository" >&2; exit 2; }
g() { git -c core.quotepath=false -C "$REPO" "$@"; }   # quotepath=false: print accents as they are
say() { [ "$QUIET" = 1 ] || printf '%s\n' "$*"; }

# ---- the name rules: "extended regular expression|reason" (matched against the path, ignoring case) ----
RULES='(^|/)[^/]*(browser|chrome|chromium|firefox|zen)[-_ ]?profile[^/]*/|browser profile folder
(^|/)(Cookies|Cookies-journal|Login Data|Login Data-journal|Web Data|Network Persistent State|TransportSecurity|Affiliation Database)$|browser data (cookies / logins)
/(Local Storage|Session Storage|IndexedDB|Sync Data|Extension State|Extension Rules|Extension Scripts|shared_proto_db|Site Characteristics Database|Service Worker)/|browser data (site storage)
(^|/)Default/Preferences$|browser profile settings
(^|/)Local State$|browser profile settings
\.(kdbx|kdb|pem|p12|pfx|keystore|jks|ovpn|asc|gpg)$|key / vault / certificate file
(^|/)id_(rsa|dsa|ecdsa|ed25519)$|SSH private key
(^|/)\.env$|environment file with secrets
(^|/)\.env\.[^/]+$|environment file with secrets
(^|/)secrets?\.(env|json|ya?ml|txt)$|secrets file
(^|/)\.(git-credentials|netrc|npmrc|pypirc)$|stored credentials
(^|/)credentials(\.json)?$|credentials file
(^|/)\.(zsh_history|bash_history|python_history|lesshst|viminfo|zsh_sessions)(/|$)|shell or editor history
\.(sqlite3?|db)$|database file (can hold private data)
\.sparsebundle(/|$)|Time Machine / disk image
Backups\.backupdb|Time Machine data'
ALLOWED='(^|/)\.env\.(example|sample|template)$'
CONTENT='-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{32,}|AIza[0-9A-Za-z_-]{35}'

TMP="$(mktemp -d "${TMPDIR:-/tmp}/cbp.XXXXXX")" || exit 2
trap 'rm -rf "$TMP"' EXIT
FILES="$TMP/files"      # lines: "set|path"
FOUND="$TMP/found"      # lines: "path|reason"
: > "$FILES"; : > "$FOUND"

# ---- 1. staged ----
g diff --cached --name-only --diff-filter=ACMR 2>/dev/null | while IFS= read -r f; do printf '1|%s\n' "$f"; done >> "$FILES"
n1="$(grep -c '^1|' "$FILES")"
say "check-before-push $VERSION in $REPO"
say "[1] files staged for the next commit: $n1"

# ---- 2. unpushed commits ----
up="$(g rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null)"
if [ -n "$up" ]; then
  g log --format= --name-only --diff-filter=ACMR "$up..HEAD" 2>/dev/null | grep -v '^$' | while IFS= read -r f; do printf '2|%s\n' "$f"; done >> "$FILES"
  n2="$(grep -c '^2|' "$FILES")"
  say "[2] files touched by commits NOT pushed yet ($up..HEAD): $n2"
else
  say "[2] no upstream branch is configured, so the unpushed commits cannot be listed (use --all-tracked)"
fi

# ---- 3. everything tracked ----
if [ "$ALL" = 1 ]; then
  g ls-files 2>/dev/null | while IFS= read -r f; do printf '3|%s\n' "$f"; done >> "$FILES"
  say "[3] every tracked file: $(grep -c '^3|' "$FILES")"
fi

# ---- the checks, once per distinct path ----
cut -d'|' -f2- "$FILES" | sort -u > "$TMP/paths"
while IFS= read -r path; do
  [ -n "$path" ] || continue
  if ! printf '%s\n' "$path" | grep -Eiq -e "$ALLOWED"; then
    printf '%s\n' "$RULES" | while IFS= read -r rule; do
      rx="${rule%|*}"; why="${rule##*|}"
      if printf '%s\n' "$path" | grep -Eiq -e "$rx"; then printf '%s|%s\n' "$path" "$why"; break; fi
    done >> "$FOUND"
  fi
  full="$REPO/$path"
  if [ -f "$full" ]; then
    size="$(wc -c < "$full" | tr -d ' ')"
    if [ "${size:-0}" -gt $((MAX_MB * 1024 * 1024)) ]; then printf '%s|bigger than %s MB (%s bytes)\n' "$path" "$MAX_MB" "$size" >> "$FOUND"; fi
    if [ "${size:-0}" -le 1048576 ] && grep -Iq . "$full" 2>/dev/null; then
      lines="$(grep -InE -e "$CONTENT" "$full" 2>/dev/null | cut -d: -f1 | head -3 | tr '\n' ',' | sed 's/,$//')"
      [ -n "$lines" ] && printf '%s|looks like a secret key or token (line %s: text not shown)\n' "$path" "$lines" >> "$FOUND"
    fi
  fi
done < "$TMP/paths"

sort -u "$FOUND" -o "$FOUND"
count="$(grep -c . "$FOUND")"
if [ "$count" -eq 0 ]; then
  echo "RESULT: OK - nothing suspicious in the files checked. (A quick check by name, size and content: not a guarantee. Still read  git status  before you commit.)"
  exit 0
fi
if [ "$QUIET" != 1 ]; then
  echo
  echo "SUSPICIOUS FILES ($count):"
  head -25 "$FOUND" | while IFS='|' read -r p why; do printf '  STOP  %s   (%s)\n' "$p" "$why"; done
  [ "$count" -gt 25 ] && echo "  ... and $((count - 25)) more"
  echo
  echo "Folders involved (files per folder):"
  cut -d'|' -f1 "$FOUND" | awk -F/ '{ if (NF > 2) print $1 "/" $2 "/"; else if (NF > 1) print $1 "/"; else print $0 }' | sort | uniq -c | sort -rn | head -10 | sed 's/^/  /'
  echo
fi
echo "RESULT: STOP - $count suspicious file(s). Do NOT push. See docs/migration.md, step B9.1."
exit 1
