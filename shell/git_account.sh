#!/usr/bin/env bash
# Purpose: Review selected files and push the current branch with temporary GitHub authentication.
# How to run: use gitacct in Bash to reuse authentication in this terminal, or bash git_account.sh.
# Alias: git-account (runs independently and does not retain authentication in the parent shell).

_gitacct_check_tools() {
  local missing=0
  if command -v git >/dev/null 2>&1; then
    git --version || return 1
  else
    echo "Git is missing. Ubuntu: sudo apt update && sudo apt install -y git" >&2
    missing=1
  fi
  if command -v gh >/dev/null 2>&1; then
    gh --version || return 1
  else
    echo "GitHub CLI (gh) is missing. Ubuntu: sudo apt update && sudo apt install -y gh" >&2
    echo "Install it, then rerun this script. No authentication was attempted." >&2
    missing=1
  fi
  return "$missing"
}

_gitacct_saved_gh() (
  unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN GH_HOST GH_REPO
  gh "$@"
)

_gitacct_login() {
  echo "Starting interactive GitHub CLI login for $1; select the requested account."
  echo "gh auth login --hostname $1 --git-protocol https"
  echo "GitHub CLI may save this login in its credential store (or config file if unavailable)."
  _gitacct_saved_gh auth login --hostname "$1" --git-protocol https || {
    echo "GitHub CLI login failed or was cancelled; stopping." >&2; return 1;
  }
  _gitacct_saved_gh auth status --hostname "$1" || {
    echo "GitHub CLI remains unauthenticated; stopping." >&2; return 1;
  }
}

_gitacct_git_remote() (
  unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN GH_HOST GH_REPO
  if [[ $_GITACCT_HOST == github.com || $_GITACCT_HOST == *.ghe.com ]]; then
    export GH_TOKEN="$_GITACCT_TOKEN"
  else
    export GH_ENTERPRISE_TOKEN="$_GITACCT_TOKEN"
  fi
  export GH_HOST="$_GITACCT_HOST" GIT_TERMINAL_PROMPT=0
  git -c credential.helper= -c 'credential.helper=!gh auth git-credential' "$@"
)

_gitacct_run() {
  if [[ $- == *x* ]]; then
    echo "Disable shell tracing with 'set +x' before using gitacct." >&2
    return 1
  fi
  if [[ $# -gt 1 || ( $# -eq 1 && $1 != --no-push ) ]]; then
    echo "Usage: gitacct [--no-push]" >&2
    return 1
  fi
  _gitacct_check_tools || return 1
  local root host user owner repo reply token actual branch url remote_sha commits logged_in=0
  export -n _GITACCT_TOKEN _GITACCT_HOST _GITACCT_USER 2>/dev/null || return 1
  root="$(git rev-parse --show-toplevel)" || return 1
  branch="$(git symbolic-ref --quiet --short HEAD)" || {
    echo "A named branch is required; detached HEAD cannot be pushed." >&2; return 1;
  }
  echo "Repository: $root"
  echo "Current branch: $branch"
  read -r -p "GitHub host [github.com]: " host || return 1
  host="${host:-github.com}"
  if [[ ! $host =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$ || $host == *..* ]]; then
    echo "Invalid hostname; enter a hostname only, without https:// or a path." >&2; return 1
  fi
  read -r -p "Your GitHub username: " user || return 1
  if [[ ! $user =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$ ]]; then
    echo "Invalid GitHub username." >&2; return 1
  fi
  echo "Checking GitHub CLI authentication for $host..."
  if ! _gitacct_saved_gh auth status --hostname "$host"; then
    unset _GITACCT_TOKEN _GITACCT_HOST _GITACCT_USER
    _gitacct_login "$host" || return 1
    logged_in=1
  fi
  if [[ ${_GITACCT_HOST:-} != "$host" || ${_GITACCT_USER:-} != "$user" || -z ${_GITACCT_TOKEN:-} ]]; then
    if ! token="$(_gitacct_saved_gh auth token --hostname "$host" --user "$user")"; then
      if ((logged_in)); then
        echo "Login did not provide the requested account $user; stopping." >&2; return 1
      fi
      echo "The requested account $user is not available; sign in with that account."
      _gitacct_login "$host" || return 1
      token="$(_gitacct_saved_gh auth token --hostname "$host" --user "$user")" || {
        echo "No usable login for $user after authentication; stopping." >&2; return 1;
      }
    fi
    [[ -n $token ]] || { echo "Existing gh login returned an empty token." >&2; return 1; }
    _GITACCT_TOKEN="$token"
    _GITACCT_HOST="$host"
    _GITACCT_USER="$user"
    unset token
  fi
  actual="$(
    unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN GH_HOST GH_REPO
    if [[ $host == github.com || $host == *.ghe.com ]]; then
      export GH_TOKEN="$_GITACCT_TOKEN"
    else
      export GH_ENTERPRISE_TOKEN="$_GITACCT_TOKEN"
    fi
    gh api --hostname "$host" user --jq .login
  )" || { echo "Unable to verify the selected login; check access and network." >&2; return 1; }
  if [[ ${actual,,} != "${user,,}" ]]; then
    unset _GITACCT_TOKEN _GITACCT_HOST _GITACCT_USER
    echo "Account verification failed; temporary credential cleared." >&2; return 1
  fi
  read -r -p "Repository owner (your username or organization) [$user]: " owner || return 1
  owner="${owner:-$user}"
  read -r -p "Repository name [${root##*/}]: " repo || return 1
  repo="${repo:-${root##*/}}"
  if [[ ! $owner =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$ ||
        ! $repo =~ ^[A-Za-z0-9_.-]+$ || $repo == . || $repo == .. ]]; then
    echo "Invalid owner or repository name." >&2; return 1
  fi
  url="https://$host/$owner/${repo%.git}.git"
  echo "Target: $url"
  echo "Existing remote and Git configuration will not be changed."
  _gitacct_select_files "$root" || return 1
  if [[ ${1:-} == --no-push ]]; then
    echo "Push skipped (--no-push)."
    return 0
  fi
  echo "Checking the target branch (no changes will be pushed yet)..."
  remote_sha="$(_gitacct_git_remote ls-remote --heads "$url" "refs/heads/$branch")" || {
    echo "Cannot read the target; check repository access, host and network." >&2; return 1;
  }
  remote_sha="${remote_sha%%[[:space:]]*}"
  if [[ -n $remote_sha ]]; then
    if ! git cat-file -e "$remote_sha^{commit}" 2>/dev/null; then
      echo "Remote branch tip is not present locally. Fetch and review it before retrying." >&2
      return 1
    fi
    if ! git merge-base --is-ancestor "$remote_sha" HEAD; then
      echo "Remote branch is not an ancestor of HEAD; integrate it before retrying." >&2
      return 1
    fi
    commits="$remote_sha..HEAD"
  else
    commits=HEAD
    echo "Target branch does not exist: ALL reachable commits will be pushed."
  fi
  echo "Commits and files to be sent (including earlier history):"
  git --no-pager log -m --name-status --format='commit %h %s' "$commits" || return 1
  echo "Uncommitted files are not pushed. No other branches or tags will be pushed."
  read -r -p "Push current branch to $url? [y/N]: " reply || return 1
  if [[ $reply != y && $reply != Y ]]; then echo "Push cancelled."; return 0; fi
  _gitacct_git_remote push "$url" "HEAD:refs/heads/$branch" || {
    echo "Push failed; no force push was attempted." >&2; return 1;
  }
  echo "Push complete. No remote or Git identity was saved."
}

_gitacct_select_files() {
  local root=$1 reply path index name email message folder found
  local -a paths=() selected=() numbers=() remaining=()
  echo
  git -C "$root" --no-pager status --short || return 1
  echo "Choose changed files to stage, or skip staging."
  if ! git -C "$root" diff --cached --quiet --exit-code; then
    git -C "$root" diff --cached --name-status >/dev/null || return 1
    echo "Existing staged changes detected. Staging and committing are disabled to preserve your index."
    echo "Review them separately; they are not included in a push unless already committed."
    return 0
  fi
  git -C "$root" ls-files -m -d -o --exclude-standard --deduplicate -z >/dev/null || return 1
  while IFS= read -r -d '' path; do paths+=("$path"); done < <(
    git -C "$root" ls-files -m -d -o --exclude-standard --deduplicate -z
  )
  if ((${#paths[@]} == 0)); then echo "No unstaged or untracked files."; return 0; fi
  while :; do
    read -r -p "Exclude a folder relative to repo root (Enter when done): " folder || return 1
    [[ -n $folder ]] || break
    folder="${folder%/}"
    if [[ -z $folder || $folder == /* || $folder == . || $folder == .. ||
          $folder == ../* || $folder == */../* || $folder == */.. ]]; then
      echo "Enter a folder path relative to the repository root." >&2; return 1
    fi
    remaining=(); found=0
    for path in "${paths[@]}"; do
      if [[ $path == "$folder/"* ]]; then found=1; else remaining+=("$path"); fi
    done
    paths=("${remaining[@]}")
    if ((found)); then
      echo "Excluded $folder for this selection only."
    else
      echo "No changed files matched that folder."
    fi
  done
  if ((${#paths[@]} == 0)); then echo "No selectable files remain."; return 0; fi
  for index in "${!paths[@]}"; do printf '  %d) %q\n' "$((index + 1))" "${paths[index]}"; done
  echo "Enter file numbers separated by spaces. Omitted files/folders are excluded for this selection."
  read -r -p "Numbers (Enter to skip): " reply || return 1
  [[ -n $reply ]] || return 0
  read -r -a numbers <<< "$reply"
  for index in "${numbers[@]}"; do
    if [[ ! $index =~ ^[1-9][0-9]*$ ]] || (( ${#index} > 9 || 10#$index > ${#paths[@]} )); then
      echo "Invalid selection: $index. No files were staged." >&2; return 1
    fi
    selected+=("${paths[10#$index - 1]}")
  done
  echo "Selected:"
  printf '  %q\n' "${selected[@]}"
  read -r -p "Stage only these paths? [y/N]: " reply || return 1
  if [[ $reply != y && $reply != Y ]]; then echo "Staging cancelled."; return 0; fi
  git -C "$root" --literal-pathspecs add -A -- "${selected[@]}" || {
    echo "Staging failed; inspect the index before retrying." >&2; return 1;
  }
  git -C "$root" --no-pager diff --cached --name-status || return 1
  read -r -p "Create a commit with the staged files? [y/N]: " reply || return 1
  if [[ $reply != y && $reply != Y ]]; then
    echo "No commit created; selected files remain staged."
    return 0
  fi
  read -r -p "Commit name: " name || return 1
  read -r -p "Commit email: " email || return 1
  read -r -p "Commit message: " message || return 1
  if [[ -z $name || -z $email || -z $message ]]; then
    echo "Name, email and message are required. Files remain staged." >&2; return 1
  fi
  GIT_AUTHOR_NAME="$name" GIT_AUTHOR_EMAIL="$email" \
    GIT_COMMITTER_NAME="$name" GIT_COMMITTER_EMAIL="$email" \
    git -C "$root" -c user.name="$name" -c user.email="$email" commit -m "$message" || {
    echo "Commit failed; inspect the index." >&2; return 1;
  }
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  _gitacct_run "$@"
fi
