"""Step 20.68: check-website, check-links and shrink-images must show their output (the capturing default runner is not used)."""

import subprocess
import unittest
from unittest import mock

import support  # noqa: F401
import mylauncher as M


class LiveRunnerTests(unittest.TestCase):
    """live_runner: replaces the capturing default runner, keeps a runner injected by a test."""

    def test_default_runner_is_replaced_by_a_live_subprocess(self):
        """The default runner (captures output) must NOT be used: the child writes to the terminal."""
        with mock.patch.object(M.subprocess, "run") as run:
            M.live_runner(M.default_runner)(["echo", "x"], "/tmp")
        run.assert_called_once()
        self.assertNotIn("capture_output", run.call_args.kwargs)
        self.assertEqual(run.call_args.kwargs["cwd"], "/tmp")

    def test_none_is_replaced_too(self):
        """No runner at all also means a live subprocess."""
        with mock.patch.object(M.subprocess, "run") as run:
            M.live_runner(None)(["echo"], "/tmp")
        run.assert_called_once()

    def test_a_test_runner_is_kept(self):
        """A fake runner given by a test stays in charge."""
        fake = lambda cmd, cwd: 0  # noqa: E731
        self.assertIs(M.live_runner(fake), fake)


if __name__ == "__main__":
    unittest.main()
