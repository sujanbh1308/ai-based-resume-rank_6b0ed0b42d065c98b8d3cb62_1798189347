# Local setup for Windows development and testing.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

Push-Location frontend
npm.cmd ci
Pop-Location

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}

Write-Host "Local setup complete."
Write-Host "Set JWT_SECRET and AWS values in .env before deployment."
