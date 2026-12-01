# Purpose: Discovers local Git repositories for Pull Request Explorer.
# How to run: Used by PRX; run prx --help after installing the project.
import os
import re
import subprocess
from pathlib import Path
from typing import Optional

from prx.models import Repository

# Matches both HTTPS and SSH GitHub remote URLs
_GITHUB_REMOTE_RE = re.compile(
    r"github\.com[:/](?P<owner>[^/]+)/(?P<repo>[^/\s]+?)(?:\.git)?$"
)


def _get_remote_url(repo_path: Path) -> Optional[str]:
    """Return the 'origin' remote URL for the repo at *repo_path*, or None."""
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


def _parse_github_remote(remote_url: str) -> Optional[tuple[str, str]]:
    """
    Extract (owner, repo) from a GitHub remote URL.
    Supports HTTPS (https://github.com/owner/repo.git)
    and SSH  (git@github.com:owner/repo.git).
    Returns None for non-GitHub remotes.
    """
    match = _GITHUB_REMOTE_RE.search(remote_url)
    if match:
        return match.group("owner"), match.group("repo")
    return None


def scan_repositories(parent_dir: str) -> list[Repository]:
    """
    Walk *parent_dir* (one level deep) and return a list of Repository objects
    for every subdirectory that is a git repo with a GitHub origin remote.
    """
    parent = Path(parent_dir).expanduser().resolve()
    if not parent.is_dir():
        raise ValueError(f"Not a directory: {parent_dir}")

    repos: list[Repository] = []

    candidates = [parent] + [p for p in parent.iterdir() if p.is_dir()]

    for candidate in candidates:
        git_dir = candidate / ".git"
        if not git_dir.exists():
            continue

        remote_url = _get_remote_url(candidate)
        if not remote_url:
            continue

        parsed = _parse_github_remote(remote_url)
        if not parsed:
            continue

        owner, repo = parsed
        repos.append(Repository(local_path=str(candidate), owner=owner, repo=repo))

    return repos
