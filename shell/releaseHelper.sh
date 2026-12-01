#!/bin/bash
# Purpose: Interactive Git release helper; may change branches, merge or push.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/releaseHelper.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias release-helper='bash "$SCRIPTS_HOME/shell/releaseHelper.sh"'
# Review the target and requested changes before running.

set +e

pause() {
    echo ""
    read -p "Press Enter to continue..."
}

confirm_and_run() {

    CMD="$1"

    echo ""
    echo "=========================================="
    echo "Command:"
    echo "$CMD"
    echo "=========================================="
    echo ""

    read -p "Execute? (y/n): " CONFIRM

    if [[ "$CONFIRM" =~ ^[Yy]$ ]]; then
        eval "$CMD"
        return $?
    fi

    echo "Cancelled."
    return 1
}

check_git_repo() {

    git rev-parse --git-dir >/dev/null 2>&1

    if [ $? -ne 0 ]; then
        echo "❌ Not inside a git repository."
        exit 1
    fi
}

repo_name() {
    basename "$(git rev-parse --show-toplevel)"
}

current_branch() {
    git rev-parse --abbrev-ref HEAD
}

sync_repository() {

    BRANCH=$(current_branch)

    echo ""
    echo "Repository : $(repo_name)"
    echo "Current Branch : $BRANCH"

    if [ -n "$(git status --porcelain)" ]; then

        STASH_MSG="AUTO_STASH_$(date '+%Y%m%d_%H%M%S')"

        echo ""
        echo "Uncommitted changes found."

        confirm_and_run "git stash push -u -m \"$STASH_MSG\""
    fi

    confirm_and_run "git fetch --all --prune"

    confirm_and_run "git pull origin $BRANCH"

    echo ""
    git status -sb
}

create_branch() {

    read -p "Enter branch name: " BRANCH

    [ -z "$BRANCH" ] && return

    if git show-ref --verify --quiet refs/heads/"$BRANCH"; then
        echo "❌ Branch already exists."
        return
    fi

    confirm_and_run "git checkout -b \"$BRANCH\""

    if [ $? -eq 0 ]; then

        echo ""

        read -p "Push branch now? (y/n): " PUSH

        if [[ "$PUSH" =~ ^[Yy]$ ]]; then
            confirm_and_run "git push -u origin \"$BRANCH\""
        fi
    fi
}

push_branch() {

    BRANCH=$(current_branch)

    confirm_and_run "git push -u origin \"$BRANCH\""
}

switch_branch() {

    echo ""
    git branch -a

    echo ""

    read -p "Enter branch name: " BRANCH

    [ -z "$BRANCH" ] && return

    confirm_and_run "git checkout \"$BRANCH\""
}

delete_branch() {

    echo ""
    git branch

    echo ""

    read -p "Enter branch name to delete: " BRANCH

    [ -z "$BRANCH" ] && return

    CURRENT=$(current_branch)

    if [ "$CURRENT" = "$BRANCH" ]; then
        echo "❌ Cannot delete current branch."
        return
    fi

    confirm_and_run "git branch -D \"$BRANCH\""

    echo ""

    read -p "Delete remote branch also? (y/n): " REMOTE

    if [[ "$REMOTE" =~ ^[Yy]$ ]]; then
        confirm_and_run "git push origin --delete \"$BRANCH\""
    fi
}

show_status() {

    confirm_and_run "git status -sb"

    confirm_and_run "git branch -vv"

    confirm_and_run "git remote -v"
}

check_branch_sync() {

    CURRENT=$(current_branch)

    echo ""
    echo "Current Branch : $CURRENT"

    confirm_and_run "git fetch --all --prune"

    echo ""
    echo "Remote Sync Status"
    echo "------------------"

    STATUS=$(git status -sb | head -1)

    echo "$STATUS"

    if [[ "$STATUS" == *ahead* ]]; then
        echo "⚠ Local branch ahead of remote."
    elif [[ "$STATUS" == *behind* ]]; then
        echo "⚠ Local branch behind remote."
    else
        echo "✅ Synced with remote."
    fi

    echo ""
    read -p "Development branch [development]: " DEV

    DEV=${DEV:-development}

    echo ""
    echo "Command:"
    echo "git log --oneline $CURRENT..origin/$DEV"
    echo ""

    read -p "Execute? (y/n): " CONFIRM

    if [[ "$CONFIRM" =~ ^[Yy]$ ]]; then

        COMMITS=$(git log --oneline "$CURRENT"..origin/"$DEV")

        if [ -z "$COMMITS" ]; then
            echo ""
            echo "✅ Synced with origin/$DEV"
        else
            echo ""
            echo "⚠ Branch behind origin/$DEV"
            echo ""
            echo "$COMMITS"
        fi
    fi
}

smart_sync() {

    CURRENT=$(current_branch)

    echo ""
    echo "Smart Sync"
    echo "Current Branch : $CURRENT"

    confirm_and_run "git fetch --all --prune"

    STATUS=$(git status -sb | head -1)

    echo ""
    echo "Remote Status:"
    echo "$STATUS"

    if [[ "$STATUS" == *behind* ]]; then

        echo ""

        confirm_and_run "git pull origin $CURRENT"

        if [ $? -ne 0 ]; then

            echo ""
            echo "⚠ Pull/Merge conflict detected."
            echo ""
            echo "Resolve conflicts in IntelliJ."
            echo ""
            echo "After resolving:"
            echo "git add ."
            echo "git commit"
            echo ""
            pause
            return
        fi
    else
        echo "✅ Remote Sync OK"
    fi

    echo ""
    read -p "Development branch [development]: " DEV

    DEV=${DEV:-development}

    COMMITS=$(git log --oneline "$CURRENT"..origin/"$DEV")

    if [ -z "$COMMITS" ]; then

        echo ""
        echo "✅ Already synced with origin/$DEV"
        return
    fi

    echo ""
    echo "⚠ Branch behind development."
    echo ""
    echo "$COMMITS"

    echo ""
    echo "1) Merge"
    echo "2) Rebase"
    echo "3) Skip"

    read -p "Choose: " CHOICE

    case "$CHOICE" in

        1)

            confirm_and_run "git merge origin/$DEV"

            if [ $? -ne 0 ]; then

                echo ""
                echo "⚠ Merge conflict detected."
                echo ""
                echo "Resolve conflicts in IntelliJ."
                echo ""
                echo "Run:"
                echo "git add ."
                echo "git commit"
                echo ""
                pause
            fi
            ;;

        2)

            confirm_and_run "git rebase origin/$DEV"

            if [ $? -ne 0 ]; then

                echo ""
                echo "⚠ Rebase conflict detected."
                echo ""
                echo "Resolve conflicts in IntelliJ."
                echo ""
                echo "Run:"
                echo "git add ."
                echo "git rebase --continue"
                echo ""
                pause
            fi
            ;;

        *)
            echo "Skipped."
            ;;
    esac
}

release_readiness() {

    CURRENT=$(current_branch)

    read -p "Development branch [development]: " DEV

    DEV=${DEV:-development}

    confirm_and_run "git fetch --all --prune"

    echo ""
    echo "============== SUMMARY =============="
    echo "Repository : $(repo_name)"
    echo "Branch     : $CURRENT"
    echo "Compare To : origin/$DEV"
    echo "====================================="

    if [ -z "$(git status --porcelain)" ]; then
        echo "✅ Working tree clean"
    else
        echo "⚠ Uncommitted files present"
    fi

    COMMITS=$(git log --oneline "$CURRENT"..origin/"$DEV")

    if [ -z "$COMMITS" ]; then
        echo "✅ Synced with development"
    else
        COUNT=$(echo "$COMMITS" | wc -l)
        echo "⚠ Behind development by $COUNT commit(s)"
    fi

    STATUS=$(git status -sb | head -1)

    echo ""
    echo "$STATUS"
}

check_git_repo

while true
do

clear

echo "=========================================="
echo "          Git Release Manager"
echo "=========================================="
echo "Repo   : $(repo_name)"
echo "Branch : $(current_branch)"
echo "=========================================="
echo ""
echo "1) Sync Repository"
echo "2) Create Branch"
echo "3) Push Current Branch"
echo "4) Delete Branch"
echo "5) Switch Branch"
echo "6) Show Status"
echo "7) Check Branch Sync"
echo "8) Smart Sync Branch"
echo "9) Release Readiness Check"
echo "10) Exit"
echo ""

read -p "Choose option: " OPTION

case "$OPTION" in

1) sync_repository ;;
2) create_branch ;;
3) push_branch ;;
4) delete_branch ;;
5) switch_branch ;;
6) show_status ;;
7) check_branch_sync ;;
8) smart_sync ;;
9) release_readiness ;;
10) exit 0 ;;

*)
echo "Invalid option"
;;

esac

pause

done
