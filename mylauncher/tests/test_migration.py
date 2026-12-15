"""Step 20.24: the migration helpers (migration/inventory.sh, migration/gitignore.template) and the guide docs/migration.md."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVENTORY = ROOT / "migration" / "inventory.sh"
TEMPLATE = ROOT / "migration" / "gitignore.template"
HAVE_GIT = shutil.which("git") is not None


def clean_env() -> dict:
    """Environment for running inventory.sh in a fake home: only a minimal PATH (no Homebrew/uv), no DOTFILES / STOW_PACKAGES / OUT of the real user.

    Why: on your Mac the shell exports DOTFILES (your real ~/macOS), so the script inspected your real repository instead of the test's fake one (Step 20.55).
    """
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C"}
HAVE_BASH = shutil.which("bash") is not None


@unittest.skipUnless(HAVE_BASH, "bash needed")
class InventoryIsReadOnly(unittest.TestCase):
    """Tests of "inventory is read only" (test_migration.py): 9 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: syntax; no command that changes anything; runs in a fake home writes only its report and never leaks secret values; files in stow local ignore are not reported missing."""
    def test_syntax(self):
        """Checks: Syntax."""
        r = subprocess.run(["bash", "-n", str(INVENTORY)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_command_that_changes_anything(self):
        # Static check of the CODE (comments removed): the script must not contain any of these.
        """Checks: No command that changes anything."""
        code = "\n".join(line for line in INVENTORY.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
        # A command word counts only where a command can START (line start, after ; & | ( or $( ), so the
        # explanatory text inside note "..." strings does not trigger it.
        start = r"(?:^|[;&|(`]|\$\()\s*"
        words = [r"sudo", r"rm", r"mv", r"cp", r"kill(?:all)?", r"chmod", r"chown", r"dd", r"curl", r"wget", r"ssh-keygen", r"stow",
                 r"defaults\s+(?:write|delete)", r"brew\s+(?:install|uninstall|upgrade|update|reinstall|link|unlink)",
                 r"brew\s+bundle\s+(?:install|dump)", r"git\s+(?:-C\s+\S+\s+)?(?:add|commit|push|checkout|reset|clean|rm|stash|pull|merge|rebase)",
                 r"launchctl\s+(?:load|unload|bootstrap|bootout|remove|kickstart|enable|disable)", r"security\s+(?:find|add|delete|import|export)-?\S*"]
        forbidden = [start + w + r"\b" for w in words] + [r"brew\s+bundle\s+cleanup\s+(?:\S+\s+)*--force", r"\bcat\b[^\n]*\.ssh/"]
        hits = [p for p in forbidden if re.search(p, code, flags=re.M)]
        self.assertEqual(hits, [], "inventory.sh must stay read-only; found: " + ", ".join(hits))

    def test_runs_in_a_fake_home_writes_only_its_report_and_never_leaks_secret_values(self):
        """Checks: Runs in a fake home writes only its report and never leaks secret values."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            repo = home / "macOS"
            (repo / "zsh").mkdir(parents=True)
            (repo / "zsh" / ".zshrc").write_text("# z\n")
            (repo / "ssh" / ".ssh").mkdir(parents=True)
            (repo / "ssh" / ".ssh" / "config").write_text("Host x\n")
            (home / ".ssh").mkdir()
            (home / ".ssh" / "id_ed25519").write_text("PRIVATE-KEY-CONTENT-DO-NOT-LEAK\n")
            (home / ".config" / "mylauncher").mkdir(parents=True)
            (home / ".config" / "mylauncher" / "secrets.env").write_text("OPENAI_KEY=supersecretvalue123\nexport OTHER = hidden456\n")
            (home / ".zshrc").symlink_to(repo / "zsh" / ".zshrc")
            (home / ".zshrc.local").write_text("export TOKEN=localsecret789\n")
            before = {p.relative_to(home).as_posix() for p in home.rglob("*")}
            out = home / "report.txt"
            env = {**clean_env(), "HOME": str(home), "STOW_PACKAGES": "zsh ssh nothere"}  # no Homebrew/uv: the script must not run them
            r = subprocess.run(["bash", str(INVENTORY), "--out", str(out)], capture_output=True, text=True, env=env, timeout=180)
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            after = {p.relative_to(home).as_posix() for p in home.rglob("*")}
            self.assertEqual(after - before, {"report.txt"}, "the script may create only the report")
            text = out.read_text(encoding="utf-8")
            for leaked in ("PRIVATE-KEY-CONTENT", "supersecretvalue123", "hidden456", "localsecret789"):
                self.assertNotIn(leaked, text)
            self.assertIn("OPENAI_KEY", text)  # the NAME is listed
            self.assertIn("OTHER", text)
            self.assertIn("[zsh] linked=1", text)
            self.assertIn("[ssh] linked=0 missing=1", text)
            self.assertIn("MISSING: .ssh/config", text)
            self.assertIn("(not a folder in", text)
            self.assertIn("end of report", text)

    def run_inventory(self, home, **extra):
        """Run migration/inventory.sh in a fake HOME and return the text of its report.

        Args:
            home: folder used as HOME (the report is written to home/report.txt).
            **extra: extra environment variables for the script.

        Returns:
            The report file text.

        Side effects:
            Runs `bash inventory.sh --out ...` (up to 180 s); asserts exit code 0. It only reads the fake HOME.
        """
        env = {**clean_env(), "HOME": str(home), **extra}  # no Homebrew/uv on PATH: nothing real may run
        out = Path(home) / "report.txt"
        r = subprocess.run(["bash", str(INVENTORY), "--out", str(out)], capture_output=True, text=True, env=env, timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return out.read_text(encoding="utf-8")

    def test_files_in_stow_local_ignore_are_not_reported_missing(self):
        # Found on the real report of 2026-11-30: code/vs-code-extensions.txt is MEANT not to be linked.
        """Checks: Files in stow local ignore are not reported missing."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            pkg = home / "macOS" / "code"
            (pkg / "Library").mkdir(parents=True)
            (pkg / "vs-code-extensions.txt").write_text("x")
            (pkg / "notes.txt").write_text("x")
            (pkg / ".stow-local-ignore").write_text("^/vs-code-extensions\\.txt$\n# a comment\n\nnotes\\.txt\n")
            text = self.run_inventory(home, STOW_PACKAGES="code")
            self.assertIn("[code] linked=0 missing=0 conflict=0 ignored=2", text)
            self.assertNotIn("MISSING: vs-code-extensions.txt", text)

    @unittest.skipUnless(HAVE_GIT, "git needed")
    def test_deny_by_default_is_judged_by_a_file_inside_an_allowed_folder(self):
        # Found on the real report: a new TOP-LEVEL name is ignored on purpose, that is not a problem.
        """Checks: Deny by default is judged by a file inside an allowed folder."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            repo = home / "macOS"
            (repo / "scripts").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            shutil.copy(TEMPLATE, repo / ".gitignore")
            text = self.run_inventory(home)
            self.assertIn("good: a new file inside scripts/ would NOT be ignored", text)
            self.assertNotIn("PROBLEM", text)
            self.assertIn("info: a new TOP-LEVEL name is ignored", text)
            shutil.copy(ROOT / "tests" / "test_migration.py", repo / ".gitignore")  # a .gitignore that is not valid rules...
            (repo / ".gitignore").write_text("*\n")  # ...the old pytest one: ignores everything
            text = self.run_inventory(home)
            self.assertIn("PROBLEM: a new file inside scripts/ would be IGNORED", text)

    def test_syncthing_default_folder_is_skipped_and_git_credentials_never_read(self):
        """Checks: Syncthing default folder is skipped and git credentials never read."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cfg = home / "Library" / "Application Support" / "Syncthing"
            cfg.mkdir(parents=True)
            (cfg / "config.xml").write_text('<configuration><folder id="abc" label="L" path="~/x" type="sendreceive"></folder>'
                                            '<defaults><folder id="" label="" path="" type="sendreceive"></folder></defaults></configuration>')
            (home / ".git-credentials").write_text("https://user:ghp_SECRETTOKENVALUE@github.com\n")
            text = self.run_inventory(home)
            self.assertIn('<folder id="abc"', text)
            self.assertNotIn('<folder id=""', text)
            self.assertIn("~/.git-credentials EXISTS", text)
            self.assertNotIn("SECRETTOKENVALUE", text)

    def test_openclaw_section_lists_names_and_versions_but_never_contents(self):
        """Checks: Openclaw section lists names and versions but never contents."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            oc = home / ".openclaw"
            (oc / "credentials").mkdir(parents=True)
            (oc / "credentials" / "token.txt").write_text("OPENCLAW-SECRET-TOKEN-VALUE")
            (oc / "openclaw.json").write_text('{"apiKey": "TOPSECRETKEYVALUE"}')
            (oc / ".env").write_text("TELEGRAM_BOT_TOKEN=telegramsecret999\n")
            skill = home / "macOS" / "claude" / "skills" / "finance"
            (skill / ".venv" / "lib" / "python3.13" / "site-packages" / "requests").mkdir(parents=True)
            (skill / ".venv" / "pyvenv.cfg").write_text("home = /opt/x/bin\nversion = 3.13.1\nuv = 0.13.10\nsecret-not-printed = zzz\n")
            (skill / "requirements.txt").write_text("requests\n")
            (skill / "SKILL.md").write_text("---\nname: finance\ndescription: do not print this long description\n---\n")
            (home / "macOS" / "claude" / "skills" / "plain").mkdir()
            text = self.run_inventory(home)
            self.assertIn("[finance]", text)
            self.assertIn("requirements.txt", text)
            self.assertIn("venv: version = 3.13.1", text)
            self.assertIn("venv: uv = 0.13.10", text)
            self.assertIn("SKILL.md name: finance", text)
            self.assertIn("[plain]", text)
            self.assertIn("(none of the usual ones)", text)
            self.assertIn("credentials", text)  # the NAME of a folder inside ~/.openclaw is listed...
            for leaked in ("OPENCLAW-SECRET-TOKEN-VALUE", "TOPSECRETKEYVALUE", "telegramsecret999", "secret-not-printed", "do not print this long description"):
                self.assertNotIn(leaked, text)  # ...but never anything inside it

    def test_the_secret_scan_warns(self):
        """Checks: The secret scan warns."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".config" / "mylauncher").mkdir(parents=True)
            fake_key = "gh" + "p_" + "A" * 36
            (home / ".crontab-note").write_text("x\n")
            # a dotfile NAME that looks like a token is enough to reach the report (names of dotfiles are listed)
            (home / (".x-" + fake_key)).write_text("")
            r = subprocess.run(["bash", str(INVENTORY), "--out", str(home / "r.txt")], capture_output=True, text=True, env={**os.environ, "HOME": str(home)}, timeout=180)
            self.assertIn("WARNING", r.stdout)

    def test_bad_option(self):
        """Checks: Bad option."""
        r = subprocess.run(["bash", str(INVENTORY), "--nope"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


@unittest.skipUnless(HAVE_GIT, "git needed")
class GitignoreTemplate(unittest.TestCase):
    """Tests of "gitignore template" (test_migration.py): 2 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: deny by default with an allow list and a safety net; template lists every folder the guide says the repo has."""
    def ignored(self, repo, path):
        """Ask git whether a path would be ignored in a repo (git check-ignore).

        Args:
            repo: path of the temp git repository.
            path: path relative to the repo, e.g. "zsh/.zshrc".

        Returns:
            True if git ignores it, False if it would be tracked.
        """
        return subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", "--", path]).returncode == 0

    def test_deny_by_default_with_an_allow_list_and_a_safety_net(self):
        """Checks: Deny by default with an allow list and a safety net."""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            shutil.copy(TEMPLATE, repo / ".gitignore")
            for rel in ("claude/token.txt", "KeePassXC/Documents/Passwords/passwords.kdbx", "docs/a.md", "newfile.txt", ".stfolder/m.txt",
                        "ssh/.ssh/id_ed25519", "ssh/.ssh/id_ed25519.pub", "myPython/.env", "mylauncher/conf/x.json.bak", "mylauncher/scripts/searx.sh",
                        "btop/.config/btop/btop.log", "zsh/.DS_Store", "mylauncher/.venv/bin/python", "mylauncher/cli/__pycache__/a.pyc", "x/secrets.env", "Backups.backupdb/x",
                        "myPython/facebook-browser-profile/Default/Cookies", "myPython/facebook-browser-profile/x.txt", "myPython/a-chrome-profile/Preferences",
                        "myPython/p/Default/Login Data", "myPython/p/Default/Local Storage/leveldb/1.log", "myPython/p/state.sqlite"):
                p = repo / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("x")
                self.assertTrue(self.ignored(repo, rel), f"{rel} must be ignored")
            for rel in ("Brewfile", "README.md", "zsh/.zshrc", "zsh/.config/starship.toml", "btop/.config/btop/btop.conf", "btop/.config/btop/themes/x.theme", "scripts/help.sh", "scripts/searx.sh",
                        "ssh/.ssh/config", "myPython/.env.example", "mylauncher/conf/myconfiguration.json", "Espanso/Library/Application Support/espanso/match/base.yml",
                        "git/.gitignore_global", "launchagents/Library/LaunchAgents/a.plist", ".github/workflows/lint.yml"):
                p = repo / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("x")
                self.assertFalse(self.ignored(repo, rel), f"{rel} must NOT be ignored")
            added = subprocess.run(["git", "-C", str(repo), "add", "-A", "--dry-run"], capture_output=True, text=True).stdout
            for private in ("claude", "KeePassXC", "kdbx", "id_ed25519", ".env'"):
                self.assertNotIn(private, added.replace(".env.example", ""))

    def test_template_lists_every_folder_the_guide_says_the_repo_has(self):
        """Checks: Template lists every folder the guide says the repo has."""
        text = TEMPLATE.read_text(encoding="utf-8")
        for name in ("Espanso", "aerospace", "btop", "code", "continue", "ghostty", "git", "launchagents", "mylauncher", "myPython", "scripts", "ssh", "zsh"):
            self.assertIn(f"!/{name}/", text)
        self.assertNotIn("!/claude/", text)
        self.assertNotIn("!/KeePassXC/", text)


@unittest.skipUnless(HAVE_BASH, "bash needed")
class AfterBrew(unittest.TestCase):
    """Tests of "after brew" (test_migration.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: dry run installs nothing; run installs only what is missing; refuses when the disk is too small and when ollama is off; the shipped list and script are sane."""
    SCRIPT = ROOT / "migration" / "after-brew.sh"

    def fake_bin(self, tmp, uv_has="", ollama_has="", ollama_running=True):
        """A folder of fake `uv` and `ollama` programs that only RECORD what they are asked to do."""
        bindir = Path(tmp) / "bin"
        bindir.mkdir()
        log = Path(tmp) / "calls.log"
        (bindir / "uv").write_text(f"""#!/bin/sh
echo "uv $*" >> '{log}'
if [ "$1 $2" = "tool list" ]; then printf '%s\n' '{uv_has}'; fi
""")
        running = "" if ollama_running else "exit 1"
        (bindir / "ollama").write_text(f"""#!/bin/sh
echo "ollama $*" >> '{log}'
{running}
if [ "$1" = "list" ]; then printf 'NAME ID SIZE MODIFIED\n'; printf '%s\n' '{ollama_has}'; fi
""")
        for f in bindir.iterdir():
            f.chmod(0o755)
        return bindir, log

    def run_script(self, tmp, bindir, listing, *args):
        """Run migration/after-brew.sh with the fake programs first in PATH.

        Args:
            tmp: temp folder used as HOME; the package list is written to tmp/x.list.
            bindir: folder with the fake `uv` and `ollama` (from fake_bin).
            listing: text of the package list (lines like "uv-tool mflux").
            *args: extra command line options for the script, e.g. "--run".

        Returns:
            The CompletedProcess (returncode, stdout, stderr).
        """
        lst = Path(tmp) / "x.list"
        lst.write_text(listing)
        env = {**os.environ, "PATH": f"{bindir}:/usr/bin:/bin", "HOME": str(tmp)}
        return subprocess.run(["bash", str(self.SCRIPT), "--list", str(lst), *args], capture_output=True, text=True, env=env, timeout=60)

    def test_dry_run_installs_nothing(self):
        """Checks: Dry run installs nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            bindir, log = self.fake_bin(tmp)
            r = self.run_script(tmp, bindir, "uv-tool mflux\nollama m1:1b 1\nmanual Do this by hand\n")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("dry run", r.stdout)
            self.assertIn("would run  uv tool install mflux", r.stdout)
            self.assertIn("would run  ollama pull m1:1b", r.stdout)
            self.assertIn("[ ] Do this by hand", r.stdout)
            calls = log.read_text()
            self.assertNotIn("tool install", calls)
            self.assertNotIn("pull", calls)

    def test_run_installs_only_what_is_missing(self):
        """Checks: Run installs only what is missing."""
        with tempfile.TemporaryDirectory() as tmp:
            bindir, log = self.fake_bin(tmp, uv_has="mflux v0.24.0", ollama_has="have:1b 1 GB now")
            r = self.run_script(tmp, bindir, "uv-tool mflux\nuv-tool ruff\nollama have:1b 1\nollama new:1b 1\n", "--run")
            self.assertEqual(r.returncode, 0, r.stderr)
            calls = log.read_text()
            self.assertIn("uv tool install ruff", calls)
            self.assertNotIn("uv tool install mflux", calls)
            self.assertIn("ollama pull new:1b", calls)
            self.assertNotIn("ollama pull have:1b", calls)
            self.assertIn("already installed", r.stdout)
            self.assertIn("already downloaded", r.stdout)

    def test_refuses_when_the_disk_is_too_small_and_when_ollama_is_off(self):
        """Checks: Refuses when the disk is too small and when ollama is off."""
        with tempfile.TemporaryDirectory() as tmp:
            bindir, log = self.fake_bin(tmp)
            r = self.run_script(tmp, bindir, "ollama huge:1t 99999999\n", "--run")
            self.assertIn("NOT ENOUGH SPACE", r.stdout)
            self.assertNotIn("pull", log.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            bindir, log = self.fake_bin(tmp, ollama_running=False)
            r = self.run_script(tmp, bindir, "ollama m:1b 1\n", "--run")
            self.assertIn("Ollama is not running", r.stdout)
            self.assertNotIn("pull", log.read_text())

    def test_the_shipped_list_and_script_are_sane(self):
        """Checks: The shipped list and script are sane."""
        self.assertEqual(subprocess.run(["bash", "-n", str(self.SCRIPT)]).returncode, 0)
        text = (ROOT / "migration" / "after-brew.list").read_text(encoding="utf-8")
        for needed in ("uv-tool  mflux", "qwen3.8:27b", "qwen3.6:27b", "nomic-embed-text:latest", "manual   OpenClaw"):
            self.assertIn(needed, text)
        # decisions of 2026-12-01: the Ollama models are documentation only (every model line is a comment); no App Store/ChatGPT lines
        active = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]
        self.assertFalse([l for l in active if l.startswith("ollama")], "the Ollama lines must stay comments")
        self.assertFalse([l for l in active if "App Store" in l or "ChatGPT" in l])
        code = "\n".join(l for l in self.SCRIPT.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        self.assertNotRegex(code, r"curl|wget|sudo|\|\s*bash|\|\s*sh\b", "after-brew.sh must never download and run an installer")


class StignoreTemplate(unittest.TestCase):
    """Tests of "stignore template" (test_migration.py): 3 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: ignores the environments and junk; nothing dangerous is active; every line is a comment or a plain pattern."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.lines = (ROOT / "migration" / "stignore.template").read_text(encoding="utf-8").splitlines()
        self.active = [l for l in self.lines if l.strip() and not l.startswith("//")]

    def test_ignores_the_environments_and_junk(self):
        """Checks: Ignores the environments and junk."""
        for must in (".venv", "venv", "node_modules", "__pycache__", "*.pyc", ".DS_Store"):
            self.assertIn(must, self.active)

    def test_nothing_dangerous_is_active(self):
        """Checks: Nothing dangerous is active."""
        self.assertNotIn(".git", self.active, ".git is an OPTIONAL decision: it must stay commented")
        self.assertNotIn("/tools", self.active)
        self.assertFalse([l for l in self.active if "(?d)" in l], "(?d) can delete files: never in the template")
        self.assertFalse([l for l in self.active if l.startswith("!")])
        for folder in ("claude", "KeePassXC", "docs", "scripts", "zsh", "mylauncher", "myPython"):
            self.assertNotIn(folder, " ".join(self.active), f"{folder} holds data that must keep syncing")

    def test_every_line_is_a_comment_or_a_plain_pattern(self):
        """Checks: Every line is a comment or a plain pattern."""
        for l in self.active:
            self.assertFalse(l.startswith(" "), repr(l))
            self.assertNotIn("//", l)


class GuideStaysTrue(unittest.TestCase):
    """Tests of "guide stays true" (test_migration.py): 23 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: registered in the docs index; every step of part a has the same shape; part b6 steps have a check and the brew 7 fix is documented; part b7 steps have a check and ssh is the answer to the push problem."""
    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.doc = (ROOT / "docs" / "migration.md").read_text(encoding="utf-8")

    def test_registered_in_the_docs_index(self):
        """Checks: Registered in the docs index."""
        self.assertIn("migration.md", (ROOT / "docs" / "README.md").read_text(encoding="utf-8"))

    def test_every_step_of_part_a_has_the_same_shape(self):
        """Checks: Every step of part a has the same shape."""
        steps = re.findall(r"^### (A\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"A{i}" for i in range(0, 13)])
        a = self.doc.split("## Part A")[1].split("## Part B")[0]
        for block in re.split(r"^### ", a, flags=re.M)[1:]:
            title = block.splitlines()[0]
            if "**Do" in block:
                self.assertIn("**Check", block, "step without a Check: " + title)

    def test_part_b6_steps_have_a_check_and_the_brew_7_fix_is_documented(self):
        """Checks: Part b6 steps have a check and the brew 7 fix is documented."""
        steps = re.findall(r"^### (B6\.\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"B6.{i}" for i in range(1, 8)])
        b6 = self.doc.split("## Part B6")[1].split("## Part B7")[0]
        for block in re.split(r"^### ", b6, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        self.assertNotIn("dump --describe --file", self.doc.replace("Older guides write `dump --describe`", ""))
        self.assertIn("Homebrew 7", self.doc)

    def test_part_b7_steps_have_a_check_and_ssh_is_the_answer_to_the_push_problem(self):
        """Checks: Part b7 steps have a check and ssh is the answer to the push problem."""
        steps = re.findall(r"^### (B7\.\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"B7.{i}" for i in range(1, 8)])
        b7 = self.doc.split("## Part B7")[1].split("### Decisions on record")[0]
        self.assertIn("REBUILD it, do not restore it", b7)
        for block in re.split(r"^### ", b7, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        self.assertIn("git remote set-url origin git@github.com:nmaximo7/macOS.git", b7)
        self.assertIn("credential-osxkeychain erase", b7)
        self.assertIn("openclaw backup create --output ~/Backups/openclaw --verify", b7)
        self.assertIn("never a token", self.doc)
        for name in ("stignore.template", "after-brew.list", "after-brew.sh"):
            self.assertIn(name, b7)
            self.assertTrue((ROOT / "migration" / name).is_file())

    def test_part_b9_documents_the_profile_incident_and_has_a_check_everywhere(self):
        """Checks: Part b9 documents the profile incident and has a check everywhere."""
        steps = re.findall(r"^### (B9\.\d+b?)\.", self.doc, flags=re.M)
        self.assertEqual(steps, ["B9.0", "B9.1", "B9.1b", "B9.2", "B9.3", "B9.4", "B9.5", "B9.6"])
        b9 = self.doc.split("## Part B9")[1].split("## Part B10")[0]
        for block in re.split(r"^### ", b9, flags=re.M)[1:]:
            if "**Do" in block:
                self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("git reset --soft origin/main", "git rm -r --cached --quiet myPython/facebook-browser-profile",
                       "git bundle create", "check-before-push.sh", 'npm "openclaw"', "type -a openclaw", "git-filter-repo"):
            self.assertIn(phrase, b9)
        self.assertNotIn("git reset --hard", b9.replace("`git reset --hard` is **not** the undo", ""))
        self.assertTrue((ROOT / "migration" / "check-before-push.sh").is_file())
        self.assertGreaterEqual(self.doc.count("check-before-push.sh"), 5)

    def test_inventory_names_the_startup_file_that_mentions_openclaw_without_printing_it(self):
        """Checks: Inventory names the startup file that mentions openclaw without printing it."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / ".zprofile").write_text('# x\nexport PATH="/h/.openclaw/bin:$PATH"\nexport OPENCLAW_TOKEN=supersecretvalue123\n')
            env = dict(os.environ, HOME=str(home), PATH=os.environ["PATH"])
            r = subprocess.run(["bash", str(INVENTORY), "--out", str(home / "r.txt")], capture_output=True, text=True, env=env, cwd=tmp)
            report = (home / "r.txt").read_text() if (home / "r.txt").exists() else r.stdout
            self.assertIn(".zprofile: line(s) 2 3", report)
            self.assertNotIn("supersecretvalue123", report + r.stdout + r.stderr)

    def test_part_b10_documents_the_openclaw_rebuild_kit(self):
        """Checks: Part b10 documents the openclaw rebuild kit."""
        steps = re.findall(r"^### (B10\.\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"B10.{i}" for i in range(1, 5)])
        b10 = self.doc.split("## Part B10")[1].split("## Part C —")[0]
        for block in re.split(r"^### ", b10, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("openclaw-rebuild.sh", "openclaw-skills.list", "feedparser==6.0.14", "--run", "BY HAND"):
            self.assertIn(phrase, b10)
        self.assertTrue((ROOT / "migration" / "openclaw-rebuild.sh").is_file())

    def test_parts_c_to_f_are_written_with_a_check_in_every_step(self):
        """Checks: Parts c to f are written with a check in every step."""
        for letter, count in (("C", 14), ("D", 9), ("E", 1), ("F", 5)):
            steps = re.findall(rf"^### ({letter}\d+)\.", self.doc, flags=re.M)
            self.assertEqual(steps, [f"{letter}{i}" for i in range(1, count + 1)], letter)
        nxt = {"C": "## Part D —", "D": "## Part E —", "E": "## Part F —", "F": "## Part G —"}
        for letter in "CDEF":
            part = self.doc.split(f"## Part {letter} —")[1].split(nxt[letter])[0]
            for block in re.split(r"^### ", part, flags=re.M)[1:]:
                self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])

    def test_parts_c_to_f_keep_the_decisions_and_the_safety_rules(self):
        """Checks: Parts c to f keep the decisions and the safety rules."""
        c_to_f = self.doc.split("## Part C —")[1].split("## Part G —")[0]
        for phrase in ("Account name", "exactly `nmaximo7`", "Not Now", "Create a recovery key", "fdesetup status", "macOS-new",
                       "xcode-select --install", "less ~/brew-install.sh", "brew shellenv", "brew doctor", "passwords.kdbx", "shasum -a 256",
                       "justtothepoint-toolkit", "Bankinter", "check-before-push.sh", "Backups/openclaw"):
            self.assertIn(phrase, c_to_f)
        self.assertNotIn("| bash", c_to_f.replace("never piping", ""))
        self.assertNotIn("stow --adopt", c_to_f.replace("never", ""))
        self.assertNotIn("git reset --hard", c_to_f)

    def test_parts_g_and_h_clone_first_then_brewfile_and_record_the_git_decision(self):
        """Checks: Parts g and h clone first then brewfile and record the git decision."""
        for letter, count in (("G", 4), ("H", 5)):
            steps = re.findall(rf"^### ({letter}\d+)\.", self.doc, flags=re.M)
            self.assertEqual(steps, [f"{letter}{i}" for i in range(1, count + 1)], letter)
        g = self.doc.split("## Part G —")[1].split("## Part H —")[0]
        h = self.doc.split("## Part H —")[1].split("## Part I —")[0]
        for part in (g, h):
            for block in re.split(r"^### ", part, flags=re.M)[1:]:
                self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        self.assertLess(self.doc.index("## Part G —"), self.doc.index("## Part H —"))
        for phrase in ("git clone https://github.com/nmaximo7/macOS.git ~/macOS", "stignore.template", "OWN .git", ".git\\n'", "**own** `.git`", "Order fix"):
            self.assertIn(phrase, g)
        for phrase in ("brew bundle install --file=~/macOS/Brewfile", "after-brew.sh --run", "macOS-new", "TLS", "cleanup --force"):
            self.assertIn(phrase, h)

    def test_c8_corrects_the_keepassxc_claim(self):
        """Checks: C8 corrects the keepassxc claim."""
        c8 = self.doc.split("### C8.")[1].split("### C9.")[0]
        self.assertIn("Correction of 2026-12-02", c8)
        self.assertIn("cp -pL", c8)
        self.assertNotIn("(it travels by hand)", self.doc)

    def test_part_i_documents_stow_with_the_safety_rules(self):
        """Checks: Part i documents stow with the safety rules."""
        steps = re.findall(r"^### (I\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"I{i}" for i in range(1, 8)])
        part = self.doc.split("## Part I —")[1].split("## Part J —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("stow-prepare.sh", "--no-folding", "stow -D", "Never `stow --adopt`", "**Never** answer a conflict with `--adopt`",
                       "--fold-packages", "MOVED.txt", "drwx------", "/bin/ls -l", "Oh My Zsh is not installed yet", "no error", "folder links", "is never used on the old Mac"):
            self.assertIn(phrase, part)
        self.assertTrue((ROOT / "migration" / "stow-prepare.sh").is_file())

    def test_part_o_verifies_and_retires_safely(self):
        """Checks: Part o verifies and retires safely."""
        steps = re.findall(r"^### (O\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"O{i}" for i in range(1, 8)])
        part = self.doc.split("## Part O —")[1].split("## The map of the parts")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("inventory.sh", "Send & Receive", "**Pause**", "Edit → Remove", "Erase All Content and Settings", "Backups.backupdb",
                       "Stop at the first failure", "Do NOT run** `ml daily-gospel-all`", "ml daily-gospel-all", "delete the old Mac's key", "Find My Mac"):
            self.assertIn(phrase, part)
        self.assertIn("The whole guide is written", self.doc)
        self.assertIn("OPTIONAL and was NOT done", self.doc)
        self.assertNotIn("rm -rf", part)
        self.assertNotIn("sudo", part)

    def test_part_n_rehearsal_has_safety_rules_and_cleanup(self):
        """Checks: Part n rehearsal has safety rules and cleanup."""
        steps = re.findall(r"^### (N\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"N{i}" for i in range(1, 9)])
        part = self.doc.split("## Part N —")[1].split("## Part O —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("tart clone", "rehearsal-clean", "tart delete rehearsal", "Never run Syncthing in the VM", "Never push from the VM",
                       "VM rehearsal", "admin", "FileVault", "Apple-silicon", "brew search tart", "df -h"):
            self.assertIn(phrase, part.replace("**Never** push", "Never push").replace("**Never run Syncthing in the VM**", "Never run Syncthing in the VM"))
        self.assertNotIn("curl", part)
        self.assertNotIn("sudo", part)

    def test_part_m_secrets_are_never_typed_on_the_command_line(self):
        """Checks: Part m secrets are never typed on the command line."""
        steps = re.findall(r"^### (M\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"M{i}" for i in range(1, 8)])
        part = self.doc.split("## Part M —")[1].split("## Part N —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("bash ~/macOS/mylauncher/setup.sh", "ml secret-set google", "**hides**", "shell history", "ml doctor",
                       "launchctl bootstrap", "launchctl bootout", "Only on the NEW Mac", "keypasswd", "bankinterPassword"):
            self.assertIn(phrase, part)
        self.assertNotIn("secret-set google myvalue\n", part.replace("`ml secret-set google myvalue`", ""))
        self.assertNotIn("rm -rf", part)

    def test_part_l_syncthing_is_receive_only_and_never_reverts(self):
        """Checks: Part l syncthing is receive only and never reverts."""
        steps = re.findall(r"^### (L\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"L{i}" for i in range(1, 10)])
        part = self.doc.split("## Part L —")[1].split("## Part M —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("Receive Only", "**Never click it.**", "/Users/nmaximo7/macOS", "Introducer", "stow -v -d ~/macOS -t ~ KeePassXC",
                       "shasum -a 256", "Only on the NEW Mac", "MacDatosMaster", "Accessibility", "Login Items"):
            self.assertIn(phrase, part)
        self.assertNotIn("--adopt ", part.replace("Never** use `--adopt`", ""))
        self.assertNotIn("rm -rf", part)

    def test_part_k_new_ssh_key_never_copies_the_old_one(self):
        """Checks: Part k new ssh key never copies the old one."""
        steps = re.findall(r"^### (K\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"K{i}" for i in range(1, 8)])
        part = self.doc.split("## Part K —")[1].split("## Part L —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("ssh-keygen -t ed25519", "ssh-add --apple-use-keychain", "pbcopy < ~/.ssh/id_ed25519.pub", "ssh -T git@github.com",
                       "git remote set-url origin git@github.com:nmaximo7/macOS.git", "never copied", "-rw-------", "Only on the NEW Mac"):
            self.assertIn(phrase, part)
        self.assertNotIn("pbcopy < ~/.ssh/id_ed25519 ", part)
        self.assertNotIn("cat ~/.ssh/id_ed25519\n", part)
        self.assertIn("Only on the NEW Mac", self.doc.split("## Part J —")[1].split("## Part K —")[0])

    def test_part_j_oh_my_zsh_keeps_the_zshrc(self):
        """Checks: Part j oh my zsh keeps the zshrc."""
        steps = re.findall(r"^### (J\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"J{i}" for i in range(1, 6)])
        part = self.doc.split("## Part J —")[1].split("## Part K —")[0]
        for block in re.split(r"^### ", part, flags=re.M)[1:]:
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        for phrase in ("KEEP_ZSHRC=yes RUNZSH=no CHSH=no sh ~/omz-install.sh", "-o ~/omz-install.sh", ".zshrc.pre-oh-my-zsh",
                       "type -a openclaw", "Do **not** run `omz update`", "/bin/ls -l ~/.zshrc"):
            self.assertIn(phrase, part)
        self.assertNotIn("| sh", part)
        self.assertNotIn("rm -rf", part)

    def test_b9_6_openclaw_app_cask_without_force(self):
        """Checks: B9 6 openclaw app cask without force."""
        b96 = self.doc.split("### B9.6.")[1].split("---")[0]
        for phrase in ("brew install --cask --adopt openclaw", 'cask "openclaw"', "do **not** add `--force`", "**Check"):
            self.assertIn(phrase, b96)

    def test_part_b8_steps_have_a_check_and_record_the_decisions(self):
        """Checks: Part b8 steps have a check and record the decisions."""
        steps = re.findall(r"^### (B8\.\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"B8.{i}" for i in range(1, 6)])
        b8 = self.doc.split("## Part B8")[1].split("## Part B9")[0]
        for block in re.split(r"^### ", b8, flags=re.M)[1:]:
            if "nothing to do" in block.splitlines()[0]:
                continue
            self.assertIn("**Check", block, "step without a Check: " + block.splitlines()[0])
        self.assertIn('cask "chatgpt"', b8)
        self.assertIn("openclaw gateway status --deep", b8)
        self.assertIn("MyWindows", b8)
        self.assertIn("Attach the file", b8)

    def test_the_brewfile_lines_of_b6_2_cover_what_mylauncher_needs(self):
        """Checks: The brewfile lines of b6 2 cover what mylauncher needs."""
        for needed in ('brew "python@3.13"', 'brew "python-tk@3.13"', 'brew "terminal-notifier"', 'brew "hugo"'):
            self.assertIn(needed, self.doc)

    def test_the_files_the_guide_names_exist(self):
        """Checks: The files the guide names exist."""
        self.assertTrue(INVENTORY.is_file() and TEMPLATE.is_file())
        self.assertIn("migration/inventory.sh", self.doc)
        self.assertIn("migration/gitignore.template", self.doc)

    def test_the_dangerous_commands_are_warned_about(self):
        """Checks: The dangerous commands are warned about."""
        self.assertIn("Do not run** `brew bundle dump --force`", self.doc)
        self.assertIn("you must never add `--force` here", self.doc)
        self.assertIn("Never `stow --adopt`", self.doc)
        self.assertIn("git rm --cached", self.doc)
        self.assertIn("Syncthing's marker", self.doc)


if __name__ == "__main__":
    unittest.main()


CHECKER = ROOT / "migration" / "check-before-push.sh"


@unittest.skipUnless(HAVE_BASH and HAVE_GIT, "bash and git needed")
class CheckBeforePush(unittest.TestCase):
    """Step 20.28: the second lock against publishing private files (the Facebook-profile incident)."""

    def git(self, repo, *args):
        """Run a git command in a repo with a fixed author and committer, and fail the test if git fails.

        Args:
            repo: path of the repository (-C).
            *args: git arguments, e.g. "add", ".".

        Returns:
            The CompletedProcess (stdout and stderr as text).
        """
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env, check=True)

    def run_check(self, repo, *args):
        """Run migration/check-before-push.sh on a repo.

        Args:
            repo: path of the repository (--repo).
            *args: extra options for the script.

        Returns:
            The CompletedProcess; the tests check its exit code and output (no check=True, so non-zero is allowed).
        """
        return subprocess.run(["bash", str(CHECKER), "--repo", str(repo), *args], capture_output=True, text=True)

    def make_pair(self, tmp):
        """Make a pretend remote and a clone of it, so there is something to push to.

        Args:
            tmp: folder in which origin/ and work/ are created.

        Returns:
            Path of the clone (work/); origin has one commit with README.md on branch main.
        """
        origin = Path(tmp) / "origin"
        origin.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main", str(origin)], check=True)
        (origin / "README.md").write_text("hi")
        self.git(origin, "add", "."); self.git(origin, "commit", "-qm", "base")
        work = Path(tmp) / "work"
        subprocess.run(["git", "clone", "-q", str(origin), str(work)], check=True)
        return work

    def test_syntax_and_help(self):
        """Checks: Syntax and help."""
        self.assertEqual(subprocess.run(["bash", "-n", str(CHECKER)]).returncode, 0)
        r = subprocess.run(["bash", str(CHECKER), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("USAGE", r.stdout)

    def test_not_a_repository_is_exit_2(self):
        """Checks: Not a repository is exit 2."""
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_check(tmp).returncode, 2)

    def test_clean_repo_is_ok(self):
        """Checks: Clean repo is ok."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            (work / "a.py").write_text("print(1)")
            self.git(work, "add", "."); self.git(work, "commit", "-qm", "a")
            r = self.run_check(work, "--all-tracked")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("RESULT: OK", r.stdout)

    def test_unpushed_browser_profile_stops(self):
        """Checks: Unpushed browser profile stops."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            prof = work / "myPython" / "facebook-browser-profile" / "Default"
            (prof / "Local Storage").mkdir(parents=True)
            (prof / "Cookies").write_text("x")
            (prof / "Local Storage" / "a").write_text("y")
            (work / "ok.py").write_text("print(1)")
            self.git(work, "add", "-A"); self.git(work, "commit", "-qm", "bad")
            r = self.run_check(work)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn("facebook-browser-profile", r.stdout)
            self.assertIn("STOP", r.stdout)
            self.assertNotIn("ok.py   (", r.stdout)

    def test_history_counts_even_if_the_next_commit_deleted_the_file(self):
        """Checks: History counts even if the next commit deleted the file."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            (work / "id_ed25519").write_text("x")
            self.git(work, "add", "-A"); self.git(work, "commit", "-qm", "key")
            self.git(work, "rm", "-q", "id_ed25519"); self.git(work, "commit", "-qm", "oops removed")
            self.assertEqual(self.run_check(work).returncode, 1)

    def test_fix_with_soft_reset_makes_it_pass(self):
        """Checks: Fix with soft reset makes it pass."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            d = work / "myPython" / "x-browser-profile"
            d.mkdir(parents=True)
            (d / "Cookies").write_text("x")
            (work / "ok.py").write_text("1")
            self.git(work, "add", "-A"); self.git(work, "commit", "-qm", "bad")
            self.git(work, "reset", "-q", "--soft", "origin/main")
            self.git(work, "rm", "-r", "-q", "--cached", "myPython/x-browser-profile")
            r = self.run_check(work)
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_staged_secret_by_content_never_prints_the_secret(self):
        """Checks: Staged secret by content never prints the secret."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            secret = "AKIA" + "ABCDEFGHIJKLMNOP"
            (work / "conf.txt").write_text("key=" + secret + "\n")
            self.git(work, "add", "conf.txt")
            r = self.run_check(work)
            self.assertEqual(r.returncode, 1)
            self.assertIn("conf.txt", r.stdout)
            self.assertNotIn(secret, r.stdout + r.stderr)

    def test_big_file_and_env_example_allowed(self):
        """Checks: Big file and env example allowed."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            (work / ".env.example").write_text("TOKEN=\n")
            self.git(work, "add", "-A")
            self.assertEqual(self.run_check(work).returncode, 0)
            (work / "big.bin").write_bytes(b"\0" * (6 * 1024 * 1024))
            self.git(work, "add", "-A")
            r = self.run_check(work)
            self.assertEqual(r.returncode, 1)
            self.assertIn("bigger than", r.stdout)

    def test_never_changes_the_repository(self):
        """Checks: Never changes the repository."""
        with tempfile.TemporaryDirectory() as tmp:
            work = self.make_pair(tmp)
            (work / "Cookies").write_text("x")
            self.git(work, "add", "-A")
            before = self.git(work, "status", "--porcelain").stdout
            self.run_check(work, "--all-tracked")
            self.assertEqual(before, self.git(work, "status", "--porcelain").stdout)

    def test_script_contains_no_mutating_git_command(self):
        """Checks: Script contains no mutating git command."""
        code = "\n".join(l for l in CHECKER.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        for bad in ("git add", "git commit", "git push", "git reset", "git rm", "git fetch", "git clean", "g add", "g rm", "g reset", "g push", "g commit"):
            self.assertNotIn(bad, code)


REBUILD = ROOT / "migration" / "openclaw-rebuild.sh"
SKILLS_LIST = ROOT / "migration" / "openclaw-skills.list"


@unittest.skipUnless(HAVE_BASH, "bash needed")
class OpenClawRebuild(unittest.TestCase):
    """Step 20.31: the script that recreates the per-skill environments (fake python3.99, temp folders)."""

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.skills = self.root / "skills"
        for s in ("s1", "s2"):
            (self.skills / s).mkdir(parents=True)
        (self.skills / "s2" / "requirements.txt").write_text("pkgC==3\n")
        (self.root / "bin").mkdir()
        self.log = self.root / "fake.log"
        fake = self.root / "bin" / "python3.99"
        fake.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "-m" ] && [ "$2" = "venv" ]; then\n'
            '  mkdir -p "$3/bin"\n'
            '  printf \'#!/bin/sh\\necho "$@" >> "$FAKE_LOG"\\nexit 0\\n\' > "$3/bin/python"\n'
            '  chmod +x "$3/bin/python"; echo "venv $3" >> "$FAKE_LOG"; exit 0\n'
            "fi\nexit 0\n")
        fake.chmod(0o755)
        self.list = self.root / "x.list"
        self.list.write_text("# c\npip s1 3.99 pkgA==1 pkgB\nreq s2 3.99 requirements.txt\nmanual do this by hand\n")
        self.env = dict(os.environ, FAKE_LOG=str(self.log), PATH=f"{self.root / 'bin'}:{os.environ['PATH']}", HOME=str(self.root))

    def tearDown(self):
        """Clean up after each test."""
        self.tmp.cleanup()

    def run_it(self, *args, lst=None):
        """Run migration/openclaw-rebuild.sh with the fake skills folder, package list and PATH set up by setUp.

        Args:
            *args: extra options for the script, e.g. "--run".
            lst: path of another package list to use instead of self.list (default None).

        Returns:
            The CompletedProcess (returncode, stdout, stderr).
        """
        return subprocess.run(["bash", str(REBUILD), "--skills-dir", str(self.skills), "--list", str(lst or self.list), *args],
                              capture_output=True, text=True, env=self.env)

    def test_syntax_and_help(self):
        """Checks: Syntax and help."""
        self.assertEqual(subprocess.run(["bash", "-n", str(REBUILD)]).returncode, 0)
        r = subprocess.run(["bash", str(REBUILD), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("DRY RUN", r.stdout)

    def test_dry_run_changes_nothing(self):
        """Checks: Dry run changes nothing."""
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("would run", r.stdout)
        self.assertFalse((self.skills / "s1" / ".venv").exists())
        self.assertFalse(self.log.exists())
        self.assertIn("BY HAND", r.stdout)
        self.assertIn("do this by hand", r.stdout)

    def test_run_builds_the_venvs_with_the_listed_packages_and_is_idempotent(self):
        """Checks: Run builds the venvs with the listed packages and is idempotent."""
        r = self.run_it("--run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.skills / "s1" / ".venv" / "bin" / "python").is_file())
        text = self.log.read_text()
        self.assertIn("-m pip install --disable-pip-version-check --quiet pkgA==1 pkgB", text)
        self.assertIn(f"-r {self.skills / 's2' / 'requirements.txt'}", text)
        size = len(text)
        r2 = self.run_it("--run")
        self.assertEqual(r2.returncode, 0)
        self.assertIn("ok (exists)", r2.stdout)
        self.assertEqual(len(self.log.read_text()), size + 2 * len("-c pass\n"))  # only the two health checks, no new install

    def test_a_broken_venv_is_reported_and_never_touched(self):
        """Checks: A broken venv is reported and never touched."""
        b = self.skills / "s1" / ".venv" / "bin"
        b.mkdir(parents=True)
        (b / "python").write_text("#!/bin/sh\nexit 1\n")
        (b / "python").chmod(0o755)
        r = self.run_it("--run")
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not start", r.stdout)
        self.assertEqual((b / "python").read_text(), "#!/bin/sh\nexit 1\n")

    def test_missing_python_and_missing_skill_are_explained(self):
        """Checks: Missing python and missing skill are explained."""
        self.list.write_text("pip s1 3.98 pkgA\npip nothere 3.99 pkgB\n")
        r = self.run_it()
        self.assertEqual(r.returncode, 1)
        self.assertIn("brew install python@3.98", r.stdout)
        self.assertIn("MISSING", r.stdout)

    def test_script_has_no_destructive_or_privileged_command(self):
        """Checks: Script has no destructive or privileged command."""
        code = "\n".join(l for l in REBUILD.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        for bad in ("sudo", "rm -", "rm \"", "curl", "wget", "git ", "chmod", "mv "):
            self.assertNotIn(bad, code.replace("mv \\\"", "").replace("mv \"$dir", ""))

    def test_the_real_list_names_the_skills_of_the_inventory(self):
        """Checks: The real list names the skills of the inventory."""
        text = SKILLS_LIST.read_text(encoding="utf-8")
        for needed in ("pip    daily-gospel", "pip    openclaw-feeds", "feedparser==6.0.14", "req    finance", "req    mac-setup-expert", "npm    local-search", "3.13", "3.15"):
            self.assertIn(needed, text)


PREPARE = ROOT / "migration" / "stow-prepare.sh"


@unittest.skipUnless(HAVE_BASH, "bash needed")
class StowPrepare(unittest.TestCase):
    """Step 20.34: the script that moves conflicting files away (never deletes) before stow."""

    def setUp(self):
        """Create the fixtures of each test (it runs again before every test method, so tests never share state)."""
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "macOS"
        self.home = self.root / "home"
        self.bk = self.root / "bk"
        self.home.mkdir()
        self.put(self.repo / "zsh" / ".zshrc", "from repo\n")
        self.put(self.repo / "ssh" / ".ssh" / "config", "Host x\n")
        self.put(self.repo / "code" / "Library" / "Application Support" / "Code" / "User" / "settings.json", "{}\n")
        self.put(self.repo / "KeePassXC" / "Documents" / "Passwords" / "passwords.kdbx", "db\n")

    def tearDown(self):
        """Clean up after each test."""
        self.tmp.cleanup()

    @staticmethod
    def put(path, text):
        """Write a text file, creating missing parent folders (static helper).

        Args:
            path: Path of the file.
            text: its content.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_it(self, *args, packages="zsh ssh code ghost"):
        """Run migration/stow-prepare.sh against the fake repo and fake home built in setUp.

        Args:
            *args: extra options for the script, e.g. "--run".
            packages: space-separated stow package names (default "zsh ssh code ghost").

        Returns:
            The CompletedProcess (returncode, stdout, stderr).
        """
        return subprocess.run(["bash", str(PREPARE), "--repo", str(self.repo), "--home", str(self.home), "--packages", packages,
                               "--backup-dir", str(self.bk), *args], capture_output=True, text=True)

    def test_syntax_and_help(self):
        """Checks: Syntax and help."""
        self.assertEqual(subprocess.run(["bash", "-n", str(PREPARE)]).returncode, 0)
        r = subprocess.run(["bash", str(PREPARE), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("never deleted", r.stdout)

    def test_dry_run_changes_nothing_and_says_what_it_would_do(self):
        """Checks: Dry run changes nothing and says what it would do."""
        self.put(self.home / ".zshrc", "from the mac\n")
        r = self.run_it()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("MOVE   .zshrc", r.stdout)
        self.assertIn("DIFFERENT", r.stdout)
        self.assertEqual((self.home / ".zshrc").read_text(), "from the mac\n")
        self.assertFalse(self.bk.exists())
        self.assertFalse((self.home / ".ssh").exists())
        self.assertIn("not a folder in the repository: skipped", r.stdout)
        self.assertNotIn("ghost", r.stdout.split("NEXT")[1])   # a skipped package is not offered to stow

    def test_run_moves_to_the_backup_keeps_content_and_is_idempotent(self):
        """Checks: Run moves to the backup keeps content and is idempotent."""
        self.put(self.home / ".zshrc", "from the mac\n")
        self.put(self.home / "Library" / "Application Support" / "Code" / "User" / "settings.json", "mine\n")
        r = self.run_it("--run")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertEqual((self.bk / ".zshrc").read_text(), "from the mac\n")
        self.assertEqual((self.bk / "Library" / "Application Support" / "Code" / "User" / "settings.json").read_text(), "mine\n")
        moved = (self.bk / "MOVED.txt").read_text().splitlines()
        self.assertIn(".zshrc", moved)
        self.assertEqual(oct(os.stat(self.home / ".ssh").st_mode & 0o777), "0o700")
        r2 = subprocess.run(["bash", str(PREPARE), "--repo", str(self.repo), "--home", str(self.home), "--packages", "zsh ssh code",
                             "--backup-dir", str(self.root / "bk2"), "--run"], capture_output=True, text=True)
        self.assertEqual(r2.returncode, 0)
        self.assertIn("moved 0", r2.stdout)
        self.assertFalse((self.root / "bk2").exists())

    def test_a_link_into_the_repository_is_left_alone_and_a_link_elsewhere_is_moved(self):
        """Checks: A link into the repository is left alone and a link elsewhere is moved."""
        os.symlink(self.repo / "zsh" / ".zshrc", self.home / ".zshrc")
        r = self.run_it("--run", packages="zsh")
        self.assertIn("already linked 1", r.stdout)
        self.assertTrue((self.home / ".zshrc").is_symlink())
        other = self.root / "elsewhere"
        other.write_text("x")
        (self.home / ".zshrc").unlink()
        os.symlink(other, self.home / ".zshrc")
        r = self.run_it("--run", packages="zsh")
        self.assertIn("a link that points somewhere else", r.stdout)
        self.assertTrue(other.exists())   # the target of the link is never touched
        self.assertTrue((self.bk / ".zshrc").is_symlink())

    def test_a_folder_in_the_way_of_a_file_is_manual_and_exit_1(self):
        """Checks: A folder in the way of a file is manual and exit 1."""
        (self.home / ".zshrc").mkdir()
        (self.home / ".zshrc" / "keep").write_text("x")
        r = self.run_it("--run", packages="zsh")
        self.assertEqual(r.returncode, 1)
        self.assertIn("MANUAL", r.stdout)
        self.assertTrue((self.home / ".zshrc" / "keep").exists())
        self.assertNotIn("NEXT", r.stdout)

    def test_a_file_where_a_parent_folder_is_needed_is_manual(self):
        """Checks: A file where a parent folder is needed is manual."""
        (self.home / ".ssh").write_text("i am a file")
        r = self.run_it("--run", packages="ssh")
        self.assertEqual(r.returncode, 1)
        self.assertIn("is a FILE", r.stdout)
        self.assertEqual((self.home / ".ssh").read_text(), "i am a file")

    def test_fold_package_moves_a_real_folder_and_accepts_a_folder_link(self):
        """Checks: Fold package moves a real folder and accepts a folder link."""
        self.put(self.home / "Documents" / "Passwords" / "passwords.kdbx", "old\n")
        r = self.run_it("--run", packages="")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual((self.bk / "Documents" / "Passwords" / "passwords.kdbx").read_text(), "old\n")
        self.assertFalse((self.home / "Documents" / "Passwords").exists())
        os.symlink(self.repo / "KeePassXC" / "Documents" / "Passwords", self.home / "Documents" / "Passwords")
        r2 = subprocess.run(["bash", str(PREPARE), "--repo", str(self.repo), "--home", str(self.home), "--packages", "",
                             "--backup-dir", str(self.root / "bk3")], capture_output=True, text=True)
        self.assertIn("already linked 1", r2.stdout)
        self.assertNotIn("MOVE", r2.stdout)

    def test_a_folder_link_into_the_repository_counts_as_linked_and_the_repo_file_is_never_moved(self):
        # The real incident (2026-12-03): ~/.config/ghostty is a folder link into the repository, so
        # ~/.config/ghostty/config LOOKS like a real file. Moving it would move the repository's own file.
        """Checks: A folder link into the repository counts as linked and the repo file is never moved."""
        self.put(self.repo / "ghostty" / ".config" / "ghostty" / "config", "theme = x\n")
        (self.home / ".config").mkdir()
        os.symlink(self.repo / "ghostty" / ".config" / "ghostty", self.home / ".config" / "ghostty")
        for extra in ("--run", ):
            r = self.run_it(extra, packages="ghostty")
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("already linked 1", r.stdout)
            self.assertNotIn("MOVE", r.stdout)
        self.assertEqual((self.repo / "ghostty" / ".config" / "ghostty" / "config").read_text(), "theme = x\n")
        self.assertFalse(self.bk.exists())

    def test_a_folder_link_that_leads_to_another_file_is_manual_and_nothing_moves(self):
        """Checks: A folder link that leads to another file is manual and nothing moves."""
        self.put(self.repo / "ghostty" / ".config" / "ghostty" / "config", "theme = x\n")
        self.put(self.repo / "other" / "dir" / "config", "other\n")
        (self.home / ".config").mkdir()
        os.symlink(self.repo / "other" / "dir", self.home / ".config" / "ghostty")
        r = self.run_it("--run", packages="ghostty")
        self.assertEqual(r.returncode, 1)
        self.assertIn("MANUAL", r.stdout)
        self.assertTrue((self.repo / "other" / "dir" / "config").exists())

    def test_stow_local_ignore_is_honoured(self):
        """Checks: Stow local ignore is honoured."""
        self.put(self.repo / "zsh" / ".stow-local-ignore", "^/ignored\\.txt\nREADME.*\n")
        self.put(self.repo / "zsh" / "ignored.txt", "x")
        self.put(self.repo / "zsh" / "README.md", "x")
        self.put(self.home / "ignored.txt", "mine")
        self.put(self.home / "README.md", "mine")
        r = self.run_it("--run", packages="zsh")
        self.assertEqual((self.home / "ignored.txt").read_text(), "mine")
        self.assertEqual((self.home / "README.md").read_text(), "mine")
        self.assertNotIn("ignored.txt", r.stdout)

    def test_script_never_deletes_and_never_runs_stow(self):
        """Checks: Script never deletes and never runs stow."""
        code = "\n".join(l for l in PREPARE.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
        for bad in ("sudo", "rm ", "rm -", "unlink", "--adopt", "curl", "wget", "git add", "git commit", "git push"):
            self.assertNotIn(bad, code)
        for line in code.splitlines():
            self.assertFalse(line.lstrip().startswith("stow "), line)
