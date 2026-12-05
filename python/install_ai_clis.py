#!/usr/bin/env python3
"""
Purpose: Install popular AI coding CLIs into the current user's profile without administrator rights.
How to run: python install_ai_clis.py   (or use shell/install_ai_clis.sh / powershell/install_ai_clis.ps1)
Usage: Add --dry-run to print commands only, or --tool codex to select a tool directly.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class Tool:
    key: str
    name: str
    executable: str
    description: str
    prerequisite: str


TOOLS = (
    Tool("copilot", "GitHub Copilot CLI", "copilot", "GitHub coding agent CLI", "Node.js 22+ or winget"),
    Tool("codex", "OpenAI Codex CLI", "codex", "OpenAI coding agent CLI", "Node.js 16+"),
    Tool("claude", "Claude Code", "claude", "Anthropic coding agent CLI", "curl or PowerShell"),
    Tool("gemini", "Gemini CLI", "gemini", "Google Gemini coding agent CLI", "Node.js 20+"),
    Tool("opencode", "OpenCode", "opencode", "Open-source coding agent CLI", "Node.js 18+"),
    Tool("aider", "Aider", "aider", "AI pair-programming CLI", "Python 3.10+"),
)


def is_windows() -> bool:
    return os.name == "nt" and "WSL_DISTRO_NAME" not in os.environ


def command_exists(name: str) -> bool:
    return shutil.which(name) is not None


def node_version_ok(minimum: int) -> bool:
    try:
        result = subprocess.run(
            ["node", "--version"], capture_output=True, text=True, check=False, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    version = (result.stdout or result.stderr).strip().lstrip("v").split(".", 1)[0]
    return result.returncode == 0 and version.isdigit() and int(version) >= minimum


def windows_local_appdata() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))


def npm_prefix() -> Path:
    return windows_local_appdata() / "AI-CLI" / "npm" if is_windows() else Path.home() / ".local"


def path_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except (OSError, ValueError):
        return False


def is_user_path(path: str) -> bool:
    executable = Path(path)
    user_roots = [Path.home(), windows_local_appdata()] if is_windows() else [Path.home()]
    return any(path_within(executable, root) for root in user_roots)


def tool_status(tool: Tool) -> tuple[str, str]:
    path = shutil.which(tool.executable)
    if path:
        return ("installed (user)" if is_user_path(path) else "installed (global)", path)
    return "not installed", ""


def add_user_path(path: Path) -> str:
    if not is_windows():
        return ""
    value = str(path)
    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            (
                "$p=[Environment]::GetEnvironmentVariable('Path','User');"
                f"$n='{value.replace(chr(39), chr(39) * 2)}';"
                "if([string]::IsNullOrWhiteSpace($p)){$v=$n}"
                "elseif(($p -split ';') -contains $n){$v=$n+';'+(($p -split ';' | Where-Object {$_ -ne $n}) -join ';')}"
                "else{$v=$n+';'+$p};"
                "[Environment]::SetEnvironmentVariable('Path',$v,'User')"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Could not update the user PATH: {(result.stderr or result.stdout).strip()}")
    return value


def add_unix_path(path: Path) -> Path:
    profile = Path.home() / ".profile"
    marker = "# AI CLI installer user PATH"
    value = f'export PATH="{path}:$PATH"'
    try:
        content = profile.read_text(encoding="utf-8") if profile.exists() else ""
        lines = content.splitlines()
        lines = [line for line in lines if line != value]
        if marker in lines:
            marker_index = lines.index(marker)
            lines.pop(marker_index)
        lines.extend([marker, value])
        profile.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Could not update {profile}: {exc}") from exc
    return profile


def npm_command(package: str) -> list[str]:
    prefix = npm_prefix()
    return ["npm", "install", "--global", "--prefix", str(prefix), package]


def plan_for(tool: Tool) -> tuple[list[list[str]], list[str]]:
    commands: list[list[str]] = []
    notes: list[str] = []

    if tool.key == "copilot":
        if is_windows() and command_exists("winget"):
            commands.append([
                "winget", "install", "--id", "GitHub.Copilot", "--exact",
                "--scope", "user", "--accept-source-agreements",
                "--accept-package-agreements",
            ])
            notes.append("Uses WinGet in the current user's scope.")
        else:
            if command_exists("npm"):
                minimum = 22
                if not node_version_ok(minimum):
                    raise RuntimeError(f"GitHub Copilot CLI needs Node.js {minimum}+ for npm installation.")
                commands.append(npm_command("@github/copilot"))
                notes.append(f"npm installs beneath {npm_prefix()}.")
            elif not is_windows():
                commands.append(["bash", "-lc",
                                 'curl -fsSL https://gh.io/copilot-install | PREFIX="$HOME/.local" bash'])
                notes.append("Official installer writes beneath $HOME/.local; no sudo is used.")
            else:
                raise RuntimeError("Install Node.js 22+ or WinGet, then retry.")
    elif tool.key in {"codex", "gemini", "opencode"}:
        if not command_exists("npm"):
            raise RuntimeError(f"{tool.name} requires npm. Install Node.js first.")
        minimum = {"codex": 16, "gemini": 20, "opencode": 18}[tool.key]
        if not node_version_ok(minimum):
            raise RuntimeError(f"{tool.name} needs Node.js {minimum}+.")
        packages = {
            "codex": "@openai/codex",
            "gemini": "@google/gemini-cli",
            "opencode": "opencode-ai",
        }
        commands.append(npm_command(packages[tool.key]))
        notes.append(f"npm installs beneath {npm_prefix()}.")
    elif tool.key == "claude":
        if is_windows():
            if not command_exists("powershell.exe"):
                raise RuntimeError("Claude Code installation requires PowerShell on Windows.")
            commands.append([
                "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                "irm https://claude.ai/install.ps1 | iex",
            ])
            notes.append("The official Claude installer writes to the current Windows user profile.")
        else:
            if not command_exists("curl"):
                raise RuntimeError("Claude Code installation requires curl.")
            commands.append([
                "bash", "-lc", "curl -fsSL https://claude.ai/install.sh | bash"
            ])
            notes.append("The official Claude installer runs without sudo for a non-root user.")
    elif tool.key == "aider":
        if not command_exists("pipx") and is_windows():
            commands.append([sys.executable, "-m", "pip", "install", "--user", "pipx"])
            commands.append([sys.executable, "-m", "pipx", "ensurepath"])
        elif not command_exists("pipx"):
            commands.append([sys.executable, "-m", "pip", "install", "--user", "pipx"])
            commands.append([sys.executable, "-m", "pipx", "ensurepath"])
        commands.append([sys.executable, "-m", "pipx", "install", "aider-chat"])
        notes.append("pipx installs the tool in an isolated current-user environment.")
    else:
        raise RuntimeError(f"Unknown tool: {tool.key}")
    return commands, notes


def render(command: Sequence[str]) -> str:
    if is_windows():
        return subprocess.list2cmdline([str(part) for part in command])
    return shlex.join([str(part) for part in command])


def install(tool: Tool, *, dry_run: bool = False) -> bool:
    status, path = tool_status(tool)
    if status == "installed (user)":
        print(f"[skip] {tool.name} is already installed: {path}")
        return True
    if status == "installed (global)":
        print(f"[info] {tool.name} exists only at a system/global location: {path}")
        print("       A separate current-user installation will be attempted.")
    try:
        commands, notes = plan_for(tool)
    except RuntimeError as exc:
        print(f"[error] {tool.name}: {exc}")
        return False

    print(f"\nInstalling: {tool.name}")
    for note in notes:
        print(f"  {note}")
    for command in commands:
        print(f"  $ {render(command)}")

    if dry_run:
        return True
    if input("Run these current-user installation commands? [y/N]: ").strip().lower() not in {
        "y", "yes"
    }:
        print("[cancelled]")
        return False

    if tool.key in {"copilot", "codex", "gemini", "opencode"}:
        npm_prefix().mkdir(parents=True, exist_ok=True)

    for command in commands:
        print(f"\n$ {render(command)}")
        try:
            result = subprocess.run(command, check=False)
        except OSError as exc:
            print(f"[error] Could not start installer: {exc}")
            return False
        if result.returncode != 0:
            print(f"[error] Installer exited with status {result.returncode}.")
            return False

    binary_path = npm_prefix() if tool.key in {"copilot", "codex", "gemini", "opencode"} else None
    if binary_path and is_windows():
        add_user_path(binary_path)
        os.environ["PATH"] = str(binary_path) + os.pathsep + os.environ.get("PATH", "")
    elif binary_path:
        user_bin = binary_path / "bin"
        profile = add_unix_path(user_bin)
        os.environ["PATH"] = str(user_bin) + os.pathsep + os.environ.get("PATH", "")
        print(f"Updated {profile} so {user_bin} is first in the user PATH.")
    print("Open a new terminal after installation so the user-scoped PATH takes precedence.")
    print(f"[ok] {tool.name} installation finished.")
    return True


def print_status() -> None:
    print("\nCurrent user installation status")
    print("-" * 72)
    for tool in TOOLS:
        status, path = tool_status(tool)
        detail = path if path else tool.prerequisite
        print(f"{tool.name:<22} {status:<14} {detail}")


def choose_tool() -> Tool | None:
    while True:
        print("\nAI CLI user-mode installer")
        for index, tool in enumerate(TOOLS, 1):
            status, _ = tool_status(tool)
            print(f"{index}. {tool.name} ({status})")
        print(f"{len(TOOLS) + 1}. Install all missing")
        print(f"{len(TOOLS) + 2}. Refresh status")
        print("0. Exit")
        raw = input("Select: ").strip()
        if raw == "0":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(TOOLS):
            return TOOLS[int(raw) - 1]
        if raw == str(len(TOOLS) + 1):
            return Tool("all", "All missing AI CLIs", "", "Install every missing tool", "Varies")
        if raw == str(len(TOOLS) + 2):
            print_status()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tool", choices=[tool.key for tool in TOOLS] + ["all", "status"],
        help="Skip the interactive tool menu.",
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the exact current-user commands without running them.")
    parser.add_argument("--json", action="store_true",
                        help="Print machine-readable status (use with --tool status).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.tool == "status":
        if args.json:
            print(json.dumps({
                tool.key: {"name": tool.name, "status": tool_status(tool)[0],
                           "path": tool_status(tool)[1]}
                for tool in TOOLS
            }, indent=2))
        else:
            print_status()
        return 0

    selected = next((tool for tool in TOOLS if tool.key == args.tool), None)
    if args.tool == "all":
        selected = Tool("all", "All missing AI CLIs", "", "Install every missing tool", "Varies")
    if selected is None:
        selected = choose_tool()
    if selected is None:
        return 0

    if selected.key == "all":
        successful = True
        for tool in TOOLS:
            successful = install(tool, dry_run=args.dry_run) and successful
        return 0 if successful else 1
    return 0 if install(selected, dry_run=args.dry_run) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        raise SystemExit(130)
