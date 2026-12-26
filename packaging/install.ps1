# bloodmcp installer for Windows.
#
#   irm https://github.com/ahmed-dev25/bloodmcp/releases/latest/download/install.ps1 | iex
#
# Parameters (when run as a file):
#   -Version <latest|X.Y.Z>   release version (default: latest)
#   -BaseUrl <url>            download base URL (default: GitHub releases)
#   -InstallDir <dir>         install directory (default: %LOCALAPPDATA%\bloodmcp\bin)
#   -NoPath                   do not add the install directory to the user PATH
param(
    [string]$Version = "latest",
    [string]$BaseUrl = "",
    [string]$InstallDir = "",
    [switch]$NoPath
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

if (-not $PSBoundParameters.ContainsKey("Version") -and $env:BLOODMCP_VERSION) { $Version = $env:BLOODMCP_VERSION }
if (-not $PSBoundParameters.ContainsKey("BaseUrl") -and $env:BLOODMCP_BASE_URL) { $BaseUrl = $env:BLOODMCP_BASE_URL }
if (-not $PSBoundParameters.ContainsKey("InstallDir") -and $env:BLOODMCP_INSTALL_DIR) { $InstallDir = $env:BLOODMCP_INSTALL_DIR }

$arch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
if ($arch -ne [System.Runtime.InteropServices.Architecture]::X64) {
    throw "bloodmcp: unsupported Windows architecture: $arch (x64 only)"
}

if (-not $BaseUrl) {
    if ($Version -eq "latest") {
        $BaseUrl = "https://github.com/ahmed-dev25/bloodmcp/releases/latest/download"
    } else {
        $BaseUrl = "https://github.com/ahmed-dev25/bloodmcp/releases/download/v$Version"
    }
}
$BaseUrl = $BaseUrl.TrimEnd("/")
$artifact = "bloodmcp-windows-x86_64.zip"
if (-not $InstallDir) {
    if ($env:LOCALAPPDATA) { $InstallDir = Join-Path $env:LOCALAPPDATA "bloodmcp\bin" }
    else { $InstallDir = Join-Path $HOME ".bloodmcp\bin" }
}

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("bloodmcp-install-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
try {
    Write-Host "Downloading $artifact from $BaseUrl ..."
    Invoke-WebRequest -Uri "$BaseUrl/$artifact" -OutFile (Join-Path $tmp $artifact)
    Invoke-WebRequest -Uri "$BaseUrl/SHA256SUMS.txt" -OutFile (Join-Path $tmp "SHA256SUMS.txt")

    $expected = $null
    foreach ($line in Get-Content (Join-Path $tmp "SHA256SUMS.txt")) {
        $parts = $line -split '\s+'
        if ($parts.Length -ge 2 -and $parts[1] -eq $artifact) { $expected = $parts[0].ToLower() }
    }
    if (-not $expected) { throw "bloodmcp: $artifact not listed in SHA256SUMS.txt" }
    $actual = (Get-FileHash (Join-Path $tmp $artifact) -Algorithm SHA256).Hash.ToLower()
    if ($expected -ne $actual) {
        throw "bloodmcp: checksum mismatch for $artifact (expected $expected, got $actual)"
    }

    $extract = Join-Path $tmp "extract"
    Expand-Archive -Path (Join-Path $tmp $artifact) -DestinationPath $extract -Force
    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    foreach ($f in @("bloodmcp.exe", "bloodmcp-fetch.exe", "LICENSE", "NOTICE", "README.md")) {
        $src = Join-Path $extract $f
        if (Test-Path $src) { Copy-Item -Path $src -Destination (Join-Path $InstallDir $f) -Force }
    }
    Write-Host "Installed bloodmcp and bloodmcp-fetch to $InstallDir"

    if (-not $NoPath) {
        $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
        if (-not $userPath) { $userPath = "" }
        $entries = $userPath -split ';' | Where-Object { $_ -ne "" }
        if ($entries -notcontains $InstallDir) {
            $newPath = if ($userPath) { "$userPath;$InstallDir" } else { $InstallDir }
            [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
            Write-Host "Added $InstallDir to your user PATH (open a new terminal to pick it up)."
        }
        if (($env:Path -split ';') -notcontains $InstallDir) { $env:Path = "$env:Path;$InstallDir" }
    }

    Write-Host ""
    Write-Host "Next steps:"
    Write-Host "  bloodmcp doctor     # verify all six servers start"
    Write-Host "  bloodmcp migrate    # rewrite existing MCP client configs (backup kept; 'bloodmcp restore' undoes)"
} finally {
    Remove-Item -Recurse -Force -Path $tmp -ErrorAction SilentlyContinue
}
