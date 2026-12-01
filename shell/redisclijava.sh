#!/bin/bash
# Purpose: Runs a locally built Java Redis CLI application.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/redisclijava.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias redisclijava='bash "$SCRIPTS_HOME/shell/redisclijava.sh"'
java -cp "C:\\workspace\\redis-test\\target\\classes;C:\\workspace\\redis-test\\target\\lib\\*" com.redis.cli.RedissonCliApp "$@"
