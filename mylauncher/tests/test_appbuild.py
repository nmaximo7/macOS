"""Step 20.59: the portable MyLauncher folder: appbuild/build_app.py (the builder) and appbuild/payload/bin/mlbox (the tool inside the folder).

Nothing here downloads anything or touches the real home: the builder gets a FAKE private Python (a shell script that answers like Python) and a fake
repository to snapshot; `mlbox` is run with bash on Linux or macOS with MLBOX_HOME pointing to a temporary home. What cannot be tested here (the real
uv download, PyObjC, the double-click menu, launchctl) is listed in docs/app.md as "not verified on a Mac".
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "appbuild"))
import build_app as B  # noqa: E402

FAKE_PYTHON = """#!/bin/sh
# a fake "python3" for the tests: answers like Python for the few questions the builder and mlbox ask
case "$*" in
  *"pip download"*) while [ $# -gt 0 ]; do if [ "$1" = "-d" ]; then touch "$2/PyYAML-6.0-py3-none-any.whl"; fi; shift; done; exit 0 ;;
  *"pip install"*) exit 0 ;;
  *"import tkinter; print(tkinter.TkVersion)"*) echo 8.6; exit 0 ;;
  *"print(sys.version"*) echo 3.13.0; exit 0 ;;
  *"os.path.realpath"*) echo "$0"; exit 0 ;;
  *"-c"*) echo "Tk 8.6"; exit 0 ;;
esac
exit 0
"""


def make_fake_python(folder: Path) -> Path:
    """Create a minimal 'Python install' folder (bin/python3.13 = the fake script, lib/python3.13/EXTERNALLY-MANAGED) and return it."""
    (folder / "bin").mkdir(parents=True)
    script = folder / "bin" / "python3.13"
    script.write_text(FAKE_PYTHON)
    script.chmod(0o755)
    (folder / "lib" / "python3.13").mkdir(parents=True)
    (folder / "lib" / "python3.13" / "EXTERNALLY-MANAGED").write_text("[externally-managed]\n")
    return folder


def make_fake_repo(folder: Path) -> Path:
    """Create a tiny 'dotfiles repository': a stow package, a script, a password database (must be left out), a cache folder (left out), a symlink."""
    (folder / "zsh").mkdir(parents=True)
    (folder / "zsh" / ".zshrc").write_text("export X=1\n")
    (folder / "scripts").mkdir()
    (folder / "scripts" / "help.sh").write_text("echo help\n")
    (folder / "KeePassXC").mkdir()
    (folder / "KeePassXC" / "passwords.kdbx").write_bytes(b"SECRET")
    (folder / "myPython" / ".venv").mkdir(parents=True)
    (folder / "myPython" / ".venv" / "big.bin").write_bytes(b"x" * 100)
    (folder / "myPython" / "tool.py").write_text("print(1)\n")
    os.symlink("scripts/help.sh", folder / "link-to-help")
    return folder


class Quiet:
    """A `log` function that keeps what it was given (so tests can look at the messages)."""

    def __init__(self):
        """Start with no lines."""
        self.lines = []

    def __call__(self, *args):
        """Remember one message."""
        self.lines.append(" ".join(str(a) for a in args))

    def text(self) -> str:
        """All the messages as one text."""
        return "\n".join(self.lines)


def real_run(command, **kwargs):
    """The `run` of the builder in tests: a real subprocess (the fake python and bash are all it ever starts), `du` included."""
    return subprocess.run(command, **kwargs)


class Pure(unittest.TestCase):
    """The small pure helpers of build_app.py."""

    def test_version_is_read_from_myversion(self):
        """Checks: The version is read from cli/myversion.py (no import)."""
        import re
        self.assertEqual(B.read_version(), re.search(r'VERSION\s*=\s*"([^"]+)"', (ROOT / "cli" / "myversion.py").read_text()).group(1))
        self.assertRegex(B.read_version(), r"^\d+\.\d+\.\d+$")

    def test_patterns_name_anywhere_and_path_from_the_top(self):
        """Checks: A pattern without a slash matches a NAME at any depth; with a slash only from the top."""
        self.assertTrue(B.is_excluded("a/b/x.kdbx", "x.kdbx", ["*.kdbx"]))
        self.assertTrue(B.is_excluded("deep/.venv", ".venv", [".venv"]))
        self.assertTrue(B.is_excluded("conf", "conf", ["/conf"]))
        self.assertFalse(B.is_excluded("docs/conf", "conf", ["/conf"]))   # only the top one
        self.assertTrue(B.is_excluded("tools/x", "x", ["tools/*"]))
        self.assertFalse(B.is_excluded("a/b", "b", ["c"]))

    def test_read_patterns_ignores_comments_and_blank_lines(self):
        """Checks: read_patterns ignores comments and blank lines; a missing file gives an empty list."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.txt"
            path.write_text("# c\n\n.venv\n  *.kdbx  \n")
            self.assertEqual(B.read_patterns(path), [".venv", "*.kdbx"])
            self.assertEqual(B.read_patterns(Path(tmp) / "none"), [])

    def test_the_shipped_exclude_list_protects_the_password_database_and_the_caches(self):
        """Checks: kit-exclude.txt leaves out the password database (*.kdbx), the virtual environments, caches and Time Machine data."""
        patterns = B.read_patterns(ROOT / "appbuild" / "kit-exclude.txt")
        for needed in ("*.kdbx", ".venv", "__pycache__", "node_modules", "Backups.backupdb"):
            self.assertIn(needed, patterns)

    def test_human_sizes(self):
        """Checks: human() writes sizes for people."""
        self.assertEqual(B.human(500), "500 B")
        self.assertEqual(B.human(2048), "2 KB")
        self.assertEqual(B.human(3_500_000_000), "3.3 GB")

    def test_the_templates_are_valid(self):
        """Checks: the plist is valid XML with the placeholder, and every shell file passes `bash -n`."""
        import plistlib
        plist = ROOT / "appbuild" / "payload" / "MyLauncher.app" / "Contents" / "Info.plist"
        data = plistlib.loads(plist.read_bytes().replace(b"@VERSION@", b"1.2.3"))
        self.assertEqual(data["CFBundleExecutable"], "MyLauncher")
        self.assertNotEqual(data["CFBundleIdentifier"], "com.mylauncher.app")   # that is the launchd label of the normal install
        for script in (ROOT / "appbuild" / "payload" / "bin" / "mlbox", ROOT / "appbuild" / "payload" / "MyLauncher.app" / "Contents" / "MacOS" / "MyLauncher", ROOT / "appbuild" / "build_app.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", str(script)], capture_output=True).returncode, 0, script)


class Copying(unittest.TestCase):
    """copy_tree and write_manifest."""

    def setUp(self):
        """A temporary folder for each test."""
        self.tmp = Path(tempfile.mkdtemp(prefix="appbuild-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_copy_keeps_links_leaves_out_and_counts(self):
        """Checks: copy_tree keeps a link as a link, leaves out what the patterns say, and counts everything."""
        repo = make_fake_repo(self.tmp / "repo")
        report = B.copy_tree(repo, self.tmp / "out", patterns=B.read_patterns(ROOT / "appbuild" / "kit-exclude.txt"), log=Quiet())
        self.assertTrue((self.tmp / "out" / "zsh" / ".zshrc").is_file())
        self.assertFalse((self.tmp / "out" / "KeePassXC" / "passwords.kdbx").exists())   # the password database stays home
        self.assertFalse((self.tmp / "out" / "myPython" / ".venv").exists())
        link = self.tmp / "out" / "link-to-help"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "scripts/help.sh")      # relative, as it was
        self.assertEqual(report.links, 1)
        self.assertGreaterEqual(report.excluded, 2)
        self.assertEqual(report.skipped, [])

    def test_a_file_that_cannot_be_copied_is_listed_not_hidden(self):
        """Checks: an unreadable file is reported in .skipped with the reason and the copy goes on."""
        repo = make_fake_repo(self.tmp / "repo")
        real = shutil.copy2

        def flaky(src, dst, *a, **k):
            """copy2 that fails for one file."""
            if str(src).endswith("help.sh"):
                raise PermissionError("denied")
            return real(src, dst, *a, **k)
        with mock.patch.object(shutil, "copy2", flaky):
            report = B.copy_tree(repo, self.tmp / "out", log=Quiet())
        self.assertEqual(len(report.skipped), 1)
        self.assertIn("denied", report.skipped[0][1])
        self.assertTrue((self.tmp / "out" / "zsh" / ".zshrc").is_file())

    def test_manifest_lists_program_files_in_shasum_format(self):
        """Checks: write_manifest writes 'hash  path' lines for bin, app, mylauncher, wheels, VERSION, INSTALL.txt; skips links and caches."""
        box = self.tmp / "box"
        for rel, text in {"bin/mlbox": "a", "mylauncher/x.py": "b", "mylauncher/__pycache__/x.pyc": "c", "wheels/w.whl": "d", "VERSION": "v", "data/conf/mine.json": "z"}.items():
            (box / rel).parent.mkdir(parents=True, exist_ok=True)
            (box / rel).write_text(text)
        os.symlink("../data/conf", box / "mylauncher" / "conf")
        (box / "MyLauncher.app").mkdir()
        count = B.write_manifest(box)
        lines = (box / "MANIFEST.sha256").read_text().splitlines()
        self.assertEqual(count, len(lines))
        names = [line.split("  ", 1)[1] for line in lines]
        self.assertEqual(sorted(names), ["VERSION", "bin/mlbox", "mylauncher/x.py", "wheels/w.whl"])   # no data, no pyc, no link
        self.assertRegex(lines[0], r"^[0-9a-f]{64}  ")


class BuildAndBox(unittest.TestCase):
    """A complete build with a fake Python and a fake repository, then `mlbox` on the result."""

    @classmethod
    def setUpClass(cls):
        """Build ONE folder for all the tests of this class (the build copies the whole project, so it is done once)."""
        cls.tmp = Path(tempfile.mkdtemp(prefix="appbuild-box-"))
        cls.py = make_fake_python(cls.tmp / "pyinstall")
        cls.repo = make_fake_repo(cls.tmp / "repo")
        cls.home = cls.tmp / "home"
        cls.home.mkdir()
        cls.log = Quiet()
        opts = B.build_options(["--out", str(cls.tmp / "out"), "--python-dir", str(cls.py), "--kit-from", str(cls.repo), "--allow-other-platform"])
        cls.code = B.build(opts, run=real_run, log=cls.log)
        cls.box = cls.tmp / "out" / "MyLauncher"

    @classmethod
    def tearDownClass(cls):
        """Remove the temporary build."""
        shutil.rmtree(cls.tmp, True)

    def mlbox(self, *args, box=None, extra_env=None):
        """Run bin/mlbox of the built folder with a temporary home; returns the CompletedProcess (text)."""
        env = dict(os.environ, MLBOX_HOME=str(self.home), MLBOX_OS="Linux", MLBOX_DRY="1", **(extra_env or {}))
        return subprocess.run(["bash", str((box or self.box) / "bin" / "mlbox"), *args], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    def test_the_build_succeeded_and_the_layout_is_complete(self):
        """Checks: the build returns 0 and makes every part of the folder."""
        self.assertEqual(self.code, 0, self.log.text())
        for item in ("MyLauncher.app/Contents/Info.plist", "MyLauncher.app/Contents/MacOS/MyLauncher", "bin/mlbox", "python/bin/python3", "python/bin/python", "mylauncher/cli/mylauncher.py",
                     "mylauncher/docs/app.md", "mylauncher/appbuild/build_app.py", "data/conf/myconfiguration.json", "data/logs", "data/backups", "wheels", "kit/macOS/zsh/.zshrc",
                     "VERSION", "MANIFEST.sha256", "INSTALL.txt"):
            self.assertTrue((self.box / item).exists(), item)

    def test_the_two_links_and_your_settings(self):
        """Checks: mylauncher/.venv -> ../python and mylauncher/conf -> ../data/conf; the conf of the project is the one in data/."""
        self.assertEqual(os.readlink(self.box / "mylauncher" / ".venv"), "../python")
        self.assertEqual(os.readlink(self.box / "mylauncher" / "conf"), "../data/conf")
        self.assertEqual((self.box / "data" / "conf" / "myconfiguration.json").read_text(), (ROOT / "conf" / "myconfiguration.json").read_text())
        self.assertTrue((self.box / "mylauncher" / "defaults" / "myconfiguration.json").is_file())

    def test_python_was_made_usable_for_pip(self):
        """Checks: uv's EXTERNALLY-MANAGED marker is removed from the private Python (pip must be able to install)."""
        self.assertFalse(list((self.box / "python").glob("lib/python3*/EXTERNALLY-MANAGED")))

    def test_the_snapshot_leaves_out_the_password_database_and_caches(self):
        """Checks: kit/macOS has the repository but not *.kdbx nor .venv."""
        kit = self.box / "kit" / "macOS"
        self.assertTrue((kit / "scripts" / "help.sh").is_file())
        self.assertTrue((kit / "myPython" / "tool.py").is_file())
        self.assertFalse(list(kit.rglob("*.kdbx")))
        self.assertFalse((kit / "myPython" / ".venv").exists())
        self.assertTrue((kit / "link-to-help").is_symlink())

    def test_version_files(self):
        """Checks: VERSION names the mylauncher version; the plist got the version in place of the placeholder."""
        self.assertIn(B.read_version(), (self.box / "VERSION").read_text())
        plist = (self.box / "MyLauncher.app" / "Contents" / "Info.plist").read_text()
        self.assertNotIn("@VERSION@", plist)
        self.assertIn(B.read_version(), plist)

    def test_the_programs_are_executable(self):
        """Checks: bin/mlbox and the app's script are executable."""
        for item in ("bin/mlbox", "MyLauncher.app/Contents/MacOS/MyLauncher"):
            self.assertTrue(os.access(self.box / item, os.X_OK), item)

    def test_mlbox_check_is_green_on_a_fresh_build(self):
        """Checks: `mlbox check` (full: with checksums) ends with 'OK: no problem found.' and exit code 0."""
        result = self.mlbox("check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: no problem found.", result.stdout)
        self.assertIn("files match their checksum", result.stdout)

    def test_mlbox_check_notices_a_missing_file_and_a_changed_file(self):
        """Checks: on a COPY of the folder, a deleted program file and an edited one are both reported with a fix."""
        copy = self.tmp / "damaged"
        subprocess.run(["cp", "-R", "-P", str(self.box), str(copy)], check=True)
        (copy / "mylauncher" / "cli" / "myversion.py").write_text("# edited\n")
        (copy / "INSTALL.txt").unlink()
        result = self.mlbox("check", box=copy)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing: INSTALL.txt", result.stdout)
        self.assertIn("different from the day the folder was made", result.stdout)
        self.assertIn("myversion.py", result.stdout)
        shutil.rmtree(copy)

    def test_mlbox_repair_makes_the_links_again_and_never_touches_data(self):
        """Checks: repair recreates a lost .venv link and a conf folder that became a real folder is MOVED to data/conf, not deleted."""
        copy = self.tmp / "repairme"
        subprocess.run(["cp", "-R", "-P", str(self.box), str(copy)], check=True)
        (copy / "mylauncher" / ".venv").unlink()
        os.unlink(copy / "mylauncher" / "conf")                     # a zip tool that drops links; the conf of this Mac is then in data/conf
        mine = copy / "data" / "conf" / "mine.json"
        mine.write_text("{}")
        result = self.mlbox("repair", box=copy)
        self.assertIn("Now run:  bin/mlbox check", result.stdout)
        self.assertEqual(os.readlink(copy / "mylauncher" / ".venv"), "../python")
        self.assertEqual(os.readlink(copy / "mylauncher" / "conf"), "../data/conf")
        self.assertEqual(mine.read_text(), "{}")
        # a real folder where the link should be, and no data/conf yet: it is moved, not lost
        copy2 = self.tmp / "repair2"
        subprocess.run(["cp", "-R", "-P", str(self.box), str(copy2)], check=True)
        os.unlink(copy2 / "mylauncher" / "conf")
        shutil.move(str(copy2 / "data" / "conf"), str(copy2 / "mylauncher" / "conf"))
        (copy2 / "mylauncher" / "conf" / "mine.json").write_text("{}")
        self.mlbox("repair", box=copy2)
        self.assertTrue((copy2 / "data" / "conf" / "mine.json").is_file())
        shutil.rmtree(copy)
        shutil.rmtree(copy2)

    def test_mlbox_backup_makes_a_tarball_of_data_only(self):
        """Checks: backup writes data/backups/data-*.tar.gz holding data/conf but not data/backups or data/logs."""
        result = self.mlbox("backup")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        archives = list((self.box / "data" / "backups").glob("data-*.tar.gz"))
        self.assertTrue(archives)
        names = subprocess.run(["tar", "-tzf", str(archives[-1])], capture_output=True, text=True).stdout
        self.assertIn("data/conf/myconfiguration.json", names)
        self.assertNotIn("data/backups", names)
        for archive in archives:
            archive.unlink()

    def test_mlbox_kit_restores_only_into_an_empty_place(self):
        """Checks: kit refuses a non-empty destination (nothing is overwritten) and restores into an empty one."""
        busy = self.home / "macOS"
        busy.mkdir()
        (busy / "mine.txt").write_text("mine")
        refused = self.mlbox("kit")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("NOT touching it", refused.stdout)
        self.assertEqual((busy / "mine.txt").read_text(), "mine")
        self.assertFalse((busy / "zsh").exists())
        shutil.rmtree(busy)
        done = self.mlbox("kit")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertTrue((self.home / "macOS" / "zsh" / ".zshrc").is_file())
        elsewhere = self.mlbox("kit", "--to", str(self.home / "other"))
        self.assertTrue((self.home / "other" / "scripts" / "help.sh").is_file(), elsewhere.stdout)
        shutil.rmtree(self.home / "macOS")
        shutil.rmtree(self.home / "other")

    def test_mlbox_install_makes_the_shortcuts_in_the_given_home_only(self):
        """Checks: install (dry run, Linux) makes ~/.local/bin/ml and mlbox as links INTO the folder, inside MLBOX_HOME, and prints the path to allow."""
        result = self.mlbox("install")
        self.assertEqual(os.readlink(self.home / ".local" / "bin" / "ml"), str(self.box / "mylauncher" / "cli" / "ml"))
        self.assertEqual(os.readlink(self.home / ".local" / "bin" / "mlbox"), str(self.box / "bin" / "mlbox"))
        self.assertIn("Accessibility", result.stdout)
        self.assertIn(str(self.box), result.stdout)
        shutil.rmtree(self.home / ".local")

    def test_mlbox_install_does_not_overwrite_a_real_ml_file(self):
        """Checks: a ~/.local/bin/ml that is a real file (not a link) is left alone with a warning."""
        (self.home / ".local" / "bin").mkdir(parents=True)
        (self.home / ".local" / "bin" / "ml").write_text("mine")
        result = self.mlbox("install")
        self.assertEqual((self.home / ".local" / "bin" / "ml").read_text(), "mine")
        self.assertIn("left alone", result.stdout)
        shutil.rmtree(self.home / ".local")

    def test_mlbox_update_keeps_data_and_merges(self):
        """Checks: update copies the program from a newer folder, keeps data/ (your own file survives), makes a backup first."""
        old = self.tmp / "old"
        subprocess.run(["cp", "-R", "-P", str(self.box), str(old)], check=True)
        (old / "data" / "conf" / "mine.json").write_text('{"mine": 1}')
        new = self.tmp / "newer"
        subprocess.run(["cp", "-R", "-P", str(self.box), str(new)], check=True)
        (new / "mylauncher" / "NEWFILE.txt").write_text("new in the newer version")
        (new / "VERSION").write_text("MyLauncher box for mylauncher 9.9.9\nbuilt today\n")
        result = self.mlbox("update", str(new), box=old)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((old / "mylauncher" / "NEWFILE.txt").is_file())
        self.assertIn("9.9.9", (old / "VERSION").read_text())
        self.assertEqual((old / "data" / "conf" / "mine.json").read_text(), '{"mine": 1}')
        self.assertEqual(os.readlink(old / "mylauncher" / "conf"), "../data/conf")
        self.assertTrue(list((old / "data" / "backups").glob("data-*.tar.gz")))
        refused = self.mlbox("update", str(self.tmp / "nowhere"), box=old)
        self.assertNotEqual(refused.returncode, 0)
        shutil.rmtree(old)
        shutil.rmtree(new)

    def test_mlbox_where_version_help_and_unknown(self):
        """Checks: where / version / help print what they promise; an unknown command exits 2."""
        self.assertIn(str(self.box / "data" / "conf"), self.mlbox("where").stdout)
        self.assertIn("mylauncher", self.mlbox("version").stdout)
        self.assertIn("mlbox check", self.mlbox("help").stdout)
        self.assertEqual(self.mlbox("frobnicate").returncode, 2)


class Refusals(unittest.TestCase):
    """The builder says no, with the reason, before doing anything."""

    def setUp(self):
        """A temporary folder for each test."""
        self.tmp = Path(tempfile.mkdtemp(prefix="appbuild-no-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_never_overwrites_a_previous_build(self):
        """Checks: an existing MyLauncher folder in --out stops the build (exit 2) and is not touched."""
        (self.tmp / "MyLauncher").mkdir()
        (self.tmp / "MyLauncher" / "keep.txt").write_text("keep")
        log = Quiet()
        code = B.build(B.build_options(["--out", str(self.tmp), "--python-dir", str(self.tmp), "--no-kit", "--allow-other-platform"]), run=real_run, log=log)
        self.assertEqual(code, 2)
        self.assertIn("already exists", log.text())
        self.assertEqual((self.tmp / "MyLauncher" / "keep.txt").read_text(), "keep")

    def test_needs_uv_or_a_ready_python(self):
        """Checks: without uv and without --python-dir the builder stops and says `brew install uv`."""
        log = Quiet()
        with mock.patch.object(shutil, "which", return_value=None):
            code = B.build(B.build_options(["--out", str(self.tmp / "o"), "--no-kit", "--allow-other-platform"]), run=real_run, log=log)
        self.assertEqual(code, 2)
        self.assertIn("brew install uv", log.text())

    def test_refuses_a_non_mac_unless_told(self):
        """Checks: on Linux, without --allow-other-platform, the builder refuses (the Python and PyObjC must be macOS ones)."""
        if sys.platform == "darwin":
            self.skipTest("this test is about non-Mac systems")
        log = Quiet()
        code = B.build(B.build_options(["--out", str(self.tmp / "o"), "--python-dir", str(self.tmp), "--no-kit"]), run=real_run, log=log)
        self.assertEqual(code, 2)
        self.assertIn("Apple-silicon", log.text())

    def test_missing_snapshot_folder_and_not_enough_space(self):
        """Checks: a missing --kit-from stops with the choices; too little free space stops before copying."""
        log = Quiet()
        code = B.build(B.build_options(["--out", str(self.tmp / "o"), "--python-dir", str(self.tmp), "--kit-from", str(self.tmp / "nope"), "--allow-other-platform"]), run=real_run, log=log)
        self.assertEqual(code, 2)
        self.assertIn("--no-kit", log.text())
        log = Quiet()
        full = mock.Mock(free=10, total=100, used=90)
        with mock.patch.object(shutil, "disk_usage", return_value=full):
            code = B.build(B.build_options(["--out", str(self.tmp / "p"), "--python-dir", str(self.tmp), "--no-kit", "--allow-other-platform"]), run=real_run, log=log)
        self.assertEqual(code, 2)
        self.assertIn("not enough free space", log.text())

    def test_dry_run_builds_nothing(self):
        """Checks: --dry-run prints the plan and leaves no MyLauncher folder."""
        log = Quiet()
        code = B.build(B.build_options(["--out", str(self.tmp / "d"), "--python-dir", str(self.tmp), "--no-kit", "--dry-run", "--allow-other-platform"]), run=real_run, log=log)
        self.assertEqual(code, 0)
        self.assertIn("dry run", log.text())
        self.assertFalse((self.tmp / "d" / "MyLauncher").exists())

    def test_a_failing_download_is_reported_and_the_half_build_is_kept(self):
        """Checks: when pip fails the builder says BUILD FAILED with pip's words, returns 1, and leaves the half-built folder for inspection."""
        py = make_fake_python(self.tmp / "py")
        log = Quiet()

        def run(command, **kwargs):
            """Fail `pip download`, do everything else for real."""
            if "download" in command:
                return subprocess.CompletedProcess(command, 1, "", "no network")
            return subprocess.run(command, **kwargs)
        code = B.build(B.build_options(["--out", str(self.tmp / "f"), "--python-dir", str(py), "--no-kit", "--allow-other-platform"]), run=run, log=log)
        self.assertEqual(code, 1)
        self.assertIn("BUILD FAILED", log.text())
        self.assertIn("no network", log.text())
        self.assertTrue((self.tmp / "f" / "MyLauncher").exists())


if __name__ == "__main__":
    unittest.main()
