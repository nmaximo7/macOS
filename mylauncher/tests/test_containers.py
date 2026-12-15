"""Step 20.42: `ml container start|stop NAME` (kasm, tor-browser, gimp, ubuntu, hollywood). No Docker, no network: a fake `docker`."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "cli"))

import mycontainers  # noqa: E402


class FakeDocker:
    """Remembers which containers exist. Answers the few `docker` commands the module uses."""

    def __init__(self, up=True, fail_run=False, stubborn=False, slow=0):
        """Create the fake Docker.

        Args:
            up: False makes `docker info` fail (Docker Desktop not running).
            fail_run: True makes `docker run` fail with "pull access denied".
            stubborn: True means stopped/removed containers do NOT disappear.
            slow: stored but not read anywhere in this file (the tests use the
                slow_exists helper instead).

        Attributes:
            calls: every command received; exist / running: container names.
        """
        self.calls, self.exist, self.running, self.up, self.fail_run, self.stubborn = [], set(), set(), up, fail_run, stubborn
        self.slow = slow  # Docker deletes a --rm container this many checks AFTER it stopped (the bug of the first version)
        self.lingering = set()

    def __call__(self, cmd, **kw):
        """Answer one `docker` command and update the pretend containers.

        Args:
            cmd: the command as a list, e.g. ["docker", "stop", "ml-kasm"].
            **kw: ignored (the real runner takes input, timeout...).

        Returns:
            SimpleNamespace(returncode, stdout, stderr). Understood: info, ps (-a,
            -q, --format, name filter), run, stop (a --rm container disappears unless
            `stubborn`) and rm -f. Anything else succeeds silently.

        Note:
            Not reproduced: images, ports, volumes, networks, pulling or real timing.
        """
        self.calls.append(list(cmd))
        out, code = "", 0
        if cmd[:2] == ["docker", "info"]:
            code = 0 if self.up else 1
        elif cmd[:4] == ["docker", "ps", "-a", "--format"]:
            out = "".join(f"id-{n} {n}\n" for n in sorted(self.exist))
        elif cmd[:4] == ["docker", "ps", "-a", "-q"] and len(cmd) == 4:
            out = "".join(f"id-{n}\n" for n in sorted(self.exist))
        elif cmd[:3] == ["docker", "ps", "-a"] or cmd[:2] == ["docker", "ps"]:
            name = cmd[-1].replace("name=^/", "").rstrip("$")
            pool = self.exist if "-a" in cmd else self.running
            out = "abc123\n" if name in pool else ""
        elif cmd[:2] == ["docker", "run"]:
            if self.fail_run:
                return SimpleNamespace(returncode=1, stdout="", stderr="pull access denied")
            name = cmd[cmd.index("--name") + 1]
            self.exist.add(name), self.running.add(name)
        elif cmd[:2] == ["docker", "stop"]:
            self.running.discard(cmd[-1])
            if not self.stubborn:  # --rm: stopping deletes it
                self.exist.discard(cmd[-1])
        elif cmd[:3] == ["docker", "rm", "-f"] and not self.stubborn:
            for arg in cmd[3:]:
                arg = arg[3:] if arg.startswith("id-") else arg
                self.exist.discard(arg), self.running.discard(arg)
        return SimpleNamespace(returncode=code, stdout=out, stderr="")


class Notes:
    """Fake notification sender: remembers (title, text) pairs in .sent. Passed as notify= to go()."""

    def __init__(self):
        """Start with an empty list of notifications."""
        self.sent = []

    def __call__(self, title, text):
        """Record a notification instead of showing it.

        Args:
            title: notification title.
            text: notification body.

        Used as `notify=` in go(); tests check `.sent`.
        """
        self.sent.append((title, text))


def go(action, key, docker, **kw):
    """Run mycontainers.main_action with everything slow or noisy switched off.

    Args:
        action: "start" or "stop".
        key: container key from mycontainers.SPECS ("kasm", "gimp", "ubuntu"...).
        docker: a FakeDocker, used as the command runner.
        **kw: more options for main_action; `sleep` and `is_open` default to
            "do nothing" and "the port is open", `say` is always silent.

    Returns:
        what main_action returns: (exit code, message text).
    """
    kw.setdefault("sleep", lambda s: None)
    kw.setdefault("is_open", lambda h, p: True)
    return mycontainers.main_action(action, key, run=docker, say=lambda *_: None, **kw)


class Commands(unittest.TestCase):
    """Tests of "commands" (test_containers.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: every container is removed when it stops; the images you asked for; web desktops only listen on this mac with their own port; shell containers are interactive."""
    def test_every_container_is_removed_when_it_stops(self):
        """Checks: Every container is removed when it stops."""
        for spec in mycontainers.SPECS.values():
            self.assertIn("--rm", mycontainers.run_command(spec), spec.key)
            self.assertEqual(spec.name, f"ml-{spec.key}")

    def test_the_images_you_asked_for(self):
        """Checks: The images you asked for."""
        images = {k: s.image for k, s in mycontainers.SPECS.items()}
        self.assertEqual(images, {"kasm": "kasmweb/ubuntu-noble-desktop:1.19.0", "tor-browser": "kasmweb/tor-browser:1.19.0", "gimp": "kasmweb/gimp:1.19.0",
                                  "ubuntu": "ubuntu:26.10", "hollywood": "bcbcarl/hollywood"})

    def test_web_desktops_only_listen_on_this_mac_with_their_own_port(self):
        """Checks: Web desktops only listen on this mac with their own port."""
        ports = []
        for key in ("kasm", "tor-browser", "gimp"):
            cmd = mycontainers.run_command(mycontainers.SPECS[key])
            self.assertIn("-d", cmd)
            self.assertIn("--shm-size=512m", cmd)
            self.assertIn("VNC_PW=password", cmd)
            publish = cmd[cmd.index("-p") + 1]
            self.assertTrue(publish.startswith("127.0.0.1:"), publish)
            ports.append(publish)
        self.assertEqual(len(set(ports)), 3)
        self.assertEqual(ports[0], "127.0.0.1:6901:6901")

    def test_shell_containers_are_interactive(self):
        """Checks: Shell containers are interactive."""
        self.assertEqual(mycontainers.run_command(mycontainers.SPECS["ubuntu"]), ["docker", "run", "--rm", "-it", "--name", "ml-ubuntu", "ubuntu:26.10", "bash"])
        self.assertEqual(mycontainers.run_command(mycontainers.SPECS["hollywood"]), ["docker", "run", "--rm", "-it", "--name", "ml-hollywood", "bcbcarl/hollywood"])


class StartStop(unittest.TestCase):
    """Tests of "start stop" (test_containers.py): 12 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: kasm start notifies with user and password then stop removes; start twice does not run twice; stop when nothing runs or docker is off; a container that takes a moment to disappear is waited for."""
    def test_kasm_start_notifies_with_user_and_password_then_stop_removes(self):
        """Checks: Kasm start notifies with user and password then stop removes."""
        docker, notes = FakeDocker(), Notes()
        code, text = go("start", "kasm", docker, notify=notes)
        self.assertEqual(code, 0)
        self.assertEqual(len(notes.sent), 1)
        title, body = notes.sent[0]
        self.assertIn("ready", title)
        for part in ("https://localhost:6901", "kasm_user", "password"):
            self.assertIn(part, body)
            self.assertIn(part, text)
        self.assertIn("ml-kasm", docker.exist)
        code, text = go("stop", "kasm", docker)
        self.assertEqual(code, 0)
        self.assertNotIn("ml-kasm", docker.exist)  # really gone, not only stopped
        self.assertIn("removed", text)
        self.assertIn(["docker", "rm", "-f", "ml-kasm"], docker.calls)

    def test_start_twice_does_not_run_twice(self):
        """Checks: Start twice does not run twice."""
        docker, notes = FakeDocker(), Notes()
        go("start", "gimp", docker, notify=notes)
        runs = sum(1 for c in docker.calls if c[:2] == ["docker", "run"])
        code, text = go("start", "gimp", docker, notify=notes)
        self.assertEqual(code, 0)
        self.assertEqual(runs, sum(1 for c in docker.calls if c[:2] == ["docker", "run"]))
        self.assertIn("already running", text)
        self.assertIn("https://localhost:6903", text)

    def test_stop_when_nothing_runs_or_docker_is_off(self):
        """Checks: Stop when nothing runs or docker is off."""
        self.assertIn("not running", go("stop", "tor-browser", FakeDocker())[1])
        code, text = go("stop", "tor-browser", FakeDocker(up=False))
        self.assertEqual(code, 0)
        self.assertIn("Docker is not running", text)

    def test_a_container_that_takes_a_moment_to_disappear_is_waited_for(self):
        """Checks: A container that takes a moment to disappear is waited for."""
        docker = FakeDocker()
        go("start", "kasm", docker)
        real_exists = mycontainers.exists
        checks = {"n": 0}
        def slow_exists(spec, run=None):
            """Pretend the container is still there for the first 4 checks.

            Replaces mycontainers.exists for one test, to copy how Docker deletes a --rm
            container a little AFTER it stopped. After 4 checks it asks the real function.

            Args:
                spec: the container spec (passed on to the real function).
                run: the command runner (passed on).

            Returns:
                True while still "lingering", then the real answer.
            """
            checks["n"] += 1
            return checks["n"] <= 4 or real_exists(spec, run)  # "still there" for the first checks, as Docker does
        old = mycontainers.exists
        mycontainers.exists = slow_exists
        try:
            code, text = go("stop", "kasm", docker)
        finally:
            mycontainers.exists = old
        self.assertEqual(code, 0, text)
        self.assertIn("removed", text)

    def test_delete_all_removes_every_container_and_nothing_else(self):
        """Checks: Delete all removes every container and nothing else."""
        docker = FakeDocker()
        docker.exist |= {"ml-kasm", "searxng", "mylauncher-tor"}
        docker.running |= {"searxng"}
        code, text = go("delete-all", "", docker)
        self.assertEqual(code, 0, text)
        self.assertEqual(docker.exist, set())
        self.assertIn("Deleted 3", text)
        self.assertIn("searxng", text)
        for call in docker.calls:  # only containers: never images, volumes or prune of anything else
            self.assertNotIn("-v", call)
            self.assertNotIn("rmi", call)
            self.assertNotIn("volume", call)
            self.assertNotIn("system", call)

    def test_delete_all_with_nothing_or_without_docker(self):
        """Checks: Delete all with nothing or without docker."""
        self.assertIn("nothing to delete", go("delete-all", "", FakeDocker())[1])
        self.assertIn("Docker is not running", go("delete-all", "", FakeDocker(up=False))[1])

    def test_a_stubborn_container_is_reported(self):
        """Checks: A stubborn container is reported."""
        docker = FakeDocker()
        go("start", "kasm", docker)
        docker.stubborn = True
        code, text = go("stop", "kasm", docker)
        self.assertEqual(code, 1)
        self.assertIn("docker rm -f ml-kasm", text)

    def test_docker_run_failure_is_a_message_not_a_traceback(self):
        """Checks: Docker run failure is a message not a traceback."""
        code, text = go("start", "gimp", FakeDocker(fail_run=True))
        self.assertEqual(code, 1)
        self.assertIn("pull access denied", text)

    def test_the_port_never_answering_is_reported(self):
        """Checks: The port never answering is reported."""
        code, text = go("start", "kasm", FakeDocker(), is_open=lambda h, p: False, wait=4)
        self.assertEqual(code, 1)
        self.assertIn("docker logs ml-kasm", text)

    def test_shell_container_runs_in_the_terminal_and_is_removed_after(self):
        """Checks: Shell container runs in the terminal and is removed after."""
        docker, seen = FakeDocker(), []
        def interactive(cmd):
            """Pretend to run the container in the terminal and leave it behind.

            Args:
                cmd: the docker command; it is recorded in `seen`.

            Returns:
                0 (exit code of the "terminal session"); also adds ml-ubuntu to
                docker.exist, as a container left behind when the user quits.
            """
            seen.append(cmd)
            docker.exist.add("ml-ubuntu")  # the container the user left behind
            return 0
        code, text = go("start", "ubuntu", docker, interactive=interactive)
        self.assertEqual(code, 0)
        self.assertEqual(seen, [mycontainers.run_command(mycontainers.SPECS["ubuntu"])])
        self.assertNotIn("ml-ubuntu", docker.exist)
        self.assertIn("removed", text)

    def test_a_shell_container_already_open_is_not_started_again(self):
        """Checks: A shell container already open is not started again."""
        docker = FakeDocker()
        docker.exist.add("ml-hollywood"), docker.running.add("ml-hollywood")
        code, text = go("start", "hollywood", docker, interactive=lambda c: self.fail("must not run"))
        self.assertEqual(code, 1)
        self.assertIn("docker hollywood stop", text)

    def test_unknown_name_and_action(self):
        """Checks: Unknown name and action."""
        self.assertEqual(go("start", "nope", FakeDocker())[0], 2)
        self.assertEqual(go("restart", "kasm", FakeDocker())[0], 2)


class Launcher(unittest.TestCase):
    """Tests of "launcher" (test_containers.py): 4 test(s), run with the others by `python3 -m unittest discover -s tests`. For example: rows exist in both json files and use the placeholder; a row gets the real folder; delete all needs no name but start does; the cli knows the command."""
    def test_rows_exist_in_both_json_files_and_use_the_placeholder(self):
        """Checks: Rows exist in both json files and use the placeholder."""
        for folder in ("conf", "defaults"):
            entries = {e["description"].split(",")[0]: e for e in json.loads((ROOT / folder / "docker.json").read_text(encoding="utf-8"))}
            for key in mycontainers.SPECS:
                for action in ("start", "stop"):
                    entry = entries[f"{key} {action}"]
                    self.assertEqual(entry["command"], f"bash {{mylauncher}}/cli/ml container {action} {key}", (folder, key, action))
                    self.assertTrue(entry["terminal"])
            self.assertIn("quit", entries)  # the old rows are still there
            self.assertEqual(entries["delete containers"]["command"], "bash {mylauncher}/cli/ml container delete-all")

    def test_a_row_gets_the_real_folder(self):
        """Checks: A row gets the real folder."""
        done = subprocess.run([sys.executable, str(ROOT / "cli" / "mylauncher.py"), "run", "docker kasm stop", "--dry-run"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertIn(f"bash {ROOT}/cli/ml container stop kasm", done.stdout)

    def test_delete_all_needs_no_name_but_start_does(self):
        """Checks: Delete all needs no name but start does."""
        done = subprocess.run([sys.executable, str(ROOT / "cli" / "mylauncher.py"), "container", "start"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(done.returncode, 2)
        self.assertIn("say which container", done.stderr)

    def test_the_cli_knows_the_command(self):
        """Checks: The cli knows the command."""
        done = subprocess.run([sys.executable, str(ROOT / "cli" / "mylauncher.py"), "container", "start", "nope"], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(done.returncode, 2)
        self.assertIn("invalid choice", done.stderr)


if __name__ == "__main__":
    unittest.main()
