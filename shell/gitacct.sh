#!/usr/bin/env bash
# Purpose: Defines the gitacct function: switch this repo AND this shell between a personal and an organization GitHub account.
# How to run: source it (aliases.sh does this for you), then type:  gitacct   (run inside a git repo)
# Alias: none needed - it is a shell function; add to ~/.bashrc:  source /path/to/my-scripts/shell/gitacct.sh
# Why a function: a script cannot change the GITHUB_TOKEN of the shell that started it, a function can.
# Optional: if you keep a company token as `export GITHUB_TOKEN=...` in ~/.bashrc, put this on that line so personal
#   mode does not load it:   [ "$(cat ~/.git_account_mode 2>/dev/null)" = personal ] || export GITHUB_TOKEN="..."

_GITACCT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

gitacct() {
  bash "$_GITACCT_DIR/git_account.sh" "$@"
  if [ "$(cat ~/.git_account_mode 2>/dev/null)" = personal ]; then
    unset GITHUB_TOKEN GH_TOKEN
  else
    eval "$(grep -m1 'export GITHUB_TOKEN=' ~/.bashrc 2>/dev/null)"
  fi
  echo "GITHUB_TOKEN in this shell: $([ -n "${GITHUB_TOKEN:-}" ] && echo set || echo unset)"
}
