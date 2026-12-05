#!/usr/bin/env python3
# Purpose: Browse paths and register aliases for any script or program, with explicit runner and file-edit approval.
# How to run: bash shell/aliasAnyProgramOrScipt.sh (creates the shared .venv if needed)
# Alias: alias-any
from __future__ import annotations

import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import menu


class Quit(Exception):
    pass


def ask(prompt: str) -> str:
    answer = input(prompt + " [b=back, q=quit]: ").strip()
    if answer.lower() == "q":
        raise Quit
    return answer


def resolve_path(text: str) -> Path:
    text = text.strip().strip('"').strip("'")
    if os.name == "nt" and text.startswith("/"):
        converter = shutil.which("cygpath")
        if converter:
            text = subprocess.run(
                [converter, "-w", text], check=True, capture_output=True, text=True
            ).stdout.strip()
    return Path(text).expanduser().resolve(strict=True)


def executable(runner: str) -> str:
    found = shutil.which(runner)
    if not found:
        raise ValueError(f"Required runner not found: {runner}. Install it before registering.")
    return found


def command_for(path: Path, custom: str = "") -> str:
    suffix = path.suffix.lower()
    target = shlex.quote(str(path))
    if custom:
        runner = resolve_path(custom) if any(c in custom for c in ("/", "\\")) else Path(executable(custom))
        if not runner.is_file():
            raise ValueError("Runner must be an executable file.")
        return f"{shlex.quote(str(runner))} {target}"
    if suffix == ".py":
        # Prefer the target's own environment; otherwise use this tool's interpreter.
        candidates = [path.parent / ".venv" / part for part in ("bin/python", "Scripts/python.exe")]
        python = next((p for p in candidates if p.is_file()), Path(sys.executable))
        return f"{shlex.quote(str(python))} {target}"
    if suffix == ".sh":
        return f"{shlex.quote(executable('bash'))} {target}"
    if suffix in {".java", ".jar"}:
        return f"{shlex.quote(executable('java'))} {'-jar ' if suffix == '.jar' else ''}{target}"
    if suffix == ".ps1":
        return f"{shlex.quote(executable('pwsh'))} -NoProfile -File {target}"
    if suffix in {".bat", ".cmd"}:
        if os.name != "nt":
            raise ValueError("Windows batch files require Windows; choose a compatible custom runner.")
        if re.search(r'[&|<>^%!"]', str(path)):
            raise ValueError("Batch path contains cmd.exe metacharacters; rename it before aliasing.")
        return f"MSYS2_ARG_CONV_EXCL='*' {shlex.quote(executable('cmd.exe'))} /d /c call {target}"
    if suffix == ".exe" and os.name == "nt":
        return target
    if os.access(path, os.X_OK):
        with path.open("rb") as stream:
            header = stream.read(4)
        if header.startswith((b"#!", b"\x7fELF", b"MZ")):
            return target
    raise ValueError("No safe default runner. Choose a custom interpreter/program; not every file is executable.")


def prepare(path: Path) -> None:
    if path.suffix.lower() in {".py", ".sh"}:
        content = path.read_bytes()
        if not content.startswith(b"#!"):
            shebang = b"#!/usr/bin/env python3\n" if path.suffix.lower() == ".py" else b"#!/usr/bin/env bash\n"
            print(f"Proposed edit: prepend {shebang.decode().strip()} to {path}")
            reply = ask("Add this shebang? y/N")
            if reply.lower() == "b":
                return
            if reply.lower() == "y":
                if content.startswith(b"\xef\xbb\xbf"):
                    content = content[3:]
                path.write_bytes(shebang + content)
                print("Shebang added; existing content otherwise preserved.")
        else:
            print("Existing shebang preserved.")
    if os.name != "nt" and not os.access(path, os.X_OK):
        print(f"Proposed permission change: chmod u+x {shlex.quote(str(path))}")
        if ask("Add owner execute permission? y/N").lower() == "y":
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
    elif os.name == "nt":
        print("Windows: chmod is not required for aliases using explicit interpreters.")


def detail(path: Path) -> None:
    while True:
        print(f"\nSelected file: {path}")
        print(f"Alias store: {menu.ALIAS_FILE}\nStartup loader: {menu.BASHRC}")
        print("1) Default runner and register alias\n2) Custom runner and register alias\n3) Shebang/permissions")
        choice = ask("Select 1/2/3")
        if choice.lower() == "b":
            return
        try:
            if choice == "3":
                prepare(path)
            elif choice in {"1", "2"}:
                runner = ask("Interpreter/program name or full path") if choice == "2" else ""
                if runner.lower() == "b":
                    continue
                command = command_for(path, runner)
                print(f"Command from any folder: {command}")
                if path.suffix.lower() == ".java":
                    print("Java source launch requires JDK 11+; complex projects may need a custom build launcher.")
                if path.suffix.lower() == ".py":
                    print("No target dependencies are installed automatically; use its own .venv or a custom interpreter.")
                print("Only register trusted programs; this tool does not run the selected file.")
                menu.make_alias(menu.Script(path, "", ""), command, prompt=ask)
            else:
                print("Choose 1, 2, 3, b or q.")
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"Operation failed: {exc}", file=sys.stderr)


def browse(directory: Path) -> None:
    page = 0
    while True:
        entries = sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.casefold()))
        print(f"\nDirectory: {directory}\nFolders open; all file types are selectable.")
        for index, entry in enumerate(entries[page * 20:(page + 1) * 20], page * 20 + 1):
            print(f"{index}) {'[folder] ' if entry.is_dir() else ''}{entry.name!r}")
        choice = ask("Number, n=next, p=previous, u=parent")
        if choice.lower() == "b":
            return
        if choice.lower() == "n":
            page = min(page + 1, max(0, (len(entries) - 1) // 20))
        elif choice.lower() == "p":
            page = max(0, page - 1)
        elif choice.lower() == "u":
            directory, page = directory.parent, 0
        elif choice.isdigit() and 1 <= int(choice) <= len(entries):
            selected = entries[int(choice) - 1]
            if selected.is_dir():
                directory, page = selected, 0
            elif selected.is_file():
                detail(selected.resolve())
            else:
                print("Not a regular file; select a program or script.")
        else:
            print("Invalid selection.")


def main() -> None:
    while True:
        print("\nAlias Any Program Or Script")
        print(f"Current directory: {Path.cwd()}")
        print(f"Aliases: {menu.ALIAS_FILE}\nBash registration: {menu.BASHRC}")
        print("1) Browse current directory\n2) Give directory path\n3) Give file path")
        choice = ask("Select 1/2/3")
        try:
            if choice == "1":
                browse(Path.cwd())
            elif choice in {"2", "3"}:
                text = ask("Enter full or relative path")
                if text.lower() == "b":
                    continue
                path = resolve_path(text)
                if choice == "2" and path.is_dir():
                    browse(path)
                elif choice == "3" and path.is_file():
                    detail(path)
                else:
                    print("Expected a directory." if choice == "2" else "Expected a regular file.")
            elif choice.lower() != "b":
                print("Choose 1, 2, 3 or q.")
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"Operation failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except (Quit, EOFError, KeyboardInterrupt):
        print("\nExited; saved aliases remain registered.")
