# Purpose: Provides GitHub API access for Pull Request Explorer.
# How to run: Used by PRX; run prx --help after installing the project.
import os
from typing import Optional

import requests

from prx.models import PullRequest

_BASE_URL = "https://api.github.com"
_TIMEOUT = 15  # seconds


class GitHubAuthError(Exception):
    """Raised when GITHUB_TOKEN is missing or rejected."""


class GitHubAPIError(Exception):
    """Raised for non-2xx responses from the GitHub API."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(f"GitHub API error {status_code}: {message}")


class GitHubClient:
    """Thin wrapper around the GitHub REST API."""

    def __init__(self, token: Optional[str] = None) -> None:
        resolved_token = token or os.environ.get("GITHUB_TOKEN")
        if not resolved_token:
            raise GitHubAuthError(
                "GitHub token not found. Set the GITHUB_TOKEN environment variable."
            )

        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {resolved_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get(self, path: str, params: Optional[dict] = None) -> list[dict] | dict:
        """Perform a GET request and return the parsed JSON body."""
        url = f"{_BASE_URL}{path}"
        try:
            response = self._session.get(url, params=params, timeout=_TIMEOUT)
        except requests.ConnectionError as exc:
            raise GitHubAPIError(0, f"Connection failed: {exc}") from exc
        except requests.Timeout as exc:
            raise GitHubAPIError(0, f"Request timed out: {exc}") from exc

        if response.status_code == 401:
            raise GitHubAuthError("Invalid or expired GitHub token.")
        if not response.ok:
            try:
                message = response.json().get("message", response.text)
            except ValueError:
                message = response.text
            raise GitHubAPIError(response.status_code, message)

        return response.json()

    def _paginate(self, path: str, params: Optional[dict] = None) -> list[dict]:
        """Collect all pages from a paginated GitHub list endpoint."""
        params = dict(params or {})
        params.setdefault("per_page", 100)

        results: list[dict] = []
        page = 1

        while True:
            params["page"] = page
            data = self._get(path, params=params)

            if not isinstance(data, list) or not data:
                break

            results.extend(data)

            if len(data) < params["per_page"]:
                break  # last page

            page += 1

        return results

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_open_prs(self, owner: str, repo: str) -> list[PullRequest]:
        """Return all open pull requests for *owner/repo*."""
        path = f"/repos/{owner}/{repo}/pulls"
        items = self._paginate(path, params={"state": "open"})
        return [PullRequest.from_api(item, f"{owner}/{repo}") for item in items]

    def _search_issues_batched(self, repos: list[tuple[str, str]], extra: str, state: str = "all") -> list[dict]:
        """Search one repo at a time to avoid GitHub 422 query-length/complexity errors.
        state: 'open', 'closed', or 'all' (default)
        """
        import sys
        all_items: list[dict] = []
        state_qualifier = f"is:{state}" if state in ("open", "closed") else ""
        for owner, repo in repos:
            query = f"repo:{owner}/{repo} is:pr {state_qualifier} {extra}".strip()
            try:
                data = self._get("/search/issues", params={"q": query, "per_page": 100})
                all_items.extend(data.get("items", []) if isinstance(data, dict) else [])
            except GitHubAPIError as exc:
                if "403" not in str(exc):
                    print(f"  [warning] {owner}/{repo}: {exc}", file=sys.stderr)
        return all_items

    def _items_to_prs(self, items: list[dict]) -> list[PullRequest]:
        import sys
        prs: list[PullRequest] = []
        for item in items:
            repo_url = item.get("repository_url", "")
            full_name = "/".join(repo_url.rstrip("/").split("/")[-2:])
            owner_r, repo_r = full_name.split("/", 1) if "/" in full_name else ("", "")
            try:
                pr_data = self._get(f"/repos/{owner_r}/{repo_r}/pulls/{item['number']}")
                if isinstance(pr_data, dict):
                    prs.append(PullRequest.from_api(pr_data, full_name))
            except GitHubAPIError as exc:
                print(f"  [warning] {full_name}#{item.get('number')}: {exc}", file=sys.stderr)
        return prs

    def search_prs_by_author(
        self, repos: list[tuple[str, str]], author: str, state: str = "all"
    ) -> list[PullRequest]:
        """Search PRs authored by *author* across all given (owner, repo) pairs."""
        items = self._search_issues_batched(repos, f"author:{author}", state=state)
        return self._items_to_prs(items)

    def search_prs_by_ticket(
        self, repos: list[tuple[str, str]], ticket: str, state: str = "all"
    ) -> list[PullRequest]:
        """Search PRs referencing *ticket* in title/body across all given repos."""
        items = self._search_issues_batched(repos, f"{ticket} in:title in:body", state=state)
        return self._items_to_prs(items)
