"""
mypaths.py - the two placeholders that make the folder portable: {mylauncher} and {paths.NAME} (Step 20.23).

THE PROBLEM. Settings used to contain absolute paths written for ONE Mac: "~/macOS/scripts", "~/macOS/Espanso/...", "~/macOS/mylauncher/cli/ml".
Copy the folder to another Mac (or put it elsewhere) and every one of them breaks.

THE SOLUTION, in two parts.
  1. {mylauncher} is the folder that holds cli/, app/ and conf/ (found from this file's own location). It never needs to be written down.
  2. The section "paths" of conf/myconfiguration.json NAMES the folders that live OUTSIDE the project (your data):

         "paths": {"macos": "~/macOS",
                   "scripts": "{mylauncher}/scripts",
                   "espanso": "{paths.macos}/Espanso/Library/Application Support", ...}

     and any other setting, command or edit path may say  {paths.espanso}  instead of a long literal path. Moving to a new Mac then means editing
     ONE block (usually only "macos"), not forty strings.

HOW IT WORKS (read top to bottom):
  resolve(section)      turns the raw "paths" section into a dict of finished paths. A value may mention {mylauncher} and OTHER names
                        ({paths.macos}); resolving repeats until nothing is left to replace, and a name that (directly or through others) mentions
                        itself is reported as a cycle instead of looping forever.
  expand(text, paths)   replaces the placeholders inside ONE string; an unknown name raises ConfigError that says which one and lists the known ones.
  expand_tree(data, paths)   walks a whole JSON structure (dicts, lists, strings) and expands every string. Keys are never touched, numbers are never
                        touched. `mylauncher=False` leaves {mylauncher} alone (the command lists keep it, expanded only when a row is built, so the
                        subtitle of a row stays short).

A path set to "" (empty) is allowed and means "not used on this Mac".
"""

from __future__ import annotations

import re
from pathlib import Path

from mytypes import ConfigError

INSTALL_DIR = Path(__file__).resolve().parent.parent  # cli/mypaths.py -> cli/ -> the project folder
NAME = r"[A-Za-z_][A-Za-z0-9_]*"
PATHS_REF = re.compile(r"\{paths\.(" + NAME + r")\}")


def expand(text: str, paths: dict, *, mylauncher: bool = True, root: Path = INSTALL_DIR, where: str = "") -> str:
    """Replace {paths.NAME} (and, when `mylauncher` is true, {mylauncher}) in one string. `where` names the setting for the error message."""

    def one(match):
        """Replace one `{paths.NAME}` found in a text (callback of re.sub inside `expand`).

        Args:
            match: the regular-expression match; group 1 is NAME.

        Returns:
            The finished path of NAME.

        Raises:
            ConfigError: NAME is not in the section "paths"; the message lists the known names and says where it was used.
        """
        name = match.group(1)
        if name not in paths:
            known = ", ".join(sorted(paths)) or "(none: the section \"paths\" is empty)"
            raise ConfigError(f'{where or "a setting"} mentions {{paths.{name}}} but "paths" has no "{name}". Known names: {known}')
        return paths[name]

    text = PATHS_REF.sub(one, text)
    return text.replace("{mylauncher}", str(root)) if mylauncher else text


def resolve(section, root: Path = INSTALL_DIR) -> dict:
    """The raw section -> {name: finished path}. Raises ConfigError for a wrong type, a bad name, an unknown reference or a cycle."""
    if not isinstance(section, dict):
        raise ConfigError('setting "paths" must be an object like {"macos": "~/macOS"}')
    for name, value in section.items():
        if not re.fullmatch(NAME, str(name)):
            raise ConfigError(f'"paths.{name}": a name may use letters, digits and _ and must not start with a digit')
        if not isinstance(value, str):
            raise ConfigError(f'setting "paths.{name}" must be text (a path), not {type(value).__name__}')
    done: dict = {}
    pending = dict(section)
    # Each round resolves every name whose references are all resolved already. If a round resolves nothing, what is left is a cycle (or an
    # unknown reference): either way no later round can help, so we stop instead of looping.
    while pending:
        progress = False
        for name, value in list(pending.items()):
            refs = set(PATHS_REF.findall(value))
            if all(ref in done for ref in refs):
                done[name] = str(Path(expand(value, done, root=root, where=f'"paths.{name}"')).expanduser()) if value else ""
                del pending[name]
                progress = True
        if not progress:
            unknown = sorted({r for v in pending.values() for r in PATHS_REF.findall(v) if r not in section})
            if unknown:
                raise ConfigError(f'"paths" mentions {{paths.{unknown[0]}}} but has no "{unknown[0]}"')
            raise ConfigError('"paths" has a cycle: ' + ", ".join(sorted(pending)) + " refer to each other")
    return done


def expand_tree(data, paths: dict, *, mylauncher: bool = True, root: Path = INSTALL_DIR, where: str = "", skip=()):
    """A copy of `data` (JSON structure) with the placeholders expanded in every string value. `skip` = top-level keys left alone (e.g. "paths")."""
    if isinstance(data, str):
        return expand(data, paths, mylauncher=mylauncher, root=root, where=where)
    if isinstance(data, list):
        return [expand_tree(v, paths, mylauncher=mylauncher, root=root, where=f"{where}[{i}]") for i, v in enumerate(data)]
    if isinstance(data, dict):
        return {k: (v if k in skip else expand_tree(v, paths, mylauncher=mylauncher, root=root, where=f"{where}.{k}" if where else str(k))) for k, v in data.items()}
    return data
