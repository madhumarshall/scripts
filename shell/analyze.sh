#!/bin/bash
# Purpose: Interactive analysis helper for project/build configuration.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/analyze.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias analyze='bash "$SCRIPTS_HOME/shell/analyze.sh"'

MODULE="${1:-abc-atm}"

show_build() {
    echo
    echo "=== BUILD FILES ==="
    find "$MODULE" -maxdepth 2 -name "build.xml" 2>/dev/null
}

show_java() {
    echo
    echo "=== JAVA VERSION ==="
    grep -Rni \
    --include="*.xml" \
    --include="*.groovy" \
    "jdk.target" "$MODULE" 2>/dev/null | head -5
}

show_framework() {
    echo
    echo "=== FRAMEWORK ==="
    grep -Rni \
    --include="*.java" \
    "ActionServlet" "$MODULE" 2>/dev/null | head -5
}

show_jdbc() {
    echo
    echo "=== JDBC URLS ==="
    grep -RniE \
    --include="*.xml" \
    --include="*.properties" \
    --include="*.java" \
    "jdbc:jtds|jdbc:sqlserver" "$MODULE" 2>/dev/null
}

show_ds() {
    echo
    echo "=== DATASOURCES ==="
    find "$MODULE" -name "*ds.xml" 2>/dev/null
}

show_driver_manager() {
    echo
    echo "=== DRIVERMANAGER ==="
    grep -Rni \
    --include="*.java" \
    "DriverManager.getConnection" "$MODULE" 2>/dev/null
}

show_hibernate() {
    echo
    echo "=== HIBERNATE ==="
    grep -Rni \
    --include="*.xml" \
    --include="*.properties" \
    "SQLServerDialect" "$MODULE" 2>/dev/null
}

show_hardening() {
    echo
    echo "=== DB HARDENING ==="
    grep -RniE \
    --include="*.xml" \
    --include="*.properties" \
    "encrypt|trustServerCertificate|integratedSecurity|authenticationScheme" \
    "$MODULE" 2>/dev/null
}

show_sso() {
    echo
    echo "=== SSO / KERBEROS ==="
    grep -RniE \
    --include="*.java" \
    --include="*.xml" \
    --include="*.properties" \
    "Kerberos|SSO|CAS|SAML|authenticationScheme|integratedSecurity" \
    "$MODULE" 2>/dev/null
}

show_summary() {
    echo
    echo "====================================="
    echo "SUMMARY : $MODULE"
    echo "====================================="

    echo
    echo "Build:"
    find "$MODULE" -maxdepth 2 -name "build.xml" | head -1

    echo
    echo "Java:"
    grep -Rni "jdk.target" "$MODULE" 2>/dev/null | head -1

    echo
    echo "Datasource:"
    find "$MODULE" -name "*ds.xml" | head -1

    echo
    echo "JDBC:"
    grep -RniE \
    --include="*.xml" \
    --include="*.properties" \
    "jdbc:jtds|jdbc:sqlserver" \
    "$MODULE" 2>/dev/null | head -1

    echo
    echo "Direct JDBC Files:"
    grep -Ril \
    --include="*.java" \
    "DriverManager.getConnection" \
    "$MODULE" 2>/dev/null | wc -l

    echo
    echo "Framework:"
    grep -Rni \
    --include="*.java" \
    "ActionServlet" \
    "$MODULE" 2>/dev/null | head -1
}

while true
do
    echo
    echo "====================================="
    echo "MODULE : $MODULE"
    echo "====================================="
    echo "1  - Build Files"
    echo "2  - Java Version"
    echo "3  - Framework"
    echo "4  - JDBC URLs"
    echo "5  - Datasources"
    echo "6  - DriverManager Usage"
    echo "7  - Hibernate"
    echo "8  - DB Hardening"
    echo "9  - SSO/Kerberos"
    echo "10 - Summary"
    echo "0  - Exit"
    echo

    read -p "Choice: " CHOICE

    case $CHOICE in
        1) show_build ;;
        2) show_java ;;
        3) show_framework ;;
        4) show_jdbc ;;
        5) show_ds ;;
        6) show_driver_manager ;;
        7) show_hibernate ;;
        8) show_hardening ;;
        9) show_sso ;;
        10) show_summary ;;
        0) exit 0 ;;
        *) echo "Invalid choice" ;;
    esac
done
