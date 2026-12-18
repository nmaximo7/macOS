#!/usr/bin/env python3
"""build_app.py - make the portable MyLauncher folder (Step 20.59).

RUN IT with  bash appbuild/build_app.sh  (or `python3 appbuild/build_app.py`) on the Mac where you work. It builds ONE folder, `MyLauncher/`:

    MyLauncher/MyLauncher.app   double-click menu          MyLauncher/python/    a private Python 3.13 with tkinter + all libraries
    MyLauncher/bin/mlbox        maintenance tool           MyLauncher/mylauncher/ the whole project (source, docs, tests, migration tools)
    MyLauncher/data/            YOUR settings (data/conf)  MyLauncher/kit/macOS/  a snapshot of your ~/macOS repository (optional)
    MyLauncher/wheels/          the libraries as files     MyLauncher/VERSION, MANIFEST.sha256, INSTALL.txt

WHY A BUILDER AND NOT A READY FILE? The private Python and the compiled libraries (PyObjC, ...) must be the macOS ones and the snapshot must be of YOUR
repository as it is today. The builder fetches them on your Mac (uv for the Python, pip for the libraries), copies your files, checks the result, and
prints what to do next. It never changes anything outside the output folder (except uv's own cache) and it refuses to overwrite a previous build.

DESIGN RULES (each has a test in tests/test_appbuild.py):
  * Nothing is deleted. The output folder must not exist yet.
  * Nothing is skipped silently: every file that cannot be copied is counted and listed at the end.
  * Secrets: the snapshot leaves out *.kdbx (your password database) and everything in kit-exclude.txt; the Keychain is never read.
  * Everything that touches the world is a parameter (`run`, `log`), so the tests use fake commands and a fake Python.

Python 3.9 syntax only: this is run with macOS's own /usr/bin/python3.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent            # .../mylauncher/appbuild
PROJECT = HERE.parent                              # .../mylauncher
PAYLOAD = HERE / "payload"                         # the files that are copied as they are (the .app, bin/mlbox, INSTALL.txt)
DEFAULT_OUT = Path("~/MyLauncher-build")
PROJECT_SKIP = {".venv", "venv", "__pycache__", ".git", "node_modules", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".DS_Store"}
MANIFEST_FOLDERS = ("bin", "MyLauncher.app", "mylauncher", "wheels")
MANIFEST_FILES = ("VERSION", "INSTALL.txt")


# ----------------------------------------------------------------------------------------------------------------------------- small pure helpers
def read_version(project: Path = PROJECT) -> str:
    """The mylauncher version, read from cli/myversion.py (no import: this file must run with any Python).

    Example: read_version() -> "0.19.62"
    """
    text = (project / "cli" / "myversion.py").read_text(encoding="utf-8")
    found = re.search(r'VERSION\s*=\s*"([^"]+)"', text)
    return found.group(1) if found else "unknown"


def read_patterns(path: Path) -> list:
    """Read an exclude file: one pattern per line, blank lines and lines starting with # ignored.

    Example: a file with "# c\\n.venv\\n*.kdbx\\n" -> [".venv", "*.kdbx"]
    """
    if not path.is_file():
        return []
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    return [line for line in lines if line and not line.startswith("#")]


def is_excluded(rel: str, name: str, patterns) -> bool:
    """Does one of the patterns match this file or folder?

    A pattern without "/" is matched against the NAME at any depth; a pattern with "/" against the whole relative path from the top.
    Example: is_excluded("a/b/x.kdbx", "x.kdbx", ["*.kdbx"]) -> True;  is_excluded("tools", "tools", ["/tools"]) -> True
    """
    for pattern in patterns:
        bare = pattern.strip("/")
        if pattern.startswith("/") or "/" in bare:
            if rel == bare or fnmatch.fnmatch(rel, bare):      # a path pattern: from the top only
                return True
        elif fnmatch.fnmatch(name, bare):                      # a name pattern: at any depth
            return True
    return False


def sha256_of(path: Path) -> str:
    """SHA-256 of a file, read in blocks (the wheels and the Python are big).

    Example: sha256_of(Path("VERSION")) -> "9f86d0..." (64 hex characters)
    """
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def human(size: int) -> str:
    """Bytes as text: human(3_500_000_000) -> '3.3 GB'."""
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit in ("B", "KB") else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


# ----------------------------------------------------------------------------------------------------------------------------- copying
class CopyReport:
    """What a copy did: files copied, bytes, links, and the things it could NOT copy (with the reason). Nothing is hidden."""

    def __init__(self) -> None:
        """Start empty."""
        self.files = 0
        self.links = 0
        self.size = 0
        self.skipped = []      # (path, why)
        self.excluded = 0      # entries left out on purpose (the patterns)

    def line(self) -> str:
        """One line for the log: '12,345 files (3.3 GB), 4 links, 6 left out on purpose, 0 could not be copied'."""
        return f"{self.files:,} files ({human(self.size)}), {self.links} links, {self.excluded} left out on purpose, {len(self.skipped)} could not be copied"


def copy_tree(src: Path, dst: Path, patterns=(), skip_names=(), log=print, progress_every: int = 5000) -> CopyReport:
    """Copy a folder, keeping links as links (never following them), skipping the excluded names, and reporting what failed.

    Args:
        src, dst: the folder to copy and where (dst is created; it may already exist but files are not merged with care: the builder only uses new folders).
        patterns: exclude patterns (see is_excluded).
        skip_names: folder/file NAMES left out at any depth (the project's caches).
        log: where progress dots go.

    Returns:
        a CopyReport. A file that cannot be read (permission, vanished) is listed in .skipped and the copy goes on.
    """
    report = CopyReport()
    src = Path(src)
    dst = Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for current, dirs, files in os.walk(src, followlinks=False):
        rel_dir = Path(current).relative_to(src)
        keep = []
        for name in sorted(dirs):
            rel = (rel_dir / name).as_posix() if str(rel_dir) != "." else name
            if name in skip_names or is_excluded(rel, name, patterns):
                report.excluded += 1
                continue
            full = Path(current) / name
            if full.is_symlink():          # a link to a folder: keep it as a link
                _copy_link(full, dst / rel, report)
                continue
            keep.append(name)
            (dst / rel).mkdir(parents=True, exist_ok=True)
        dirs[:] = keep
        for name in sorted(files):
            rel = (rel_dir / name).as_posix() if str(rel_dir) != "." else name
            if name in skip_names or is_excluded(rel, name, patterns):
                report.excluded += 1
                continue
            full = Path(current) / name
            try:
                if full.is_symlink():
                    _copy_link(full, dst / rel, report)
                elif full.is_file():
                    shutil.copy2(full, dst / rel)
                    report.files += 1
                    report.size += full.stat().st_size
                    if progress_every and report.files % progress_every == 0:
                        log(f"    ... {report.files:,} files")
                else:
                    report.skipped.append((str(full), "not a regular file (socket, device...)"))
            except OSError as error:
                report.skipped.append((str(full), str(error)))
    return report


def _copy_link(source: Path, target: Path, report: CopyReport) -> None:
    """Recreate one symbolic link at `target` with the same text (relative links stay relative)."""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or target.exists():
            target.unlink()
        os.symlink(os.readlink(source), target)
        report.links += 1
    except OSError as error:
        report.skipped.append((str(source), f"link: {error}"))


def write_manifest(box: Path) -> int:
    """Write box/MANIFEST.sha256 ("hash  relative/path", the format of `shasum -a 256 -c`) for the program files; returns how many lines.

    Covered: bin/, MyLauncher.app/, mylauncher/ (without caches and links), wheels/, VERSION, INSTALL.txt. NOT covered: python/ (pip changes it),
    data/ (it is yours and changes), kit/ (a snapshot, big).
    """
    entries = []
    for folder in MANIFEST_FOLDERS:
        base = box / folder
        for current, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not (Path(current) / d).is_symlink())
            for name in sorted(files):
                full = Path(current) / name
                if full.is_symlink() or name.endswith(".pyc") or name == ".DS_Store":
                    continue
                entries.append(full)
    for name in MANIFEST_FILES:
        if (box / name).is_file():
            entries.append(box / name)
    lines = [f"{sha256_of(path)}  {path.relative_to(box).as_posix()}" for path in entries]
    (box / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


# ----------------------------------------------------------------------------------------------------------------------------- the build
def build_options(argv=None) -> argparse.Namespace:
    """Parse the command line (see --help)."""
    parser = argparse.ArgumentParser(prog="build_app.py", description="Build the portable MyLauncher folder (see docs/app.md).")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="folder to build into (default ~/MyLauncher-build); it must not contain a MyLauncher folder yet")
    parser.add_argument("--kit-from", default="~/macOS", help="the repository to snapshot into kit/macOS (default ~/macOS)")
    parser.add_argument("--no-kit", action="store_true", help="do not snapshot ~/macOS (much smaller)")
    parser.add_argument("--kit-without-git", action="store_true", help="leave .git out of the snapshot")
    parser.add_argument("--python-version", default="3.13", help="Python to bundle (default 3.13)")
    parser.add_argument("--python-dir", help="use this ready Python folder instead of asking uv (offline builds, tests)")
    parser.add_argument("--wheels-dir", help="use the libraries in this folder instead of downloading them")
    parser.add_argument("--zip", action="store_true", help="also make MyLauncher.zip next to the folder")
    parser.add_argument("--no-sign", action="store_true", help="do not ad-hoc sign the .app")
    parser.add_argument("--allow-other-platform", action="store_true", help="build on something that is not an Apple-silicon Mac (tests, Linux)")
    parser.add_argument("--dry-run", action="store_true", help="only say what would be done")
    return parser.parse_args(argv)


def preflight(opts, run, log) -> str:
    """Check everything that can be checked BEFORE the long steps. Returns "" when all is fine, else the reason to stop (plain words)."""
    is_apple = sys.platform == "darwin" and os.uname().machine == "arm64"
    if not is_apple and not opts.allow_other_platform:
        return "this is not an Apple-silicon Mac. The private Python and the PyObjC libraries must be macOS ones: build on the Mac you work on."
    if not (PROJECT / "cli" / "mylauncher.py").is_file():
        return f"I do not find the project next to me ({PROJECT}): run build_app from mylauncher/appbuild."
    out = Path(opts.out).expanduser()
    if (out / "MyLauncher").exists():
        return f"{out / 'MyLauncher'} already exists. I never overwrite a build: rename or move it first (for example:  mv '{out / 'MyLauncher'}' '{out / 'MyLauncher.old'}')."
    if not opts.python_dir and shutil.which("uv") is None:
        return "uv is not installed (it fetches the private Python). Install it:  brew install uv   then run this again. (Or give me a ready Python with --python-dir.)"
    if not opts.no_kit and not Path(opts.kit_from).expanduser().is_dir():
        return f"the folder to snapshot ({opts.kit_from}) does not exist. Use --no-kit, or --kit-from FOLDER."
    out.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(out).free
    need = 2 * 1024 ** 3
    if not opts.no_kit:
        result = run(["du", "-sk", str(Path(opts.kit_from).expanduser())], capture_output=True, text=True)
        try:
            need += int(result.stdout.split()[0]) * 1024
        except (ValueError, IndexError, AttributeError):
            need += 8 * 1024 ** 3   # could not measure: assume the worst
    log(f"  free space: {human(free)}, needed (worst case): {human(need)}")
    if free < need:
        return f"not enough free space in {out} ({human(free)} free, up to {human(need)} needed). Free some space, or use --no-kit, or --out another-disk."
    return ""


def step_python(opts, box: Path, run, log) -> Path:
    """Put a private, complete Python in box/python and return the path of its python3. Raises RuntimeError with the reason on failure."""
    target = box / "python"
    if opts.python_dir:
        source = Path(opts.python_dir).expanduser()
    else:
        cache = box.parent / ".uv-python"
        env = dict(os.environ, UV_PYTHON_INSTALL_DIR=str(cache))
        log(f"  asking uv for a standalone Python {opts.python_version} (a download of ~50 MB the first time) ...")
        result = run(["uv", "python", "install", opts.python_version], env=env, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"uv could not install Python {opts.python_version}: {(result.stderr or result.stdout or '').strip()[-400:]}")
        found = sorted(p for p in cache.glob(f"cpython-{opts.python_version}*") if p.is_dir())
        if not found:
            raise RuntimeError(f"uv says it installed Python but I find nothing in {cache}")
        source = found[-1]
    report = copy_tree(source, target, log=log)
    if report.skipped:
        raise RuntimeError(f"could not copy the Python ({len(report.skipped)} problems, first: {report.skipped[0]})")
    for marker in target.glob("lib/python3*/EXTERNALLY-MANAGED"):   # uv's Python refuses `pip install`; this copy is OURS
        marker.unlink()
    python3 = target / "bin" / "python3"
    if not python3.exists() and (target / "bin" / f"python{opts.python_version}").exists():
        os.symlink(f"python{opts.python_version}", python3)
    if not (target / "bin" / "python").exists() and python3.exists():
        os.symlink("python3", target / "bin" / "python")      # the name the project asks for (.venv/bin/python)
    log(f"  private Python copied: {report.line()}")
    return python3


def step_packages(opts, box: Path, python3: Path, run, log) -> None:
    """Download the libraries as files (box/wheels) and install them from those files into the private Python. Raises RuntimeError on failure."""
    requirements = PROJECT / "app" / "requirements.txt"
    wheels = box / "wheels"
    if opts.wheels_dir:
        copy_tree(Path(opts.wheels_dir).expanduser(), wheels, log=log)
    else:
        wheels.mkdir(parents=True, exist_ok=True)
        log("  downloading the libraries (pynput, PyObjC, PyYAML and what they need) ...")
        result = run([str(python3), "-m", "pip", "download", "--only-binary=:all:", "-r", str(requirements), "-d", str(wheels)], capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"pip could not download the libraries: {(result.stderr or result.stdout or '').strip()[-500:]}")
    log("  installing them into the private Python from those files (no internet) ...")
    result = run([str(python3), "-m", "pip", "install", "--no-index", "--find-links", str(wheels), "-r", str(requirements)], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"pip could not install from the downloaded files: {(result.stderr or result.stdout or '').strip()[-500:]}")
    modules = "tkinter, yaml, pynput" + (", AppKit, Quartz" if sys.platform == "darwin" else "")
    result = run([str(python3), "-c", f"import {modules}; import tkinter; print('Tk', tkinter.TkVersion)"], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"the private Python cannot import its libraries ({modules}): {(result.stderr or '').strip()[-400:]}")
    log(f"  libraries import fine ({(result.stdout or '').strip()})")


def step_project(box: Path, log) -> None:
    """Copy the project into box/mylauncher, its settings into box/data/conf, and make the two links the unchanged project relies on."""
    report = copy_tree(PROJECT, box / "mylauncher", patterns=["/conf"], skip_names=PROJECT_SKIP, log=log)
    if report.skipped:
        raise RuntimeError(f"could not copy the project: {report.skipped[:3]}")
    log(f"  project copied: {report.line()}")
    conf_report = copy_tree(PROJECT / "conf", box / "data" / "conf", skip_names={".DS_Store"}, log=log)
    if conf_report.skipped:
        raise RuntimeError(f"could not copy your settings: {conf_report.skipped[:3]}")
    log(f"  YOUR settings copied to data/conf: {conf_report.line()}")
    (box / "data" / "logs").mkdir(parents=True, exist_ok=True)
    (box / "data" / "backups").mkdir(parents=True, exist_ok=True)
    os.symlink("../python", box / "mylauncher" / ".venv")
    os.symlink("../data/conf", box / "mylauncher" / "conf")


def step_kit(opts, box: Path, log) -> CopyReport:
    """Snapshot the repository into box/kit/macOS (honouring kit-exclude.txt); returns the report. Failures are listed, never silent."""
    patterns = read_patterns(HERE / "kit-exclude.txt")
    if opts.kit_without_git:
        patterns.append(".git")
    source = Path(opts.kit_from).expanduser()
    log(f"  snapshot of {source} (this can take several minutes for a big repository) ...")
    report = copy_tree(source, box / "kit" / "macOS", patterns=patterns, log=log)
    log(f"  snapshot: {report.line()}")
    for path, why in report.skipped[:15]:
        log(f"    could not copy: {path}  ({why})")
    return report


def step_payload(box: Path, version: str, log) -> None:
    """Put the app, bin/mlbox, INSTALL.txt and VERSION in place."""
    copy_tree(PAYLOAD / "MyLauncher.app", box / "MyLauncher.app", log=log)
    plist = box / "MyLauncher.app" / "Contents" / "Info.plist"
    plist.write_text(plist.read_text(encoding="utf-8").replace("@VERSION@", version), encoding="utf-8")
    (box / "bin").mkdir(exist_ok=True)
    shutil.copy2(PAYLOAD / "bin" / "mlbox", box / "bin" / "mlbox")
    shutil.copy2(PAYLOAD / "INSTALL.txt", box / "INSTALL.txt")
    for path in (box / "bin" / "mlbox", box / "MyLauncher.app" / "Contents" / "MacOS" / "MyLauncher"):
        path.chmod(0o755)
    stamp = time.strftime("%Y-%m-%d %H:%M")
    (box / "VERSION").write_text(f"MyLauncher box for mylauncher {version}\nbuilt {stamp} on {os.uname().nodename}\n", encoding="utf-8")


def build(opts, run=subprocess.run, log=print) -> int:
    """Do the whole build. Returns 0 = built and checked, 1 = failed (the reason was printed), 2 = could not start (preflight).

    Example:  build(build_options(["--out", "/tmp/x", "--no-kit"]))
    """
    version = read_version()
    log(f"build_app: mylauncher {version} -> {Path(opts.out).expanduser() / 'MyLauncher'}")
    log("== 0/8 preflight")
    reason = preflight(opts, run, log)
    if reason:
        log(f"STOP: {reason}")
        return 2
    if opts.dry_run:
        log("dry run: nothing was built. It would: bundle Python, download+install the libraries, copy the project and your settings, "
            + ("" if opts.no_kit else "snapshot the repository, ") + "write the app, the manifest, check, and (optionally) zip.")
        return 0
    box = Path(opts.out).expanduser() / "MyLauncher"
    try:
        box.mkdir(parents=True)
        log("== 1/8 private Python")
        python3 = step_python(opts, box, run, log)
        log("== 2/8 libraries")
        step_packages(opts, box, python3, run, log)
        log("== 3/8 the project and your settings")
        step_project(box, log)
        log("== 4/8 the app, the tool, the instructions")
        step_payload(box, version, log)
        if not opts.no_sign and sys.platform == "darwin":
            run(["codesign", "--force", "--deep", "--sign", "-", str(box / "MyLauncher.app")], capture_output=True, text=True)   # failure is fine: only comfort
        log("== 5/8 snapshot of the repository")
        if opts.no_kit:
            log("  (skipped: --no-kit)")
        else:
            step_kit(opts, box, log)
        log("== 6/8 checksums")
        log(f"  {write_manifest(box):,} program files written to MANIFEST.sha256")
        log("== 7/8 checking the result")
        result = run([str(box / "bin" / "mlbox"), "check", "--quick"], capture_output=True, text=True)
        text = (result.stdout or "") + (result.stderr or "")
        for line in text.strip().splitlines()[-22:]:
            log("    " + line)
        if opts.zip:
            log("== 8/8 zip")
            archive = box.parent / "MyLauncher.zip"
            command = ["ditto", "-c", "-k", "--keepParent", str(box), str(archive)] if sys.platform == "darwin" else ["zip", "-qry", str(archive), "MyLauncher"]
            zipped = run(command, capture_output=True, text=True, cwd=str(box.parent))
            log(f"  {archive} ({human(archive.stat().st_size)})" if zipped.returncode == 0 and archive.exists() else f"  zip failed: {(zipped.stderr or '').strip()[-200:]}")
        else:
            log("== 8/8 zip: skipped (add --zip to make MyLauncher.zip)")
        failed = result.returncode != 0
    except (RuntimeError, OSError) as error:
        log(f"\nBUILD FAILED: {error}")
        log(f"The half-built folder is left in {box} so that you can look at it; remove it before trying again.")
        return 1
    log("\n" + ("DONE, with problems in the check above: read them first." if failed else "DONE."))
    log(f"  the folder:  {box}")
    log("  copy it to another Mac, then there:  cd MyLauncher && bin/mlbox install      (INSTALL.txt and mylauncher/docs/app.md explain everything)")
    return 1 if failed else 0


def main(argv=None) -> int:
    """Command-line entry point."""
    return build(build_options(argv))


if __name__ == "__main__":
    sys.exit(main())
