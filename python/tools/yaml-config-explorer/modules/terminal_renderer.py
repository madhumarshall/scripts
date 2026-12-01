# Purpose: Renders the YAML Config Explorer terminal display.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""ANSI terminal renderer with live current-key highlighting."""

import shutil


def clear_screen():
    print("\033[2J\033[H", end="", flush=True)


def render(root, paths, file_index, lines, entries, key_index,
           speed, status, message=""):
    clear_screen()
    width = max(65, min(shutil.get_terminal_size((100, 30)).columns, 140))
    path = paths[file_index]
    relative = str(path.relative_to(root)).replace("\\", "/")
    entry = entries[key_index] if entries and 0 <= key_index < len(entries) else None

    print("\033[1;36mYAML CONFIG EXPLORER\033[0m")
    print("─" * min(width, 110))
    print(f"Repository : {root}")
    print(f"File       : {relative}")
    print(f"File index : {file_index + 1} / {len(paths)}")
    print(f"Key index  : {key_index + 1 if entry else 0} / {len(entries)}")
    print(f"Speed      : {speed:.1f} seconds/key  (+ faster, - slower)")
    print(f"Status     : {status}")
    if entry:
        print(f"Current key: {entry.full_key}")
        print(f"Value      : {entry.value}")
    else:
        print("Current key: (no mapping keys indexed)")
    print("─" * min(width, 110))
    print("YAML source preview:")

    if entry:
        start = max(0, entry.line_index - 8)
        end = min(len(lines), max(entry.line_index + 12, start + 20))
    else:
        start, end = 0, min(len(lines), 20)

    for number in range(start, end):
        line = lines[number]
        if len(line) > width - 9:
            line = line[:width - 12] + "..."
        prefix = f"{number + 1:>5} "
        if entry and number == entry.line_index:
            print(f"\033[1;30;103m{prefix}{line}\033[0m")
        else:
            print(f"\033[90m{prefix}\033[0m{line}")

    if start:
        print("       ...")
    if end < len(lines):
        print("       ...")
    print("─" * min(width, 110))
    print("SPACE: pause/menu | ESC: exit | +: faster | -: slower")
    if message:
        print(f"\033[1;32m{message}\033[0m")
