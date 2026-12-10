param(
    [Parameter(Mandatory=$true)][string]$RunDirectory,
    [Parameter(Mandatory=$true)][string]$LogDirectory,
    [int]$PerClass = 32,
    [int]$BatchSize = 16,
    [int]$Threads = 2
)

$ErrorActionPreference = 'Stop'
if ($PerClass -lt 0) { throw 'PerClass must be nonnegative; 0 selects the full cohort.' }
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$trainer = Join-Path $root 'scripts\cnn.py'
if (Test-Path -LiteralPath $LogDirectory) {
    throw "Pilot log directory already exists: $LogDirectory"
}
New-Item -ItemType Directory -Path $LogDirectory | Out-Null
$env:OMP_NUM_THREADS = "$Threads"
$env:MKL_NUM_THREADS = "$Threads"
$env:OPENBLAS_NUM_THREADS = "$Threads"
$stdout = Join-Path $LogDirectory 'stdout.txt'
$stderr = Join-Path $LogDirectory 'stderr.txt'
$arguments = @("`"$trainer`"", 'train', '--condition', 'B', '--out',
               "`"$RunDirectory`"", '--epochs', '1', '--batch-size', "$BatchSize")
if ($PerClass -gt 0) { $arguments += @('--limit-per-class', "$PerClass") }
$clock = [Diagnostics.Stopwatch]::StartNew()
$process = Start-Process -FilePath $python -ArgumentList $arguments -PassThru `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr -NoNewWindow
$null = $process.Handle
$maxWorkingSet = [long]0
do {
    $tree = @(Get-CimInstance Win32_Process | Where-Object {
        $_.ProcessId -eq $process.Id -or $_.ParentProcessId -eq $process.Id
    })
    $bytes = [long]0
    foreach ($item in $tree) { $bytes += [long]$item.WorkingSetSize }
    if ($bytes -gt $maxWorkingSet) { $maxWorkingSet = $bytes }
    Start-Sleep -Milliseconds 500
    $process.Refresh()
} while (-not $process.HasExited)
$process.WaitForExit()
$clock.Stop()
if ($null -eq $process.ExitCode) {
    throw 'Unable to retrieve the pilot process exit code.'
}
$result = @{
    exit_code = $process.ExitCode
    elapsed_seconds = $clock.Elapsed.TotalSeconds
    sampled_peak_working_set_bytes = $maxWorkingSet
    sampling_interval_ms = 500
    processes_measured = 'launcher and direct child, combined working set'
    per_class = $PerClass
    batch_size = $BatchSize
    threads = $Threads
    stdout = $stdout
    stderr = $stderr
}
$result | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $LogDirectory 'measurement.json')
Get-Content $stdout
if ((Get-Item $stderr).Length -gt 0) { Get-Content $stderr }
$result | ConvertTo-Json
if ($process.ExitCode -ne 0) { exit $process.ExitCode }
