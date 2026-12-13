# `automate_fb`

Interactive Playwright script that opens YouTube Studio in a persistent Chrome
profile and dumps the visible page text for manual inspection.

## Overview

`automate_fb.py` is an interactive script, not a library module. It has **no `if
__name__ == "__main__"` guard** — all Playwright code runs at top level on
import, so importing it will launch a browser. It defines no functions; the
entire flow is inline.

**Dependencies:** `pathlib`, `playwright.sync_api`.

**External tools:** Playwright with Google Chrome (`channel="chrome"`); Chrome
must be installed.

**Profile:** uses a persistent profile at `~/playwright-youtube-profile`.

**Note:** despite the filename suggesting Facebook automation, the script
navigates to `https://studio.youtube.com/` (YouTube Studio) and prints the first
20,000 characters of visible page text. It pauses twice for manual input
(sign-in/navigation, then close).

**Cross-links:** [youtube](youtube.md) — another interactive Playwright script
using a separate profile (`~/chrome-youtube-profile`) and with extractable
functions.

## Quick Example

```bash
python automate_fb.py
```

Then sign in if needed, navigate to the desired page, press Enter when ready,
review the dumped text, and press Enter again to close.

## API Reference

No importable functions or classes — top-level script only.

## CLI / runtime behavior

Run directly:

```bash
python automate_fb.py
```

The script:

1. Launches Chrome with a persistent profile at `~/playwright-youtube-profile`,
   headful (`headless=False`).

2. Navigates to `https://studio.youtube.com/`.
3. Pauses for manual sign-in/navigation (`input(...)`).
4. Prints the first 20,000 characters of `body` inner text.
5. Pauses again before closing the browser context.
