#!/usr/bin/env python3
# Purpose: Runs the Pull Request Explorer command-line interface.
# How to run: PowerShell: prx --help (requires PRX and dependencies installed).
"""
PRX — Pull Request Explorer

Usage:
    prx scan                       # list discovered repositories
    prx open                       # show all open PRs
    prx user <name>                # PRs by a developer
    prx ticket <ticket>            # PRs referencing a ticket
    prx repo <repo-name>           # all open PRs for one repo
"""

import sys
import os

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from prx.github_client import GitHubAuthError, GitHubAPIError, GitHubClient
from prx.models import PullRequest
from prx.repo_scanner import scan_repositories
from prx.search_service import SearchService

console = Console()

# ---------------------------------------------------------------------------
# Shared context object
# ---------------------------------------------------------------------------

class PRXContext:
    def __init__(self, service: SearchService) -> None:
        self.service = service

pass_ctx = click.make_pass_decorator(PRXContext)

# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _state_markup(pr: PullRequest) -> str:
    if pr.draft:
        return "[dim]draft[/dim]"
    return "[green]open[/green]" if pr.state == "open" else "[red]closed[/red]"


# Maps GitHub mergeable_state → (label, rich colour)
_MERGEABLE_LABELS: dict[str, tuple[str, str]] = {
    "clean":    ("✔ Ready",      "green"),
    "dirty":    ("✖ Conflicts",  "red"),
    "blocked":  ("⚑ Blocked",    "yellow"),
    "behind":   ("↓ Behind",     "yellow"),
    "unstable": ("⚠ Unstable",   "yellow"),
    "unknown":  ("? Unknown",    "dim"),
}

# Maps GitHub review_decision → (label, colour)
_REVIEW_LABELS: dict[str, tuple[str, str]] = {
    "APPROVED":           ("✔ Approved",    "green"),
    "CHANGES_REQUESTED":  ("↺ Changes req", "red"),
    "REVIEW_REQUIRED":    ("⧗ Review req",  "yellow"),
}


def _substatus_markup(pr: PullRequest) -> str:
    parts: list[str] = []

    if pr.review_decision and pr.review_decision in _REVIEW_LABELS:
        label, colour = _REVIEW_LABELS[pr.review_decision]
        parts.append(f"[{colour}]{label}[/{colour}]")

    ms = pr.mergeable_state
    if ms and ms in _MERGEABLE_LABELS:
        label, colour = _MERGEABLE_LABELS[ms]
        # Only show mergeable_state when it adds info beyond "clean"
        if ms != "clean" or not parts:
            parts.append(f"[{colour}]{label}[/{colour}]")

    return "\n".join(parts) if parts else "[dim]—[/dim]"


_STATE_CHOICES = {
    "1": ("open",   "Open"),
    "2": ("closed", "Closed"),
    "3": ("all",    "All"),
}


def _ask_state() -> tuple[str, str]:
    """Prompt the user to choose PR state; returns (api_value, label)."""
    from rich.prompt import Prompt
    console.print(
        "\n  [bold cyan]1.[/bold cyan] Open\n"
        "  [bold cyan]2.[/bold cyan] Closed\n"
        "  [bold cyan]3.[/bold cyan] All (open + closed)\n"
    )
    choice = Prompt.ask("Filter by state", choices=["1", "2", "3"], default="1")
    return _STATE_CHOICES[choice]


def _short_date(iso: str) -> str:
    return iso[:10] if iso else ""


def _pr_index(prs: list[PullRequest]) -> dict[str, PullRequest]:
    """Build a number→PR lookup for quick browser-open."""
    return {str(pr.number): pr for pr in prs}


def _render_table(prs: list[PullRequest], title: str) -> None:
    from rich.prompt import Prompt

    if not prs:
        console.print(f"\n[yellow]No pull requests found.[/yellow] ({title})\n")
        return

    table = Table(
        title=title,
        box=box.ROUNDED,
        show_lines=True,
        header_style="bold cyan",
        expand=False,
    )
    table.add_column("#",          style="bold",    justify="right", no_wrap=True)
    table.add_column("Repository", style="cyan",                     no_wrap=True)
    table.add_column("Title",                       max_width=48)
    table.add_column("Author",     style="magenta",                  no_wrap=True)
    table.add_column("State",                                        no_wrap=True)
    table.add_column("Sub-status",                                   no_wrap=False)
    table.add_column("Updated",                                      no_wrap=True)

    for pr in prs:
        table.add_row(
            str(pr.number),
            pr.repo_full_name,
            pr.title,
            pr.author,
            _state_markup(pr),
            _substatus_markup(pr),
            _short_date(pr.updated_at),
        )

    console.print()
    console.print(table)
    console.print(f"  [dim]{len(prs)} result(s)[/dim]\n")

    # --- Open in browser loop ---
    index = _pr_index(prs)
    opened: set[str] = set()

    while True:
        remaining = {k: v for k, v in index.items() if k not in opened}
        if not remaining:
            console.print("[dim]All PRs in this result have been opened.[/dim]")
            break

        answer = Prompt.ask(
            "Enter PR [bold]#[/bold] to open in browser (or press [bold]Enter[/bold] to go back to menu)",
            default="",
        )
        if not answer.strip():
            break

        if answer.strip() in index:
            pr = index[answer.strip()]
            console.print(f"  Opening [blue]{pr.url}[/blue]")
            click.launch(pr.url)
            opened.add(answer.strip())

            # If there are more unopened PRs, ask if they want another
            still_remaining = {k: v for k, v in index.items() if k not in opened}
            if still_remaining:
                again = Prompt.ask(
                    "View another PR from these results?",
                    choices=["y", "n"],
                    default="y",
                )
                if again == "n":
                    break
            else:
                break
        else:
            console.print(f"  [yellow]PR #{answer.strip()} not in current results.[/yellow]")

# ---------------------------------------------------------------------------
# Root group — bootstraps client + service, passes context to sub-commands
# ---------------------------------------------------------------------------

@click.group(invoke_without_command=True)
@click.option(
    "--dir", "-d",
    "parent_dir",
    default=".",
    show_default=True,
    help="Parent directory to scan for git repositories.",
    type=click.Path(exists=True, file_okay=False, resolve_path=True),
)
@click.pass_context
def cli(ctx: click.Context, parent_dir: str) -> None:
    """PRX — Pull Request Explorer\n
    Scans a directory for git repos and searches GitHub pull requests."""

    # Discover repos (needed for every sub-command except bare --help)
    with console.status(f"Scanning [cyan]{parent_dir}[/cyan] for git repositories…"):
        try:
            repos = scan_repositories(parent_dir)
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)

    if not repos:
        console.print(
            f"[yellow]No GitHub repositories found under[/yellow] [cyan]{parent_dir}[/cyan]"
        )
        sys.exit(0)

    # Initialise GitHub client
    try:
        client = GitHubClient()
    except GitHubAuthError as exc:
        console.print(f"[red]Auth error:[/red] {exc}")
        sys.exit(1)

    ctx.ensure_object(dict)
    ctx.obj = PRXContext(service=SearchService(client, repos))

    # No sub-command typed → launch interactive menu
    if ctx.invoked_subcommand is None:
        _run_interactive_menu(ctx.obj)

# ---------------------------------------------------------------------------
# Interactive menu (launched when bare `prx` is run)
# ---------------------------------------------------------------------------

def _run_interactive_menu(ctx: PRXContext) -> None:
    from rich.prompt import Prompt

    while True:
        repo_names = ", ".join(r.full_name for r in ctx.service._repositories)
        console.print(Panel(
            "  [bold cyan]1.[/bold cyan] Search by Developer\n"
            "  [bold cyan]2.[/bold cyan] Search by Ticket\n"
            "  [bold cyan]3.[/bold cyan] Show Open PRs\n"
            "  [bold cyan]4.[/bold cyan] List Repositories\n"
            "  [bold cyan]6.[/bold cyan] Change Directory\n"
            "  [bold cyan]5.[/bold cyan] Exit",
            title=f"[bold cyan]PRX — Pull Request Explorer[/bold cyan]  [dim]({repo_names})[/dim]",
            expand=False,
        ))
        choice = Prompt.ask("Choose", choices=["1", "2", "3", "4", "5", "6"])

        if choice == "1":
            name = Prompt.ask("GitHub username")
            state_val, state_label = _ask_state()
            with console.status(f"Searching [bold]{state_label}[/bold] PRs by [magenta]{name}[/magenta]…"):
                prs = ctx.service.search_by_developer(name.strip(), state=state_val)
            _render_table(prs, f"{state_label} PRs by {name}")

        elif choice == "2":
            t = Prompt.ask("Ticket / keyword (e.g. PROJ-123)")
            state_val, state_label = _ask_state()
            with console.status(f"Searching [bold]{state_label}[/bold] PRs for [yellow]{t}[/yellow]…"):
                prs = ctx.service.search_by_ticket(t.strip(), state=state_val)
            _render_table(prs, f"{state_label} PRs matching '{t}'")

        elif choice == "3":
            with console.status("Fetching open PRs…"):
                prs = ctx.service.get_open_prs()
            _render_table(prs, "Open Pull Requests")

        elif choice == "4":
            repos = ctx.service._repositories
            console.print(Panel(
                "\n".join(
                    f"[cyan]{r.full_name}[/cyan]  [dim]{r.local_path}[/dim]"
                    for r in repos
                ),
                title=f"[bold green]Found {len(repos)} repository(s)[/bold green]",
                expand=False,
            ))

        elif choice == "6":
            new_dir = Prompt.ask("Enter directory path to scan", default=os.getcwd())
            new_dir = os.path.expanduser(new_dir.strip())
            if not os.path.isdir(new_dir):
                console.print(f"[red]Directory not found:[/red] {new_dir}")
                continue
            with console.status(f"Scanning [cyan]{new_dir}[/cyan] for git repositories…"):
                try:
                    new_repos = scan_repositories(new_dir)
                except ValueError as exc:
                    console.print(f"[red]Error:[/red] {exc}")
                    continue
            if not new_repos:
                console.print(f"[yellow]No GitHub repositories found under[/yellow] [cyan]{new_dir}[/cyan]")
                continue
            ctx.service._repositories = new_repos
            console.print(
                f"[green]Switched to[/green] [cyan]{new_dir}[/cyan] — "
                f"[bold]{len(new_repos)}[/bold] repo(s) found."
            )

        elif choice == "5":
            console.print("[dim]Bye![/dim]")
            break

# ---------------------------------------------------------------------------
# prx scan
# ---------------------------------------------------------------------------

@cli.command()
@pass_ctx
def scan(ctx: PRXContext) -> None:
    """List all discovered git repositories."""
    repos = ctx.service._repositories
    console.print(Panel(
        "\n".join(
            f"[cyan]{r.full_name}[/cyan]  [dim]{r.local_path}[/dim]"
            for r in repos
        ),
        title=f"[bold green]Found {len(repos)} repository(s)[/bold green]",
        expand=False,
    ))

# ---------------------------------------------------------------------------
# prx open
# ---------------------------------------------------------------------------

@cli.command(name="open")
@pass_ctx
def open_prs(ctx: PRXContext) -> None:
    """Show all open pull requests across discovered repositories."""
    with console.status("Fetching open PRs…"):
        prs = ctx.service.get_open_prs()
    _render_table(prs, "Open Pull Requests")

# ---------------------------------------------------------------------------
# prx user <name>
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("name")
@pass_ctx
def user(ctx: PRXContext, name: str) -> None:
    """Show pull requests authored by NAME (GitHub username)."""
    with console.status(f"Searching PRs by [magenta]{name}[/magenta]…"):
        prs = ctx.service.search_by_developer(name)
    _render_table(prs, f"PRs by {name}")

# ---------------------------------------------------------------------------
# prx ticket <ticket>
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("ticket")
@pass_ctx
def ticket(ctx: PRXContext, ticket: str) -> None:
    """Show pull requests that reference TICKET (e.g. PROJ-123 or 507)."""
    with console.status(f"Searching PRs for [yellow]{ticket}[/yellow]…"):
        prs = ctx.service.search_by_ticket(ticket)
    _render_table(prs, f"PRs matching '{ticket}'")

# ---------------------------------------------------------------------------
# prx repo <repo-name>
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("repo_name")
@pass_ctx
def repo(ctx: PRXContext, repo_name: str) -> None:
    """Show open pull requests for a single REPO-NAME (owner/repo or just repo)."""
    # Accept bare repo name OR full owner/repo
    repos = ctx.service._repositories
    matched = [
        r for r in repos
        if r.repo == repo_name or r.full_name == repo_name
    ]

    if not matched:
        available = ", ".join(r.full_name for r in repos)
        console.print(
            f"[red]Repository '[bold]{repo_name}[/bold]' not found in scan.[/red]\n"
            f"Available: {available}"
        )
        sys.exit(1)

    with console.status(f"Fetching open PRs for [cyan]{matched[0].full_name}[/cyan]…"):
        prs = ctx.service.get_open_prs(repo_filter=matched[0].full_name)
    _render_table(prs, f"Open PRs — {matched[0].full_name}")

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    try:
        cli()
    except (KeyboardInterrupt, EOFError):
        console.print("\n[dim]Interrupted — bye![/dim]")

if __name__ == "__main__":
    main()
