# EXP-002 readiness: inspect the registered WSL distribution's backing drive.
# No profile path, distro name, host name, SID, or registry identifier exported.
param([Parameter(Mandatory=$true)][string]$Distro)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$match = @(
    Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss' -ErrorAction Stop |
        ForEach-Object { Get-ItemProperty -LiteralPath $_.PSPath } |
        Where-Object { $_.DistributionName -ceq $Distro }
)
$drive = $null
$wslVersion = $null
if ($match.Count -eq 1) {
    $wslVersion = $match[0].Version
    # The backing VHD path must be local and drive-qualified. Do not guess otherwise.
    $basePath = [string]$match[0].BasePath
    if ($basePath -match '^(?:\\\\\?\\)?([A-Za-z]:)\\') {
        $drive = $Matches[1].ToUpperInvariant()
    }
}
$nvidiaPath = $null
try { $nvidiaPath = (Get-Command nvidia-smi.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source } catch {}
$profile = 'unknown'
try {
    $scheme = (& powercfg.exe /GETACTIVESCHEME | Out-String)
    if ($LASTEXITCODE -eq 0) {
        if ($scheme -match '381b4222-f694-41f0-9685-ff5bb260df2e') { $profile = 'balanced' }
        elseif ($scheme -match '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c') { $profile = 'high-performance' }
        elseif ($scheme -match 'a1841308-3541-4fab-bc81-f71556f20b4a') { $profile = 'power-saver' }
        else { $profile = 'custom-or-unknown' }
    }
} catch {}
[ordered]@{
    target_match = ($env:COMPUTERNAME -ieq 'MAXIOMEN')
    registered_matches = $match.Count
    wsl_version = $wslVersion
    backing_drive = $drive
    power_profile = $profile
    nvidia_executable = $nvidiaPath
    powershell_version = $PSVersionTable.PSVersion.ToString()
} | ConvertTo-Json -Compress
