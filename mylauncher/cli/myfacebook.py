"""daily-gospel-facebook: today's prayer as a Facebook post, with the browser doing the typing and YOU pressing "Post".

What it does (the first approximation you asked for):
  1. today's prayer and pictures must exist (`ml daily-gospel` makes them if not);
  2. the text of the prayer WITHOUT Hugo front matter and WITHOUT pictures goes to the clipboard (pbcopy) and to DATE-facebook.txt;
  3. Playwright opens Chrome with a dedicated profile (you sign in to Facebook once; the profile remembers it);
  4. you open "Create post" and "Photo/video" and press Enter in the terminal;
  5. the text is pasted into the post and the pictures are attached (two by default: gospel.image_count);
  6. the browser stays open: you read it and press Post yourself. Nothing is ever published automatically.

Two ways to get the browser (facebook.mode):
  "persistent"  Playwright starts your installed Chrome with its own profile folder (default; nothing to start by hand);
  "cdp"         you start Chrome yourself with  --remote-debugging-port=9222 --user-data-dir=$HOME/chrome-fb-profile  and Playwright
                connects to it (the profile is then really yours, not "controlled by automation").

Playwright and the question "press Enter" are parameters (the tests use fakes): nothing here needs a browser to be tested.

GUIDED TOUR: the smallest of the four, and the one with the most human in the loop.
  facebook_text       the prayer as text: reuse myprayer.render with images and notes removed.
  copy_to_clipboard   `pbcopy` reads text from its standard input and puts it in the clipboard (the runner gets the text as a second argument).
  load_playwright     import it only when needed, with a friendly message if it is missing (the same "optional dependency" idea as tomllib or litcal).
  open_browser        two modes: "persistent" (Playwright starts Chrome with its own profile folder) or "cdp" (you start Chrome; Playwright CONNECTS).
  fill_post           click the text box, paste with Meta+V (Command+V), check that something landed, else type it; attach the pictures.
  run                 the sequence, with `ask` pauses where YOU act: sign in, open the dialog, press Post.
WHAT IS PLAYWRIGHT? A library that remote-controls a real browser from Python: find an element (a "locator", here a CSS selector such as
[role="dialog"] [role="textbox"]), click it, type, upload files. Web pages change, so selectors like these are the fragile part of the file: if Facebook
changes its page, only the three constants at the top need updating.
WHY THE HUMAN STAYS: logging in, finding the dialog and pressing Post are done by YOU. That is deliberate (safety, and Facebook's rules about automation):
the program prepares, you publish. `try/finally` makes sure the browser is closed (or left alone in cdp mode) whatever happens.
Not tested on a Mac with a real Facebook: only the fake-Playwright tests run in this project.
"""
from __future__ import annotations

from pathlib import Path

import myprayer

# CSS selectors: [role="dialog"] = an element with role=dialog; a space means "inside it"; [contenteditable="true"] = a box you can type in.
DIALOG_TEXTBOX = '[role="dialog"] [role="textbox"][contenteditable="true"]'
DIALOG_FILE_INPUT = '[role="dialog"] input[type="file"]'
FACEBOOK = "https://www.facebook.com"


class FacebookError(Exception):
    """Something the person can fix; the message says how."""


def facebook_text(g: dict) -> str:
    """The prayer as plain text for Facebook: the Markdown without pictures (and without the Hugo front matter, which is not in it)."""
    return myprayer.render({**g, "images": [], "notes": []}).rstrip() + "\n"


def copy_to_clipboard(text: str, runner) -> bool:
    """Copy text to the macOS clipboard with `pbcopy`.

    Args:
        text: what to copy (given as the program's input, not as an argument).
        runner: runs commands, accepts (command, input_text).

    Returns:
        True if pbcopy succeeded, False if it failed or does not exist (not a Mac).
    """
    try:
        return runner(["pbcopy"], text).returncode == 0  # the text is passed as the program's INPUT, not as an argument
    except FileNotFoundError:  # not a Mac
        return False


def load_playwright():
    """Import Playwright only when needed.

    Returns:
        The `sync_playwright` function.

    Raises:
        FacebookError: Playwright is not installed (the message gives the pip and playwright install commands for the launcher's venv).
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise FacebookError("Playwright is not installed. In the launcher's venv:\n  ~/macOS/mylauncher/.venv/bin/pip install playwright\n  ~/macOS/mylauncher/.venv/bin/playwright install chromium") from None
    return sync_playwright


def open_browser(p, config):
    """(context, close_function): a Chrome with a profile of its own, or the one you started with --remote-debugging-port."""
    if config.facebook_mode == "cdp":
        try:
            browser = p.chromium.connect_over_cdp(f"http://localhost:{config.facebook_cdp_port}")
        except Exception as error:  # noqa: BLE001
            raise FacebookError(f"cannot reach Chrome on port {config.facebook_cdp_port} ({error}).\nStart it first:\n  /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port={config.facebook_cdp_port} --user-data-dir=\"$HOME/chrome-fb-profile\"") from None
        # Returns a PAIR: the context and a function to call at the end. In cdp mode that function does nothing (`lambda: None`): it is YOUR Chrome and we
        # must not close it. In persistent mode it is context.close. The caller just calls close() and does not care which mode it is.
        context = browser.contexts[0] if browser.contexts else browser.new_context()
        return context, lambda: None  # your Chrome: we leave it open
    profile = Path(config.facebook_profile).expanduser()
    context = p.chromium.launch_persistent_context(
        user_data_dir=str(profile), channel=config.facebook_channel, headless=False,
        args=["--disable-blink-features=AutomationControlled"], ignore_default_args=["--enable-automation"])
    return context, context.close


def fill_post(page, text: str, images: list, keyboard_paste: bool = True) -> str:
    """Put the text into the open "Create post" dialog and attach the pictures. Returns what was done, for the terminal."""
    box = page.locator(DIALOG_TEXTBOX).first
    box.click()
    done = []
    if keyboard_paste:
        page.keyboard.press("Meta+V")  # a real paste of the clipboard (keeps the line breaks)
        done.append("text pasted")
    typed = (box.inner_text() or "").strip()
    if not typed:  # the paste did nothing (clipboard empty, another keyboard layout...): type it instead
        page.keyboard.insert_text(text)
        done.append("text typed (the paste did not work)")
    if images:
        page.locator(DIALOG_FILE_INPUT).first.set_input_files([str(i) for i in images])
        done.append(f"{len(images)} picture(s) attached")
    return ", ".join(done)


def run(config, g: dict, images: list, runner, ask=input, out=None, sync_playwright=None, dry_run: bool = False, copy_only: bool = False, text: str = "") -> int:
    """Prepare the Facebook post and, unless told otherwise, fill it in the browser. YOU press Post.

    Args:
        config: the Config (facebook_* settings).
        g: the day's prayer data (used for the text when `text` is empty).
        images: picture paths to attach.
        runner: runs commands (pbcopy).
        ask: how to wait for you (default input(); tests pass a fake).
        out: where to print progress (default stderr).
        sync_playwright: the Playwright entry (tests pass a fake).
        dry_run, copy_only: True = copy the text to the clipboard only, never open the browser.
        text: the post text; "" = built from `g`. `ml prayer facebook` passes your revised text.

    Returns:
        0 (problems raise FacebookError from the helpers).

    Side effects:
        Clipboard; opens a browser and types into Facebook; waits for Enter twice (sign in; read and press Post). Never posts by itself.
    """
    import sys
    out = out or sys.stderr
    text = text or facebook_text(g)  # `ml prayer facebook` passes the text of YOUR revised document
    copied = copy_to_clipboard(text, runner)
    print(("✔ the text is in the clipboard" if copied else "(could not use pbcopy: the text is only in the file)") + f"  ({len(text)} characters)", file=out, flush=True)
    if copy_only or dry_run:
        print("(" + ("--copy-only" if copy_only else "--dry-run") + ": the browser was not opened)", file=out, flush=True)
        return 0
    sync_playwright = sync_playwright or load_playwright()
    # The `with` block starts Playwright and stops it at the end. Inside, `try/finally` guarantees close() runs even if a step raises.
    with sync_playwright() as p:
        context, close = open_browser(p, config)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(config.facebook_url)
            ask("Sign in if needed, open  Create post -> Photo/video,  then press Enter here ... ")
            print("  " + fill_post(page, text, images), file=out, flush=True)
            ask("Read the post in the browser and press Post yourself. Then press Enter here to finish ... ")
        finally:
            close()
    return 0
