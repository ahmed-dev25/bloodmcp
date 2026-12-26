# Packages built Windows binaries into a release zip and appends its SHA-256 to SHA256SUMS.txt.
# Usage: scripts/package-release.ps1 [-Os windows] [-Arch x86_64] [-BinDir dist] [-OutDir release]
param(
    [string]$Os = "windows",
    [string]$Arch = "x86_64",
    [string]$BinDir = "dist",
    [string]$OutDir = "release"
)
$ErrorActionPreference = "Stop"
$artifact = "bloodmcp-$Os-$Arch.zip"
$repoRoot = Split-Path -Parent $PSScriptRoot
$stage = Join-Path ([System.IO.Path]::GetTempPath()) ("bm-rel-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $stage | Out-Null
try {
    foreach ($f in @("bloodmcp.exe", "bloodmcp-fetch.exe")) {
        Copy-Item -Path (Join-Path $BinDir $f) -Destination (Join-Path $stage $f) -Force
    }
    foreach ($f in @("LICENSE", "NOTICE", "README.md")) {
        Copy-Item -Path (Join-Path $repoRoot $f) -Destination (Join-Path $stage $f) -Force
    }
    New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
    $zip = Join-Path $OutDir $artifact
    if (Test-Path $zip) { Remove-Item -Force $zip }
    Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
    $sums = Join-Path $OutDir "SHA256SUMS.txt"
    if (Test-Path $sums) {
        $kept = Get-Content $sums | Where-Object { $_ -notmatch ("  " + [regex]::Escape($artifact) + '$') }
        if ($kept) { Set-Content -Path $sums -Value $kept } else { Set-Content -Path $sums -Value @() }
    }
    Add-Content -Path $sums -Value "$hash  $artifact"
    Write-Host "packaged $zip ($hash)"
} finally {
    Remove-Item -Recurse -Force -Path $stage -ErrorAction SilentlyContinue
}
