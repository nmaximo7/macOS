# docker.md — Docker Desktop and SearXNG, from the launcher

Written for a novice. Version of this text: mylauncher 0.19.47 (Step 20.44). Code: `cli/mysearxsearch.py` (the search), `conf/docker.json` (the list), `scripts/searx.sh` and `extras/mysearx.py` (copies for your own folders). Related: `use_gui.md` 4.6c, `05-troubleshooting.md` (the two Docker sections), `settings.md` (sections `docker` and `searx`), `secrets.md` (a different topic that lives next door).

## 1. What this page is about, in one minute
**Docker Desktop** is an app that runs small, sealed programs called **containers**. You use it for one thing: a container with **SearXNG**, a private search engine. SearXNG asks Google, Brave, DuckDuckGo... for you and gives back the merged answer without trackers. It listens **only on your Mac**, at `http://localhost:8080/`.

The problem: Docker Desktop is heavy (it runs a whole virtual machine) and your Mac does not have many resources. So the rule of this page is **start it only when you need it, and quit it completely afterwards**. The launcher word `docker` does exactly that.

| You type in the launcher | What happens |
|---|---|
| `docker` | the list below |
| `docker searx start` | starts Docker Desktop and SearXNG, waits until it answers, runs a test search, then **opens Zen at `http://localhost:8080/`** (and goes to workspace Z) |
| `docker searx stop` | stops SearXNG, stops **every other container** and **always quits Docker Desktop** |
| `docker searx restart` | stops and starts SearXNG again (forgets engines it had switched off, see 5) |
| `docker searx status` | is Docker up? is SearXNG up? does a JSON search work? |
| `docker search_searx properties of groups` | **one polite search** in your SearXNG, printed in a terminal window (see 4) |
| `docker tor start` / `docker tor stop` / `docker tor monitoring` | Tor proxy in Docker, your public IP and your website through it (section 11) |
| `docker kasm start` / `stop`, `docker tor-browser start` / `stop`, `docker gimp start` / `stop`, `docker ubuntu start` / `stop`, `docker hollywood start` / `stop` | throw-away containers, always **removed** when stopped (section 12) |
| `docker delete containers` | **removes every container**, running or not (section 12) |
| `docker quit` | stops every container and quits Docker Desktop, without SearXNG |
| `docker open` | opens the Docker Desktop app (typing `docker` alone shows the list, not the app) |

In a terminal: `ml run 'docker searx start' --dry-run` shows what would run; `ml searx properties of groups` is the search; `ml search -- docker` shows the list.

## 2. Installing it (once)
1. `cp ~/macOS/mylauncher/scripts/searx.sh ~/macOS/scripts/searx.sh` (the new one: `stop --all`, `quit`, `reconfigure`, a gentle quit).
2. `cp ~/macOS/mylauncher/extras/mysearx.py <the folder where your mysearx.py lives>` (patient version, see 6).
3. `cd ~/macOS/mylauncher && .venv/bin/python merge_conf.py` adds the sections `docker` and `searx`, the file `docker.json`, and upgrades the old `searx start` line **only if you never edited it**.
4. Optional but recommended: `bash ~/macOS/scripts/searx.sh reconfigure` then `docker searx restart` (see 5).
5. `mlauto restart`.

## 3. The list in detail (`conf/docker.json`)
The file has the same format as `execute.json` and `favorites.json`: each entry has a `description` (the **name** is the words before the first comma), an `emoji`, a `command`, `terminal` (true = a terminal window opens, so you can watch), `confirm` and, optionally, `workspace`.

* **searx start:** `bash ~/macOS/scripts/searx.sh start && open -a "Zen" "http://localhost:8080/"`. The `&&` means *only if the start worked*, so Zen never opens on an error page. `"workspace": "Z"` then moves AeroSpace to workspace Z, where Zen lives. If you changed `SEARX_PORT` in `searx.conf`, change the number here too.
* **searx stop:** `searx.sh stop --all`. This is the important one for a Mac with few resources: it stops SearXNG, then **every** other container (politely, `docker stop`), then quits Docker Desktop even if something else was running in it.
* **searx restart / status / quit / open:** one-line commands, read them in the file.
* **search_searx:** the list entry only explains; the real row appears when you type a question after it (4).
* To add another container later, add one more entry in the same file: no code changes.

## 4. `docker search_searx QUESTION` — one polite search
```
docker search_searx properties of groups        (launcher, opens a terminal window)
ml searx properties of groups                   (terminal)
ml searx --json properties of groups            (for scripts)
```
**Before:** SearXNG must be running (`docker searx start`). If it is not, you get a clear message, not a hang: the search never starts Docker by itself, because starting Docker is the heavy and fragile part.

**What it does:** **one** request (no query variants, no second page, no downloading of pages), then a numbered list: title, address, a short text. Results from sites that are of no use as reference material are hidden (`searx.exclude`: YouTube, Facebook, Instagram, TikTok, Twitter/X, Pinterest, Udemy) and the line says how many were hidden.

**When the engines refuse** (the log you sent: *duckduckgo: CAPTCHA*, *brave: too many requests*, *google cse: Suspended*...), a refusal is called a **denial**: nothing came back **and** an engine says *too many requests*, *CAPTCHA*, *Suspended* or *access denied*. Then:

| Denial | Waits | Then |
|---|---|---|
| 1st | 30 s | tries again |
| 2nd | 60 s | tries again |
| 3rd | 120 s | tries again |
| 4th | — | **stops**, says what to do |

The wait is `searx.wait_seconds` (30) doubled each time; the number of denials is `searx.max_denials` (4). Four requests in about 3.5 minutes, never a fifth: more would only make the block longer.

**When it is a CAPTCHA it calls your attention:** the terminal bell, a macOS notification ("SearXNG needs you") and your browser (`searx.browser`, Zen) opens the page of that engine (DuckDuckGo, Brave, Google...) for the same question. If you are at a terminal it asks *"Solved it? Enter = try again, q = stop"*.
**Honest limit:** the CAPTCHA was shown to SearXNG's request, **not to you**. Solving it in Zen helps only sometimes: engines often tie the CAPTCHA to a cookie, and Zen's cookies are not the container's. What does usually help is the **same IP address getting calm**: waiting. So the program does both: it calls you, and it waits.

**Exit codes:** 0 results; 1 nothing found or stopped by denials; 2 you did not say what to search for.

## 5. Why "Suspended" and what to do
SearXNG protects itself and the engines: when an engine answers *too many requests* it **switches that engine off for a while**. The built-in times are long: **1 hour** for *too many requests*, **24 hours** for a CAPTCHA or *access denied*. During that time every search says *No results ... Suspended: too many requests*. That is the message you saw with `python3 mysearx.py Isomorphism`.

Two cures:
1. `docker searx restart`: the suspension list lives in the container's memory, a restart forgets it. (It does **not** change how the engines feel about your IP address: if you were rude a minute ago, they may refuse again.)
2. `bash ~/macOS/scripts/searx.sh reconfigure` (once): writes a new `settings.yml` (the old one is saved next to it as `settings.yml.bak-DATE`, your `secret_key` is kept) with shorter times: 15 minutes for *too many requests*, 1 hour for a CAPTCHA or *access denied*, and a small rest after every error. Then `docker searx restart`. If SearXNG does not start afterwards, put the `.bak-` file back (`cp settings.yml.bak-DATE settings.yml`). *These keys (`search.suspended_times`, `ban_time_on_fail`, `max_ban_time_on_fail`) are from SearXNG's documentation; I could not test them against your SearXNG version.*

**The best cure is asking less:** a few searches by hand, spaced out. That is what this design assumes.

## 6. `mysearx.py` and the "deep research" (your own file)
`extras/mysearx.py` is your file, fixed. It stays standard-library only. Changes of Step 20.20 and 20.21:
* **Patient:** `patient_search()` does what section 4 describes (30, 60, 120 s, stop after 4 denials, CAPTCHA call). The command line of the file uses it, so `python3 mysearx.py Isomorphism` waits and, at the end, tells you what to do instead of printing only *No results*. Settings in `.env`: `SEARX_DENIAL_WAIT` (30), `SEARX_MAX_DENIALS` (4), `SEARX_BROWSER` (Zen).
* **Fewer requests:** the defaults are now 2 queries (was 4), 1 page (was 2), a 2.5 s pause (was 1 s) that doubles by itself up to 20 s when an engine complains.
* **`gather()` (many searches):** a denial (nothing came back + a refusal word) makes it wait 30 s, 60 s... and it **stops after 4 denials** instead of continuing.
* **Downloads:** video and social links (YouTube, Vimeo, TikTok, Facebook...) never use a download place; a page that fails (`HTTP 403`, *no readable text*) is replaced by the next candidate.
* **Docker:** quitting is gentle (see `searx.sh`, section 7).

## 7. `searx.sh` (your script, fixed)
`scripts/searx.sh` has everything the old one had plus:

| Command | What it does |
|---|---|
| `stop --all` | stop SearXNG, **stop every other container**, always quit Docker Desktop |
| `quit` | stop every container and quit Docker Desktop (no SearXNG needed) |
| `reconfigure` | new `settings.yml` (see 5) |
| `restart` | stop + start (it existed) |

**The gentle quit** (this is what the crash dialog *"the virtualization process exited without being asked to"* is about): Docker Desktop runs a virtual machine, and killing it while it is alive can make the next launch complain. So the quit goes: `docker desktop stop` (if your version has it) → the normal *Quit* → wait until every Docker process is gone (`DOCKER_QUIT_WAIT`, 90 s) → SIGTERM → only as the very last resort SIGKILL, with a warning. It is a **likely** cause, not a proven one: if the dialog still appears, see `05-troubleshooting.md` ("Docker Desktop crashes").

## 8. Content creation does not use SearXNG any more
`extras/content_creation.py` is your file without any trace of searx (no step, no options `--search`, `--search-results`, `--keep-searx`, no research handed to the rewrite). The checks are now: frontmatter, latex, links, images, quotes, render, expand. You can delete `content_searx.py`; `mysearx.py` stays because `ml`'s sibling scripts may use it. Copy it with `cp ~/macOS/mylauncher/extras/content_creation.py <your myPython folder>/content_creation.py`. If you want web research for a page, do it yourself: `docker searx start`, then `docker search_searx the title of the page`.

## 9. Settings
`docker` (`word`, `file`) and `searx` (`url`, `results`, `timeout`, `exclude`, `wait_seconds`, `max_denials`, `browser`) in `conf/myconfiguration.json`; every key is explained in `settings.md`.

## 10. What was tested and what was not
Tested (automatic tests, 0 real waits, 0 real Docker): the denial table (waits 30/60/120, never a fifth request), the CAPTCHA call (notification, browser, question), the hidden sites, the quoting of the question, the scripts `searx.sh` (`stop --all`, `quit`, SIGKILL last, `reconfigure`) run against **fake** `docker`/`osascript`/`pgrep`/`pkill`.
**Not tested on a real Mac:** Docker Desktop itself, `docker desktop stop`, Zen opening and the workspace switch, the real engines' reaction, the new `settings.yml` keys.

## 11. Tor in Docker (`docker tor ...`, Step 20.22)
**What Tor is, in a paragraph:** a network where your traffic hops through three volunteer computers, so the website you visit sees the address of the last one (the *exit node*), not yours. The container (`dockurr/tor`) is only the **door**: a **SOCKS5 proxy** on `127.0.0.1:9050`, reachable **only from this Mac** (the `127.0.0.1:` in the port line; without it any device on your Wi-Fi could use your Tor). SOCKS5 is a way for a program to say "connect to that address *for* me".

| You type | What happens |
|---|---|
| `docker tor start` | starts Docker Desktop if it is not running (waits up to 240 s), `docker compose up -d`, then waits until port 9050 answers (up to 90 s) |
| `docker tor stop` | `docker compose down`: the container is removed (the downloaded image stays). **Docker Desktop stays open**, because other containers may use it: `docker quit` closes it |
| `docker tor monitoring` | your public IP **without and through Tor**, and the HTTP status of your website(s) through Tor |

Terminal: `ml tor start`, `ml tor stop`, `ml tor monitoring [URL...]` (exit code 0 fine, 1 a problem or a site DOWN).

**The compose file** is `docker/tor/compose.yaml` **inside the mylauncher folder** (portable, see `portability.md`): your three lines (`image: dockurr/tor`, port `127.0.0.1:9050:9050`, `restart: unless-stopped`) plus a `container_name` and `${TOR_PORT:-9050}` so the port is set in one place (`tor.port`). *`restart: unless-stopped`* means Docker starts the container again whenever Docker Desktop starts, unless you stopped it; `docker tor stop` removes it, so afterwards nothing restarts it. I could not check the image name `dockurr/tor` against Docker Hub.

**What `monitoring` prints** (`cli/mytor.py`):
```
Public IP address
  without Tor : 203.0.113.7
  through Tor : 185.220.101.4   (through Tor, as it should)

Websites (requested through Tor)
  UP: https://justtothepoint.com returned HTTP 200
```
1. The IP service is `https://check.torproject.org/api/ip` (it answers `{"IsTor": true, "IP": "..."}`); the two addresses must differ and the Tor one must say `IsTor: true`, otherwise it warns *"the traffic is not going through Tor"*.
2. For each address of `tor.monitor_urls` it runs your script's command: `curl -sS -o /dev/null -w '%{http_code}' --socks5-hostname 127.0.0.1:9050 --max-time 30 URL`. **`--socks5-hostname`** (what `socks5h://` means) makes **Tor resolve the name**, so your DNS never learns which site you asked about. **2xx or 3xx = UP**, anything else (including `000` = no connection) = *DOWN or unexpected*, exactly your rule.
3. **Honest limit:** the request leaves from a Tor exit node, and many sites (Cloudflare, banks) refuse those. A `403`, `429` or `503` may not mean your site is down; the report says so. For a trustworthy "is my site up?" also check from outside Tor.
Settings: section `tor` (`port`, `monitor_urls`, `ip_check_url`, `timeout`, `start_wait`, `docker_wait`, `compose_file`) in `settings.md`.
**Not tested on a real Mac:** Docker, the real image, the real Tor network (only fakes, and `compose.yaml` is checked for the local-only port).

## 12. Throw-away containers (`docker kasm start`, ..., Step 20.42)
Five containers you start and stop by name. **Every one is started with `--rm` and a fixed name (`ml-kasm`...), and `stop` removes it** (`docker stop`, then `docker rm -f`, then a check that it is gone), so a stopped one uses no memory, CPU or disk. Only the downloaded **image** stays (next start is fast; `docker image prune` frees the disk).

| You type | Image | How it runs |
|---|---|---|
| `docker kasm start` / `stop` | `kasmweb/ubuntu-noble-desktop:1.19.0` | background, `https://localhost:6901`, user `kasm_user`, password `password`; **a notification shows the address, user and password** |
| `docker tor-browser start` / `stop` | `kasmweb/tor-browser:1.19.0` | same, port **6902** |
| `docker gimp start` / `stop` | `kasmweb/gimp:1.19.0` | same, port **6903** |
| `docker ubuntu start` / `stop` | `ubuntu:26.10` | an Ubuntu `bash` **in the terminal window** (`exit` closes it and removes the container); `stop` closes it from another window |
| `docker hollywood start` / `stop` | `bcbcarl/hollywood` | the Hollywood screen in the terminal window (Ctrl+C closes it); `stop` from another window |

**Image fix (2026-12-06):** `kasmweb/desktop:1.18.0` has no Apple-silicon build (Docker said *no matching manifest for linux/arm64*). `kasm` now uses **`kasmweb/ubuntu-noble-desktop:1.19.0`**, the Ubuntu desktop that Kasm's own list marks as ARM64 (as are `tor-browser:1.19.0` and `gimp:1.19.0`). It is the same kind of desktop with the same user and password.

**Two differences from the commands you gave me, and why:**
1. The Kasm ones run in the **background** (`-d`) instead of `-it`: a desktop for the browser has no terminal to type in, and the window would stay busy.
2. The port is published as **`127.0.0.1:6901:6901`** (only this Mac), not `6901:6901`. With the plain form anyone on your Wi-Fi could try the password `password` on a desktop that has a shell inside. The three web containers have their own ports (6901, 6902, 6903) so they can run together.
The browser warns once about the certificate (Kasm makes its own): **Advanced > Continue**. The first start downloads the image (hundreds of MB to a few GB): be patient. **Not tested on a real Mac:** the images (I could not check that each one has an Apple-silicon version; if Docker says *no matching manifest*, tell me which), the notification (it uses your `notifications.method`; `ml notify-test` checks it). In a terminal: `ml container start kasm`, `ml container stop kasm`.

**`docker delete containers`** (or `ml container delete-all`) removes **every** container of Docker, running or not: your five here, but also SearXNG and the Tor proxy (their own `docker searx start` / `docker tor start` create them again). It removes **only containers**: images, volumes and your files stay. It prints the names it removed and waits until `docker ps -a` is empty.
**Use `https://`, not `http://`:** Kasm only answers on HTTPS (with `http://` the browser says *The connection was reset*). The notification and the terminal text say so.
**Fix of 2026-12-06:** `stop` said *still there* because Docker deletes a `--rm` container a moment **after** it stops; it now waits up to 15 s.
