#!/bin/bash
# Purpose: Starts the legacy developer assistant workflow.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/devpilot.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias devpilot='bash "$SCRIPTS_HOME/shell/devpilot.sh"'

cd /c/AI/Workspace/Agent/workbench || exit 1

echo "Compiling..."

javac -d out src/main/java/com/workbench/*.java

if [ $? -ne 0 ]; then
    echo "Compilation failed"
    exit 1
fi

echo "Starting DevPilot..."

java -cp out com.workbench.WorkbenchApp
