#!/usr/bin/env python3
# Purpose: Analyzes local build logs and can write a report.
# How to run: PowerShell: python $SCRIPTS_HOME/python/logsAnalyzer.py
# Alias (add to ~/.bashrc, see aliases.sh): alias logs-analyzer='python "$SCRIPTS_HOME/python/logsAnalyzer.py"'

import re
import os
from pathlib import Path
from collections import Counter

WIDTH = 90
""" this is the script used to check the jenkins build logs and find the root cause of the failure
how to use means got to the logs folder and run the script and select the log file to analyze"""

ROOT_PATTERNS = [
    ("Configuration Error", r"Could not resolve placeholder"),
    ("Spring Bean Error", r"BeanCreationException"),
    ("Spring Dependency Error", r"UnsatisfiedDependencyException"),
    ("Missing Class", r"NoClassDefFoundError"),
    ("Missing Class", r"ClassNotFoundException"),
    ("Dependency Resolution", r"Could not resolve artifact"),
    ("Dependency Resolution", r"Failed to collect dependencies"),
    ("Compilation Error", r"cannot find symbol"),
    ("Compilation Error", r"COMPILATION ERROR"),
    ("Test Failure", r"Failed tests"),
    ("Test Failure", r"AssertionError"),
    ("Network Error", r"ConnectException"),
    ("Network Error", r"UnknownHostException"),
    ("SSL Error", r"SSLHandshakeException"),
    ("Memory Error", r"OutOfMemoryError"),
    ("Memory Error", r"Java heap space"),
]


def clear():
    if "MINGW" in os.environ.get("MSYSTEM", ""):
          os.system("clear")
    elif os.name == "nt":
          os.system("cls")
    else:       
          os.system("clear")


def header(title):
    clear()
    print("=" * WIDTH)
    print(title.center(WIDTH))
    print("=" * WIDTH)


def pause():
    input("\nPress ENTER to continue...")


def get_logs():
    files = []

    for ext in ("*.txt", "*.log"):
        files.extend(Path(".").glob(ext))

    ignore = (
        "report",
        "analysis",
        "summary",
    )

    result = []

    for f in files:
        lower = f.name.lower()
        if any(x in lower for x in ignore):
            continue
        result.append(f)

    return sorted(result)


def choose_file():

    logs = get_logs()

    if not logs:
        print("No txt/log files found")
        return None

    header("JENKINS FAILURE DOCTOR")

    print("\nAvailable Files\n")

    for i, f in enumerate(logs, 1):
        print(f" [{i}] {f.name}")

    print("\n [0] Exit")

    choice = input("\nSelect File : ")

    if choice == "0":
        return None

    return logs[int(choice) - 1]


def load_text(file):
    return file.read_text(errors="ignore", encoding="utf-8")


def extract_java(text):

    patterns = [
        r"Java version[: ]+([^\n]+)",
        r"openjdk version \"([^\"]+)\"",
        r"java version \"([^\"]+)\"",
    ]

    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            return m.group(1)

    return "Not Found"


def extract_maven(text):
    m = re.search(r"Apache Maven ([0-9.]+)", text, re.I)
    return m.group(1) if m else "Not Found"


def extract_spring(text):

    patterns = [
        r"spring-boot[:=\- ]*([0-9.]+)",
        r"Spring Boot[^\d]*([0-9.]+)",
    ]

    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            return m.group(1)

    return "Not Found"


def find_root_cause(text):

    for category, pattern in ROOT_PATTERNS:

        m = re.search(pattern + r".*", text, re.I)

        if m:
            return {
                "category": category,
                "match": m.group(0)
            }

    causes = re.findall(r"Caused by:.*", text)

    if causes:
        return {
            "category": "Exception",
            "match": causes[-1]
        }

    return {
        "category": "Unknown",
        "match": "Root cause not detected"
    }


def context(text, keyword, radius=12):

    lines = text.splitlines()

    for idx, line in enumerate(lines):

        if keyword.lower() in line.lower():

            start = max(0, idx - radius)
            end = min(len(lines), idx + radius)

            return "\n".join(lines[start:end])

    return "No context found"


def quick_summary(text):

    print("\n")
    print("-" * WIDTH)
    print("QUICK SUMMARY".center(WIDTH))
    print("-" * WIDTH)

    root = find_root_cause(text)

    print(f"\nBuild Failure : {'YES' if 'BUILD FAILURE' in text else 'UNKNOWN'}")
    print(f"Category      : {root['category']}")
    print(f"Root Cause    : {root['match'][:150]}")


def root_cause_menu(text):

    while True:

        header("ROOT CAUSE ANALYSIS")

        print("\n1. Most Likely Root Cause")
        print("2. Show Failure Context")
        print("3. Back")

        choice = input("\nChoice : ")

        if choice == "1":

            header("MOST LIKELY ROOT CAUSE")

            root = find_root_cause(text)

            print("\nCategory :")
            print(root["category"])

            print("\nMatch :")
            print(root["match"])

            pause()

        elif choice == "2":

            root = find_root_cause(text)

            header("FAILURE CONTEXT")

            print(context(text, root["match"][:40]))

            pause()

        elif choice == "3":
            return


def environment_menu(text):

    while True:

        header("BUILD ENVIRONMENT")

        print("\n1. Show Environment")
        print("2. Back")

        c = input("\nChoice : ")

        if c == "1":

            header("VERSION DETAILS")

            print(f"\nJava Version      : {extract_java(text)}")
            print(f"Maven Version     : {extract_maven(text)}")
            print(f"Spring Boot       : {extract_spring(text)}")

            pause()

        elif c == "2":
            return


def generate_report(file_name, text):

    root = find_root_cause(text)

    report = f"""
JENKINS FAILURE REPORT

File
----
{file_name}

Root Cause Category
-------------------
{root['category']}

Root Cause
----------
{root['match']}

Java
----
{extract_java(text)}

Maven
-----
{extract_maven(text)}

Spring Boot
-----------
{extract_spring(text)}

Context
-------
{context(text, root['match'][:40])}
"""

    Path("build_report.txt").write_text(
        report,
        encoding="utf-8"
    )

    print("\nGenerated build_report.txt")


def report_menu(file_name, text):

    header("REPORT")

    generate_report(file_name, text)

    pause()


def main():

    file = choose_file()

    if not file:
        return

    text = load_text(file)

    while True:

        header("JENKINS FAILURE DOCTOR")

        print(f"\nCurrent File : {file.name}")

        quick_summary(text)

        print("\n")
        print("1. Root Cause Analysis")
        print("2. Build Environment")
        print("3. Generate Report")
        print("0. Exit")

        choice = input("\nChoice : ")

        if choice == "1":
            root_cause_menu(text)

        elif choice == "2":
            environment_menu(text)

        elif choice == "3":
            report_menu(file.name, text)

        elif choice == "0":
            break


if __name__ == "__main__":
    main()
