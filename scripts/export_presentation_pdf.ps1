param(
    [Parameter(Mandatory = $true)]
    [string]$InputPptx,

    [Parameter(Mandatory = $true)]
    [string]$OutputPdf,

    [switch]$Overwrite
)

$ErrorActionPreference = "Stop"
$inputPath = [System.IO.Path]::GetFullPath($InputPptx)
$outputPath = [System.IO.Path]::GetFullPath($OutputPdf)

if (-not (Test-Path -LiteralPath $inputPath -PathType Leaf)) {
    throw "PowerPoint input does not exist: $inputPath"
}
if ([System.IO.Path]::GetExtension($inputPath) -ne ".pptx") {
    throw "Input must be a .pptx file: $inputPath"
}
if ((Test-Path -LiteralPath $outputPath) -and -not $Overwrite) {
    throw "PDF already exists; pass -Overwrite to replace it: $outputPath"
}

$outputDirectory = [System.IO.Path]::GetDirectoryName($outputPath)
if (-not (Test-Path -LiteralPath $outputDirectory -PathType Container)) {
    New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
}

$powerPoint = $null
$presentation = $null
try {
    $powerPoint = New-Object -ComObject PowerPoint.Application
    $presentation = $powerPoint.Presentations.Open($inputPath, -1, 0, 0)
    $presentation.SaveAs($outputPath, 32)
}
finally {
    if ($null -ne $presentation) {
        $presentation.Close()
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($presentation)
    }
    if ($null -ne $powerPoint) {
        $powerPoint.Quit()
        [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($powerPoint)
    }
}

if (-not (Test-Path -LiteralPath $outputPath -PathType Leaf)) {
    throw "PowerPoint did not create the requested PDF: $outputPath"
}
if ((Get-Item -LiteralPath $outputPath).Length -eq 0) {
    throw "PowerPoint created an empty PDF: $outputPath"
}

$checklistPath = Join-Path $outputDirectory "submission_checklist.md"
if (Test-Path -LiteralPath $checklistPath -PathType Leaf) {
    $checklist = [System.IO.File]::ReadAllText($checklistPath)
    $checklist = $checklist.Replace(
        "- [ ] Matching presentation PDF:",
        "- [x] Matching presentation PDF:"
    )
    [System.IO.File]::WriteAllText(
        $checklistPath,
        $checklist,
        [System.Text.UTF8Encoding]::new($false)
    )
}
Write-Output "Exported $inputPath to $outputPath"
