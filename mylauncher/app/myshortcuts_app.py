#!/usr/bin/env python3
"""
myshortcuts_app.py - the SHORTCUTS WINDOW: a big window with every shortcut in sections, until you press Esc (like the hotkey overlay of Niri on Arch).

    python3 app/myshortcuts_app.py            show the window (this is what `ml shortcuts` starts)
    python3 app/myshortcuts_app.py --config FILE

It is a SEPARATE little program, not part of the launcher window: it never touches the launcher, you can have both open, and a mistake here cannot stop the hotkey.
What is shown comes from conf/shortcuts.json (read by cli/myshortcuts.py); this file only draws.

GUIDED TOUR (for someone who is just starting to program) ---------------------------------------------------------------
  build        makes the widgets. A Canvas (a scrollable drawing area) holds one Frame; the Frame holds the columns; each column holds sections; each section is a
               heading and a grid of two labels per row: the SHORTCUT (bold, monospaced, coloured) and its DESCRIPTION. If everything does not fit the screen
               height you scroll with the mouse wheel, Up / Down, Page Up / Page Down, Space.
  size_for     the window is `screen_percent` (94 %) of the screen, centred: "almost the whole screen" but you still see the desktop around it.
  bring_to_front  a program started from another program does not get the keyboard on macOS by itself, so we ask the system to activate us (PyObjC) and force the focus.
               Without it Esc would go to the app behind. If PyObjC is missing we still try Tk's own focus_force.
  main         read the settings, read the shortcuts (an error is shown IN the window, not only in a log you never open), build, mainloop.
Esc closes it; so does Cmd+W. It does NOT close when you click elsewhere: it stays until you say so. Window title: "mylauncher shortcuts"
(AeroSpace: to make it float instead of tile, see docs/shortcuts.md).
Not tested on a real Mac: the tests build the window under a virtual screen (xvfb) on Linux.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cli"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import myshortcuts
from myconfig import ConfigError, find_config_path, load_config
from mytheme import make_theme

try:  # tkinter is imported softly so that the pure parts (and tests on a machine without Tk) can import this file
    import tkinter as tk
except ImportError:  # pragma: no cover
    tk = None

TITLE = "mylauncher shortcuts"


def size_for(screen_width: int, screen_height: int, percent: int) -> tuple:
    """(width, height, x, y) of a window that is `percent` % of the screen, centred. // is integer division (a pixel cannot be a fraction)."""
    width, height = screen_width * percent // 100, screen_height * percent // 100
    return width, height, (screen_width - width) // 2, (screen_height - height) // 2


def bring_to_front(root, log=print) -> None:
    """Ask macOS to make THIS program the active one so that the keyboard (Esc) comes to us. Never raises."""
    try:
        root.lift()
        root.attributes("-topmost", True)
        root.focus_force()
        if sys.platform == "darwin":
            import AppKit
            AppKit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
    except Exception as error:  # noqa: BLE001 - no PyObjC or a changed API: the window still works, it only may not have the keyboard at once
        log(f"[shortcuts] could not activate the window ({error}); click it once so that Esc works")


def make_floating(config, log=print, run=None) -> bool:
    """Step 20.50: ask AeroSpace to make the FOCUSED window (this one, bring_to_front just gave it the focus) a floating window, so it is not tiled
    with the others: `aerospace layout floating`. Needs nothing in aerospace.toml. Never raises; False when it could not be done."""
    import subprocess
    import myaerospace
    program = myaerospace.find_command(config.aerospace_command)
    if not program:
        log(f"[shortcuts] the program '{config.aerospace_command}' was not found: the window stays tiled")
        return False
    try:
        done = (run or subprocess.run)([program, "layout", "floating"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as error:
        log(f"[shortcuts] could not float the window ({error})")
        return False
    if done.returncode != 0:
        log(f"[shortcuts] aerospace layout floating failed: {((done.stderr or '').strip().splitlines() or [done.returncode])[-1]}")
        return False
    return True


def build(root, sections, theme, columns: int, problem: str = "", source: str = "") -> dict:
    """Draw everything into `root`. Returns the main widgets (the tests look at them)."""
    root.configure(bg=theme.background)
    head = tk.Frame(root, bg=theme.background)
    head.pack(fill="x", padx=30, pady=(20, 6))
    tk.Label(head, text="⌨️  Shortcuts", bg=theme.background, fg=theme.text, font=(theme.font, theme.size + 8, "bold")).pack(side="left")
    tk.Label(head, text="Esc closes", bg=theme.background, fg=theme.muted, font=(theme.font, theme.small_size + 2)).pack(side="right")
    canvas = tk.Canvas(root, bg=theme.background, highlightthickness=0)
    canvas.pack(fill="both", expand=True, padx=30)
    body = tk.Frame(canvas, bg=theme.background)
    window_id = canvas.create_window((0, 0), window=body, anchor="nw")
    foot = tk.Label(root, text=source or "", bg=theme.background, fg=theme.muted, font=(theme.font, theme.small_size), anchor="w")
    foot.pack(fill="x", padx=30, pady=(4, 12))
    labels = []
    if problem:
        message = tk.Label(body, text=f"⚠️  {problem}", bg=theme.background, fg=theme.command, font=(theme.font, theme.row_size), justify="left", wraplength=900)
        message.grid(row=0, column=0, sticky="w", pady=20)  # (grid, like the columns: one body may use only ONE of pack / grid)
        labels.append(message)
    cols = []
    for index, group in enumerate(myshortcuts.balance(sections, columns) if sections else []):
        column = tk.Frame(body, bg=theme.background)
        column.grid(row=1, column=index, sticky="n", padx=(0, 40))
        cols.append(column)
        for section in group:
            tk.Label(column, text=section.title, bg=theme.background, fg=theme.command, font=(theme.font, theme.row_size + 2, "bold"), anchor="w").pack(fill="x", pady=(16, 2))
            if section.note:
                tk.Label(column, text=f"({section.note})", bg=theme.background, fg=theme.muted, font=(theme.font, theme.small_size), anchor="w", wraplength=520, justify="left").pack(fill="x")
            grid = tk.Frame(column, bg=theme.background)
            grid.pack(fill="x")
            for number, row in enumerate(section.rows):
                key = tk.Label(grid, text=row.shortcut, bg=theme.input_background, fg=theme.text, font=("Menlo", theme.row_size - 2, "bold"), anchor="w", padx=8, pady=2)
                key.grid(row=number, column=0, sticky="w", pady=2, padx=(0, 12))
                action = tk.Label(grid, text=row.action, bg=theme.background, fg=theme.text, font=(theme.font, theme.row_size - 2), anchor="w", justify="left", wraplength=360)
                action.grid(row=number, column=1, sticky="w", pady=2)
                labels += [key, action]
    # The scroll region is the size of everything inside; it is recomputed whenever the body changes size.
    body.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window_id, width=max(event.width, body.winfo_reqwidth())))

    def scroll(units: int) -> str:
        """Scroll the canvas by `units` lines (mouse wheel, arrows, Page keys, Space) and stop Tk's own handling.

        Returns:
            "break".
        """
        canvas.yview_scroll(units, "units")
        return "break"

    root.bind("<MouseWheel>", lambda event: scroll(-1 if event.delta > 0 else 1))
    root.bind("<Button-4>", lambda event: scroll(-3))  # Linux wheel (the tests' virtual screen)
    root.bind("<Button-5>", lambda event: scroll(3))
    root.bind("<Up>", lambda event: scroll(-3))
    root.bind("<Down>", lambda event: scroll(3))
    root.bind("<Prior>", lambda event: scroll(-15))
    root.bind("<Next>", lambda event: scroll(15))
    root.bind("<space>", lambda event: scroll(15))
    root.bind("<Escape>", lambda event: root.destroy())
    try:
        root.bind("<Command-w>", lambda event: root.destroy())
    except Exception:  # noqa: BLE001 - Tk on other systems does not know the Command key; Esc is the documented way
        pass
    return {"canvas": canvas, "body": body, "columns": cols, "labels": labels, "foot": foot}


def show(config, config_path=None, root=None, mainloop=True, log=print, front=None) -> int:
    """Read the shortcuts and open the window. `root`, `mainloop` and `front` are parameters so that a test can use its own window, not wait for the keys
    and not really bring the window to the front (`front` = a function(root, log); None = `bring_to_front`; Step 20.56: the real one crashed Tk 9.1 in tests)."""
    problem, sections = "", []
    try:
        sections = myshortcuts.load(config.shortcuts_path, config.aerospace_config, config.help_functions_file, dict(config.shortcuts_workspace_apps))
    except myshortcuts.ShortcutsError as error:
        problem = str(error)
    theme = make_theme(config)
    root = root or tk.Tk()
    root.title(TITLE)
    width, height, x, y = size_for(root.winfo_screenwidth(), root.winfo_screenheight(), config.shortcuts_screen_percent)
    root.geometry(f"{width}x{height}+{x}+{y}")
    columns = myshortcuts.columns_for(width - 60, config.shortcuts_columns)
    build(root, sections, theme, columns, problem, source=f"{config.shortcuts_path}   ·   edit this file to change what is shown")
    (front or bring_to_front)(root, log)
    if config.shortcuts_float:
        root.after(400, lambda: make_floating(config, log))  # after the window exists and has the focus (AeroSpace acts on the focused window)
    if mainloop:
        root.mainloop()
    return 2 if problem else 0


def main(argv=None) -> int:
    """Command line of `myshortcuts_app.py`: read the settings (--config FILE) and open the window.

    Args:
        argv: the arguments (None = sys.argv).

    Returns:
        The exit code: 2 for a settings error (message on stderr), else what `show` returns (2 if the shortcuts file had a problem, shown in the window, else 0).
    """
    parser = argparse.ArgumentParser(description="the shortcuts window (Esc closes it)")
    parser.add_argument("--config", default="", help="another myconfiguration.json")
    args = parser.parse_args(argv)
    try:
        config = load_config(find_config_path(args.config))
    except ConfigError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return show(config)


if __name__ == "__main__":
    sys.exit(main())
