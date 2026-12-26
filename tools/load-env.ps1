# Loads .env from the project root into the current PowerShell process.
# Never prints secret values.
$envFile = Join-Path (Split-Path -Parent $PSScriptRoot) '.env'
if (-not (Test-Path $envFile)) {
    Write-Host "No .env found at $envFile"
    exit 0
}
$loaded = @()
foreach ($line in Get-Content $envFile) {
    $t = $line.Trim()
    if ($t -eq '' -or $t.StartsWith('#')) { continue }
    $eq = $t.IndexOf('=')
    if ($eq -lt 1) { continue }
    $key = $t.Substring(0, $eq).Trim()
    $val = $t.Substring($eq + 1).Trim().Trim('"', "'")
    if ($key -eq 'INSTABOX_API_KEY' -and $val -eq 'ibk_replace_me') { continue }
    [Environment]::SetEnvironmentVariable($key, $val, 'Process')
    $loaded += $key
}
Write-Host ("Loaded env vars: " + ($loaded -join ', '))
