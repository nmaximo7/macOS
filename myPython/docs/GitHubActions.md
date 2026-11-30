# GitHub Actions and CI for your macOS dotfiles repo

Oct 29, 2026 · @Máximo Núñez Alarcón

## 1. The problem CI solves, in your own project

CI (continuous integration) is a robot that runs your tests for you, on a clean computer, every time you push code to GitHub. In your case it runs the 130 tests of `myPython` and tells you with a green tick or a red cross whether they still pass.

Here is why that matters for you specifically. Your Python toolkit has 15 modules that talk to each other (`content_creation`, `content_quotes`, `util`, `myconfig`...). When you change one function, you can easily break another module without noticing. Before CI, the only protection was your own memory: you had to remember to type `python -m pytest` before every push. With CI, the check happens whether you remember or not.

There is a second, quieter benefit: your Mac is not a clean room. It has years of installed packages, a `.env` file, a macOS Keychain, the `fortune` command, a Hugo site in `/Volumes/MacDatosMaster/justtothepoint` and a virtual environment on Python 3.15. A test can pass on your Mac only because of something that happens to be installed there. The GitHub robot starts from an empty Linux machine, so if the tests pass there too, they do not depend on anything hidden on your Mac.

Your first run already proved this. Commit `29b0fae`, "Add tests workflow", passed on GitHub's Linux machine in 34 seconds, and the same 130 tests passed on your Mac (`130 passed, 31 subtests passed in 0.19s`). Two different machines, same result: that is the whole value of CI in one sentence.

What CI does not do: it does not write tests for you, it does not fix bugs, and it does not touch your Mac. It only runs what is in the repository and reports the result. If your tests are weak, a green tick means little; if they are good (and yours are mutation-checked), it means a lot.

## 2. Vocabulary: workflow, trigger, job, runner, step, action

GitHub Actions has six words you must know. Each row says what the word means and where you can see it in your own `tests.yml`.

| Word | What it means | In your file |
| --- | --- | --- |
| GitHub Actions | GitHub's built-in robot service; the name of the whole feature. | The "Actions" tab of your repo |
| Workflow | One YAML file in `.github/workflows/` that describes one automation. | `tests.yml`, named "Tests" |
| Trigger (`on:`) | The event that starts the workflow: a push, a pull request, a button, a schedule. | `push`, `pull_request`, `workflow_dispatch` |
| Job | A group of steps that runs on one fresh machine. Jobs are independent of each other. | `test` |
| Runner | The machine that runs a job. GitHub lends it to you and throws it away afterwards. | `ubuntu-latest` (a Linux machine) |
| Step | One command (`run:`) or one ready-made action (`uses:`), executed in order. | "Install packages", "Run the tests" |
| Action | A reusable step written by someone else, referenced as `owner/name@version`. | `actions/checkout@v4`, `actions/setup-python@v5` |

Three more words you will meet in the interface:

- **Run**: one execution of a workflow. Yours is "Tests #1". The number goes up with every push.
- **Commit SHA**: the short code like `29b0fae` that identifies the exact version of your files the run tested.
- **Artifact / cache**: files saved between runs (the pip cache is one). You do not need them yet.

The mental model: a **trigger** starts a **run** of a **workflow**, which sends each **job** to a **runner**, which executes the **steps** one by one. If any step fails, the job stops and the run turns red.

## 3. Your setup at a glance: the macOS repo, stow, myPython

Your repository `nmaximo7/macOS` is public, its default branch is `main`, and it is a collection of stow packages: one top-level folder per tool (`zsh`, `git`, `ssh`, `ghostty`, `aerospace`, `Espanso`, `continue`, `bin`, `code`, `myPython`...). Stow links the content of each folder into your home directory. `myPython` is the folder with the toolkit, its `tests/` and its `pyproject.toml`.

CI adds exactly one new thing to this picture, and it lives in a different place from the project:

| What | Where | Who reads it |
| --- | --- | --- |
| The toolkit and its tests | `myPython/` | You, Python, pytest |
| The robot's instructions | `.github/workflows/tests.yml` at the top of the repo | GitHub only |
| The results | The "Actions" tab on github.com | You, in a browser |

The one rule that surprises everybody: GitHub only looks for workflows in `.github/workflows/` at the very top of the repository. A workflow file inside `myPython/` would be ignored. That is why your file sits next to `Brewfile` and `install.sh`, not next to `pyproject.toml`.

Because the project is in a subfolder, the workflow has to say so. That is the job of this setting in your file:

```yaml
defaults:
  run:
    working-directory: myPython
```

It means "run every `run:` command as if I had typed `cd myPython` first". Without it, `pip install -r requirements.txt` would look for the file at the top of the repo and fail with "No such file".

The same idea explains the `paths:` filter. Your repo holds many unrelated things (shell config, SSH config, Brewfile). You do not want a Python test run every time you change `zsh`. With `paths: ["myPython/**", ...]`, the robot only wakes up when something inside `myPython` (or the workflow itself) changes.

## 4. Your tests.yml, line by line

This is the file as I gave it to you (if you changed anything, the idea is the same). Read it once in full, then go through the explanation below.

```yaml
name: Tests

on:
  push:
    paths: ["myPython/**", ".github/workflows/tests.yml"]
  pull_request:
    paths: ["myPython/**", ".github/workflows/tests.yml"]
  workflow_dispatch:

jobs:
  test:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: myPython
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
          cache-dependency-path: myPython/requirements.txt
      - name: Install packages
        run: python -m pip install -r requirements.txt pytest
      - name: Run the tests
        run: python -m pytest
```

**YAML basics first.** YAML is a settings format made of `key: value` pairs. Indentation (two spaces per level) shows what belongs to what. Use spaces, never tabs: a tab is the most common reason a first workflow does not even start. A line starting with `-` is one item of a list. Quotes around `"3.12"` matter, see below.

**Line by line:**

- `name: Tests` is the label shown in the Actions tab and in your badge.
- `on:` lists the triggers. `push` fires when you push commits, `pull_request` when you open or update a pull request, and `workflow_dispatch` adds a "Run workflow" button so you can start a run by hand.
- `paths:` under a trigger limits it to commits that touch those files. `myPython/**` means "anything inside myPython, at any depth".
- `jobs:` starts the list of jobs. You have one, called `test` (the name is yours to choose).
- `runs-on: ubuntu-latest` asks for a Linux machine. Linux is the right choice: it is the fastest and, for public repos, free.
- `defaults.run.working-directory: myPython` is the `cd myPython` explained in section 3.
- `steps:` is the ordered list of things to do.
- `uses: actions/checkout@v4` downloads your repository onto the empty runner. Without it the machine has no files. `@v4` is the version of that action.
- `uses: actions/setup-python@v5` installs Python. The `with:` block passes settings to it: the Python version, and `cache: pip` which keeps downloaded packages between runs so later runs are faster. `cache-dependency-path` says which file decides when the cache is stale: when `requirements.txt` changes, the cache is rebuilt.
- `name: Install packages` + `run: python -m pip install -r requirements.txt pytest` installs your pinned packages and pytest (pytest is not in `requirements.txt` because it is a development tool, listed in the `dev` extra of `pyproject.toml`).
- `name: Run the tests` + `run: python -m pytest` is the same command you type on your Mac. Its exit code decides the colour: 0 is green, anything else is red.

**Why `"3.12"` has quotes.** Without quotes YAML reads `3.10` as the number 3.1. With quotes it stays the text "3.10". Always quote versions.

**Why Python 3.12 and not your Mac's 3.15.** Your project says `requires-python >= 3.11`, so 3.12 is inside the supported range. Using a stable, widely available version on the runner is normal; section 11 shows how to test several versions at once.

**A note on names.** `uses:` steps are shared code from other people. `actions/` is GitHub's own organisation, which is why these two are safe. Pin the major version (`@v4`) as you did; section 9 explains why.

## 5. The life of one run, step by step

Follow what happens from the moment you type `git push` until the green tick appears. Your first run took 34 seconds in total.

1. **You push.** On your Mac: `git add`, `git commit`, `git push`. The commit reaches GitHub (for example commit `29b0fae`).
2. **GitHub checks the trigger.** It reads every file in `.github/workflows/` at that commit. For `tests.yml` it asks: is this a push? Did it touch `myPython/**` or the workflow file? If not, nothing happens and no run is created.
3. **A run is queued.** It appears in the Actions tab as "Tests #N" with a yellow dot. Usually it starts within seconds.
4. **A fresh runner is created.** GitHub boots a clean Linux virtual machine just for this job. It has Python, git and common tools, but none of your files and none of your packages.
5. **`checkout` copies your repo onto it.** About one second. Now `myPython/` exists on the runner.
6. **`setup-python` installs Python 3.12** and restores the pip cache if there is one (the first run has none).
7. **`pip install` downloads your pinned packages and pytest.** This is the longest step, roughly 20 seconds the first time and less once the cache exists.
8. **`pytest` runs your 130 tests.** On your Mac it takes 0.19 seconds, on the runner a little more.
9. **The result is decided.** pytest exits with code 0 if everything passed. Any other code marks the step, the job and the run as failed.
10. **The runner is destroyed.** Nothing stays behind: no files, no packages, no state. The next run starts from zero again. This is exactly what makes the test trustworthy.
11. **You are notified.** The run gets a green tick or a red cross, shown in the Actions tab, next to the commit in the file list, in your badge, and (for failures) by email to the account owner.

Two consequences follow from step 10, and both matter for you:

- **Everything the tests need must be in the repository or installed by the workflow.** Your real `.env`, the Keychain, your Hugo site and your fortunes file are not there. Your tests passed anyway, which tells you they do not depend on them.
- **A step that works on your Mac may fail on the runner.** That is not CI being picky; it is CI finding a hidden dependency. Section 7 lists the typical ones.

## 6. Reading the Actions tab and the logs

Open `github.com/nmaximo7/macOS` and click **Actions**. This is what you will see, and what each part is for.

**The list of runs.** Each row is one run: a title (the commit message, e.g. "Add tests workflow"), the label "Tests #1", the short commit code, the branch (`main`), who pushed, how long ago and how long it took (34s). The icon on the left is the verdict: green tick = passed, red cross = failed, yellow dot = running, grey = cancelled or skipped.

**The left sidebar.** Under "Workflows" you see "Tests". Click it to see only the runs of that workflow, and to find the "Run workflow" button created by `workflow_dispatch`.

**Inside a run.** Click a row. You see the job (`test`) with its duration, and a summary. Click the job to open the log: one collapsible line per step. A green tick on a step means it exited with code 0. Click a step to unfold its output, which is exactly what you would see in your terminal.

A habit that saves hours: when a run is red, do these three things in this order.

1. Open the run and find the **first** red step. Later steps are usually skipped or just consequences.
2. Unfold that step and read the **last 20 lines**. pytest prints the failing test name, the line and the assertion.
3. Copy that error, and try to reproduce it on your Mac with the same command (`cd myPython && python -m pytest -x -q`). If it fails there too, it is an ordinary bug; if not, it is a difference between your Mac and the runner (section 7).

**Useful buttons.**

- **Re-run all jobs / Re-run failed jobs** (top right of a run): repeats the run on the same commit. Useful when a failure was a network hiccup while downloading packages.
- **Run workflow** (sidebar, when you open "Tests"): starts the workflow by hand on the branch you choose.
- **"..." menu on a row** (the three dots you can see in your screenshot): view the workflow file, delete a run, or copy a link to the run.
- **Cancel workflow** (while running): stops a run you started by mistake.

**Where else the result shows up.**

- On the main page of the repo, a small icon next to the latest commit message (green tick or red cross).
- In the badge you added to your README: it always shows the state of the latest run on the default branch.
- In the commit list: each commit that triggered a run carries its own tick or cross, so you can see which commit broke things.

Logs are kept for 90 days by default, then GitHub deletes them. The result of a run (green or red) stays in the history.

## 7. When it turns red: the failures you are most likely to meet

A red run is normal and useful; it is the reason CI exists. Your first run was green, so these are the failures to expect in the future, ordered from most to least likely for your project.

| Symptom in the log | Likely cause | What to do |
| --- | --- | --- |
| A test fails with an assertion error (`assert 3 == 4`) | You changed behaviour and a test noticed. | Reproduce on your Mac with the same command. Fix the code, or update the test if the new behaviour is intended. |
| `ModuleNotFoundError: No module named 'xyz'` | You started importing a package that is not in `requirements.txt`. It worked on your Mac because it was installed there. | Add it to `requirements.in`, `requirements.txt` and `pyproject.toml` (keep the three lists equal). |
| `ERROR: Could not find a version that satisfies the requirement ...` during pip install | A pinned package exists only for macOS, or the pin is too new/old for Python 3.12. | Check the package name in the log. Remove or relax that pin, or install it only on macOS with a marker such as `pkg==1.0; sys_platform == "darwin"`. |
| `FileNotFoundError` or `No such file or directory` with a path like `/Volumes/...` or `/Users/nmaximo7/...` | A test depends on a path that exists only on your Mac. | Make the test build its own files in a temporary folder (`tmp_path` in pytest) instead of using real paths. |
| A test passes on the Mac and fails only on the runner because of upper/lower case in a file name | macOS ignores case in file names by default; Linux does not. | Fix the file name or the import so the case matches exactly. |
| `command not found: fortune`, or an error about the keychain | The runner has no `fortune` command and no macOS Keychain. | Tests must not depend on them: use fakes, as your quote tests already do with `SOURCES`. |
| `No such file: .env` or settings that are empty | `.env` is ignored by git, so it is not in the repo. | Tests should set what they need themselves (your `conftest.py` and `myconfig` tests already do). |
| `SyntaxError` or a deprecation error that appears only on one Python version | Your Mac runs Python 3.15, the runner 3.12. | Reproduce with the same version, or avoid syntax and standard-library features newer than 3.11. |
| `ConnectionError`, timeouts, "rate limit" | A test reaches the real internet and the network or a website had a bad moment. | Click "Re-run failed jobs". If it keeps happening, replace the network call with a fake. |
| The run never starts, or the Actions tab says "Invalid workflow file" | A YAML mistake: a tab, wrong indentation or a missing colon. | Click the error: GitHub shows the exact line. Fix it and push again. |

**Test it yourself: the "break it on purpose" exercise.** The best way to understand red runs is to cause one safely, on a branch, without touching `main`.

1. `git switch -c experiment-ci` creates and opens a new branch.
2. In `myPython/`, open one test (for example in `tests/test_quotes.py`) and change an expected value so that it is wrong.
3. Run `python -m pytest` on your Mac. It fails, as expected.
4. `git add -A && git commit -m "Break a test on purpose" && git push -u origin experiment-ci`.
5. Open the Actions tab. A new run appears for the branch `experiment-ci`, and it turns red. Open it and find your wrong assertion in the log. You will also receive an email.
6. Go back: `git switch main`, then delete the experiment with `git branch -D experiment-ci` and `git push origin --delete experiment-ci`.

Nothing of this reaches `main`, and you have now seen the whole red cycle once.

**A general rule for fixing.** Never edit the workflow to hide a failure (removing a step, adding `|| true`, skipping tests). That turns the robot into a decoration. Fix the cause, or make the test independent of your Mac.

## 8. Stow, .github and your Mac

Your repository is also your dotfiles: stow links its folders into your home directory. So you may reasonably worry that adding `.github/` will clutter your home folder. It will not, and here is why.

- **Stow works one package at a time.** You run `stow zsh`, `stow git`, `stow myPython`: each command links the content of one top-level folder. A folder you never name is never linked.
- **`.github` is not a package you stow.** Never run `stow .github`. It would try to link `workflows/tests.yml` into `~/workflows/`, which is meaningless.
- **Shell patterns skip it.** If you use `stow */` or a loop in `install.sh`, the pattern `*` does not match names starting with a dot, so `.github` is skipped automatically. Open your `install.sh` once and check how it chooses the packages; if it lists folders explicitly, nothing changes.
- **`.stfolder` is a different thing.** That folder in your repo belongs to Syncthing, not to GitHub. Leave it alone.

**How editing works day to day.** Your files live in two forms that are always the same thing: the git repository (e.g. `~/macOS`) and, through stow's symbolic links, your home directory. When you edit `~/.zshrc`, you edit the file in the repo. The workflow is a file in the repo that nothing on your Mac depends on; it only matters when you push.

**What the robot can and cannot see.** It sees only what is committed and pushed:

| Visible to the robot | Not visible to the robot |
| --- | --- |
| Every file committed in `macOS` | Your real `.env` (ignored by `.gitignore`) |
| `requirements.txt`, `pyproject.toml`, `tests/` | The macOS Keychain and your OpenRouter key |
| Whatever the workflow installs | `/Volumes/MacDatosMaster`, your Hugo site, Ollama, your fortunes file |
| The branch you pushed | Uncommitted or unpushed changes |

This last row is a common beginner trap: you fix something, forget to commit it, and CI is still red because it tests the old version. If the log shows code that you have already fixed, run `git status` and `git push`.

**Recommended commands for the workflow file itself.** After editing `.github/workflows/tests.yml` locally:

```bash
cd ~/macOS            # your repo folder (use your real path)
git status            # see what changed
git add .github       # stage the workflow
git commit -m "Update CI workflow"
git push
```

If you edit the file in the GitHub web editor instead, run `git pull` on your Mac before your next local commit, otherwise git will tell you that your branch is behind.

## 9. Security in a public repository

Your repo is public: everyone on the internet can read your files, your commits and the logs of your runs. That is fine as long as you follow a few simple rules.

**1. Logs are public too.** Anyone can open the Actions tab of a public repo and read the output of every step. Never print secrets (`echo $KEY`, `print(settings)`, `pip install` with a token in the URL). GitHub hides values stored as official "secrets" in the log, but it cannot hide something your own code prints in another form.

**2. Do not put secrets in the workflow file or in the repo.** Your toolkit does not need any in CI: the OpenRouter key lives in the Keychain, the real `.env` is ignored by git, and the tests use fakes. If one day a workflow needs a secret, store it in *Settings > Secrets and variables > Actions* and read it as `${{ secrets.NAME }}`. Never as plain text in `tests.yml`.

**3. Check your `.gitignore` before the first push of anything new.** It must contain `.env`, `.venv/` and `__pycache__/`. A secret committed once stays in the history even if you delete the file later; in that case, change the secret, because deleting is not enough. This is also why I asked you to change `TOR_CONTROL_PASS`, which you pasted in chat.

**4. Your SSH folder is safe as it is.** The file you showed me (`ssh/.ssh/config`) contains host entries and the path of the key (`IdentityFile ~/.ssh/id_ed25519`), not the key. Never commit `id_ed25519` (the private key); `id_ed25519.pub` (the public key) is harmless but unnecessary. A good safety net is a line `ssh/.ssh/id_*` in `.gitignore` for private keys, with an exception for `*.pub` if you want them.

**5. Limit what the workflow is allowed to do.** Every run receives a temporary token (`GITHUB_TOKEN`) that can, by default, do more than a test needs. Declare the minimum at the top of the file:

```yaml
permissions:
  contents: read
```

This means "the robot may read the repo and nothing else". A test run never needs more.

**6. Be careful with other people's actions.** `uses:` runs someone else's code on your runner. Rules of thumb: prefer `actions/...` (GitHub's own) and well-known publishers; pin a version (`@v4`, never `@main`) so an update cannot silently change what runs; for anything unfamiliar, read its repository first. The strictest pinning is a full commit code, which is rarely necessary for a personal repo.

**7. Pull requests from strangers.** Anyone can fork your public repo and open a pull request. For first-time contributors GitHub asks you to approve the run before it starts, and workflows triggered by forks do not receive your secrets. Keep it that way: use the `pull_request` trigger as you do, and avoid `pull_request_target` unless you fully understand it, because it runs with more power.

**8. Turn on the free alerts.** In *Settings > Code security*, enable Dependabot alerts and secret scanning (public repos get secret scanning for free). They email you if a package you pin has a known vulnerability or if a key shaped like a real token appears in a commit.

## 10. Costs, limits and housekeeping

For your situation the cost is zero. GitHub does not charge for standard runners on public repositories, and your run uses well under a minute. The figures below are the ones to keep in mind; GitHub changes plans from time to time, so check the current pricing page before relying on them.

| Topic | What to know |
| --- | --- |
| Public repo (yours) | Free, unlimited use of standard Linux, Windows and macOS runners. |
| If you make the repo private | You get a monthly allowance of free minutes on a Free account (about 2,000 minutes at the time of writing). Linux minutes count 1x, Windows 2x, macOS 10x. Keep `runs-on: ubuntu-latest`. |
| One run of yours | About 35 seconds. Even 100 runs a month would be about one hour. |
| Time limit of a job | 6 hours by default. Add `timeout-minutes: 10` to the job so a stuck test cannot run for hours. |
| Logs | Kept 90 days by default. |
| Scheduled workflows (`on: schedule`) | GitHub pauses them in a public repo after 60 days without repository activity. You have none, so this does not affect you. |
| Concurrent jobs | Plenty for one person. A second push while one run is active simply queues another run. |

**Housekeeping, only if you want it.**

- **Delete old runs**: in the Actions tab, the "..." menu on a row has "Delete workflow run". Not necessary, they cost nothing.
- **Disable the workflow temporarily**: *Actions > Tests > "..." > Disable workflow*. Useful if you are doing many experimental commits.
- **Cancel waste automatically**: add a `concurrency` block (section 11) so a new push cancels the previous run of the same branch.
- **Keep the workflow file small.** One file, one purpose. If you later add a linter or a release job, put each in its own file in `.github/workflows/`, each with its own badge and its own history.

**A simple budget of attention.** Most of CI's cost is human: reading red runs and keeping the tests healthy. A rule that works well for a personal project is "never leave `main` red for more than a day". If a test is flaky (sometimes red, sometimes green with no change), fix it or delete it; a test you ignore trains you to ignore all of them.

## 11. Improvements, one small step at a time

You have a working setup. Everything below is optional. Add one item, push, see it green, and only then add the next. Each is ordered by usefulness for your project.

**Step 1: the minimum safety settings (recommended now).** Add three small things to `tests.yml`: read-only permissions, a time limit, and cancellation of obsolete runs.

```yaml
name: Tests

on:
  push:
    paths: ["myPython/**", ".github/workflows/tests.yml"]
  pull_request:
    paths: ["myPython/**", ".github/workflows/tests.yml"]
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: tests-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    defaults:
      run:
        working-directory: myPython
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
          cache-dependency-path: myPython/requirements.txt
      - run: python -m pip install -r requirements.txt pytest
      - run: python -m pytest
```

What each addition does: `permissions` limits the token (section 9); `concurrency` makes a new push to the same branch cancel the older unfinished run; `timeout-minutes` kills a run that hangs.

**Step 2: test several Python versions (recommended soon).** Your project promises Python 3.11 or newer, but only 3.12 is tested. A matrix runs the same job once per version, in parallel:

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python-version: ["3.11", "3.12", "3.13"]
    # ... the same defaults as before ...
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
          cache-dependency-path: myPython/requirements.txt
      # ... install and test as before ...
```

You then see three jobs (3.11, 3.12, 3.13) in one run. `fail-fast: false` lets the others finish even if one fails, so you learn which versions break. Add a newer version to the list when you upgrade your Mac, and drop 3.11 when you raise `requires-python`.

**Step 3: let a bot keep your packages and actions current.** Create the file `.github/dependabot.yml` at the top of the repo:

```yaml
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/myPython"
    schedule:
      interval: "monthly"
  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "monthly"
```

Once a month Dependabot opens pull requests such as "Bump requests from 2.32 to 2.33". CI runs on each one. If it is green, you merge with one click; if it is red, you have learned that the update breaks something, before it reached `main`. This is where CI pays off most.

**Step 4: protect `main` (optional).** In *Settings > Branches > Add rule* for `main`, tick "Require status checks to pass" and choose the check named `test`. Then no pull request can be merged while red. For a one-person repo that pushes directly to `main` this is not needed, and a rule can get in your way, so skip it unless you start working with pull requests.

**Step 5: a linter (optional, later).** A linter such as `ruff` finds unused imports and obvious mistakes without running the code. Add it as a separate step (`pip install ruff` and `ruff check .`) only after you have run it locally and cleaned the existing warnings, otherwise your first run will be red for reasons unrelated to your change.

**Step 6: tests for the network parts (optional, later).** Your suite checks the pure functions. The code that calls Ollama, OpenRouter, Hugo and the web is covered only by fakes. A future step is a small fake local server in the tests; it makes CI more thorough without making it flaky.

**What I would not do for this project.** Windows and macOS runners (your tools are for your Mac, and macOS minutes cost ten times more in private repos), deployment or release jobs (nothing to deploy), and Docker (the plain runner is enough).

## 12. Daily workflow, checklist and glossary

**Your everyday routine, in five lines.**

1. Edit code in `myPython/`.
2. Run the tests on your Mac: `cd myPython && python -m pytest`. Fix what fails.
3. Commit and push: `git add -A`, `git commit -m "What I changed"`, `git push`.
4. Wait about a minute, then look at the tick next to your commit (or the badge in the README).
5. If it is red, open the log, read the last 20 lines of the first red step, and fix the cause.

Step 2 is not redundant: running tests locally takes a fraction of a second and gives faster feedback than waiting for GitHub. CI is the second opinion, not a replacement.

**Setup checklist (everything below is already done in your case unless marked).**

- [x] Tests run on your Mac: 130 passed.
- [x] `.github/workflows/tests.yml` at the top of the repo, committed and pushed.
- [x] First run green on GitHub (34 seconds).
- [x] Badge added to the README.
- [ ] Add `permissions`, `concurrency` and `timeout-minutes` (section 11, step 1).
- [ ] Do the "break it on purpose" exercise once (section 7).
- [ ] Open `install.sh` and confirm it does not try to stow `.github` (section 8).
- [ ] Make sure `.gitignore` lists `.env`, `.venv/` and private SSH keys (section 9).
- [ ] Enable Dependabot alerts and secret scanning in the repo settings (section 9).
- [ ] Optional: matrix of Python versions and `dependabot.yml` (section 11).

**Quick answers to common worries.**

- *"I pushed and nothing happened."* The push did not touch `myPython/**` or the workflow file, so the `paths` filter skipped it. That is expected. Use "Run workflow" to start one by hand.
- *"The badge is grey or says 'no status'."* The workflow name or path in the badge URL does not match the file, or no run has finished yet on the default branch.
- *"It is red but I changed nothing."* A package released a new version, a website was down, or GitHub changed the runner image. Re-run once; if still red, read the log.
- *"Can I test the workflow without pushing?"* Not exactly. The usual approach is a branch like `experiment-ci`: push there, look at the run, and delete the branch afterwards.
- *"Will this slow me down?"* No. The run happens on GitHub's machines, not yours, and you are not required to wait for it.

**Glossary.**

| Term | Plain meaning |
| --- | --- |
| CI | Continuous integration: automatically testing every change. |
| GitHub Actions | GitHub's service that runs automations such as CI. |
| Workflow | A YAML file in `.github/workflows/` describing an automation. |
| Trigger | The event that starts a workflow (`on:`). |
| Run | One execution of a workflow. |
| Job | A set of steps that runs on one runner. |
| Runner | The temporary machine that runs a job. |
| Step | One command or one action inside a job. |
| Action | A reusable step from someone's repository (`uses:`). |
| Matrix | The same job repeated for several values (e.g. Python versions). |
| Cache | Files kept between runs to save time. |
| Secret | A private value stored in GitHub, never in the code. |
| Badge | A small image showing the latest status, for the README. |
| Dependabot | A GitHub bot that proposes updates to packages and actions. |
| YAML | The indented settings format used by workflows. |
| Exit code | The number a command returns; 0 means success. |

**Where to learn more.** The official documentation at docs.github.com/actions has a "Quickstart", a "Workflow syntax" reference and the list of triggers. For your project you do not need more than sections 4, 7 and 11 of this article.
