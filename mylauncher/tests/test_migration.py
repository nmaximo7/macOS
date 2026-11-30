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
HAVE_BASH = shutil.which("bash") is not None


@unittest.skipUnless(HAVE_BASH, "bash needed")
class InventoryIsReadOnly(unittest.TestCase):
    def test_syntax(self):
        r = subprocess.run(["bash", "-n", str(INVENTORY)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_command_that_changes_anything(self):
        # Static check of the CODE (comments removed): the script must not contain any of these.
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
            env = {**os.environ, "HOME": str(home), "STOW_PACKAGES": "zsh ssh nothere"}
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

    def test_the_secret_scan_warns(self):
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
        r = subprocess.run(["bash", str(INVENTORY), "--nope"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


@unittest.skipUnless(HAVE_GIT, "git needed")
class GitignoreTemplate(unittest.TestCase):
    def ignored(self, repo, path):
        return subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", "--", path]).returncode == 0

    def test_deny_by_default_with_an_allow_list_and_a_safety_net(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            shutil.copy(TEMPLATE, repo / ".gitignore")
            for rel in ("claude/token.txt", "KeePassXC/Documents/Passwords/passwords.kdbx", "docs/a.md", "newfile.txt", ".stfolder/m.txt",
                        "ssh/.ssh/id_ed25519", "ssh/.ssh/id_ed25519.pub", "myPython/.env", "mylauncher/conf/x.json.bak", "mylauncher/scripts/searx.sh",
                        "zsh/.DS_Store", "mylauncher/.venv/bin/python", "mylauncher/cli/__pycache__/a.pyc", "x/secrets.env", "Backups.backupdb/x"):
                p = repo / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("x")
                self.assertTrue(self.ignored(repo, rel), f"{rel} must be ignored")
            for rel in ("Brewfile", "README.md", "zsh/.zshrc", "zsh/.config/starship.toml", "scripts/help.sh", "scripts/searx.sh",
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
        text = TEMPLATE.read_text(encoding="utf-8")
        for name in ("Espanso", "aerospace", "code", "continue", "ghostty", "git", "launchagents", "mylauncher", "myPython", "scripts", "ssh", "zsh"):
            self.assertIn(f"!/{name}/", text)
        self.assertNotIn("!/claude/", text)
        self.assertNotIn("!/KeePassXC/", text)


class GuideStaysTrue(unittest.TestCase):
    def setUp(self):
        self.doc = (ROOT / "docs" / "migration.md").read_text(encoding="utf-8")

    def test_registered_in_the_docs_index(self):
        self.assertIn("migration.md", (ROOT / "docs" / "README.md").read_text(encoding="utf-8"))

    def test_every_step_of_part_a_has_the_same_shape(self):
        steps = re.findall(r"^### (A\d+)\.", self.doc, flags=re.M)
        self.assertEqual(steps, [f"A{i}" for i in range(0, 13)])
        a = self.doc.split("## Part A")[1].split("## Part B")[0]
        for block in re.split(r"^### ", a, flags=re.M)[1:]:
            title = block.splitlines()[0]
            if "**Do" in block:
                self.assertIn("**Check", block, "step without a Check: " + title)

    def test_the_files_the_guide_names_exist(self):
        self.assertTrue(INVENTORY.is_file() and TEMPLATE.is_file())
        self.assertIn("migration/inventory.sh", self.doc)
        self.assertIn("migration/gitignore.template", self.doc)

    def test_the_dangerous_commands_are_warned_about(self):
        self.assertIn("Do not run** `brew bundle dump --force`", self.doc)
        self.assertIn("you must never add `--force` here", self.doc)
        self.assertIn("Never `stow --adopt`", self.doc)
        self.assertIn("git rm --cached", self.doc)
        self.assertIn("Syncthing's marker", self.doc)


if __name__ == "__main__":
    unittest.main()
