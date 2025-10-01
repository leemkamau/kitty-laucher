#!/usr/bin/env python3  # -> shebang
# ~/.config/kitty/kittens/launcher.py -> file path
# kitty launcher kittens runs inside kitty overlay

from __future__ import annotations
import os
from typing import List

# Kitty APIs
""" 
kitten_ui -> transforms main() into an overlay capable entrypoint and (when allow_remote_control=True) 
injects main_remote_control() capabilities
"""
from kitty.boss import Boss
from kittens.tui.handler import kitten_ui

# ASCII art banner
#import pyfiglet

# Ansi color helpers
# standard terminal color/format codes. They are printed to the overlay and control the color and style
CSI = "\x1b["
RESET = "0m"
BOLD = CSI + "1m"
CYAN = CSI + "36m"
YELLOW = CSI + "33m"
GREEN = CSI + "32m"
MAGENTA = CSI + "35m"


"""
method of safely passing an arbitrary string to sh -ls '...' by single quoting it and escaping internal single quotes with '\''
"""
def sh_quote(s: str) -> str:
    """
    produce a posix-safe single-quoted representation
    handles text safety
    """
    if s is None:
        return "''"
    # replace every single quote with '\''
    return "'" + s.replace("'", "'\\''") + "'"


# main runs inside the overlay window that kitty opens
@kitten_ui(allow_remote_control=True)
def main(args: List[str]) -> str:
    raw_banner = ("Kitty Launcher")
    # using pyfiglet to create the banner
   # raw_banner = pyfiglet.figlet_format("Kitty Launcher", font="slant")
    banner = f"{CYAN}{BOLD}{raw_banner}{RESET}"

    menu = [
        ("Open vim in a new tab", "launch_vim"),
        ("Run htop in a new tab", "launch_htop"),
        ("open README.md in cwd", "open_readme"),
        ("Paste a common git commit message", "paste_commit"),
        ("open url(xdg-open)", "open_url"),
        ("Cancel / Close", "cancel"),
    ]

    # compute width for pretty box printing ensures the printed ASCII box is wide enough
    width = max(len(label) for label, _ in menu) + 8

    # Print overlay UI (runs inside the overlay)
    print(banner)
    print(CYAN + "(" + "_" * width + ")" + RESET)
    print(CYAN + "|" + "KITTY QUICK LAUNCHER".center(width) + "|" + RESET)
    print(CYAN + "(" + "_" * width + ")" + RESET)

    for i, (label, _) in enumerate(menu, start=1):
        num = f"{YELLOW}{i}{RESET}"
        line = f" {num}. {label}"
        color = GREEN if (i % 2 == 0) else ""
        print(CYAN + "|" + RESET + color + line.ljust(width) + RESET + CYAN + "|" + RESET)

    print(CYAN + "(" + "-" * width + ")" + RESET)

    # read user choice from overlay stdin
    choice = input("\nChoice (number): ").strip()
    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(menu):
            return "cancelled"
    except Exception:
        return "cancelled"

    action = menu[idx][1]

    # Action handlers (trigger kitty remote-control)
    if action == "launch_vim":
        # launch a new tab running nvim
        main.remote_control(
            ["launch", "--type=tab", "--tab-title", "vim", "sh", "-lc", "vim"],
            check=False,
        )
        return "launched:vim"

    if action == "launch_htop":
        main.remote_control(
            ["launch", "--type=tab", "--tab-title", "htop", "sh", "-lc", "htop"],
            check=False,
        )
        return "launched:htop"

    if action == "open_readme":
        # kitty runs the kitten with CWD set to invoking window's cwd
        if os.path.exists("README.md"):
            main.remote_control(
                ["launch", "--type=tab", "--tab-title", "README", "sh", "-lc", "vim README.md"],
                check=False,
            )
            return "launched:readme"
        else:
            return "no_readme"

    if action == "paste_commit":
        snippet = (
            "feat: add quick launcher kitten\n\n"
            "- small interactive menu to launch dev tools\n\n"
        )
        return "PASTE:" + snippet

    if action == "open_url":
        # Ask for URL inside overlay; then open with xdg-open in background
        url = input("Enter URL to open (or leave empty to cancel): ").strip()

        if url:
            # use manual quoting helper to safely wrap the URL for sh -lc
            quoted = sh_quote(url)
            main.remote_control(
                ["launch", "--type=background", "sh", "-lc", f"xdg-open {quoted} || true"]
            )
            return "launched:url"
        else:
            return "cancelled"

    return "cancelled"


"""
handles result runs inside kitty core after main. 
This is where we have direct access to the boss object and can manipulate windows safely.
We use target_window.paste_text(...) to insert text into the invoking terminal as if it were typed.
For non-paste results we send-text an echo into that window to show a brief message.
"""
def handle_result(args: List[str], answer: str, target_window_id: int, boss: Boss) -> None:
    # find the window object that invoked the kitten
    target_window = boss.window_id_map.get(target_window_id)
    if target_window is None:
        return

    # if main() returned paste:payload, paste it into the invoking window
    if isinstance(answer, str) and answer.startswith("PASTE:"):
        snippet = answer[len("PASTE:") :]
        target_window.paste_text(snippet)
        return

    # otherwise show a small, temporary message in the invoking window
    boss.call_remote_control(
        target_window,
        (
            "send_text",
            f"--match=id:{target_window.id}",
            f"echo 'Kitten result: {sh_quote(answer)}' && sleep 1\n",
        ),
    )


