# My scripts

Developer helper scripts (Python, Git Bash, PowerShell) collected in one place. Every script starts with a
comment header: **Purpose**, **How to run** and **Alias**.

## Easiest way: the interactive menu (Ubuntu / Git Bash)
```bash
cd my-scripts
bash menu.sh
```
It lists every Python/shell script with what it does. Type a number to pick one (or text to filter), then:
`r` run it, `a` add a global alias (works from any folder), `b` back. If Python or `.venv` is missing it creates
the venv (Ubuntu may need `sudo apt install -y python3 python3-venv`) and offers to install a script's
`requirements*.txt`. After creating an alias:

1. Open a **new Git Bash or Ubuntu Bash terminal** and type the alias name from any folder.
2. In a terminal that was **already open**, run `source ~/.my_scripts_aliases` once, then type the alias.

The menu stores aliases in `~/.my_scripts_aliases` and adds a loading line to `~/.bashrc`. If a new
terminal doesn't recognize the alias, run `source ~/.my_scripts_aliases` there and check that its Bash
startup loads `~/.bashrc`. These aliases are for the current user's Bash, not PowerShell. Set them up
separately in Ubuntu/WSL using that environment's repository path (typically `/mnt/c/Agents/my-scripts`
for a Windows checkout). If you move the repository, recreate menu aliases because they contain absolute paths.

## One-time setup (Git Bash)
```bash
git clone <this-repo-url> /c/Agents/my-scripts
echo 'source /c/Agents/my-scripts/aliases.sh' >> ~/.bashrc
source ~/.bashrc
```
`aliases.sh` sets `SCRIPTS_HOME` to the repo folder and defines one alias per runnable script (table below).
PowerShell: `$env:SCRIPTS_HOME = 'C:\Agents\my-scripts'`, then `python $env:SCRIPTS_HOME\python\<script>.py`.

## Layout
- `python/` - Python scripts (`tools/` holds multi-file tools).
- `shell/` - Git Bash scripts.
- `powershell/` - `.ps1` / `.cmd` scripts.

## Alias any program or script

Git Bash: `bash /c/Agents/my-scripts/shell/aliasAnyProgramOrScipt.sh`.
Ubuntu: `bash /path/to/my-scripts/shell/aliasAnyProgramOrScipt.sh`.
After loading `aliases.sh`, you can also run `alias-any`.
The existing scripts menu discovers both entry points. The Bash entry point creates/repairs
the repository's `.venv` when a usable one is missing; Python 3.10+ must already be installed.
No global packages or target-program dependencies are installed.

Choose the current directory, supply a directory, or supply a file path. Browse folders and
all file types, with pagination, parent navigation, **b** back and **q** quit. For a selected file,
choose its default runner, specify a custom executable/interpreter, or approve shebang/permission
changes. Supported defaults include Python, Bash, Java source (JDK 11+), JAR, PowerShell and Windows
EXE/batch files. Other files require an appropriate runner; aliasing does not turn data files into
programs. Batch files need Windows. Programs with relative-file dependencies may require their
own wrapper; aliases do not change the directory where you invoke them.

Before registration, the tool shows the exact command, alias file (`~/.my_scripts_aliases`),
startup file (`~/.bashrc`) and source loader, then asks permission to save. New Bash terminals
load aliases when their startup reads `.bashrc`; already-open terminals need
`source ~/.my_scripts_aliases`. It never executes the selected program while registering.
Shebangs are added only with approval and existing shebangs are preserved; Ubuntu owner execute
permission is also optional. Explicit interpreters do not require `chmod` on Windows.
Paths are absolute: recreate an alias after moving its target. Registrations are per user and
per Bash environment, not system-wide or shared with PowerShell/another Ubuntu installation.

## Aliases
`gitacct` is a function (not an alias), loaded by `aliases.sh`. Run it inside a Git repository.
It checks Git and GitHub CLI installation and prints their versions. If either is missing, it shows
the Ubuntu `sudo apt update && sudo apt install -y git` or `... gh` command and stops.
It asks for a GitHub host, a `gh` username, and a personal or organization
repository owner. It checks `gh auth status --hostname HOST`; if unauthenticated or the requested
account is unavailable, it launches the official interactive
`gh auth login --hostname HOST --git-protocol https`, then rechecks authentication.
Login failure or an account mismatch stops the workflow. A new login may be saved by GitHub CLI and
may change its active account; the script does not call `gh auth switch` or `gh auth setup-git`.
For an existing valid login, it verifies that account without switching it. The selected
credential stays in the current Bash process until the terminal closes; run `gitacct-forget` to clear it.
Existing `gh` credentials may already be stored separately; this does not remove them.

The workflow previews changed files, lets you temporarily exclude folders and select files to stage,
then asks before staging and committing. Existing staged changes disable staging/committing so they
are not mixed into a new commit. Before an optional push, it shows the current branch's commits and
files, asks for confirmation, and pushes **only that branch**, not all branches or tags. A new target
branch receives its entire reachable history: exclusions do not remove files from existing commits.
Inspect that history for secrets before approving. The target repository must already exist and be
accessible; the script never changes `origin`, upstream, Git identity or global settings.

`git-account` and the menu run the same script in a child process: authentication lasts for that
invocation only. Use the `gitacct` function for reuse in the current terminal. Bash aliases do not
apply in PowerShell; Git Bash and Ubuntu/WSL need separate setup. `gitacct --no-push` skips the push.

| Alias | Script |
|---|---|
| `alias-any` | `shell/aliasAnyProgramOrScipt.sh` |
| `analyze` | `shell/analyze.sh` |
| `devpilot` | `shell/devpilot.sh` |
| `git-account` | `shell/git_account.sh` |
| `ai-clis` (also `install-ai-clis`) | `shell/install_ai_clis.sh` |
| `install-tools` | `shell/install_tools.sh` |
| `k8s-tail` | `shell/k8s_tail.sh` |
| `kube-pods-menu` | `python/kube_pods_menu.py` |
| `kubectl-logs-dynamic` | `shell/kubectlLogsDynamic.sh` |
| `kubectl-port-forward-and-swagger` | `shell/kubectlPortForwardAndSwagger.sh` |
| `kubectlget-image` | `shell/kubectlgetImage.sh` |
| `legacy-app-env-setup-and-analysis` | `shell/legacyAppEnvSetupAndAnalysis.sh` |
| `logs-analyzer` | `python/logsAnalyzer.py` |
| `redisclijava` | `shell/redisclijava.sh` |
| `release-helper` | `shell/releaseHelper.sh` |
| `rovo-upgrade` | `powershell/rovo_upgrade.ps1` |
| `run-java-service` | `shell/run_java_service.sh` |
| `sync-branch` | `shell/sync-branch.sh` |
| `versions-check` | `shell/versionsCheck.sh` |

## Notes

## Install AI coding CLIs without administrator rights

Use the interactive current-user installer:

```bash
source ~/.bashrc
ai-clis
```

Or open `bash menu.sh` and type `AI` for the **AI CLI Installer** group:

```bash
cd /c/Agents/my-scripts
bash menu.sh
```

Ubuntu/WSL:

```bash
cd /mnt/c/Agents/my-scripts
bash shell/install_ai_clis.sh
```

PowerShell:

```powershell
& C:\Agents\my-scripts\powershell\install_ai_clis.ps1
```

Supported tools are GitHub Copilot CLI, OpenAI Codex CLI, Claude Code, Gemini CLI, OpenCode, and
Aider. The installer prints each command and asks before running it. On Windows, npm-based tools
install under `%LOCALAPPDATA%\AI-CLI\npm` and that directory is added only to the current user's PATH.
On Ubuntu/Git Bash, npm-based tools install under `$HOME/.local`; official Claude/Copilot install
scripts are also run without `sudo`. Authentication happens later in each tool; no API keys or
tokens are requested or stored by this script.

Existing system-wide or administrator-installed commands are deliberately **not** treated as the
requested installation. The status screen labels them `installed (global)`, and selection installs a
separate copy in the current user's path. User directories are placed first in the user PATH, so the
per-user copy wins in new terminals.

Useful non-interactive options:

```bash
bash shell/install_ai_clis.sh --dry-run
bash shell/install_ai_clis.sh --tool codex
bash shell/install_ai_clis.sh --tool status
```

```powershell
& C:\Agents\my-scripts\powershell\install_ai_clis.ps1 -DryRun
& C:\Agents\my-scripts\powershell\install_ai_clis.ps1 -Tool status
```

Prerequisites are detected and reported: Copilot/Codex/Gemini/OpenCode require npm unless a native
per-user installer is used, while Aider requires Python and installs `pipx` per user. After the user
PATH is changed, open a new terminal before running the installed command.

- Secrets, `.env`, spreadsheets, zips and generated reports are intentionally NOT included. Create your own
  `.env`/`config.*` locally (never commit them).
- Organization details (hosts, org/ticket names, service names) are replaced by placeholders such as
  `https://config.qa.example.com` or `your-org`. Set your own values: shell scripts read `CONFIG_QA_URL`,
  `CONFIG_UAT_URL`, `CONFIG_DEV_URL`; in Python scripts edit the constants at the top of the file.
- Some scripts still contain machine paths (e.g. `C:\scripts`, `C:\credentials`); adjust them for your machine.
- Company-specific scripts (credentials, password rotation, internal systems) are intentionally not included.
