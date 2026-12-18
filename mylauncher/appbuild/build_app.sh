#!/usr/bin/env bash
# build_app.sh - build the portable MyLauncher folder (Step 20.59). Usage:   bash appbuild/build_app.sh  [--no-kit] [--zip] [--out DIR] ...
# It only starts build_app.py with the Python that macOS always has. Read build_app.py (and docs/app.md) to see every step.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py="$(command -v python3 || true)"
[ -n "$py" ] || { echo "STOP: python3 not found (macOS: xcode-select --install)"; exit 2; }
exec "$py" "$here/build_app.py" "$@"
