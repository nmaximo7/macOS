"""
mypackage.py - make the mylauncher folder travel: adopt your scripts, export a package, import it (Step 20.23).

    ml adopt-scripts [--from ~/macOS/scripts] [--force]     copy your scripts INTO the folder (scripts/) and switch paths.scripts to it
    ml export [FILE] [--without-conf]                        one zip with everything + PORTABLE-CHECKLIST.md
    ml import FILE [--to FOLDER] [--force]                   unpack such a zip safely

WHAT "SELF-CONTAINED" MEANS HERE. Everything the program needs that is NOT personal lives in the folder: code, settings, docs, tests, the Tor compose
file, your helper scripts (after `ml adopt-scripts`). What cannot travel is listed in the checklist that `ml export` writes INTO the zip: the Keychain
secrets (only their NAMES are listed, never a value), the Python environment (.venv: rebuilt by setup.sh), the launch agent, the privacy permissions, the
programs, and the folders of your data (paths in conf/myconfiguration.json -> "paths").

SAFETY RULES (each one has a test):
  * adopt-scripts only COPIES. It never deletes your originals and never overwrites a file already inside scripts/ (unless --force).
  * export leaves out .venv, __pycache__, .git, backups (*.bak), .DS_Store and logs. conf/ goes in (it is YOUR configuration: no secrets live there,
    secrets are in the Keychain) unless you say --without-conf.
  * import refuses a zip with absolute paths, "..", or more than one top folder (a "zip slip" attack writes outside the target), refuses to write into a
    folder that already exists (unless --force) and NEVER touches an existing .venv.
Everything that touches the world (copying, the clock, the zip file) is a plain argument, so the tests use temporary folders.
"""

from __future__ import annotations

import json
import shutil
import time
import zipfile
from pathlib import Path, PurePosixPath

INSTALL_DIR = Path(__file__).resolve().parent.parent
TOP = "mylauncher"  # the one folder inside the zip
SKIP_DIRS = {".venv", "__pycache__", ".git", "node_modules", ".mypy_cache", ".pytest_cache"}
SKIP_SUFFIXES = (".pyc", ".bak", ".log")
SKIP_NAMES = {".DS_Store"}
SCRIPT_PATTERNS = ("*.sh", "*.conf")  # what adopt-scripts copies


class PackageProblem(Exception):
    """An expected problem; the message says what to do."""


# --------------------------------------------------------------------------- #
# adopt-scripts                                                               #
# --------------------------------------------------------------------------- #


def adopt_scripts(source: Path, dest: Path, force: bool = False) -> tuple:
    """Copy *.sh and *.conf from `source` into `dest`. Returns (copied, kept) lists of file names.

    `kept` = files that already exist in `dest` and were NOT overwritten (the shipped scripts/searx.sh is newer than the one in your old folder)."""
    source, dest = Path(source).expanduser(), Path(dest)
    if not source.is_dir():
        raise PackageProblem(f"{source} is not a folder. Say where your scripts are:  ml adopt-scripts --from FOLDER")
    if source.resolve() == dest.resolve():
        raise PackageProblem("the scripts are already in that folder")
    dest.mkdir(parents=True, exist_ok=True)
    copied, kept = [], []
    for pattern in SCRIPT_PATTERNS:
        for file in sorted(source.glob(pattern)):
            if not file.is_file():
                continue
            target = dest / file.name
            if target.exists() and not force:
                kept.append(file.name)
                continue
            shutil.copy2(file, target)  # copy2 keeps the modification time and the "executable" bit
            copied.append(file.name)
    return copied, kept


def switch_scripts_setting(conf_path: Path, value: str = "{mylauncher}/scripts") -> bool:
    """Set paths.scripts in conf/myconfiguration.json (a .bak is kept). True when something changed. The rest of the file is rewritten as it was."""
    conf_path = Path(conf_path)
    data = json.loads(conf_path.read_text(encoding="utf-8"))
    section = data.setdefault("paths", {})
    if section.get("scripts") == value:
        return False
    shutil.copy2(conf_path, conf_path.with_suffix(".json.bak"))
    section["scripts"] = value
    conf_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True


# --------------------------------------------------------------------------- #
# export                                                                      #
# --------------------------------------------------------------------------- #


def wanted(relative: PurePosixPath, include_conf: bool) -> bool:
    """Should this file (path relative to the project folder) go into the package?"""
    parts = relative.parts
    if any(p in SKIP_DIRS for p in parts[:-1]) or relative.name in SKIP_NAMES or relative.name.endswith(SKIP_SUFFIXES):
        return False
    if parts and parts[0] == "conf" and not include_conf:
        return False
    return True


def checklist(version: str, secret_names, path_values: dict, include_conf: bool, stamp: str) -> str:
    """PORTABLE-CHECKLIST.md: what to do on the new Mac. Contains NAMES only (of secrets, of paths), never a value."""
    secrets = "\n".join(f"  * `ml secret-set {n}`" for n in secret_names) or "  * (none listed: `ml secret` shows yours)"
    paths = "\n".join(f"  * `{k}` = `{v}`" for k, v in sorted(path_values.items())) or "  * (the section is empty)"
    return f"""# PORTABLE-CHECKLIST.md — moving mylauncher to another Mac

Made by `ml export` on {stamp} (mylauncher {version}). {'Your conf/ is included.' if include_conf else 'conf/ was LEFT OUT: the new Mac starts from defaults/ (run merge_conf.py).'}

## 1. Unpack and rebuild (no `ml` exists yet on a new Mac, so by hand)
```
cd ~/macOS            # or any folder you like: nothing depends on the location
unzip ~/Downloads/mylauncher-export-*.zip
cd mylauncher && bash setup.sh        # builds .venv, installs the libraries, the login agent, runs the checks
.venv/bin/python merge_conf.py        # only needed if you left conf/ out
```
## 2. Things that do NOT travel (by design) and how to recreate them
**Keychain secrets** (names only; the values were never in the package):
{secrets}

**Data folders** (`conf/myconfiguration.json` -> `paths`): edit the block once if the folders are elsewhere on the new Mac:
{paths}

**Also:** `.venv` (rebuilt by setup.sh), the launch agent (`mlauto install`), the privacy permissions (Accessibility, Input Monitoring: System Settings), the
programs (`brew install --cask zen-browser ghostty nikitabobko/tap/aerospace keepassxc docker google-chrome`), the Chrome profile of the YouTube tool (sign in again).

## 3. Check
`ml doctor` lists what is missing; `ml about` shows the version and a fingerprint of the files.
"""


def export_package(root: Path, out: Path, *, include_conf: bool = True, secret_names=(), path_values=None, version: str = "?", now=None) -> int:
    """Write the zip. Returns the number of files packed (the checklist included)."""
    root, out = Path(root), Path(out)
    stamp = now or time.strftime("%Y-%m-%d %H:%M")
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and wanted(PurePosixPath(p.relative_to(root).as_posix()), include_conf)]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as bundle:
        for file in files:
            if file.resolve() == out.resolve():  # never pack the zip into itself
                continue
            bundle.write(file, f"{TOP}/{file.relative_to(root).as_posix()}")
        bundle.writestr(f"{TOP}/PORTABLE-CHECKLIST.md", checklist(version, list(secret_names), dict(path_values or {}), include_conf, stamp))
    return len(files) + 1


# --------------------------------------------------------------------------- #
# import                                                                      #
# --------------------------------------------------------------------------- #


def check_members(names) -> str:
    """Validate the names inside a zip; returns its single top folder. PackageProblem for anything suspicious (zip slip)."""
    tops = set()
    for name in names:
        pure = PurePosixPath(name)
        if pure.is_absolute() or ".." in pure.parts or name.startswith(("/", "\\")) or "\\" in name:
            raise PackageProblem(f"the zip contains an unsafe path ({name!r}): refusing to unpack it")
        if pure.parts:
            tops.add(pure.parts[0])
    if len(tops) != 1:
        raise PackageProblem("the zip must contain exactly ONE top folder (a mylauncher package made by `ml export`)")
    return tops.pop()


def import_package(zip_path: Path, dest_parent: Path, force: bool = False) -> tuple:
    """Unpack into dest_parent/<top folder>. Returns (folder, number of files). Never overwrites an existing folder unless force; never touches .venv."""
    zip_path, dest_parent = Path(zip_path).expanduser(), Path(dest_parent).expanduser()
    try:
        bundle = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise PackageProblem(f"cannot open {zip_path}: {exc}") from None
    with bundle:
        names = [n for n in bundle.namelist() if not n.endswith("/")]
        top = check_members(bundle.namelist())
        target = dest_parent / top
        if target.exists() and not force:
            raise PackageProblem(f"{target} already exists. Choose another folder (--to) or add --force to write over the files (your .venv is never touched).")
        for name in names:
            relative = PurePosixPath(name).relative_to(top)
            if ".venv" in relative.parts:
                continue
            out = target / relative.as_posix()
            out.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(name) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
    return target, len(names)
