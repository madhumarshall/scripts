#Execution:
python3 yaml_explorer.py /c/workspace/qa-config --keys datasource,mongodb ----> this is to run with only these particular keys
if not want all keys then leave without --keys onwards
# YAML Config Explorer

YAML Config Explorer is a local, interactive terminal tool for reviewing every `application-qa.yml` file under a repository. It displays source lines, highlights the active key, and traverses keys automatically or through a pause menu. Source files are never modified, and the application makes no network requests.

## Features

- Recursively discovers `application-qa.yml` files (case-insensitive), excluding `.git` directories.
- Traverses all keys or filters by comma-separated substrings of fully qualified hierarchical key paths. Matching is case-insensitive; multiple filters use OR logic.
- Displays source YAML with live highlighting and automatic key traversal.
- Supports SPACE pause/resume, an interactive menu, copy actions, key/file navigation, and repository-wide key search.
- Restores the last visited key when returning to a file; releases the previous file's contents and reopens it from disk when revisited.
- Adjustable traversal speed and progress tracking.
- Clipboard support through `wl-copy` on Wayland or `xclip` on X11; Windows Git Bash uses `clip.exe`.

## Prerequisites

- Python 3.9 or newer.
- An interactive terminal for keyboard navigation and highlighting.
- Ubuntu: install `wl-clipboard` for Wayland or `xclip` for X11 to enable copying. At least one clipboard command must be available.
- No Python packages are required; `requirements.txt` has no third-party dependencies.

## Installation

Clone or copy this project directory to a stable location. For the examples below it is installed at `/home/madhu/scripts/yaml-config-explorer`.

```bash
cd /home/madhu/scripts/yaml-config-explorer
python3 --version
```

Ubuntu clipboard packages can be installed with either command:

```bash
sudo apt update && sudo apt install wl-clipboard
```

```bash
sudo apt update && sudo apt install xclip
```

## Directory structure

```text
yaml-config-explorer/
├── yaml_explorer.py
├── README.md
├── requirements.txt
└── modules/
    ├── __init__.py
    ├── repository_scanner.py
    ├── yaml_parser.py
    ├── clipboard_manager.py
    ├── terminal_renderer.py
    ├── keyboard_controller.py
    └── explorer.py
```

## Direct Python execution

From the project folder, scan the current working directory:

```bash
python3 yaml_explorer.py
```

The repository path is optional and defaults to `.` (the current working directory). You can also provide it explicitly:

```bash
python3 yaml_explorer.py /home/madhu/qa-config
```

For example, from a repository root:

```bash
cd /home/madhu/qa-config
python3 /home/madhu/scripts/yaml-config-explorer/yaml_explorer.py .
```

## Filter keys with `--keys`

A single filter matches any fully qualified key path containing that text:

```bash
python3 yaml_explorer.py . --keys datasource
```

Filters are case-insensitive. The filter `datasource` matches paths such as `spring.datasource.url`. Only files and keys with a matching path are traversed; files without matching keys are skipped.

## Multiple key filters

Pass comma-separated filters. A key is included when it matches any filter (OR logic):

```bash
python3 yaml_explorer.py . --keys datasource,datadog,redis
```

Whitespace around comma-separated filters is ignored. Empty filters are ignored.

## Bash function configuration

Add this function to `~/.bashrc` to define a short command:

```bash
yaml-explorer() {
    python3 /home/madhu/scripts/yaml-config-explorer/yaml_explorer.py "$PWD" "$@"
}
```

Edit the file:

```bash
nano ~/.bashrc
```

Paste the function at the end, save, then load the updated shell configuration:

```bash
source ~/.bashrc
```

## Run from any repository

The function passes the current working directory as the repository root, so change to any repository and run:

```bash
cd /home/madhu/qa-config
yaml-explorer
```

Filtered traversal from that same repository:

```bash
yaml-explorer --keys datasource

yaml-explorer --keys datasource,datadog

yaml-explorer --keys redis,kafka,datasource
```

## Keyboard shortcuts

| Key | Action |
|---|---|
| SPACE | Pause and open the menu |
| `+` | Increase speed (shorter interval) |
| `-` | Decrease speed (longer interval) |
| ESC | Exit |

The default interval is 1 second per key. Speed changes by 0.1 seconds and is bounded between 0.1 and 10 seconds.

## Pause menu options

SPACE pauses automatic traversal. Copying or navigating leaves the explorer paused until option `0` resumes it.

| Option | Action |
|---|---|
| 1 | Copy fully qualified key |
| 2 | Copy value |
| 3 | Copy `full.key.path = value` |
| 4 | Copy the current key's YAML section, including indented descendants |
| 5 | Next key |
| 6 | Previous key |
| 7 | Next file |
| 8 | Previous file |
| 9 | Search key paths across the repository |
| 0 | Resume automatic execution |
| X | Exit |

## Clipboard integration on Ubuntu

On Wayland, the application uses `wl-copy` (provided by the `wl-clipboard` package). On X11, it uses `xclip -selection clipboard`. Install the package for your desktop session using the commands in Prerequisites. The application reports when neither clipboard utility is available. Copy with the menu and paste into another application with Ctrl+V.

Check whether a clipboard utility is available:

```bash
command -v wl-copy
command -v xclip
```

## Troubleshooting

### `python3: command not found`

Install Python 3 using your distribution's package manager, or use the Python executable provided by your organization:

```bash
python3 --version
```

### Clipboard copying does not work

Confirm the matching clipboard command is installed and available in `PATH`:

```bash
command -v wl-copy
command -v xclip
```

On Wayland install `wl-clipboard`; on X11 install `xclip`. Clipboard access also requires a running graphical session with its clipboard environment available to the terminal.

### No files found

The scanner only discovers files named `application-qa.yml` (case-insensitive). Files such as `application.yml`, `application-dev.yml`, `application-qa.yaml`, and `bootstrap-qa.yml` are not included. Confirm the repository path and filename.

### No files match `--keys`

Filters match substrings of fully qualified paths, for example `spring.datasource.url`. Check spelling and use comma-separated filters without shell interpretation:

```bash
python3 yaml_explorer.py . --keys datasource,datadog
```

### Colors or keyboard controls do not work

Run in an interactive terminal rather than a non-interactive pipeline or IDE output panel.

## YAML parser limitations

The dependency-free parser handles common configuration patterns: nested mappings, ordinary scalar values, quoted keys, comments, empty mapping/sequence nodes, and block scalar text. It retains original source lines for display and section copying. It is not a complete YAML 1.2 parser. Custom tags, merge-key semantics, complex flow mappings, and some mappings inside sequences may not be indexed with full YAML semantics. For complex YAML, verify the displayed interpretation against the original file or a full YAML validator.
