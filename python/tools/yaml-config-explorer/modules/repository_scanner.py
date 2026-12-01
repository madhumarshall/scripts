# Purpose: Finds configuration files for YAML Config Explorer.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""Recursive discovery of application-qa.yml files."""

from pathlib import Path
import os
import re


def normalize_user_path(value: str) -> Path:
    """Normalize Windows paths and Git Bash paths such as /c/repos/qa-config."""
    value = os.path.expandvars(os.path.expanduser(value.strip().strip('"')))
    if os.name == "nt":
        match = re.match(r"^/([a-zA-Z])/(.*)$", value)
        if match:
            drive, rest = match.groups()
            value = f"{drive.upper()}:\\{rest.replace('/', chr(92))}"
    return Path(value).resolve()


def discover_files(root: Path):
    """Find only the requested filename; return deterministic relative-path order."""
    results = []
    for current, directories, filenames in os.walk(root):
        directories[:] = sorted(
            (name for name in directories if name.casefold() != ".git"),
            key=str.casefold
        )
        for filename in filenames:
            if filename.casefold() == "application-qa.yml":
                results.append(Path(current) / filename)

    return sorted(
        results,
        key=lambda path: str(path.relative_to(root)).replace("\\", "/").casefold()
    )
