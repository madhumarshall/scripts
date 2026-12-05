#!/usr/bin/env bash
# Purpose: Load gitacct, a temporary GitHub account and current-branch push workflow.
# How to run: source aliases.sh, then run gitacct inside a Git repository.
# The account token stays in this Bash process; use gitacct-forget to clear it.

_GITACCT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$_GITACCT_DIR/git_account.sh"

gitacct() {
  _gitacct_run "$@"
}

gitacct-forget() {
  unset _GITACCT_TOKEN _GITACCT_HOST _GITACCT_USER
  echo "Temporary gitacct authentication cleared from this shell."
}
