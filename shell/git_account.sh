#!/usr/bin/env bash
# Purpose: Switch the current repo between your personal GitHub account and an organization (prefer the gitacct function).
# Git Bash: connect the CURRENT repo to your own GitHub account or to an organization. Nothing is hard-coded or saved.
# Usage (inside a repo):  bash $SCRIPTS_HOME/shell/git_account.sh [--no-push]
# Alias (add to ~/.bashrc, see aliases.sh): alias git-account='bash "$SCRIPTS_HOME/shell/git_account.sh"'
# Asks: 1) my account or 2) organization -> the username / org name -> signs in with gh as that user
# -> takes your name/email from GitHub -> repoints origin -> offers to create the repo -> pushes.
# No tokens are read or stored; sign-in happens in the browser via gh.
set -uo pipefail
PUSH=1; [ "${1:-}" = "--no-push" ] && PUSH=0

# A GITHUB_TOKEN / GH_TOKEN in the environment (e.g. a company token) overrides gh's own login and makes
# account switching impossible. Ignore it for this script only; your environment is not changed.
unset GITHUB_TOKEN GH_TOKEN GITHUB_ENTERPRISE_TOKEN GH_ENTERPRISE_TOKEN

ask() { local v; read -r -p "$1${2:+ [$2]}: " v; echo "${v:-$2}"; }

command -v gh >/dev/null 2>&1 || { echo "GitHub CLI (gh) is required: https://cli.github.com"; exit 1; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "Run this inside a git repository."; exit 1; }
ROOT="$(git rev-parse --show-toplevel)"
CUR="$(git remote get-url origin 2>/dev/null || true)"
CUR_OWNER="$(echo "$CUR" | sed -nE 's#.*github\.com[:/]([^/]+)/.*#\1#p')"
LOGGED="$(gh auth status -h github.com 2>&1 | sed -nE 's/.*account ([^ ]+).*/\1/p' | tr '\n' ' ')"

echo
echo "Repo    : $ROOT"
echo "origin  : ${CUR:-<none>}"
echo "git user: $(git config user.name) <$(git config user.email)>"
echo "gh accounts already signed in: ${LOGGED:-none}"
echo
echo "Connect this repo to:"
echo "  1) My own GitHub account"
echo "  2) An organization"
read -r -p "Choose [1/2]: " CH

case "$CH" in
  1) GH_USER="$(ask 'Your GitHub username' "${LOGGED%% *}")"; OWNER="$GH_USER"; KEEP="org" ;;
  2) OWNER="$(ask 'Organization name' "$CUR_OWNER")"
     GH_USER="$(ask 'Your GitHub username that belongs to that org' "${LOGGED%% *}")"; KEEP="personal" ;;
  *) exit 0 ;;
esac
[ -n "$OWNER" ] && [ -n "$GH_USER" ] || { echo "Username/organization is required."; exit 1; }

echo "Signing in to GitHub as $GH_USER (a browser window may open; pick that account)..."
printf 'protocol=https\nhost=github.com\n\n' | git credential reject || true
gh auth switch -h github.com -u "$GH_USER" >/dev/null 2>&1 || gh auth login -h github.com -p https -w || exit 1
gh auth setup-git -h github.com >/dev/null 2>&1 || true
# remembered by ~/.bashrc: personal => GITHUB_TOKEN stays unset in new shells; org => it is exported again
[ "$CH" = 1 ] && echo personal > "$HOME/.git_account_mode" || echo org > "$HOME/.git_account_mode"

# identity comes from GitHub itself
ID="$(gh api user --jq .id 2>/dev/null)"; NAME_GH="$(gh api user --jq '.name // .login' 2>/dev/null)"
EMAIL_GH="$(gh api user --jq '.email // empty' 2>/dev/null)"; [ -n "$EMAIL_GH" ] || EMAIL_GH="${ID}+${GH_USER}@users.noreply.github.com"
NAME="$(ask 'Git name for commits' "$NAME_GH")"
EMAIL="$(ask 'Git email for commits' "$EMAIL_GH")"

REPO="$(ask 'Repository name on GitHub' "$(basename "$ROOT")")"
NEW="https://github.com/${OWNER}/${REPO}.git"
echo
echo "origin -> $NEW   (commits as $NAME <$EMAIL>)"
read -r -p "Continue? [y/N] " ok; [ "$ok" = "y" ] || exit 0

git config --local user.name "$NAME"
git config --local user.email "$EMAIL"
git config --local credential.https://github.com.username "$GH_USER"

if ! gh repo view "${OWNER}/${REPO}" >/dev/null 2>&1; then
  read -r -p "${OWNER}/${REPO} does not exist. Create it as PRIVATE? [y/N] " mk
  if [ "$mk" = "y" ]; then gh repo create "${OWNER}/${REPO}" --private || exit 1
  else echo "Create it on GitHub first, then re-run."; exit 1; fi
fi

if [ -n "$CUR" ] && [ "$CUR" != "$NEW" ]; then
  git remote remove "$KEEP" 2>/dev/null || true
  git remote add "$KEEP" "$CUR"
fi
if [ -n "$CUR" ]; then git remote set-url origin "$NEW"; else git remote add origin "$NEW"; fi
git remote -v

if [ "$PUSH" = 1 ]; then
  git push -u origin --all && git push origin --tags && echo "Done: https://github.com/${OWNER}/${REPO}"
else
  echo "Skipped push. Run: git push -u origin --all && git push origin --tags"
fi
