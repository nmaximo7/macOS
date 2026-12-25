#!/usr/bin/env python3
"""merge_conf.py - bring YOUR conf/ files up to date after unzipping a new version (your settings are never overwritten).

    cd ~/macOS/mylauncher && .venv/bin/python merge_conf.py          (add --dry-run to only look)

What it does, with the files of defaults/ (the configuration that ships with this version):
  * myconfiguration.json: adds every setting / section / command that you do not have yet; a backup (.bak) is made first;
  * prompts.json: adds the prompts you do not have;
  * favorites.json: copied if you have none; otherwise the favorites you do not have yet (by name) are added at the end, yours are never touched;
  * feeds.json, opening_prayers.md, closing_prayers.md, shortcuts.json, obsidian.json: copied if you have none (they are yours to edit, never overwritten);
  * UPDATES (listed in UPDATE below) take the new value even if you have an old one: they are settings whose old default was
    replaced on purpose in this version (the image size and quality, the picture description prompt, the number of prayer pictures, the myollama answer file).
  * PORTABLE PATHS (Step 20.23): the literal paths of this Mac ("~/macOS/scripts", "~/macOS/Espanso/...", "~/macOS/mylauncher/cli/ml") are REWRITTEN to the
    placeholders {paths.NAME} / {mylauncher} (see cli/mypaths.py) in myconfiguration.json, favorites.json, docker.json, execute.json and edit.json. Same meaning
    on this Mac, but the folder can now move. Backups (.bak) are made, running it twice changes nothing, --dry-run shows what would change.
Anything else you changed stays as you left it.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPDATE = {  # (file, path of keys) -> take the shipped value
    ("myconfiguration.json", ("gospel", "sources")),  # the list now has Vatican News, Word of the Day
    ("myconfiguration.json", ("post", "remote_post_dir")),  # now content/prayer
    ("myconfiguration.json", ("create_image", "mflux_command")),
    ("myconfiguration.json", ("create_image", "mflux_args")),
    ("myconfiguration.json", ("create_image", "crop_size")),
    ("myconfiguration.json", ("create_image", "timeout_seconds")),
    ("myconfiguration.json", ("gospel", "image_count")),  # Step 20.58: two pictures (was three)
    ("myconfiguration.json", ("myollama", "response")),  # Step 20.58/20.65: the answer goes to the shared document (Temporal/document.md)
    ("myconfiguration.json", ("myollama", "document")),  # Step 20.65: the shared document is Temporal/document.md (Obsidian opens .md, not .txt)
    ("myconfiguration.json", ("create_image", "folder")),  # Step 20.65: the pictures are saved in Temporal/images (Obsidian shows them)
    ("prompts.json", ("caption_image",)),
    ("prompts.json", ("gospel_image",)),  # now answers NAME: and PROMPT:
}


def merge(mine, new, file, path=(), log=None):
    """Add what `mine` lacks; apply UPDATE. Returns True when something changed."""
    changed = False
    for key, value in new.items():
        here = path + (key,)
        if key not in mine:
            mine[key] = value
            log.append(f"  + {'.'.join(here)}")
            changed = True
        elif (file, here) in UPDATE and mine[key] != value:
            mine[key] = value
            log.append(f"  ~ {'.'.join(here)} (new value)")
            changed = True
        elif isinstance(value, dict) and isinstance(mine[key], dict):
            changed |= merge(mine[key], value, file, here, log)
    return changed


# ---- Step 20.23: literal paths -> placeholders -------------------------------------------------------------------------------------------------
# ORDER MATTERS: the specific paths come first, "~/macOS" alone last, otherwise "~/macOS/scripts" would become "{paths.macos}/scripts" and never match
# {paths.scripts}. Each pair is (old text, new text); the old text is looked for as it is written and also with your home folder spelled out.
PATH_REWRITES = (
    ("~/macOS/KeePassXC/Documents/Passwords/passwords.kdbx", "{paths.keepassxc_database}"),
    ("~/macOS/Espanso/Library/Application Support", "{paths.espanso}"),
    ("~/macOS/claude/skills/daily-gospel/assets", "{paths.prayer_assets}"),
    ("~/macOS/claude/skills", "{paths.skills}"),
    ("~/macOS/myPython/.venv/bin/mflux-generate-flux2", "{paths.mflux}"),
    ("~/macOS/scripts", "{paths.scripts}"),
    ("~/macOS/mylauncher", "{mylauncher}"),
    ("~/macOS", "{paths.macos}"),
)


def rewrite_text(text: str) -> str:
    """One string: the literal paths become placeholders. Strings that already use placeholders are left as they are (so running it twice is harmless)."""
    home = str(Path.home())
    text = text.replace(home + "/macOS", "~/macOS")
    for old, new in PATH_REWRITES:
        text = text.replace(old, new)
    return text


def rewrite_tree(data, log: list, where: str = "", skip=()):
    """A copy of the JSON structure with rewrite_text applied to every string value (keys and the top-level keys in `skip` are left alone)."""
    if isinstance(data, str):
        new = rewrite_text(data)
        if new != data:
            log.append(f"  ~ {where}: {data}  ->  {new}")
        return new
    if isinstance(data, list):
        return [rewrite_tree(v, log, f"{where}[{i}]") for i, v in enumerate(data)]
    if isinstance(data, dict):
        return {k: (v if k in skip else rewrite_tree(v, log, f"{where}.{k}" if where else str(k))) for k, v in data.items()}
    return data


def migrate_file(path: Path, dry: bool, skip=()) -> None:
    """Rewrite one conf file (if it exists) and report. A backup is kept before anything is written."""
    if not path.exists():
        return
    mine = json.loads(path.read_text(encoding="utf-8"))
    log: list = []
    new = rewrite_tree(mine, log, skip=skip)
    print(f"{path.name} (portable paths): " + ("already portable" if not log else f"{len(log)} path(s) rewritten"))
    print("\n".join(log))
    if log and not dry:
        shutil.copy2(path, path.with_suffix(".json.bak"))
        path.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def keep_scripts_where_they_are(path: Path, dry: bool) -> None:
    """paths.scripts ships as {mylauncher}/scripts. If YOUR scripts are still in ~/macOS/scripts (nothing was adopted yet), pointing there would break every
    entry that uses {paths.scripts}, so it is set to the old place until you run `ml adopt-scripts` (which copies them in and switches it back)."""
    if not path.exists():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    section = data.get("paths")
    if not isinstance(section, dict) or section.get("scripts") != "{mylauncher}/scripts":
        return
    inside = HERE / "scripts"
    needed = [n for n in ("help.sh", "maintain-mac.sh") if (Path.home() / "macOS" / "scripts" / n).exists()]
    if all((inside / n).exists() for n in needed):
        return
    print('myconfiguration.json: paths.scripts = "{paths.macos}/scripts" for now (your scripts are not inside the folder yet: run  ml adopt-scripts)')
    if not dry:
        section["scripts"] = "{paths.macos}/scripts"
        shutil.copy2(path, path.with_suffix(".json.bak"))
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def favorite_name(entry) -> str:
    """The name of a favorite: "name" if given, else the words of the description before the first comma (the same rule as the launcher)."""
    return (entry.get("name") or str(entry.get("description", "")).split(",")[0]).strip().lower()


# Step 20.20: the keepassxc favorite of Step 20.19 ran KeePassXC directly. It is replaced by the new one (`ml unlock keepassxc`, which reads the
# pair app + key of conf/myconfiguration.json) ONLY when your entry still has EXACTLY that old shipped command: an entry you edited is never touched.
# Step 20.21: `docker searx start` now also opens Zen at the SearXNG page; same rule (only an entry with exactly the old shipped command is replaced).
OLD_SHIPPED = {"keepassxc": ("bash ~/macOS/mylauncher/cli/ml secret keypasswd | /Applications/KeePassXC.app/Contents/MacOS/keepassxc --pw-stdin "
                             "/Users/nmaximo7/macOS/KeePassXC/Documents/Passwords/passwords.kdbx >/dev/null 2>&1 &",),
               "searx start": ("bash ~/macOS/scripts/searx.sh start",)}


# Step 20.46: prayer_website and prayer_facebook moved into the launcher word `prayer` (prayer website / prayer facebook). The old rows are REMOVED from
# your favorites.json only when they still have EXACTLY the old shipped command (a row you edited stays); nothing else is ever removed.
# (compared by the END of the command, so the path in front - {mylauncher}, ~/macOS/mylauncher or the full path - does not matter)
RETIRED = {"prayer_website": "cli/ml daily-gospel-post", "prayer_facebook": "cli/ml daily-gospel-facebook"}


# Step 20.48: a shipped command that was WRONG is replaced in your row only when it is still exactly the old shipped text (the Antigravity app is called Gemini.app).
CORRECTED = {"antigravity": ("open -a Antigravity", "open -a Gemini")}


def merge_favorites(mine: list, new: list, log: list) -> bool:
    """Add the favorites of the new version that YOU do not have (by name). Yours are never changed or reordered; only the RETIRED ones, untouched, go."""
    changed = False
    for entry in list(mine):
        if isinstance(entry, dict) and favorite_name(entry) in RETIRED and str(entry.get("command", "")).strip().endswith(RETIRED[favorite_name(entry)]):
            mine.remove(entry)
            log.append(f"  - favorite {favorite_name(entry)} (now the launcher word `prayer`: type  prayer )")
            changed = True
    # Step 20.47: a shipped favorite marked "direct": true (type `bankinter`, not `favorites bankinter`) gets the same mark in YOUR row when it has no
    # "direct" key at all. Only that one key is added; if you wrote "direct": false it stays false.
    for entry in mine:
        old, fixed = CORRECTED.get(favorite_name(entry) if isinstance(entry, dict) else "", (None, None))
        if old and str(entry.get("command", "")).strip() == old:
            entry["command"] = fixed
            log.append(f"  ~ favorite {favorite_name(entry)}: command corrected to  {fixed}")
            changed = True
    shipped_direct = {favorite_name(n) for n in new if isinstance(n, dict) and n.get("direct") is True}
    for entry in mine:
        if isinstance(entry, dict) and favorite_name(entry) in shipped_direct and "direct" not in entry:
            entry["direct"] = True
            log.append(f"  ~ favorite {favorite_name(entry)}: now also a word of its own (\"direct\": true)")
            changed = True
    have = {favorite_name(e) for e in mine if isinstance(e, dict)}
    for position, entry in enumerate(mine):
        if isinstance(entry, dict) and entry.get("command") in OLD_SHIPPED.get(favorite_name(entry), ()):
            replacement = next((n for n in new if favorite_name(n) == favorite_name(entry)), None)
            if replacement:
                mine[position] = replacement
                log.append(f"  ~ favorite {favorite_name(entry)} (the old shipped command is replaced)")
                changed = True
    for entry in new:
        if favorite_name(entry) not in have:
            mine.append(entry)
            log.append(f"  + favorite {favorite_name(entry)}")
            changed = True
    return changed


def main(argv) -> int:
    """Command line of merge_conf.py: bring the settings of your conf/ up to date with defaults/ without losing your changes.

    Args:
        argv: the arguments; `--dry-run` shows what would change and writes nothing.

    Returns:
        0 on success.

    Side effects:
        For myconfiguration.json, prompts.json and feeds.json (and the lists copied when missing): copies a file you do not have, adds the new
        settings/rows, applies the CORRECTED and RETIRED maps only to rows that are still untouched; never overwrites a value you changed.
    """
    dry = "--dry-run" in argv
    for name in ("myconfiguration.json", "prompts.json", "feeds.json"):
        mine_path, new_path = HERE / "conf" / name, HERE / "defaults" / name
        if not new_path.exists():
            continue
        new = json.loads(new_path.read_text(encoding="utf-8"))
        if not mine_path.exists():
            print(f"{name}: not there, copied")
            if not dry:
                mine_path.parent.mkdir(exist_ok=True)
                shutil.copy2(new_path, mine_path)
            continue
        mine = json.loads(mine_path.read_text(encoding="utf-8"))
        log = []
        changed = merge(mine, new, name, (), log)
        if name == "myconfiguration.json":  # commands: add the ones with a new id
            have = {c.get("id") for c in mine.get("commands", [])}
            for command in new.get("commands", []):
                if command.get("id") not in have:
                    mine.setdefault("commands", []).append(command)
                    log.append(f"  + command {command['id']}")
                    changed = True
        print(f"{name}: " + ("up to date" if not changed else f"{len(log)} change(s)"))
        print("\n".join(log))
        if changed and not dry:
            shutil.copy2(mine_path, mine_path.with_suffix(".json.bak"))
            mine_path.write_text(json.dumps(mine, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # favorites.json: YOUR short list. Copied if you have none; otherwise only the favorites you do not have yet (by name) are ADDED at the end.
    # (Step 20.19: before, a list you already had was left alone, so a new version never brought you its new favorites.)
    for name in ("favorites.json", "docker.json"):  # (Step 20.20: docker.json works the same way)
        mine_path, new_path = HERE / "conf" / name, HERE / "defaults" / name
        if new_path.exists() and not mine_path.exists():
            print(f"{name}: not there, copied")
            if not dry:
                shutil.copy2(new_path, mine_path)
        elif new_path.exists():
            mine, new, log = json.loads(mine_path.read_text(encoding="utf-8")), json.loads(new_path.read_text(encoding="utf-8")), []
            changed = merge_favorites(mine, new, log)
            print(f"{name}: " + ("up to date" if not changed else f"{len(log)} change(s)"))
            print("\n".join(log))
            if changed and not dry:
                shutil.copy2(mine_path, mine_path.with_suffix(".json.bak"))
                mine_path.write_text(json.dumps(mine, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Step 20.23: the paths of this Mac become placeholders. AFTER the merges above (they compare the old shipped commands literally).
    keep_scripts_where_they_are(HERE / "conf" / "myconfiguration.json", dry)
    for name in ("myconfiguration.json", "favorites.json", "docker.json", "execute.json", "edit.json"):
        migrate_file(HERE / "conf" / name, dry, skip=("paths",) if name == "myconfiguration.json" else ())
    for name in ("opening_prayers.md", "closing_prayers.md", "shortcuts.json", "obsidian.json"):  # Step 20.65: obsidian.json too  # your own lists (prayers, the shortcuts window): copied only if you have none
        mine_path, new_path = HERE / "conf" / name, HERE / "defaults" / name
        if new_path.exists() and not mine_path.exists():
            print(f"{name}: not there, copied")
            if not dry:
                shutil.copy2(new_path, mine_path)
    print("(dry run: nothing was written)" if dry else "done. Now:  mlauto restart")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
