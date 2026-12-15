"""Step 20.54: the guard of tests/support.py keeps the tests away from the real Mac (Keychain, clipboard, Docker...).

Run alone:  cd tests && python3 -m unittest test_guard
"""

import shutil
import subprocess
import unittest

import support


class Guard(unittest.TestCase):
    """Tests of the guard: blocked programs behave as "not installed", other programs work."""

    def test_blocked_programs_are_refused_like_on_linux(self):
        """Checks: running security, pbcopy, osascript, open... raises FileNotFoundError (and is recorded)."""
        for program in ("security", "pbcopy", "osascript", "open", "docker", "launchctl"):
            with self.assertRaises(FileNotFoundError, msg=program):
                subprocess.run([program, "x"], capture_output=True)
        self.assertTrue(any("security" in call or "docker" in call for call in support.BLOCKED_CALLS))

    def test_a_command_string_and_a_path_are_blocked_too(self):
        """Checks: "/usr/bin/security ..." (a path) and a one-string command are blocked."""
        with self.assertRaises(FileNotFoundError):
            subprocess.run(["/usr/bin/security", "list-keychains"], capture_output=True)
        with self.assertRaises(FileNotFoundError):
            subprocess.run("security list-keychains", shell=False, capture_output=True)

    def test_which_does_not_find_blocked_programs(self):
        """Checks: shutil.which("pbcopy") is None, so code that asks "is it installed?" gets the Linux answer."""
        self.assertIsNone(shutil.which("pbcopy"))
        self.assertIsNone(shutil.which("/usr/bin/security"))

    def test_harmless_programs_still_run(self):
        """Checks: `echo` and `sh` are not blocked."""
        done = subprocess.run(["sh", "-c", "echo hi"], capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), "hi")

    def test_the_guard_is_installed_once(self):
        """Checks: calling install_guard() again does not wrap twice."""
        before = subprocess.Popen.__init__
        support.install_guard()
        self.assertIs(subprocess.Popen.__init__, before)


    def test_mflux_programs_and_the_cocoa_libraries_are_blocked(self):
        """Checks: Mflux programs and the cocoa libraries are blocked (Step 20.55)."""
        import sys
        with self.assertRaises(FileNotFoundError):
            subprocess.run(["/x/.venv/bin/mflux-generate-flux2", "--prompt", "a fox"])
        for module in ("AppKit", "Quartz", "objc"):
            self.assertIsNone(sys.modules.get(module, None), module)


if __name__ == "__main__":
    unittest.main()
