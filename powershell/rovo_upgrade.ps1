# Purpose: Checks or upgrades Rovo from a local signed MSI; upgrade changes app files.
# How to run: PowerShell: pwsh -NoProfile -File $SCRIPTS_HOME/powershell/rovo_upgrade.ps1 -CheckOnly
# Alias (add to ~/.bashrc, see aliases.sh): alias rovo-upgrade='pwsh -NoProfile -File "$SCRIPTS_HOME/powershell/rovo_upgrade.ps1"'
# Review the target and requested changes before running.
[CmdletBinding()]
param(
    [string]$MsiPath,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$root = Join-Path $env:LOCALAPPDATA 'Rovo'
$current = Join-Path $root 'Rovo'
$exe = Join-Path $current 'Rovo.exe'
$upgradeCode = '{E31DB19C-FBF5-50D2-B934-36882BF199FF}'

function Assert-AtlassianSignature([string]$Path) {
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.Subject -notmatch '(^|, )O="Atlassian US, Inc\."(,|$)') {
        throw "Expected a valid Atlassian signature: $Path"
    }
}

function Get-RovoPackage([string]$Path) {
    Assert-AtlassianSignature $Path
    $installer = $null
    $database = $null
    $view = $null
    try {
        $installer = New-Object -ComObject WindowsInstaller.Installer
        $database = $installer.OpenDatabase($Path, 0)
        $view = $database.OpenView('SELECT `Property`, `Value` FROM `Property`')
        $view.Execute()
        $properties = @{}
        while ($null -ne ($record = $view.Fetch())) {
            $properties[$record.StringData(1)] = $record.StringData(2)
        }
        if ($properties.ProductName -ne 'Rovo' -or $properties.UpgradeCode -ne $upgradeCode) {
            throw "Not the expected Rovo Windows package: $Path"
        }
        [pscustomobject]@{ Path = $Path; Version = [version]$properties.ProductVersion }
    } finally {
        foreach ($com in @($view, $database, $installer)) {
            if ($null -ne $com) {
                [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($com)
            }
        }
    }
}

function Stop-InstalledRovo {
    $processes = @(Get-Process -Name Rovo -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $exe })
    foreach ($process in $processes) {
        if ($process.MainWindowHandle -ne 0) { [void]$process.CloseMainWindow() }
    }
    if ($processes.Count -gt 0) { Start-Sleep -Seconds 5 }
    Get-Process -Name Rovo -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -eq $exe } |
        ForEach-Object { Stop-Process -Id $_.Id -ErrorAction Stop }
    Start-Sleep -Seconds 2
    if (@(Get-Process -Name Rovo -ErrorAction SilentlyContinue |
            Where-Object { $_.Path -eq $exe }).Count -gt 0) {
        throw 'Rovo is still running; cannot replace application files.'
    }
}

if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
    throw "Per-user Rovo executable not found: $exe"
}
Assert-AtlassianSignature $exe
$installedVersion = [version](Get-Item -LiteralPath $exe).VersionInfo.ProductVersion
if ($MsiPath) {
    $packages = @(Get-RovoPackage (Resolve-Path -LiteralPath $MsiPath).ProviderPath)
} else {
    $candidates = @()
    $updateDirectory = Join-Path $env:TEMP 'rovo-updates'
    if (Test-Path -LiteralPath $updateDirectory -PathType Container) {
        $candidates += Get-ChildItem -LiteralPath $updateDirectory -Filter 'Rovo*.msi' -File
    }
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    if (Test-Path -LiteralPath $downloads -PathType Container) {
        $candidates += Get-ChildItem -LiteralPath $downloads -Filter 'Rovo*.msi' -File
    }
    if ($candidates.Count -eq 0) {
        throw 'No Rovo MSI found. Let Rovo download its update, or supply -MsiPath with an official downloaded MSI.'
    }
    $packages = @($candidates | ForEach-Object { Get-RovoPackage $_.FullName })
}
$package = $packages | Sort-Object Version -Descending | Select-Object -First 1
Write-Output "Installed: $installedVersion; newest supplied/downloaded MSI: $($package.Version)"
if ($package.Version -lt $installedVersion) {
    throw 'Only an older MSI is available. Download the new update first; downgrade refused.'
}
if ($package.Version -eq $installedVersion -and -not $CheckOnly) {
    Write-Output 'Already at this package version. No changes made. This command does not check the internet for releases.'
    return
}

$id = [guid]::NewGuid().ToString('N')
$stage = Join-Path $env:TEMP "rovo-manual-upgrade-$id"
$ready = Join-Path $root "Rovo-ready-$id"
$backup = Join-Path $root "Rovo-$installedVersion-backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')-$id"
$log = Join-Path $env:TEMP "rovo-manual-upgrade-$id.log"
$lock = $null
try {
    $lock = [IO.File]::Open((Join-Path $root '.upgrade.lock'),
        [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::Write, [IO.FileShare]::None)
    if ([version](Get-Item -LiteralPath $exe).VersionInfo.ProductVersion -ne $installedVersion) {
        throw 'Installed version changed during preparation; retry.'
    }
    $extraction = Start-Process -FilePath "$env:SystemRoot\System32\msiexec.exe" -ArgumentList @(
        '/a', ('"' + $package.Path + '"'), '/qn',
        ('TARGETDIR="' + $stage + '"'), '/L*v', ('"' + $log + '"')
    ) -Wait -PassThru
    if ($extraction.ExitCode -ne 0) {
        throw "MSI extraction failed with exit code $($extraction.ExitCode). Existing app untouched."
    }
    $payload = @(Get-ChildItem -LiteralPath $stage -Filter Rovo.exe -File -Recurse)
    if ($payload.Count -ne 1) { throw 'Expected exactly one extracted Rovo.exe.' }
    Assert-AtlassianSignature $payload[0].FullName
    if ([version]$payload[0].VersionInfo.ProductVersion -ne $package.Version) {
        throw 'Extracted executable version does not match the MSI.'
    }
    $source = $payload[0].DirectoryName
    Copy-Item -LiteralPath $source -Destination $ready -Recurse
    $sourceFiles = @(Get-ChildItem -LiteralPath $source -File -Recurse)
    if ($sourceFiles.Count -ne @(Get-ChildItem -LiteralPath $ready -File -Recurse).Count) {
        throw 'Prepared application file count mismatch.'
    }
    foreach ($file in $sourceFiles) {
        $relative = $file.FullName.Substring($source.Length + 1)
        $destination = Join-Path $ready $relative
        if ((Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ne
            (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash) {
            throw "Prepared file hash mismatch: $relative"
        }
    }
    Write-Output "Verified Atlassian signatures and $($sourceFiles.Count) copied application files."
    if ($CheckOnly) {
        Write-Output 'Check passed. Existing app was not closed or replaced.'
        return
    }
    Stop-InstalledRovo
    Move-Item -LiteralPath $current -Destination $backup
    try {
        Move-Item -LiteralPath $ready -Destination $current
        Assert-AtlassianSignature $exe
        if ([version](Get-Item -LiteralPath $exe).VersionInfo.ProductVersion -ne $package.Version) {
            throw 'Installed executable version mismatch.'
        }
        $null = Start-Process -FilePath $exe -WorkingDirectory $current -PassThru
        $window = @()
        for ($attempt = 0; $attempt -lt 30; $attempt++) {
            Start-Sleep -Seconds 1
            $window = @(Get-Process -Name Rovo -ErrorAction SilentlyContinue |
                Where-Object { $_.Path -eq $exe -and $_.MainWindowHandle -ne 0 -and $_.Responding })
            if ($window.Count -gt 0) { break }
        }
        if ($window.Count -eq 0) { throw 'Updated Rovo did not open a responding window within 30 seconds.' }
    } catch {
        $failure = $_
        Stop-InstalledRovo
        if (Test-Path -LiteralPath $current) {
            $failed = Join-Path $root "Rovo-failed-$id"
            Move-Item -LiteralPath $current -Destination $failed
            Write-Warning "Failed update retained at: $failed"
        }
        Move-Item -LiteralPath $backup -Destination $current
        Write-Warning 'Original application restored. Relaunch Rovo normally.'
        throw $failure
    }
    Write-Output "Upgraded to $($package.Version); application window is responding."
    Write-Output "Backup: $backup"
    Write-Output 'Roaming\Rovo settings and conversations were not modified by this script.'
} finally {
    foreach ($temporaryPath in @($stage, $ready, $log)) {
        if (Test-Path -LiteralPath $temporaryPath) {
            try { Remove-Item -LiteralPath $temporaryPath -Recurse -Force }
            catch { Write-Warning "Temporary cleanup failed for ${temporaryPath}: $($_.Exception.Message)" }
        }
    }
    if ($null -ne $lock) { $lock.Dispose() }
}
