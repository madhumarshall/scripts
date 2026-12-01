# Purpose: Copies selected text for YAML Config Explorer.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""Copy text using the native clipboard utility for the current platform."""

import os
import subprocess


def copy_text(text):
    if not text:
        return False, "Nothing to copy."

    if os.name == "nt":
        try:
            # clip.exe reads standard input and places it on the Windows clipboard.
            completed = subprocess.run(
                ["clip.exe"],
                input=text,
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                check=False,
            )
            if completed.returncode == 0:
                return True, "Copied to clipboard. Paste with Ctrl+V."
            return False, completed.stderr.strip() or "clip.exe failed."
        except OSError as exc:
            return False, f"Clipboard error: {exc}"

    # Prefer Wayland when available, then fall back to X11.
    for command, label in (("wl-copy", "Wayland"), ("xclip", "X11")):
        try:
            completed = subprocess.run(
                [command] if command == "wl-copy" else [command, "-selection", "clipboard"],
                input=text, text=True, encoding="utf-8", errors="replace",
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=False,
            )
        except FileNotFoundError:
            continue
        except OSError as exc:
            return False, f"Clipboard error: {exc}"
        if completed.returncode == 0:
            return True, f"Copied to {label} clipboard. Paste with Ctrl+V."
    return False, "Clipboard utility not found. Install xclip (X11) or wl-clipboard (Wayland)."
