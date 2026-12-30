# AlbertIQ Research - EXP-001-T01
# Protocol: 0.1.0-draft; collector: 0.1.0
# Windows PowerShell 5.1+ / PowerShell 7+
# Read-only host inventory. Writes one JSON report; no software installation,
# configuration changes, distro startup, model downloads or inference.
[CmdletBinding()]
param(
    [string]$OutputDirectory = $PSScriptRoot
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$started = [DateTime]::UtcNow
if ([string]::IsNullOrWhiteSpace($OutputDirectory)) { $OutputDirectory = (Get-Location).Path }
if (-not (Test-Path -LiteralPath $OutputDirectory -PathType Container)) {
    throw 'OutputDirectory must already exist.'
}

function Protect-Text {
    param([AllowNull()][string]$Text)
    if ($null -eq $Text) { return $null }
    $Text = $Text.Replace([string][char]0, '')
    if ($env:USERPROFILE) { $Text = $Text -replace [regex]::Escape($env:USERPROFILE), '<USERPROFILE>' }
    return $Text.Trim()
}

function Read-Result {
    param([scriptblock]$Query)
    $t = [DateTime]::UtcNow
    try {
        $value = @(& $Query)
        [ordered]@{ status = 'OK'; timestamp_utc = $t.ToString('o'); data = $value }
    } catch {
        [ordered]@{ status = 'UNAVAILABLE'; timestamp_utc = $t.ToString('o'); data = $null; error = (Protect-Text $_.Exception.Message) }
    }
}

function Invoke-ReadonlyNative {
    param([string]$Name, [string]$Arguments, [int]$TimeoutSeconds = 20)
    $t = [DateTime]::UtcNow
    $result = [ordered]@{
        command = "$Name $Arguments"; timestamp_utc = $t.ToString('o')
        status = 'UNAVAILABLE'; exit_code = $null; stdout = $null; stderr = $null
        duration_ms = $null
    }
    $p = $null
    try {
        $app = Get-Command -Name $Name -CommandType Application -ErrorAction Stop | Select-Object -First 1
        $si = New-Object System.Diagnostics.ProcessStartInfo
        $si.FileName = $app.Source
        $si.Arguments = $Arguments
        $si.UseShellExecute = $false
        $si.CreateNoWindow = $true
        $si.RedirectStandardOutput = $true
        $si.RedirectStandardError = $true
        $p = New-Object System.Diagnostics.Process
        $p.StartInfo = $si
        if (-not $p.Start()) { throw 'Process did not start.' }
        $stdoutTask = $p.StandardOutput.ReadToEndAsync()
        $stderrTask = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
            $result.status = 'TIMEOUT'
            # Only stop the collector-owned query process. Never stop services or distros.
            try { if (-not $p.HasExited) { $p.Kill() } } catch {}
        } else {
            $result.exit_code = $p.ExitCode
            if ($stdoutTask.Wait(2000)) { $result.stdout = Protect-Text $stdoutTask.Result }
            if ($stderrTask.Wait(2000)) { $result.stderr = Protect-Text $stderrTask.Result }
            if ($p.ExitCode -eq 0 -and $stdoutTask.Status -eq 'RanToCompletion' -and $stderrTask.Status -eq 'RanToCompletion') {
                $result.status = 'OK'
            } else {
                $result.status = 'ERROR'
            }
        }
    } catch {
        $result.stderr = Protect-Text $_.Exception.Message
    } finally {
        if ($null -ne $p) { $p.Dispose() }
        $result.duration_ms = [math]::Round(([DateTime]::UtcNow - $t).TotalMilliseconds)
    }
    return $result
}

$report = [ordered]@{
    experiment_id = 'EXP-001-T01'
    protocol_version = '0.1.0-draft'
    collector_version = '0.1.0'
    started_utc = $started.ToString('o')
    expected_node = 'MAXIOMEN'
    actual_node = $env:COMPUTERNAME
    node_matches = ($env:COMPUTERNAME -ieq 'MAXIOMEN')
    powershell_version = $PSVersionTable.PSVersion.ToString()
    scope = 'Windows host inventory only; no WSL distro started; no benchmark'
    measurements = [ordered]@{}
}

$m = $report.measurements
Write-Host '[1/4] Windows, CPU, memory, storage and power...'
$m.os = Read-Result {
    Get-CimInstance Win32_OperatingSystem -OperationTimeoutSec 15 |
        Select-Object Caption, Version, BuildNumber, OSArchitecture, TotalVisibleMemorySize, FreePhysicalMemory
}
$m.system = Read-Result {
    Get-CimInstance Win32_ComputerSystem -OperationTimeoutSec 15 |
        Select-Object Manufacturer, Model, TotalPhysicalMemory, NumberOfLogicalProcessors, HypervisorPresent
}
$m.cpu = Read-Result {
    Get-CimInstance Win32_Processor -OperationTimeoutSec 15 |
        Select-Object Name, Manufacturer, Architecture, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, L2CacheSize, L3CacheSize
}
$m.memory_modules = Read-Result {
    Get-CimInstance Win32_PhysicalMemory -OperationTimeoutSec 15 |
        Select-Object Manufacturer, PartNumber, Capacity, Speed, ConfiguredClockSpeed
}
$m.memory_array = Read-Result {
    Get-CimInstance Win32_PhysicalMemoryArray -OperationTimeoutSec 15 |
        Select-Object MaxCapacity, MaxCapacityEx, MemoryDevices
}
$m.bios = Read-Result {
    Get-CimInstance Win32_BIOS -OperationTimeoutSec 15 |
        Select-Object Manufacturer, SMBIOSBIOSVersion, ReleaseDate
}
$m.physical_disks = Read-Result {
    Get-PhysicalDisk | Select-Object FriendlyName, MediaType, BusType, Size, HealthStatus
}
$m.volumes = Read-Result {
    Get-Volume | Select-Object DriveLetter, FileSystemType, DriveType, Size, SizeRemaining, HealthStatus
}
$m.battery = Read-Result {
    Get-CimInstance Win32_Battery -OperationTimeoutSec 15 |
        Select-Object BatteryStatus, EstimatedChargeRemaining, Status
}
$m.ac_power = Read-Result {
    Add-Type -AssemblyName System.Windows.Forms
    $power = [System.Windows.Forms.SystemInformation]::PowerStatus
    [ordered]@{
        power_line_status = $power.PowerLineStatus.ToString()
        battery_charge_status = $power.BatteryChargeStatus.ToString()
    }
}
$m.power_scheme = Invoke-ReadonlyNative 'powercfg.exe' '/GETACTIVESCHEME'

Write-Host '[2/4] NVIDIA hardware and availability...'
$m.gpu_windows = Read-Result {
    Get-CimInstance Win32_VideoController -OperationTimeoutSec 15 |
        Select-Object Name, DriverVersion, VideoProcessor, Status
}
$m.nvidia_version = Invoke-ReadonlyNative 'nvidia-smi.exe' '--version'
# Query only relevant fields. Do not include GPU UUID, serial or other identifiers.
$m.nvidia_core = Invoke-ReadonlyNative 'nvidia-smi.exe' '--query-gpu=index,name,driver_version,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv,noheader,nounits'
$m.nvidia_compute_capability = Invoke-ReadonlyNative 'nvidia-smi.exe' '--query-gpu=index,compute_cap --format=csv,noheader,nounits'
$m.nvidia_power = Invoke-ReadonlyNative 'nvidia-smi.exe' '--query-gpu=index,power.draw,power.limit --format=csv,noheader,nounits'
$m.nvidia_clocks = Invoke-ReadonlyNative 'nvidia-smi.exe' '--query-gpu=index,clocks.gr,clocks.mem --format=csv,noheader,nounits'
Write-Host '[3/4] WSL and installed tooling (no guest launch)...'
$m.wsl_version = Invoke-ReadonlyNative 'wsl.exe' '--version'
$m.wsl_status = Invoke-ReadonlyNative 'wsl.exe' '--status'
$m.wsl_distributions = Invoke-ReadonlyNative 'wsl.exe' '--list --verbose'
$m.wsl_configuration = Read-Result {
    # Read only resource limit entries; never write the configuration.
    $config = Join-Path $env:USERPROFILE '.wslconfig'
    if (Test-Path -LiteralPath $config -PathType Leaf) {
        $inWsl2 = $false
        $limits = [ordered]@{}
        foreach ($line in Get-Content -LiteralPath $config) {
            if ($line -match '^\s*\[([^\]]+)\]') { $inWsl2 = ($Matches[1] -ieq 'wsl2'); continue }
            if ($inWsl2 -and $line -match '^\s*(memory|processors|swap)\s*=\s*([^#;]+)') {
                $limits[$Matches[1].ToLowerInvariant()] = $Matches[2].Trim()
            }
        }
        [ordered]@{ present = $true; configured_limits = $limits; effective_limits = $null }
    } else {
        [ordered]@{ present = $false; configured_limits = $null; effective_limits = $null }
    }
}
$m.nvcc = Invoke-ReadonlyNative 'nvcc.exe' '--version'
$m.docker = Invoke-ReadonlyNative 'docker.exe' '--version'
$m.docker_compose = Invoke-ReadonlyNative 'docker.exe' 'compose version'
$m.available_programs = Read-Result {
    foreach ($program in @('ollama.exe','llama-cli.exe','llama-bench.exe','llama-server.exe','git.exe','cmake.exe')) {
        [ordered]@{ name = $program; found_on_path = [bool](Get-Command $program -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1) }
    }
}
$m.guest_inventory = [ordered]@{ status = 'NOT_RUN'; reason = 'Guest inventory must be collected separately in an existing, explicitly approved Linux distro. No guest was launched.' }

Write-Host '[4/4] Writing JSON report...'
$report.completed_utc = [DateTime]::UtcNow.ToString('o')
$report.duration_seconds = [math]::Round(([DateTime]::UtcNow - $started).TotalSeconds, 3)
$report.units = [ordered]@{
    os_memory = 'KiB'; physical_memory_and_disk = 'bytes'; cpu_cache = 'KiB'
    cpu_clock = 'MHz'; nvidia_core = 'MiB, percent, Celsius'; nvidia_power = 'W'; nvidia_clocks = 'MHz'
}
$report.notes = @(
    'Observed snapshot only; cannot establish CUDA execution or peak resource consumption.',
    'Missing metrics are not zero. WSL configured limits are not verified effective limits.',
    'NVIDIA queries omit GPU serials, UUIDs and process lists. Review report before sharing.',
    'Artifact freeze, guest inventory, compatibility smoke test and benchmarks remain pending.'
)
$report.overall_status = 'HOST_INVENTORY_COLLECTED_T01_INCOMPLETE'
$stamp = $started.ToString('yyyyMMddTHHmmssfffZ')
$outFile = Join-Path $OutputDirectory "EXP-001_T01_MAXIOMEN_$stamp.json"
if (Test-Path -LiteralPath $outFile) { throw 'Output already exists; refusing to overwrite.' }
$report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $outFile -Encoding UTF8
Write-Host "Report written: $outFile"
Write-Host 'Review the JSON before sharing. T01 is not complete until guest inventory and runtime/model validation are done.'
