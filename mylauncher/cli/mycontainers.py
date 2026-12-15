"""
mycontainers.py - throw-away Docker containers you start and stop by name (Step 20.42).

    ml container start NAME     (launcher:  docker NAME start)
    ml container stop NAME      (launcher:  docker NAME stop)
    ml container delete-all     (launcher:  docker delete containers)   remove EVERY container, running or not

    NAME        what it is                                    how it runs
    kasm        a Linux desktop in your browser (Kasm)        in the background, https://localhost:6901
    tor-browser the Tor Browser in your browser (Kasm)        in the background, https://localhost:6902
    gimp        GIMP (image editor) in your browser (Kasm)    in the background, https://localhost:6903
    ubuntu      an Ubuntu shell                               in THIS terminal window (type `exit` to leave)
    hollywood   the "Hollywood" hacker-movie screen           in THIS terminal window (Ctrl+C to leave)

THE RULE YOU ASKED FOR: nothing is left behind. Every container is started with `--rm` (Docker deletes it as soon as it stops) and with a fixed name
(`ml-kasm`, `ml-gimp`...). `stop` runs `docker stop` and then `docker rm -f` as a second net, and checks that the container is really gone. A container
that does not exist uses no memory, no CPU and no disk (only the downloaded IMAGE stays, so the next start is fast; `docker image prune` frees it).

WHY THE KASM ONES ARE STARTED IN THE BACKGROUND (`-d`), not with `-it` as in the command you gave me: a desktop for the browser has no terminal to type
in, and with `-it` the window would be busy until you stop it. In the background the window returns at once and a notification gives you the address,
the user and the password. The ONLY other change: the port is published as `127.0.0.1:6901:6901`, i.e. ONLY this Mac can open it. With the plain
`-p 6901:6901` anyone on your Wi-Fi could try the password `password` (a desktop with a shell inside!). Each web container has its own port (6901,
6902, 6903) so you can run them together.
The user is `kasm_user`, the password `password` (it is the VNC_PW value). Kasm uses HTTPS with its own certificate: the browser warns once ("not
private"); choose Advanced > Continue.

Everything that touches the world (Docker, sleeping, the port, the notification) is a PARAMETER whose default is the real thing, so the tests use fakes.
"""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass

import mytor

HOST = "127.0.0.1"
USER = "kasm_user"
PASSWORD = "password"  # the VNC_PW you asked for; it only protects a port that only this Mac can reach
SHM = "512m"


class ContainerProblem(Exception):
    """An expected problem; the message says what to do."""


@dataclass(frozen=True)
class Spec:
    """One container the `docker` word can start (a row of the CONTAINERS table).

    Attributes:
        key: what you type, `docker KEY start`.
        title: the name shown to you.
        image: the Docker image.
        kind: "web" = runs in the background and you use it in the browser (Kasm); "shell" = runs in this terminal.
        port: web only, the port on this Mac (0 for shell).
        command: shell only, the program run inside the container.
    """
    key: str  # what you type: docker KEY start
    title: str
    image: str
    kind: str  # "web" (background, Kasm in the browser) or "shell" (in this terminal)
    port: int = 0  # web only: the port on this Mac
    command: tuple = ()  # shell only: the program to run inside

    @property
    def name(self) -> str:
        """The container's name for Docker: "ml-" + key (so `docker ps` shows which ones are ours)."""
        return f"ml-{self.key}"

    @property
    def url(self) -> str:
        """The address of a web container: https://localhost:PORT (https, not http)."""
        return f"https://localhost:{self.port}"


SPECS = {
    s.key: s
    for s in (
        Spec("kasm", "Kasm Desktop", "kasmweb/ubuntu-noble-desktop:1.19.0", "web", 6901),
        Spec("tor-browser", "Kasm Tor Browser", "kasmweb/tor-browser:1.19.0", "web", 6902),
        Spec("gimp", "Kasm GIMP", "kasmweb/gimp:1.19.0", "web", 6903),
        Spec("ubuntu", "Ubuntu", "ubuntu:26.10", "shell", command=("bash",)),
        Spec("hollywood", "Hollywood", "bcbcarl/hollywood", "shell"),
    )
}


def default_run(cmd, **kw):
    """Run a command and capture its output (the real runner; tests pass a fake).

    Args:
        cmd: the command as a list, e.g. ["docker", "ps"].
        **kw: passed to subprocess.run (timeout, input...).

    Returns:
        The subprocess.CompletedProcess (text mode, stdout and stderr captured; the exit code is NOT checked).

    Note:
        Same body as `mytor.default_run`.
    """
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def run_command(spec: Spec) -> list:
    """The `docker run` line. `--rm` = delete the container when it stops; `--name` = a fixed name so `stop` finds it."""
    if spec.kind == "web":
        return ["docker", "run", "-d", "--rm", "--name", spec.name, f"--shm-size={SHM}", "-p", f"{HOST}:{spec.port}:6901", "-e", f"VNC_PW={PASSWORD}", spec.image]
    return ["docker", "run", "--rm", "-it", "--name", spec.name, spec.image, *spec.command]


def exists(spec: Spec, run=default_run) -> bool:
    """True when a container with this name exists (running or not). `^/name$` = the exact name."""
    done = run(["docker", "ps", "-a", "-q", "--filter", f"name=^/{spec.name}$"])
    return done.returncode == 0 and bool((done.stdout or "").strip())


def running(spec: Spec, run=default_run) -> bool:
    """Tell whether the container of `spec` is running now.

    Args:
        spec: the container.
        run: how to run commands (default: really run `docker`).

    Returns:
        True if `docker ps` lists a container with exactly that name; False if not, or if docker fails (not installed, Docker Desktop off).
    """
    done = run(["docker", "ps", "-q", "--filter", f"name=^/{spec.name}$"])
    return done.returncode == 0 and bool((done.stdout or "").strip())


def tail(done) -> str:
    """Keep the last 6 lines of a command's output, for error messages.

    Args:
        done: a CompletedProcess.

    Returns:
        stderr (or stdout when stderr is empty), stripped, last 6 lines joined with newlines.
    """
    return "\n".join((done.stderr or done.stdout or "").strip().splitlines()[-6:])


def start(spec: Spec, *, run=default_run, interactive=None, sleep=time.sleep, say=print, is_open=mytor.port_open, notify=None, wait: float = 120.0, **docker_fakes) -> str:
    """Docker up -> (web) run in the background, wait for the port, notify -> (shell) run in this terminal until you leave."""
    interactive = interactive or (lambda cmd: subprocess.call(cmd))
    mytor.ensure_docker(mytor.TorSettings(), run=run, sleep=sleep, say=say, **docker_fakes)
    if running(spec, run):
        if spec.kind == "web":
            return already_up(spec, notify)
        raise ContainerProblem(f"{spec.title} is already open in another terminal window. Leave it there, or close it with:  docker {spec.key} stop")
    if exists(spec, run):  # a leftover (a crash): remove it so the name is free
        run(["docker", "rm", "-f", spec.name])
    if spec.kind == "shell":
        say(f"{spec.title}: starting (the first time Docker downloads the image). Leave it with `exit` or Ctrl+C: the container is deleted then.")
        code = interactive(run_command(spec))
        run(["docker", "rm", "-f", spec.name])  # second net: nothing stays, whatever way you left
        return f"{spec.title} closed and removed (exit code {code})."
    say(f"{spec.title}: starting in the background (the first time Docker downloads the image: it can take minutes)...")
    done = run(run_command(spec))
    if done.returncode != 0:
        raise ContainerProblem(f"docker run failed:\n{tail(done)}")
    waited = 0.0
    while not is_open(HOST, spec.port):
        if waited >= wait:
            raise ContainerProblem(f"the container started but {HOST}:{spec.port} does not answer after {wait:.0f} s. Look at:  docker logs {spec.name}")
        sleep(2)
        waited += 2
    return already_up(spec, notify, fresh=True)


def access_text(spec: Spec) -> str:
    """Say how to open a web container.

    Args:
        spec: the container.

    Returns:
        One line with the address, the user and the password. The password only protects a port that this Mac alone can reach.
    """
    return f"Open {spec.url}  (https, NOT http)   user: {USER}   password: {PASSWORD}"


def already_up(spec: Spec, notify, fresh: bool = False) -> str:
    """Report that a web container is up, and notify.

    Args:
        spec: the container.
        notify: a function (title, message) that shows a notification, or None for none.
        fresh: True when we have just started it, False when it was already running (changes the wording).

    Returns:
        The text to print: state, access line, the certificate warning tip and how to stop it.

    Side effects:
        Calls `notify` once when it is given.
    """
    text = access_text(spec)
    if notify:
        notify(f"{spec.title} is ready" if fresh else f"{spec.title} is already running", text)
    return f"{spec.title} {'is ready' if fresh else 'was already running'}.\n{text}\n(the browser warns about the certificate once: Advanced > Continue)  Stop and remove it with:  docker {spec.key} stop"


def wait_until_gone(spec: Spec, run, sleep, seconds: float = 15.0) -> bool:
    """`--rm` containers are deleted by Docker a moment AFTER they stop, so checking at once says "still there" (it did, in the first version).
    Look every second for up to `seconds`; True when the name is gone."""
    waited = 0.0
    while exists(spec, run):
        if waited >= seconds:
            return False
        sleep(1)
        waited += 1
    return True


def stop(spec: Spec, *, run=default_run, sleep=time.sleep) -> str:
    """`docker stop` (a clean stop; `--rm` then deletes it) and `docker rm -f` (the net, its error "removal already in progress" is harmless);
    then wait until the name is really gone."""
    if not mytor.docker_ready(run):
        return "Docker is not running: there is nothing to stop."
    if not exists(spec, run):
        return f"{spec.title} is not running (nothing to stop, nothing left to remove)."
    run(["docker", "stop", "-t", "10", spec.name])
    run(["docker", "rm", "-f", spec.name])
    if not wait_until_gone(spec, run, sleep):
        raise ContainerProblem(f"{spec.name} is still there after 15 s. Look at:  docker ps -a   and remove it by hand:  docker rm -f {spec.name}")
    return f"{spec.title} stopped and removed (the downloaded image stays; `docker image prune` frees it)."


def delete_all(*, run=default_run, sleep=time.sleep) -> str:
    """`docker container prune`-like, but for EVERY container, running or not (SearXNG and Tor included: they are re-created by their own `start`).
    Only containers go: images, volumes and your files stay."""
    if not mytor.docker_ready(run):
        return "Docker is not running: there are no containers to delete."
    listing = run(["docker", "ps", "-a", "--format", "{{.ID}} {{.Names}}"])
    rows = [line.split(None, 1) for line in (listing.stdout or "").splitlines() if line.strip()]
    if listing.returncode != 0:
        raise ContainerProblem(f"docker ps failed:\n{tail(listing)}")
    if not rows:
        return "There are no containers: nothing to delete."
    run(["docker", "rm", "-f", *[row[0] for row in rows]])
    waited = 0.0
    while True:
        left = run(["docker", "ps", "-a", "-q"])
        if not (left.stdout or "").strip():
            break
        if waited >= 15:
            raise ContainerProblem("some containers are still there after 15 s. Look at:  docker ps -a")
        sleep(1)
        waited += 1
    names = ", ".join(row[1] if len(row) > 1 else row[0] for row in rows)
    return f"Deleted {len(rows)} container(s): {names}. Images, volumes and your files were not touched."


def main_action(action: str, key: str, *, say=print, **fakes) -> tuple:
    """(exit code, text). ContainerProblem becomes exit 1 with its message."""
    if action == "delete-all":
        try:
            return 0, delete_all(**{k: v for k, v in fakes.items() if k in ("run", "sleep")})
        except mytor.TorProblem as exc:
            return 1, str(exc)
        except ContainerProblem as exc:
            return 1, str(exc)
    spec = SPECS.get(key)
    if spec is None:
        return 2, f"unknown container {key!r}: use " + ", ".join(SPECS)
    try:
        if action == "start":
            return 0, start(spec, say=say, **fakes)
        if action == "stop":
            return 0, stop(spec, **{k: v for k, v in fakes.items() if k in ("run", "sleep")})
    except mytor.TorProblem as exc:  # Docker Desktop missing or not starting
        return 1, str(exc)
    except ContainerProblem as exc:
        return 1, str(exc)
    return 2, f"unknown action {action!r}: use start or stop"
