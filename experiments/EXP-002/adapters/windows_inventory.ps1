# EXP-002 Phase B, allowlisted read-only CIM subset of EXP-001 T01.
# Not invoked by the development fixture tests.
param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('cpu','memory','available','os','storage')]
    [string]$Query,
    [ValidatePattern('^[A-Za-z]:$')]
    [string]$Drive = 'C:'
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
switch ($Query) {
    'cpu' {
        $result = @{ rows = @(Get-CimInstance Win32_Processor -OperationTimeoutSec 10 |
            Select-Object Architecture, NumberOfCores, NumberOfLogicalProcessors) }
    }
    'memory' {
        $result = @{ rows = @(Get-CimInstance Win32_PhysicalMemory -OperationTimeoutSec 10 |
            Select-Object Capacity) }
    }
    'available' {
        $data = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory -OperationTimeoutSec 10
        $result = @{ AvailableBytes = $data.AvailableBytes }
    }
    'os' {
        $data = Get-CimInstance Win32_OperatingSystem -OperationTimeoutSec 10
        $result = @{ family = 'Windows'; Version = $data.Version }
    }
    'storage' {
        $data = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$Drive' AND DriveType=3" -OperationTimeoutSec 10
        if ($null -eq $data) { throw 'Selected fixed volume unavailable' }
        $result = @{ Size = $data.Size; FreeSpace = $data.FreeSpace }
    }
}
$result | ConvertTo-Json -Depth 5 -Compress
