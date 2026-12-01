#!/usr/bin/env bash
# =============================================================================
# after-brew.sh - install what a Brewfile cannot hold (Step 20.26)
# =============================================================================
#
# WHY IT EXISTS. `brew bundle` installs programs and apps. It cannot install a Python tool made
# with `uv` (mflux), it cannot download Ollama models (50 GB), and OpenClaw has its own installer.
# The list of those things lives in migration/after-brew.list (one line each). This script reads it.
#
# SAFE BY DEFAULT.
#   * Without --run it only PRINTS what it would do ("dry run"). Nothing is installed.
#   * It is IDEMPOTENT: it asks "is it already there?" first and skips what is installed, so you can
#     run it twice, or again after an interruption.
#   * Ollama models are big: it adds up the missing ones and REFUSES to start when the free disk space
#     is smaller than that + 10 GB (override: --ignore-space).
#   * It never runs an installer found on the internet (no `curl | bash`): "manual" lines are only printed.
#   * No sudo. It asks no questions.
#
# USAGE
#   bash after-brew.sh                 look: what is missing, how much disk it needs
#   bash after-brew.sh --run           do it
#   bash after-brew.sh --list FILE     use another list
#   bash after-brew.sh --ignore-space  skip the disk-space check
#
# Works with the bash 3.2 of macOS. No `set -e`: one failed download must not stop the others.
# =============================================================================

if [ -z "${BASH_VERSION:-}" ]; then exec /bin/bash "$0" "$@"; fi
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
LIST="${AFTER_BREW_LIST:-$HERE/after-brew.list}"
RUN=0
IGNORE_SPACE=0

while [ $# -gt 0 ]; do
  case "$1" in
    --run) RUN=1; shift ;;
    --ignore-space) IGNORE_SPACE=1; shift ;;
    --list) [ $# -ge 2 ] || { echo "--list needs a file" >&2; exit 2; }; LIST="$2"; shift 2 ;;
    -h|--help) sed -n '2,32p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
done
[ -f "$LIST" ] || { echo "list not found: $LIST" >&2; exit 2; }

have() { command -v "$1" >/dev/null 2>&1; }
[ "$RUN" = 1 ] && echo "MODE: --run (it will install)" || echo "MODE: dry run (nothing is installed; add --run to do it)"

todo_ollama=""     # lines "model gb" still to download
need_gb=0
manual_items=""
failed=0

# ---- pass 1: read the list, decide what is missing -------------------------------------
while IFS= read -r raw; do
  line="${raw%%#*}"                         # drop the comment
  set -- $line                              # split into words (empty line -> no words)
  [ $# -ge 1 ] || continue
  kind="$1"; shift
  case "$kind" in
    uv-tool)
      name="${1:-}"
      if ! have uv; then echo "uv-tool $name: SKIPPED, 'uv' is not installed (it is in the Brewfile: run brew bundle first)"; failed=$((failed+1)); continue; fi
      if uv tool list 2>/dev/null | grep -q "^$name "; then echo "uv-tool $name: already installed"
      elif [ "$RUN" = 1 ]; then
        echo "uv-tool $name: installing ..."
        uv tool install "$name" || { echo "uv-tool $name: FAILED"; failed=$((failed+1)); }
      else echo "uv-tool $name: would run  uv tool install $name"; fi ;;
    ollama)
      model="${1:-}"; gb="${2:-0}"
      if ! have ollama; then echo "ollama $model: SKIPPED, the 'ollama' command is missing (install the Ollama app: brew bundle, then open it once)"; failed=$((failed+1)); continue; fi
      if ! ollama list >/dev/null 2>&1; then echo "ollama $model: SKIPPED, Ollama is not running. Open it ( open -a Ollama ), wait 10 seconds, run this again."; failed=$((failed+1)); continue; fi
      if ollama list 2>/dev/null | awk 'NR>1 {print $1}' | grep -qx "$model"; then echo "ollama $model: already downloaded"
      else todo_ollama="$todo_ollama$model $gb
"; need_gb=$((need_gb + gb)); echo "ollama $model: missing (about $gb GB)"; fi ;;
    manual)
      manual_items="$manual_items$*
" ;;
    *) echo "WARNING: unknown kind '$kind' in the list (ignored)" ;;
  esac
done < "$LIST"

# ---- pass 2: the Ollama downloads (space check first) ----------------------------------------
if [ -n "$todo_ollama" ]; then
  free_gb="$(df -Pk "$HOME" 2>/dev/null | awk 'NR==2 {printf "%d", $4/1024/1024}')"
  free_gb="${free_gb:-0}"
  echo "Ollama: about $need_gb GB to download; free disk space: $free_gb GB"
  if [ "$IGNORE_SPACE" = 0 ] && [ "$free_gb" -lt $((need_gb + 10)) ]; then
    echo "Ollama: NOT ENOUGH SPACE (needs $need_gb GB + 10 GB spare). Free some space or use --ignore-space."
    failed=$((failed+1))
  elif [ "$RUN" = 1 ]; then
    printf '%s' "$todo_ollama" | while read -r model gb; do
      [ -n "$model" ] || continue
      echo "ollama pull $model ..."
      ollama pull "$model" || echo "ollama $model: FAILED (run again: it resumes)"
    done
  else
    printf '%s' "$todo_ollama" | while read -r model gb; do [ -n "$model" ] && echo "would run  ollama pull $model"; done
  fi
fi

# ---- the things only you can do ----------------------------------------------------------------
if [ -n "$manual_items" ]; then
  echo
  echo "BY HAND (the script cannot do these):"
  n=0
  printf '%s' "$manual_items" | while IFS= read -r item; do [ -n "$item" ] || continue; n=$((n+1)); echo "  [ ] $item"; done
fi
echo
[ "$failed" = 0 ] && echo "done." || echo "done, with $failed problem(s) above."
exit 0
