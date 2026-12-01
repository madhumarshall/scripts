#!/bin/bash
# Purpose: Sets legacy Java and Ant paths and prints tool information.
# How to run: Git Bash: source $SCRIPTS_HOME/shell/legacyAppEnvSetupAndAnalysis.sh (changes the current shell environment).
# Alias (add to ~/.bashrc, see aliases.sh): alias legacy-app-env-setup-and-analysis='bash "$SCRIPTS_HOME/shell/legacyAppEnvSetupAndAnalysis.sh"'

export JAVA_HOME="/c/softwares/amazon-corretto-8.492.09.2-windows-x64-jdk/jdk1.8.0_492"

export ANT_HOME="/c/softwares/apache-ant-1.10.17-bin/apache-ant-1.10.17"

export JQ_HOME="/c/softwares"

export PATH="$JAVA_HOME/bin:$ANT_HOME/bin:$JQ_HOME:$PATH"

echo "=================================="
echo "Legacy Environment Activated"
echo "=================================="

echo
echo "JAVA_HOME=$JAVA_HOME"

echo
echo "ANT_HOME=$ANT_HOME"

echo
echo "JQ_HOME=$JQ_HOME"

echo
echo "JAVA:"
java -version

echo
echo "JAVAC:"
javac -version

echo
echo "ANT:"
ant -version

echo
echo "JQ:"
jq --version
