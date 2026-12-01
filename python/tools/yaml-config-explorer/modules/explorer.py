# Purpose: Controls interactive navigation for YAML Config Explorer.
# How to run: Used by yaml_explorer.py; do not run this helper directly.
"""Main interactive traversal, pause menu, and navigation state."""

from pathlib import Path
import time

from modules.yaml_parser import parse_yaml_keys
from modules.clipboard_manager import copy_text
from modules.terminal_renderer import render, clear_screen
from modules import keyboard_controller as keyboard


class Explorer:
    def __init__(self, root, paths, key_filters=()):
        self.root = root
        self.paths = paths
        self.key_filters = tuple(term.casefold() for term in key_filters)
        self.file_index = 0
        self.lines = []
        self.source_text = ""
        self.entries = []
        self.key_index = 0
        self.speed = 1.0
        self.last_key_by_file = {}
        self.message = ""
        self.running = True
        self.load_file(0, remember=False)

    def load_file(self, new_index, remember=True):
        if not 0 <= new_index < len(self.paths):
            self.message = "No file exists in that direction."
            return False

        if remember and self.entries:
            self.last_key_by_file[self.file_index] = self.key_index

        # Release the prior file's parsed data before reading the next one.
        self.source_text = ""
        self.lines = []
        self.entries = []

        self.file_index = new_index
        path = self.paths[new_index]
        try:
            # read_text opens and closes the file handle within this call.
            self.source_text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            self.source_text = ""
            self.lines = []
            self.entries = []
            self.key_index = 0
            self.message = f"Could not read {path.name}: {exc}"
            return False

        self.lines = self.source_text.splitlines()
        parsed_entries = parse_yaml_keys(self.source_text)
        self.entries = [entry for entry in parsed_entries
                        if not self.key_filters or any(
                            term in entry.full_key.casefold() for term in self.key_filters
                        )]
        self.key_index = min(
            self.last_key_by_file.get(new_index, 0),
            max(0, len(self.entries) - 1)
        )
        self.message = f"Opened {path.name}; indexed {len(self.entries)} key(s)."
        return True

    def current_entry(self):
        return self.entries[self.key_index] if self.entries and self.key_index < len(self.entries) else None

    def current_section(self):
        entry = self.current_entry()
        if not entry:
            return ""
        return "\n".join(self.lines[entry.line_index:entry.end_line_index + 1])

    def current_pair(self):
        entry = self.current_entry()
        return f"{entry.full_key} = {entry.value}" if entry else ""

    def move_key(self, amount):
        if not self.entries:
            self.message = "No keys are indexed in this file."
            return
        target = self.key_index + amount
        if target < 0:
            self.message = "Already at the first key."
        elif target >= len(self.entries):
            if self.file_index + 1 < len(self.paths):
                self.load_file(self.file_index + 1)
                self.message = "End of file reached; opened the next file."
            else:
                self.key_index = len(self.entries) - 1
                self.message = "Already at the final key in the repository."
        else:
            self.key_index = target
            self.message = ""
        self.last_key_by_file[self.file_index] = self.key_index

    def copy(self, label, text):
        success, detail = copy_text(text)
        self.message = f"{label}: {detail}"

    def search_repository(self):
        query = input("\nSearch key text (case-insensitive): ").strip().casefold()
        if not query:
            self.message = "Search cancelled."
            return

        found = []
        for file_number, path in enumerate(self.paths):
            try:
                content = path.read_text(encoding="utf-8-sig", errors="replace")
                for entry in parse_yaml_keys(content):
                    if query in entry.full_key.casefold():
                        found.append((file_number, entry.full_key))
            except OSError:
                continue

        clear_screen()
        print(f"Search results for: {query}")
        print("-" * 72)
        for number, (file_number, key) in enumerate(found[:150], 1):
            relative = str(self.paths[file_number].relative_to(self.root)).replace("\\", "/")
            print(f"{number:>3}. File {file_number + 1}: {relative} :: {key}")
        if len(found) > 150:
            print(f"... {len(found) - 150} more result(s) not displayed.")
        if not found:
            input("\nNo matching keys. Press ENTER to return...")
            self.message = "No matching keys found."
            return

        selection = input("\nEnter result number to open (ENTER to return): ").strip()
        if not selection:
            self.message = "Returned from search."
            return
        try:
            file_number, key = found[int(selection) - 1]
        except (ValueError, IndexError):
            self.message = "Invalid result selection."
            return

        self.load_file(file_number)
        for index, entry in enumerate(self.entries):
            if entry.full_key == key:
                self.key_index = index
                break
        self.last_key_by_file[self.file_index] = self.key_index
        self.message = f"Opened search result: {key}"

    def paused_menu(self):
        """Remain paused until Resume or Exit is explicitly selected."""
        while self.running:
            clear_screen()
            entry = self.current_entry()
            print("\033[1;33mEXECUTION PAUSED\033[0m")
            print("=" * 62)
            print(f"File {self.file_index + 1}/{len(self.paths)}: "
                  f"{self.paths[self.file_index].relative_to(self.root)}")
            if entry:
                print(f"Key  : {entry.full_key}")
                print(f"Value: {entry.value}")
                print(f"Key  : {self.key_index + 1}/{len(self.entries)}")
            else:
                print("No key is currently indexed in this file.")
            print("=" * 62)
            print("1. Copy key")
            print("2. Copy value")
            print("3. Copy key + value")
            print("4. Copy complete YAML section")
            print("5. Next key")
            print("6. Previous key")
            print("7. Next file")
            print("8. Previous file")
            print("9. Search key across repository")
            print("0. Resume automatic execution")
            print("X. Exit")
            if self.message:
                print(f"\n{self.message}")
            choice = input("\nSelect an option: ").strip().lower()
            self.message = ""

            if choice == "1" and entry:
                self.copy("Key", entry.full_key)
            elif choice == "2" and entry:
                self.copy("Value", entry.value)
            elif choice == "3" and entry:
                self.copy("Key + value", self.current_pair())
            elif choice == "4" and entry:
                self.copy("YAML section", self.current_section())
            elif choice == "5":
                self.move_key(1)
            elif choice == "6":
                self.move_key(-1)
            elif choice == "7":
                self.load_file(self.file_index + 1)
            elif choice == "8":
                self.load_file(self.file_index - 1)
            elif choice == "9":
                self.search_repository()
            elif choice == "0":
                self.message = "Automatic traversal resumed."
                return True
            elif choice == "x":
                self.running = False
                return False
            else:
                self.message = "Invalid option, or no key is selected."

        return False

    def run(self):
        keyboard.setup_terminal()
        try:
            while self.running:
                if not self.entries:
                    if self.file_index + 1 < len(self.paths):
                        self.load_file(self.file_index + 1)
                        continue
                    render(self.root, self.paths, self.file_index, self.lines,
                           self.entries, 0, self.speed, "COMPLETE",
                           "No more indexed keys. Repository traversal finished.")
                    input("\nPress ENTER to exit...")
                    break

                render(self.root, self.paths, self.file_index, self.lines,
                       self.entries, self.key_index, self.speed, "RUNNING",
                       self.message)
                self.message = ""

                started = time.monotonic()
                interrupted_for_speed = False
                paused = False
                while time.monotonic() - started < self.speed:
                    if keyboard.key_available():
                        key = keyboard.read_key()
                        if key == " ":
                            paused = True
                            break
                        if key == "\x1b":
                            self.running = False
                            break
                        if key == "+":
                            self.speed = max(0.1, round(self.speed - 0.1, 1))
                            interrupted_for_speed = True
                            break
                        if key == "-":
                            self.speed = min(10.0, round(self.speed + 0.1, 1))
                            interrupted_for_speed = True
                            break
                    keyboard.sleep(0.025)

                if not self.running:
                    break
                if paused:
                    if not self.paused_menu():
                        break
                    continue
                if interrupted_for_speed:
                    continue

                self.last_key_by_file[self.file_index] = self.key_index
                self.key_index += 1

                if self.key_index >= len(self.entries):
                    if self.file_index + 1 < len(self.paths):
                        self.load_file(self.file_index + 1)
                    else:
                        render(self.root, self.paths, self.file_index, self.lines,
                               self.entries, len(self.entries) - 1, self.speed,
                               "COMPLETE", "All discovered files have been processed.")
                        input("\nPress ENTER to exit...")
                        break
        finally:
            keyboard.restore_terminal()
            self.source_text = ""
            self.lines = []
            self.entries = []
            print("\nYAML Config Explorer closed.")
