# Guard against committing secrets or local tracking docs to the public repo.
# Usage: powershell -File tools/check-public.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$files = @(git -C $root diff --cached --name-only --diff-filter=ACMR)
if ($files.Count -eq 0) { exit 0 }

$forbiddenPath = '(?i)(^|/)((\.local/)|(notes/)|(tracking/)|(devlog/)|(implementation/))|(\.env($|\.(?!example)))|((local|private|draft|scratch)\.md$)'
$forbiddenContent = '(?i)ibk_[A-Za-z0-9_-]{10,}|INSTABOX_API_KEY[ \t]*=[ \t]*\S+'
$placeholders = 'ibk_replace_me|ibk_your_key_here|ibk_\.\.\.'
$bad = @()

foreach ($f in $files) {
    if ($f -match $forbiddenPath) { $bad += "PATH  $f"; continue }
    $full = Join-Path $root $f
    if (-not (Test-Path $full)) { continue }
    $text = Get-Content $full -Raw -ErrorAction SilentlyContinue
    if ($text) {
        $clean = $text -replace $placeholders, ''
        if ($clean -match $forbiddenContent) { $bad += "SECRET $f" }
    }
}

if ($bad.Count -gt 0) {
    Write-Error ("Refusing commit - remove these from staging:`n" + ($bad -join "`n"))
    exit 1
}
Write-Host "Public-repo guard: OK ($($files.Count) staged files)"
exit 0
