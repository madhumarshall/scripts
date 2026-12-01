#!/usr/bin/env python3
# Purpose: Interactively explores application-qa.yml files without modifying them.
# How to run: PowerShell: python $SCRIPTS_HOME/python/tools/yaml-config-explorer/yaml_explorer.py --help
"""YAML Config Explorer: interactive, local-only application-qa.yml reviewer."""

from pathlib import Path
import argparse
import sys

PROJECT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_DIR))

from modules.repository_scanner import discover_files, normalize_user_path
from modules.explorer import Explorer


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Interactively explore application-qa.yml files in a repository."
    )
    parser.add_argument(
        "repository", nargs="?", default=".",
        help="repository root to scan (default: current working directory)",
    )
    parser.add_argument(
        "--keys", metavar="FILTERS",
        help="comma-separated, case-insensitive substrings of fully qualified key paths",
    )
    args = parser.parse_args(argv)
    args.key_filters = tuple(
        item.strip().casefold() for item in (args.keys or "").split(",") if item.strip()
    )
    return args


def main(argv=None):
    args = parse_args(argv)
    root = normalize_user_path(args.repository)
    if not root.is_dir():
        print(f"Directory does not exist: {root}", file=sys.stderr)
        return 2

    print("\033[2J\033[H", end="")
    print("YAML CONFIG EXPLORER")
    print("=" * 64)
    print("Local-only review tool. Source YAML files are never modified.")
    print("Scanning target: application-qa.yml")
    print()

    print("\nScanning repository recursively...")
    paths = discover_files(root)
    if not paths:
        print("No application-qa.yml files were found.")
        input("Press ENTER to exit...")
        return

    if args.key_filters:
        from modules.yaml_parser import parse_yaml_keys
        matched = []
        for path in paths:
            try:
                content = path.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                continue
            if any(any(term in entry.full_key.casefold() for term in args.key_filters)
                   for entry in parse_yaml_keys(content)):
                matched.append(path)
        paths = matched
        if not paths:
            print("No application-qa.yml files contain keys matching the requested filters.")
            return 0
        print(f"Matched {len(paths)} file(s) for: {', '.join(args.key_filters)}")
    else:
        print(f"Discovered {len(paths)} matching file(s).")
    input("Press ENTER to start the explorer...")
    Explorer(root, paths, args.key_filters).run()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nExited.")
