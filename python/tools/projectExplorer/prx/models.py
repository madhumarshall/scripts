# Purpose: Defines repository and pull-request models for Pull Request Explorer.
# How to run: Used by PRX; run prx --help after installing the project.
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Repository:
    """Represents a discovered local git repository with its GitHub identity."""
    local_path: str
    owner: str
    repo: str

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.repo}"


@dataclass
class PullRequest:
    """Represents a GitHub pull request."""
    number: int
    title: str
    state: str
    author: str
    url: str
    created_at: str
    updated_at: str
    draft: bool
    repo_full_name: str
    body: Optional[str] = None
    labels: list[str] = field(default_factory=list)
    assignees: list[str] = field(default_factory=list)
    mergeable_state: Optional[str] = None   # clean | dirty | blocked | behind | unstable | unknown
    review_decision: Optional[str] = None   # APPROVED | CHANGES_REQUESTED | REVIEW_REQUIRED | None

    @classmethod
    def from_api(cls, data: dict, repo_full_name: str) -> "PullRequest":
        """Construct a PullRequest from a raw GitHub API response dict."""
        return cls(
            number=data["number"],
            title=data["title"],
            state=data["state"],
            author=data["user"]["login"],
            url=data["html_url"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            draft=data.get("draft", False),
            repo_full_name=repo_full_name,
            body=data.get("body"),
            labels=[lbl["name"] for lbl in data.get("labels", [])],
            assignees=[a["login"] for a in data.get("assignees", [])],
            mergeable_state=data.get("mergeable_state"),
            review_decision=data.get("review_decision"),
        )
