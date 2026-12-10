param(
    [Parameter(Mandatory=$true)][string]$OutputRoot,
    [Parameter(Mandatory=$true)][string]$MaskInventory,
    [switch]$Resume
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root '.venv\Scripts\python.exe'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'
if ((Test-Path -LiteralPath $OutputRoot) -and -not $Resume) {
    throw "Output root exists: $OutputRoot"
}
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null
$logs = Join-Path $OutputRoot 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
foreach ($seed in @(365, 366, 367)) {
    foreach ($condition in @('B', 'C50', 'C100')) {
        $name = "${condition}_seed${seed}"
        $out = Join-Path $OutputRoot $name
        $arguments = @('scripts\cnn.py', 'train', '--condition', $condition,
                       '--mask-inventory', $MaskInventory, '--out', $out, '--epochs', '4',
                       '--batch-size', '16', '--learning-rate', '0.0001',
                       '--seed', "$seed", '--background-seed', "$($seed + 1000)")
        if (Test-Path -LiteralPath $out) {
            if (-not $Resume) { throw "Run already exists: $out" }
            $arguments += '--resume'
        }
        Write-Output "START $name $(Get-Date -Format o)"
        & $python @arguments 2>&1 | Tee-Object -FilePath (Join-Path $logs "$name.txt") -Append
        if ($LASTEXITCODE -ne 0) { throw "$name training failed with exit code $LASTEXITCODE" }
        $predictions = Join-Path $out 'validation_predictions.csv'
        if (-not (Test-Path -LiteralPath $predictions)) {
            & $python 'scripts\cnn.py' 'predict' '--checkpoint' (Join-Path $out 'best.pt') `
                '--split' 'validation' '--batch-size' '16' '--output' $predictions
            if ($LASTEXITCODE -ne 0) { throw "$name prediction failed with exit code $LASTEXITCODE" }
        }
        Write-Output "FINISH $name $(Get-Date -Format o)"
    }
}
& $python 'scripts\verify_final.py' '--root' $OutputRoot
if ($LASTEXITCODE -ne 0) { throw "Final verification failed with exit code $LASTEXITCODE" }
