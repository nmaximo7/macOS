#!/usr/bin/env python3
"""Run the whole test suite on YOUR Mac safely and write one report you can send to Claude (Step 20.54).

Why it exists: `python -m unittest discover` runs everything in ONE process. On 2026-12-15 one Tk test aborted the whole process (Tk 9.1 crash), so
the failure messages of the other tests were lost. Here every test FILE runs in its own process, with no keyboard input (a program that asks for a
password fails at once instead of waiting), a time limit, and the guard of tests/support.py (no real Keychain, clipboard, Docker...).
A file that crashes is run again test by test to find which test crashes.

Use (from the project folder):
    .venv/bin/python tests/run_on_mac.py            # all files; report in ~/mylauncher-test-report.txt
    .venv/bin/python tests/run_on_mac.py test_window test_menubar     # only these files

Output: a table (file, tests, result) on the screen and the details of every failure in the report. The report contains test names and error
messages only: no settings, no secrets, no environment variables.
"""

import platform
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPORT = Path.home() / "mylauncher-test-report.txt"
LIMIT = 240  # seconds per file


def run_module(module: str, target: str = "") -> tuple:
    """Run one test module (or one test id) in a fresh process.

    Args:
        module: file name without .py, e.g. "test_window".
        target: "" for the whole module, else "Class.test_name".

    Returns:
        (returncode, output) where output is stdout+stderr together; returncode is -N when the process was killed by signal N (a crash) and 124 on timeout.
    """
    name = f"{module}.{target}" if target else module
    try:
        done = subprocess.run([sys.executable, "-m", "unittest", name], cwd=HERE, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=LIMIT)
        return done.returncode, (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as error:
        return 124, f"TIMEOUT after {LIMIT} s\n{(error.stdout or b'')[-600:]!r}"


def summarize(code: int, output: str) -> tuple:
    """Turn a run into (status, tests, detail).

    Returns:
        status: "OK", "FAILED", "CRASH" (the process died: abort, segmentation fault) or "TIMEOUT"; tests: the number of tests run (0 if unknown);
        detail: a short text (failures/skips, or the crash reason).
    """
    ran = re.search(r"Ran (\d+) tests?", output)
    tests = int(ran.group(1)) if ran else 0
    if code == 124:
        return "TIMEOUT", tests, output[:300]
    if code < 0 or (not ran and code != 0):
        reason = next((ln for ln in output.splitlines() if "Terminating app" in ln or "Fatal Python error" in ln or "Segmentation" in ln), "")
        return "CRASH", tests, reason[:300] or f"process ended with code {code}"
    tail = [ln for ln in output.splitlines() if ln.startswith(("OK", "FAILED"))]
    return ("OK" if code == 0 else "FAILED"), tests, tail[-1] if tail else ""


def failure_blocks(output: str, limit: int = 70) -> str:
    """Return the FAIL/ERROR blocks of an unittest output (from the first '=====' line to the summary), at most `limit` lines."""
    lines = output.splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith(("FAIL:", "ERROR:"))), None)
    if start is None:
        return "\n".join(lines[-15:])
    end = next((i for i in range(len(lines) - 1, start, -1) if lines[i].startswith("Ran ")), len(lines))
    return "\n".join(lines[max(start - 1, 0):end][:limit])


def test_ids(module: str) -> list:
    """List the "Class.test_name" ids of a module (loading it, not running anything)."""
    sys.path.insert(0, str(HERE))
    suite = unittest.defaultTestLoader.loadTestsFromName(module)
    found = []

    def walk(item):
        """Collect the ids of every test inside a (nested) suite."""
        for sub in item:
            walk(sub) if isinstance(sub, unittest.TestSuite) else found.append(sub.id().split(".", 1)[1])
    walk(suite)
    return found


def main(argv=None) -> int:
    """Run the files, print the table, write the report. Returns 0 when every file is OK, else 1."""
    names = [a for a in (argv if argv is not None else sys.argv[1:]) if not a.startswith("-")]
    modules = names or sorted(p.stem for p in HERE.glob("test_*.py"))
    started = time.time()
    rows, details = [], []
    for module in modules:
        code, output = run_module(module)
        status, tests, note = summarize(code, output)
        rows.append((module, tests, status, note))
        print(f"{module:<28} {tests:>5}  {status}", flush=True)
        if status == "FAILED":
            details.append(f"===== {module}: {note}\n{failure_blocks(output)}")
        elif status in ("CRASH", "TIMEOUT"):
            crashed = []
            try:
                ids = test_ids(module)
            except Exception as error:  # noqa: BLE001 - a module that cannot even be imported
                ids, note = [], f"{note} (and the module could not be loaded: {error})"
            for one in ids:
                c, o = run_module(module, one)
                s, _n, why = summarize(c, o)
                if s != "OK":
                    crashed.append(f"  {s}: {one}  {why if s != 'FAILED' else failure_blocks(o, 12)}")
            details.append(f"===== {module}: {status} {note}\nTests run one by one (only the bad ones are listed):\n" + ("\n".join(crashed) or "  (every test passes alone: they only crash together)"))
    bad = [r for r in rows if r[2] != "OK"]
    header = (f"mylauncher test report, {time.strftime('%Y-%m-%d %H:%M:%S')}\nPython {platform.python_version()} on {platform.platform()}\n"
              f"{len(rows)} files, {sum(r[1] for r in rows)} tests, {len(bad)} file(s) not OK, {time.time() - started:.0f} s\n")
    table = "\n".join(f"{m:<28} {t:>5}  {s}  {n if s != 'OK' else ''}".rstrip() for m, t, s, n in rows)
    REPORT.write_text(header + "\n" + table + "\n\n" + "\n\n".join(details) + "\n", encoding="utf-8")
    print(f"\n{header}Report written: {REPORT}\n" + ("Everything is OK." if not bad else "Send that file to Claude (attach it to the chat)."))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
