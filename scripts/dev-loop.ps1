# Local -> InstaBox sandbox -> compile/test loop.
# Requires: npm i -g instabox, and INSTABOX_API_KEY in .env (or user env var).
param(
    [string]$Sandbox = 'blood-dev',
    [string]$Remote = '/data/bloodmcp',
    [string]$Command = 'blood check && blood test'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $root 'tools\load-env.ps1')

if (-not $env:INSTABOX_API_KEY) { throw "INSTABOX_API_KEY is not set. Put it in $root\.env" }
if (-not (Get-Command instabox -ErrorAction SilentlyContinue)) { throw 'instabox CLI not found: npm i -g instabox' }

instabox push $Sandbox $root $Remote --all
instabox exec $Sandbox -- "cd $Remote && $Command"
