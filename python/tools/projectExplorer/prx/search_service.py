# Purpose: Searches pull requests for Pull Request Explorer.
# How to run: Used by PRX; run prx --help after installing the project.
from prx.models import PullRequest, Repository
from prx.github_client import GitHubClient, GitHubAPIError, GitHubAuthError


class SearchService:
    """Orchestrates repository scanning and PR searches via GitHubClient."""

    def __init__(self, client: GitHubClient, repositories: list[Repository]) -> None:
        self._client = client
        self._repositories = repositories

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _repos_for(self, repo_filter: str | None) -> list[Repository]:
        """Return the full repo list, or filter to a single repo by full name."""
        if not repo_filter:
            return self._repositories
        return [r for r in self._repositories if r.full_name == repo_filter]

    # ------------------------------------------------------------------
    # Public search methods
    # ------------------------------------------------------------------

    def get_open_prs(self, repo_filter: str | None = None) -> list[PullRequest]:
        """Fetch all open PRs across every discovered repository."""
        results: list[PullRequest] = []
        for repo in self._repos_for(repo_filter):
            try:
                results.extend(self._client.get_open_prs(repo.owner, repo.repo))
            except (GitHubAPIError, GitHubAuthError) as exc:
                print(f"  [warning] {repo.full_name}: {exc}")
        return results

    def search_by_developer(
        self, author: str, repo_filter: str | None = None, state: str = "all"
    ) -> list[PullRequest]:
        """Search PRs by GitHub username across all (or one) repositories."""
        repos = self._repos_for(repo_filter)
        pairs = [(r.owner, r.repo) for r in repos]
        try:
            return self._client.search_prs_by_author(pairs, author, state=state)
        except (GitHubAPIError, GitHubAuthError) as exc:
            print(f"  [warning] search_by_developer: {exc}")
            return []

    def search_by_ticket(
        self, ticket: str, repo_filter: str | None = None, state: str = "all"
    ) -> list[PullRequest]:
        """Search PRs referencing a ticket (e.g. PROJ-123) across repositories."""
        repos = self._repos_for(repo_filter)
        pairs = [(r.owner, r.repo) for r in repos]
        try:
            return self._client.search_prs_by_ticket(pairs, ticket, state=state)
        except (GitHubAPIError, GitHubAuthError) as exc:
            print(f"  [warning] search_by_ticket: {exc}")
            return []
