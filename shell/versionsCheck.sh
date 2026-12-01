#!/bin/bash
# Purpose: Displays Maven project Java, Spring Boot and dependency information.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/versionsCheck.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias versions-check='bash "$SCRIPTS_HOME/shell/versionsCheck.sh"'

echo "=================================================="
echo "PROJECT JAVA VERSION"
echo "=================================================="

echo "java.version:"
mvn help:evaluate -Dexpression=java.version -q -DforceStdout 2>/dev/null

echo
echo "maven.compiler.source:"
mvn help:evaluate -Dexpression=maven.compiler.source -q -DforceStdout 2>/dev/null

echo
echo "maven.compiler.target:"
mvn help:evaluate -Dexpression=maven.compiler.target -q -DforceStdout 2>/dev/null

echo
echo "Effective POM Java Settings:"
mvn help:effective-pom 2>/dev/null | egrep "java.version|maven.compiler.source|maven.compiler.target|maven.compiler.release" | head -20

echo
echo "=================================================="
echo "SPRING BOOT VERSION"
echo "=================================================="

mvn dependency:tree 2>/dev/null | grep -i "spring-boot-starter-parent"

echo
echo "Spring Boot Property:"
mvn help:evaluate -Dexpression=spring-boot.version -q -DforceStdout 2>/dev/null

echo
echo "=================================================="
echo "REDIS / JEDIS / LETTUCE DEPENDENCIES"
echo "=================================================="

mvn dependency:tree 2>/dev/null | egrep "spring-data-redis|jedis|lettuce|redis"

echo
echo "=================================================="
echo "DIRECT POM SEARCH"
echo "=================================================="

grep -nEi "spring-boot|spring-data-redis|jedis|lettuce|redis|java.version|maven.compiler.source|maven.compiler.target" pom.xml
