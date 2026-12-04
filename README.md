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
`requirements*.txt`. Aliases are saved in `~/.my_scripts_aliases` (loaded from `~/.bashrc`; run `source ~/.bashrc`).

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

## Aliases
`gitacct` is a function (not an alias), loaded by `aliases.sh`: run it inside a repo to switch between your
personal and organization GitHub account.

| Alias | Script |
|---|---|
| `analyze` | `shell/analyze.sh` |
| `devpilot` | `shell/devpilot.sh` |
| `git-account` | `shell/git_account.sh` |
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
- Secrets, `.env`, spreadsheets, zips and generated reports are intentionally NOT included. Create your own
  `.env`/`config.*` locally (never commit them).
- Organization details (hosts, org/ticket names, service names) are replaced by placeholders such as
  `https://config.qa.example.com` or `your-org`. Set your own values: shell scripts read `CONFIG_QA_URL`,
  `CONFIG_UAT_URL`, `CONFIG_DEV_URL`; in Python scripts edit the constants at the top of the file.
- Some scripts still contain machine paths (e.g. `C:\scripts`, `C:\credentials`); adjust them for your machine.
- Company-specific scripts (credentials, password rotation, internal systems) are intentionally not included.
