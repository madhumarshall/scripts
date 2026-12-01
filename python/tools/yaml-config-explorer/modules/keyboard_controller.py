# Purpose: Handles terminal key input for YAML Config Explorer.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""Non-blocking single-key input for Git Bash on Windows."""

import os
import sys
import time

if os.name == "nt":
    import msvcrt

    def key_available():
        return msvcrt.kbhit()

    def read_key():
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()  # consume extended-key scan code
            return ""
        return char

    def setup_terminal():
        pass

    def restore_terminal():
        pass

else:
    import select
    import termios
    import tty

    _fd = sys.stdin.fileno()
    _original = None

    def setup_terminal():
        global _original
        _original = termios.tcgetattr(_fd)
        tty.setcbreak(_fd)

    def restore_terminal():
        if _original is not None:
            termios.tcsetattr(_fd, termios.TCSADRAIN, _original)

    def key_available():
        return bool(select.select([sys.stdin], [], [], 0)[0])

    def read_key():
        return sys.stdin.read(1)


def sleep(seconds):
    time.sleep(seconds)
