"""
mytor.py - a Tor proxy in Docker: start it, stop it, and use it to check your public IP and to watch your website (Step 20.22).

    ml tor start          (launcher:  docker tor start)        start Docker Desktop if needed, start the container, wait until the port answers
    ml tor stop           (launcher:  docker tor stop)         remove the container (Docker Desktop itself stays open: `docker quit` closes it)
    ml tor monitoring     (launcher:  docker tor monitoring)   your public IP with and without Tor, and is your website UP?

WHAT TOR IS, FOR A NOVICE. Tor is a network where your traffic hops through three volunteer computers, so the site you visit sees the address of
the LAST one (the "exit node") and not yours. The container (compose file: docker/tor/compose.yaml, inside this folder) is only the DOOR: a SOCKS5
proxy that listens on 127.0.0.1:9050, i.e. only on this Mac. SOCKS5 is a way for a program to say "connect to that address FOR me".
`curl --socks5-hostname 127.0.0.1:9050 URL` uses it. The "-hostname" part matters: the NAME of the site is resolved by Tor, not by your Mac, so
your DNS server never learns which site you asked for (this is what "socks5h" means in the script you gave me).

WHAT `monitoring` TELLS YOU
  1. Your public IP seen DIRECTLY and THROUGH Tor (https://check.torproject.org/api/ip answers {"IsTor": true/false, "IP": "..."}). The two must differ
     and the Tor one must say IsTor=true: that proves the proxy really works.
  2. For each address in conf/myconfiguration.json -> tor.monitor_urls: the HTTP code. 2xx/3xx = "UP", like the script you gave me; anything else
     (including 000 = no connection at all) = "DOWN or unexpected". The exit code is 1 when one is DOWN, so another script can act on it.
  HONEST LIMIT: the request comes from a Tor EXIT node, and many sites (and Cloudflare) refuse or CAPTCHA those, so a 403 does not always mean "your
  site is down". The report says so when it sees 403/429/503. For a check you can trust, also look from outside Tor.

Everything that touches the world (running programs, sleeping, opening a TCP port, printing) is a PARAMETER whose default is the real thing, so the
tests use fakes: no Docker, no network, no waiting.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

INSTALL_DIR = Path(__file__).resolve().parent.parent  # the mylauncher folder: everything Tor needs lives inside it
DEFAULT_COMPOSE = INSTALL_DIR / "docker" / "tor" / "compose.yaml"
DOCKER_APP = Path("/Applications/Docker.app")
HOST = "127.0.0.1"  # Tor is published ONLY on this address: nobody else on your Wi-Fi can use it


@dataclass(frozen=True)
class TorSettings:
    """conf/myconfiguration.json -> section "tor" (every key is optional)."""

    compose_file: str = ""  # "" = docker/tor/compose.yaml inside the mylauncher folder
    port: int = 9050
    monitor_urls: tuple = ("https://justtothepoint.com",)
    ip_check_url: str = "https://check.torproject.org/api/ip"
    timeout: float = 30.0  # seconds for each curl
    start_wait: float = 90.0  # seconds to wait for the Tor port after `compose up`
    docker_wait: float = 240.0  # seconds to wait for Docker Desktop to start (the very first launch may ask for your password)

    @property
    def compose_path(self) -> Path:
        """The compose file to use: the setting if given, else docker/tor/compose.yaml inside the project."""
        return Path(self.compose_file).expanduser() if self.compose_file else DEFAULT_COMPOSE

    @property
    def proxy(self) -> str:
        """The proxy address "127.0.0.1:PORT" (Tor listens only on this Mac)."""
        return f"{HOST}:{self.port}"


class TorProblem(Exception):
    """An expected problem; the message says what to do."""


# --------------------------------------------------------------------------- #
# Small helpers (each one replaceable in tests)                               #
# --------------------------------------------------------------------------- #


def default_run(cmd, **kw):
    """Run a command and capture its output (the real runner; tests pass a fake).

    Args:
        cmd: the command as a list.
        **kw: passed to subprocess.run.

    Returns:
        The CompletedProcess (text mode; the exit code is NOT checked).

    Note:
        Same body as `mycontainers.default_run`.
    """
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def port_open(host: str, port: int, timeout: float = 2.0) -> bool:
    """True when something accepts a TCP connection at host:port (the proxy is up)."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def docker_ready(run=default_run) -> bool:
    """`docker info` succeeds only when the Docker engine answers (Docker Desktop is up)."""
    try:
        return run(["docker", "info"], timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def ensure_docker(settings: TorSettings, *, run=default_run, sleep=time.sleep, say=print, app: Path = DOCKER_APP) -> None:
    """Make sure Docker answers; start Docker Desktop (in the background, `open -g`) and wait up to `docker_wait` seconds when it does not."""
    if docker_ready(run):
        return
    if not app.exists():
        raise TorProblem("Docker Desktop is not installed (/Applications/Docker.app not found): brew install --cask docker")
    say("Starting Docker Desktop (in the background)...")
    if run(["open", "-g", "-a", "Docker"]).returncode != 0:
        raise TorProblem("could not open Docker Desktop")
    waited = 0.0
    while not docker_ready(run):
        if waited >= settings.docker_wait:
            raise TorProblem(f"Docker did not start within {settings.docker_wait:.0f} s. Open Docker Desktop once by hand, accept its prompts, then try again.")
        sleep(2)
        waited += 2
    say("Docker is running")


def compose_command(settings: TorSettings, *args: str) -> list:
    """['docker', 'compose', '-f', FILE, ARGS...]. -f makes the command independent of the folder you are in."""
    return ["docker", "compose", "-f", str(settings.compose_path), *args]


def compose_env(settings: TorSettings) -> dict:
    """The environment for compose: TOR_PORT is read by `${TOR_PORT:-9050}` in compose.yaml, so the port is set in ONE place (the settings)."""
    return dict(os.environ, TOR_PORT=str(settings.port))


# --------------------------------------------------------------------------- #
# start / stop                                                                #
# --------------------------------------------------------------------------- #


def start(settings: TorSettings, *, run=default_run, sleep=time.sleep, say=print, is_open=port_open, app: Path = DOCKER_APP) -> str:
    """Docker up -> `docker compose up -d` -> wait for the port. Returns a one-line result; TorProblem on failure."""
    if not settings.compose_path.is_file():
        raise TorProblem(f"the compose file is missing: {settings.compose_path}  (it ships as docker/tor/compose.yaml inside the mylauncher folder)")
    ensure_docker(settings, run=run, sleep=sleep, say=say, app=app)
    say("Starting the Tor container (the first time it downloads the image)...")
    done = run(compose_command(settings, "up", "-d"), env=compose_env(settings))
    if done.returncode != 0:
        tail = "\n".join((done.stderr or done.stdout or "").strip().splitlines()[-6:])
        raise TorProblem(f"docker compose up failed:\n{tail}")
    waited = 0.0
    while not is_open(HOST, settings.port):
        if waited >= settings.start_wait:
            raise TorProblem(f"the container started but {settings.proxy} does not answer after {settings.start_wait:.0f} s. Look at:  docker logs mylauncher-tor")
        sleep(2)
        waited += 2
    return f"Tor is up: SOCKS5 proxy at {settings.proxy} (only this Mac can use it). Check it with:  docker tor monitoring"


def stop(settings: TorSettings, *, run=default_run) -> str:
    """`docker compose down`: the container is removed (the image stays). Docker Desktop is NOT quit: other containers may need it."""
    if not docker_ready(run):
        return "Docker is not running: there is nothing to stop."
    done = run(compose_command(settings, "down"), env=compose_env(settings))
    if done.returncode != 0:
        tail = "\n".join((done.stderr or done.stdout or "").strip().splitlines()[-6:])
        raise TorProblem(f"docker compose down failed:\n{tail}")
    return "Tor stopped (container removed). Docker Desktop is still open: `docker quit` closes it."


# --------------------------------------------------------------------------- #
# monitoring                                                                  #
# --------------------------------------------------------------------------- #


def curl_command(settings: TorSettings, url: str, *, through_tor: bool, body: bool) -> list:
    """The curl command line. -sS = silent but show errors; --max-time = never hang; -w '%{http_code}' prints the HTTP status after the transfer.
    `body=False` throws the page away (-o /dev/null): to monitor we only need the code."""
    cmd = ["curl", "-sS", "--max-time", f"{settings.timeout:g}"]
    if through_tor:
        cmd += ["--socks5-hostname", settings.proxy]  # the NAME is resolved by Tor too (socks5h)
    if not body:
        cmd += ["-o", "/dev/null", "-w", "%{http_code}"]
    return cmd + [url]


def public_ip(settings: TorSettings, *, through_tor: bool, run=default_run) -> tuple:
    """(ip, is_tor, problem): asks https://check.torproject.org/api/ip, directly or through the proxy. `problem` is '' when it worked."""
    done = run(curl_command(settings, settings.ip_check_url, through_tor=through_tor, body=True))
    if done.returncode != 0:
        return "", False, (done.stderr or "curl failed").strip().splitlines()[-1]
    try:
        data = json.loads(done.stdout)
        return str(data["IP"]), bool(data.get("IsTor")), ""
    except (ValueError, KeyError, TypeError):
        return "", False, "the IP service did not answer with the expected JSON"


def check_site(settings: TorSettings, url: str, *, run=default_run) -> tuple:
    """(is_up, http_code, problem). UP = a 2xx or 3xx code, exactly the rule of the script you gave me. 000 = curl got no answer at all."""
    done = run(curl_command(settings, url, through_tor=True, body=False))
    code = (done.stdout or "").strip() if done.returncode == 0 else "000"
    problem = "" if done.returncode == 0 else (done.stderr or "curl failed").strip().splitlines()[-1]
    return code[:1] in ("2", "3"), code, problem


def monitoring(settings: TorSettings, urls=None, *, run=default_run, is_open=port_open) -> tuple:
    """The whole check. Returns (ok, report text). ok is False when Tor does not answer, the IP check fails, or a site is DOWN."""
    if not is_open(HOST, settings.port):
        raise TorProblem(f"Tor does not answer at {settings.proxy}. Start it first:  docker tor start")
    lines, ok = [], True
    direct_ip, _t, direct_problem = public_ip(settings, through_tor=False, run=run)
    tor_ip, is_tor, tor_problem = public_ip(settings, through_tor=True, run=run)
    lines.append("Public IP address")
    lines.append(f"  without Tor : {direct_ip or 'unknown (' + direct_problem + ')'}")
    if tor_ip:
        verdict = "through Tor, as it should" if is_tor else "BUT the service does not recognise it as Tor"
        lines.append(f"  through Tor : {tor_ip}   ({verdict})")
        if not is_tor or (direct_ip and tor_ip == direct_ip):
            ok = False
            lines.append("  ! the two addresses should differ: the traffic is not going through Tor")
    else:
        ok = False
        lines.append(f"  through Tor : unknown ({tor_problem})")
    lines.append("")
    lines.append("Websites (requested through Tor)")
    for url in tuple(urls) if urls else settings.monitor_urls:
        up, code, problem = check_site(settings, url, run=run)
        if up:
            lines.append(f"  UP: {url} returned HTTP {code}")
            continue
        ok = False
        lines.append(f"  DOWN or unexpected: {url} returned HTTP {code}" + (f" ({problem})" if problem else ""))
        if code in ("403", "429", "503"):
            lines.append("    ! many sites refuse Tor exit nodes: this may not mean the site is down. Open it in a normal browser to be sure.")
    return ok, "\n".join(lines)


def main_action(action: str, settings: TorSettings, urls=None, *, say=print, **fakes) -> tuple:
    """Run one action. Returns (exit code, text). TorProblem becomes exit 1 with its message."""
    try:
        if action == "start":
            return 0, start(settings, say=say, **fakes)
        if action == "stop":
            return 0, stop(settings, **{k: v for k, v in fakes.items() if k == "run"})
        if action == "monitoring":
            ok, report = monitoring(settings, urls, **{k: v for k, v in fakes.items() if k in ("run", "is_open")})
            return (0 if ok else 1), report
    except TorProblem as exc:
        return 1, str(exc)
    return 2, f"unknown action {action!r}: use start, stop or monitoring"
