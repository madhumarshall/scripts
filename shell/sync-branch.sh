#!/usr/bin/env bash
# Purpose: Fetches and updates the current Git branch; can alter the working tree.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/sync-branch.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias sync-branch='bash "$SCRIPTS_HOME/shell/sync-branch.sh"'
# Universal Git sync script for Git Bash
# Works on ANY repository (qa-config, uat-config, dev-config, microservices, etc.)

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# 1. Check if we are inside a git repository
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo -e "${RED}[ERROR] Not inside a Git repository!${NC}"
    exit 1
fi

# 2. Check for dirty/uncommitted working files
if [ -n "$(git status --porcelain)" ]; then
    echo -e "${YELLOW}[WARNING] You have uncommitted changes. Please commit or stash them first.${NC}"
    exit 1
fi

# 3. Detect current active branch
CURRENT_BRANCH=$(git branch --show-current)
echo -e "${CYAN}==> Current branch: ${CURRENT_BRANCH}${NC}"

# 4. Fetch latest from origin
echo -e "${CYAN}==> Fetching latest from origin...${NC}"
git fetch origin --prune

# 5. Dynamically detect default branch (master / development / main)
DEFAULT_BRANCH=$(git symbolic-ref refs/remotes/origin/HEAD 2>/dev/null | sed 's@^refs/remotes/origin/@@' || true)

if [ -z "$DEFAULT_BRANCH" ]; then
    DEFAULT_BRANCH=$(git remote show origin 2>/dev/null | grep 'HEAD branch' | awk '{print $NF}' || true)
fi

# Fallback checks if remote HEAD isn't configured
if [ -z "$DEFAULT_BRANCH" ] || [ "$DEFAULT_BRANCH" = "(unknown)" ]; then
    for candidate in master development main develop; do
        if git rev-parse --verify "origin/$candidate" >/dev/null 2>&1; then
            DEFAULT_BRANCH="$candidate"
            break
        fi
    done
fi

DEFAULT_BRANCH=${DEFAULT_BRANCH:-master}
echo -e "${MAGENTA}==> Detected default upstream branch: ${DEFAULT_BRANCH}${NC}"

# 6. If upstream tracking exists for current branch, pull latest commits (e.g. colleagues' commits)
if git rev-parse --verify "origin/${CURRENT_BRANCH}" >/dev/null 2>&1; then
    echo -e "${CYAN}==> Pulling latest remote changes for '${CURRENT_BRANCH}'...${NC}"
    git pull origin "${CURRENT_BRANCH}" --no-edit || true
fi

# 7. Merge default branch into current feature branch (skipping Vim prompt)
if [ "${CURRENT_BRANCH}" != "${DEFAULT_BRANCH}" ]; then
    echo -e "${CYAN}==> Merging origin/${DEFAULT_BRANCH} into '${CURRENT_BRANCH}'...${NC}"
    
    # --no-edit prevents Vim from opening (no Esc + :wq needed!)
    if git merge --no-edit "origin/${DEFAULT_BRANCH}"; then
        echo -e "${GREEN}==> [SUCCESS] Cleanly merged origin/${DEFAULT_BRANCH} with 0 conflicts!${NC}"
    else
        echo -e "${RED}\n[CONFLICT DETECTED] Merge stopped due to conflicting files:${NC}"
        git diff --name-only --diff-filter=U
        echo -e "${YELLOW}\nPlease resolve conflicts in your IDE, then run: git commit${NC}"
        echo -e "${YELLOW}Or to abort this merge, run: git merge --abort${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}==> [SUCCESS] Already on default branch (${DEFAULT_BRANCH}). Everything is up to date!${NC}"
fi
