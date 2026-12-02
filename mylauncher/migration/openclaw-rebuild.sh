#!/usr/bin/env bash
# =============================================================================
# openclaw-rebuild.sh - recreate the per-skill environments of OpenClaw (Step 20.31)
# =============================================================================
# WHAT IT DOES. Reads migration/openclaw-skills.list and, for every skill of
# ~/macOS/claude/skills, creates the .venv (Python) or node_modules (npm) that does not travel
# with the files. Skills already working are left alone ("ok (exists)").
#
# SAFE BY DESIGN
#   * DRY RUN by default: it only prints what it WOULD do. Add --run to do it.
#   * It never deletes or overwrites anything: a broken .venv is reported, not touched.
#   * No sudo, no logins, nothing downloaded except the packages you listed (pip / npm).
#   * Idempotent: running it twice is the same as once.
#
# USAGE
#   bash openclaw-rebuild.sh                   dry run
#   bash openclaw-rebuild.sh --run             do it
#   bash openclaw-rebuild.sh --skills-dir DIR  another skills folder (default ~/macOS/claude/skills)
#   bash openclaw-rebuild.sh --list FILE       another list
# Exit status: 0 = everything ok (or would be), 1 = something failed or is missing.
# Works with the bash 3.2 of macOS. No `set -e`: one skill failing must not stop the others.
# =============================================================================

if [ -z "${BASH_VERSION:-}" ]; then exec /bin/bash "$0" "$@"; fi
set -u
umask 077
HERE="$(cd "$(dirname "$0")" && pwd)"
LIST="${OPENCLAW_SKILLS_LIST:-$HERE/openclaw-skills.list}"
SKILLS_DIR="${SKILLS_DIR:-$HOME/macOS/claude/skills}"
RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    --run) RUN=1; shift ;;
    --list) [ $# -ge 2 ] || { echo "--list needs a file" >&2; exit 2; }; LIST="$2"; shift 2 ;;
    --skills-dir) [ $# -ge 2 ] || { echo "--skills-dir needs a folder" >&2; exit 2; }; SKILLS_DIR="$2"; shift 2 ;;
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done
[ -f "$LIST" ] || { echo "list not found: $LIST" >&2; exit 2; }

OK=0; DONE=0; FAIL=0; MISSING=0; MANUAL=""
say() { printf '%s\n' "$*"; }

find_python() {   # $1 = 3.15  ->  prints the path of that Python, or nothing
  local ver="$1" p prefix=""
  command -v brew >/dev/null 2>&1 && prefix="$(brew --prefix 2>/dev/null)"
  for p in "$prefix/opt/python@$ver/bin/python$ver" "$(command -v "python$ver" 2>/dev/null)"; do
    [ -n "$p" ] && [ -x "$p" ] && { printf '%s' "$p"; return 0; }
  done
  return 1
}

make_venv() {     # $1 dir  $2 python version  $3.. = pip arguments ("-r FILE" or package names)
  local dir="$1" ver="$2" py; shift 2
  if [ -x "$dir/.venv/bin/python" ]; then
    if "$dir/.venv/bin/python" -c 'pass' >/dev/null 2>&1; then say "    ok (exists): .venv works"; OK=$((OK+1)); return; fi
    say "    FAIL: .venv exists but does not start (made on another Mac?). Not touched. Move it away, then run again:  mv \"$dir/.venv\" \"$dir/.venv.broken\""
    FAIL=$((FAIL+1)); return
  fi
  py="$(find_python "$ver")"
  if [ -z "$py" ]; then say "    FAIL: Python $ver not found. Install it:  brew install python@$ver   (it should be in the Brewfile)"; FAIL=$((FAIL+1)); return; fi
  say "    $([ "$RUN" = 1 ] && echo 'running' || echo 'would run'): $py -m venv $dir/.venv"
  say "    $([ "$RUN" = 1 ] && echo 'running' || echo 'would run'): $dir/.venv/bin/python -m pip install $*"
  if [ "$RUN" = 1 ]; then
    if "$py" -m venv "$dir/.venv" && "$dir/.venv/bin/python" -m pip install --disable-pip-version-check --quiet "$@"; then
      say "    done"; DONE=$((DONE+1))
    else say "    FAIL: the install did not finish (see the message above). The folder $dir/.venv may be half made; move it away and run again."; FAIL=$((FAIL+1)); fi
  else DONE=$((DONE+1)); fi
}

say "openclaw-rebuild: skills in $SKILLS_DIR   list: $LIST   mode: $([ "$RUN" = 1 ] && echo RUN || echo 'DRY RUN (nothing is changed; add --run)')"
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in ''|'#'*) continue ;; esac
  set -f; set -- $line; set +f
  kind="$1"; shift
  case "$kind" in
    manual) MANUAL="$MANUAL
  - $*"; continue ;;
    pip|req|npm) ;;
    *) say "[?] unknown kind '$kind' in the list: $line"; FAIL=$((FAIL+1)); continue ;;
  esac
  skill="${1:-}"; [ -n "$skill" ] || { say "[?] line without a skill name: $line"; FAIL=$((FAIL+1)); continue; }
  shift
  dir="$SKILLS_DIR/$skill"
  say "[$kind] $skill"
  if [ ! -d "$dir" ]; then say "    MISSING: folder $dir not found (Syncthing has not delivered the skills yet?)"; MISSING=$((MISSING+1)); continue; fi
  case "$kind" in
    pip) ver="$1"; shift; make_venv "$dir" "$ver" "$@" ;;
    req) ver="$1"; file="${2:-requirements.txt}"
         if [ ! -f "$dir/$file" ]; then say "    FAIL: $dir/$file not found"; FAIL=$((FAIL+1)); else make_venv "$dir" "$ver" -r "$dir/$file"; fi ;;
    npm) if [ ! -f "$dir/package.json" ]; then say "    FAIL: $dir/package.json not found"; FAIL=$((FAIL+1))
         elif [ -d "$dir/node_modules" ]; then say "    ok (exists): node_modules"; OK=$((OK+1))
         elif ! command -v npm >/dev/null 2>&1; then say "    FAIL: npm not found (brew install node)"; FAIL=$((FAIL+1))
         else
           say "    $([ "$RUN" = 1 ] && echo 'running' || echo 'would run'): (cd $dir && npm install --no-audit --no-fund)"
           if [ "$RUN" = 1 ]; then
             if (cd "$dir" && npm install --no-audit --no-fund >/dev/null); then say "    done"; DONE=$((DONE+1)); else say "    FAIL: npm install failed"; FAIL=$((FAIL+1)); fi
           else DONE=$((DONE+1)); fi
         fi ;;
  esac
done < "$LIST"

say ""
say "SUMMARY: already ok $OK, $([ "$RUN" = 1 ] && echo done || echo 'to do') $DONE, failed $FAIL, skill folder missing $MISSING"
[ -n "$MANUAL" ] && { say "BY HAND (the script never does these):$MANUAL"; }
[ "$FAIL" -eq 0 ] && [ "$MISSING" -eq 0 ] && exit 0
exit 1
