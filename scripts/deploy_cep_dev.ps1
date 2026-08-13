param(
    [string]$Destination = (Join-Path $env:APPDATA "Adobe\CEP\extensions\EffectPalette"),
    [switch]$RestartPremiere
)

$ErrorActionPreference = "Stop"
$SourceRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DestinationRoot = [System.IO.Path]::GetFullPath($Destination).TrimEnd('\')
$SourceCanonical = [System.IO.Path]::GetFullPath($SourceRoot).TrimEnd('\')

function Write-Step([string]$Message) {
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Copy-DevFile([string]$RelativePath) {
    $source = Join-Path $SourceRoot $RelativePath
    $target = Join-Path $DestinationRoot $RelativePath
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Required CEP file not found: $source"
    }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath $source -Destination $target -Force
}

function Copy-DevDirectory([string]$RelativePath) {
    $source = Join-Path $SourceRoot $RelativePath
    $target = Join-Path $DestinationRoot $RelativePath
    if (-not (Test-Path -LiteralPath $source -PathType Container)) {
        throw "Required CEP directory not found: $source"
    }
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Get-ChildItem -LiteralPath $source -File -Recurse | ForEach-Object {
        $relative = $_.FullName.Substring($source.Length).TrimStart('\')
        $fileTarget = Join-Path $target $relative
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $fileTarget) | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $fileTarget -Force
    }
}

if ([String]::Equals($SourceCanonical, $DestinationRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw @"
The repository is already inside the CEP installation directory:
$SourceCanonical

Move or clone the repository to a normal development folder first, then run this script there.
"@
}

$premiere = Get-Process -Name "Adobe Premiere Pro" -ErrorAction SilentlyContinue
if ($premiere) {
    throw "Close Adobe Premiere Pro before deploying the CEP development build."
}

Write-Step "Deploying CEP bridge from $SourceCanonical"
New-Item -ItemType Directory -Force -Path $DestinationRoot | Out-Null

# Only files loaded by CEP are deployed. Python source, Git metadata, tests,
# packaging files, user settings and generated data stay outside this copy.
foreach ($file in @("bridge.js", "index.html", "worker.html")) {
    Copy-DevFile $file
}
foreach ($directory in @("CSXS", "lib", "scripts")) {
    Copy-DevDirectory $directory
}

# Seed templates only when absent; never overwrite user/runtime data.
$dataTarget = Join-Path $DestinationRoot "data"
New-Item -ItemType Directory -Force -Path $dataTarget | Out-Null
foreach ($template in @("generic_item_templates.json", "generic_item_templates.example.json")) {
    $source = Join-Path $SourceRoot "data\$template"
    $target = Join-Path $dataTarget $template
    if ((Test-Path -LiteralPath $source) -and -not (Test-Path -LiteralPath $target)) {
        Copy-Item -LiteralPath $source -Destination $target
    }
}

Write-Step "CEP development build deployed to $DestinationRoot"
Write-Host "User settings and generated data were preserved." -ForegroundColor Green

if ($RestartPremiere) {
    $premierePath = Get-ChildItem "C:\Program Files\Adobe" -Filter "Adobe Premiere Pro.exe" -File -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1
    if ($premierePath) {
        Start-Process -FilePath $premierePath.FullName
    } else {
        Write-Warning "Premiere executable was not found automatically. Start it manually."
    }
}
