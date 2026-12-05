#!/usr/bin/env python3
"""Interactive launcher for every Python/Shell/PowerShell script in this repo. Standard library only.

Purpose: Lists the scripts with what they do, lets you run one, see how to run it, or add a global alias.
How to run: bash menu.sh   (creates a virtual env first if needed)   or   python3 menu.py
Alias: Choose a script, press 'a' -> it writes a command you can run from any folder (Ubuntu/Git Bash).
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
VENV_PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
ALIAS_FILE = Path.home() / ".my_scripts_aliases"
BASHRC = Path.home() / ".bashrc"
SKIP = {
    "menu.py", "gitacct.sh", "mcp_probe.py", "lsp_probe.py",
    "install_ai_clis.py", "install_ai_clis.sh", "install_ai_clis.ps1",
}
AI_INSTALLER = ROOT / "python" / "install_ai_clis.py"


@dataclass
class Script:
    path: Path
    purpose: str
    how: str

    @property
    def rel(self) -> str:
        return self.path.relative_to(ROOT).as_posix()

    @property
    def kind(self) -> str:
        return {".py": "python", ".ps1": "powershell"}.get(self.path.suffix, "shell")


def _header(path: Path) -> tuple[str, str]:
    purpose = how = ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[:16]:
        m = re.search(r"Purpose:\s*(.+)", line)
        if m and not purpose:
            purpose = m.group(1).strip()
        m = re.search(r"(?:How to run|Usage)[^:]*:\s*(.+)", line)
        if m and not how:
            how = m.group(1).strip()
    return purpose, how


def discover() -> list[Script]:
    found = []
    for sub, pattern in (("python", "*.py"), ("shell", "*.sh"), ("powershell", "*.ps1")):
        for p in sorted((ROOT / sub).rglob(pattern)):
            if p.name.startswith(("test_", "__")) or p.name.endswith("_test.py") or p.name in SKIP:
                continue
            if "tools" in p.relative_to(ROOT).parts and p.name != "yaml_explorer.py":
                continue
            purpose, how = _header(p)
            if not purpose and p.name != "yaml_explorer.py":
                continue
            found.append(Script(p, purpose or "Interactive YAML config explorer.", how))
    return found


def ensure_venv() -> bool:
    """Create .venv if it does not exist. Returns True when a usable venv python is present."""
    if VENV_PY.exists():
        return True
    print("No virtual environment found - creating .venv ...")
    try:
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True)
    except (subprocess.CalledProcessError, OSError):
        print("Could not create a venv. On Ubuntu run:  sudo apt install -y python3-venv   then retry.")
        return False
    print("Created .venv")
    return True


def install_requirements(script: Script) -> None:
    for req in sorted(script.path.parent.glob("*requirements*.txt")):
        ans = input(f"Install dependencies from {req.relative_to(ROOT)} into .venv? [Y/n] ").strip().lower()
        if ans in ("", "y", "yes"):
            subprocess.run([str(VENV_PY), "-m", "pip", "install", "-r", str(req)])


def command_for(script: Script, args: str = "") -> str:
    if script.kind == "powershell":
        # Runs from Git Bash; uses pwsh when installed, else Windows PowerShell.
        ps = "pwsh" if shutil.which("pwsh") else "powershell"
        return f'{ps} -NoProfile -File "{script.path}" {args}'.strip()
    runner = f'"{VENV_PY}"' if script.kind == "python" else "bash"
    return f'{runner} "{script.path}" {args}'.strip()


def make_alias(
    script: Script, command: str | None = None, *, prompt: Callable[[str], str] | None = None
) -> None:
    read = prompt or input
    default = re.sub(r"[^a-z0-9]+", "-", re.sub(r"(?<=[a-z])(?=[A-Z])", "-", script.path.stem).lower()).strip("-")
    name = read(f"Alias name [{default}]: ").strip() or default
    if name.lower() in {"b", "q"}:
        print("Alias registration cancelled.")
        return
    if not re.fullmatch(r"[A-Za-z][\w-]*", name):
        print("Invalid name (letters, digits, - and _ only).")
        return
    line = f"alias {name}={shlex.quote(command or command_for(script))}"
    existing = ALIAS_FILE.read_text().splitlines() if ALIAS_FILE.exists() else []
    existing = [ln for ln in existing if not ln.startswith(f"alias {name}=")] + [line]
    print(f"Alias file: {ALIAS_FILE}")
    print(f"Bash startup file: {BASHRC}")
    print(f"Register: {line}")
    print(f"Startup loader: [ -f {shlex.quote(str(ALIAS_FILE))} ] && source {shlex.quote(str(ALIAS_FILE))}")
    if read("Save this alias and register its Bash loader? [y/N]: ").strip().lower() != "y":
        print("Alias registration cancelled; startup files unchanged.")
        return
    with ALIAS_FILE.open("w", newline="\n") as fh:
        fh.write("\n".join(existing) + "\n")
    hook = f'[ -f "{ALIAS_FILE}" ] && source "{ALIAS_FILE}"'
    rc = BASHRC.read_text() if BASHRC.exists() else ""
    if str(ALIAS_FILE) not in rc:
        with BASHRC.open("a", newline="\n") as fh:
            fh.write(f"\n# my-scripts aliases\n{hook}\n")
    print(f"\nSaved alias '{name}' in {ALIAS_FILE}.")
    print("New Git Bash/Ubuntu terminal: open it, then run:")
    print(f"  {name}")
    print("Already-open terminal: run this once, then run the alias:")
    print("  source ~/.my_scripts_aliases")
    print(f"  {name}")
    print("If a new terminal does not recognize it, run the source command above;")
    print("your Bash startup must load ~/.bashrc for automatic activation.")
    print("Aliases apply to this user's Bash, not PowerShell; set up Ubuntu/WSL separately.")


def show(script: Script) -> None:
    print(f"\n{script.rel}\n  What it does : {script.purpose}")
    print(f"  Documented   : {script.how or '(no usage line)'}")
    print(f"  Run command  : {command_for(script, '[arguments]')}")


def detail(script: Script) -> None:
    if script.kind == "python" and not ensure_venv():
        return
    if script.kind == "python":
        install_requirements(script)
    while True:
        show(script)
        choice = input("\n[r] run now   [a] make alias   [b] back : ").strip().lower()
        if choice == "r":
            args = input("Arguments (Enter for none, --help to see options): ").strip()
            subprocess.run(command_for(script, args), shell=True)
            input("\nDone. Press Enter to continue ")
        elif choice == "a":
            make_alias(script)
        elif choice in ("b", ""):
            return


def main() -> None:
    scripts = discover()
    if not scripts:
        sys.exit("No scripts found.")
    flt = ""
    page, size = 0, 15
    while True:
        shown = [s for s in scripts if flt.lower() in (s.rel + s.purpose).lower()]
        pages = max(1, -(-len(shown) // size))
        page = min(page, pages - 1)
        width = shutil.get_terminal_size((100, 30)).columns
        print(f"\n=== My scripts ({len(shown)}/{len(scripts)}) page {page + 1}/{pages}"
              f"{f'  filter: {flt}' if flt else ''} ===")
        print(" AI. [group] AI CLI Installer  Copilot, Codex, Claude, Gemini, OpenCode, Aider")
        for i, s in enumerate(shown[page * size:(page + 1) * size], page * size + 1):
            print(f"{i:>3}. [{s.kind[:2]}] {s.path.name:<38} {s.purpose}"[:width - 1])
        sel = input("\nNumber=select, n=next page, p=prev page, text=filter, Enter=clear filter, q=quit: ").strip()
        if sel.lower() in ("q", "quit", "exit"):
            return
        if sel.lower() in ("ai", "group", "installer"):
            subprocess.run([sys.executable, str(AI_INSTALLER)])
            input("\nAI installer finished. Press Enter to continue ")
        elif sel.lower() == "n":
            page = (page + 1) % pages
        elif sel.lower() == "p":
            page = (page - 1) % pages
        elif sel.isdigit() and 1 <= int(sel) <= len(shown):
            detail(shown[int(sel) - 1])
        else:
            flt, page = sel, 0


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
