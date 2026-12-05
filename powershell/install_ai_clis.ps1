# Purpose: Install AI coding CLIs into the current Windows user's profile without administrator rights.
# How to run: pwsh -NoProfile -File .\powershell\install_ai_clis.ps1
# Usage: Add -DryRun, -Tool codex, or -Tool status.
[CmdletBinding()]
param(
    [ValidateSet('copilot', 'codex', 'claude', 'gemini', 'opencode', 'aider', 'all', 'status')]
    [string]$Tool,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$script = Join-Path $root 'python\install_ai_clis.py'
$python = Get-Command python, py -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $python) {
    throw 'Python 3 is required. Install Python from python.org as the current user, then retry.'
}

$arguments = @($script)
if ($Tool) { $arguments += @('--tool', $Tool) }
if ($DryRun) { $arguments += '--dry-run' }
& $python.Source @arguments
exit $LASTEXITCODE
