<#
.SYNOPSIS
  One-time local PostgreSQL 17 setup for Studio Connector (Windows, no Docker).

  Use when the postgres superuser password is unknown. Run ONCE from an
  Administrator PowerShell in the repo root:

      powershell -ExecutionPolicy Bypass -File scripts\setup-postgres.ps1

  What it does:
    1. Backs up pg_hba.conf, then temporarily allows passwordless ("trust")
       logins from 127.0.0.1 / ::1 only, and restarts the service.
    2. Creates the app role "studio" (random password, NOT a superuser) owning
       the databases "studio" and "studio_test". The connection strings are
       written only to the git-ignored .env file; the password is never printed.
    3. Lets you set a new postgres superuser password at a hidden prompt.
    4. ALWAYS restores the original pg_hba.conf (scram-sha-256) and restarts,
       even if a step above fails.
#>
$ErrorActionPreference = 'Stop'

$Service = 'postgresql-x64-17'
$PgBin   = 'C:\Program Files\PostgreSQL\17\bin'
$Data    = 'C:\Program Files\PostgreSQL\17\data'
$Hba     = Join-Path $Data 'pg_hba.conf'
$Backup  = Join-Path $Data 'pg_hba.conf.studio-backup'
$Repo    = Split-Path -Parent $PSScriptRoot
$Python  = Join-Path $Repo 'server\.venv\Scripts\python.exe'
$Helper  = Join-Path $PSScriptRoot 'create_app_db.py'

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
           ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { throw 'Run this from an Administrator PowerShell.' }
if (-not (Test-Path $Python)) { throw "Missing $Python. Run 'uv sync' in server\ first." }
if (Test-Path $Backup) {
    throw "Found $Backup from an earlier interrupted run. Check it, copy it back over pg_hba.conf, delete it, restart $Service, then re-run."
}

Write-Host '1/4  Backing up pg_hba.conf and enabling localhost-only trust...' -ForegroundColor Cyan
Copy-Item $Hba $Backup
try {
    @(
        '# TEMPORARY (scripts/setup-postgres.ps1): localhost-only trust. Restored automatically.',
        'host    all    all    127.0.0.1/32    trust',
        'host    all    all    ::1/128         trust'
    ) | Set-Content -Path $Hba -Encoding ascii
    Restart-Service $Service
    Start-Sleep -Seconds 3

    Write-Host '2/4  Creating app role "studio" and databases studio, studio_test...' -ForegroundColor Cyan
    & $Python -I $Helper --psql (Join-Path $PgBin 'psql.exe') --env-file (Join-Path $Repo '.env') --env-example (Join-Path $Repo '.env.example')
    if ($LASTEXITCODE -ne 0) { throw 'create_app_db.py failed (see message above).' }

    Write-Host '3/4  Set a NEW password for the postgres superuser (input is hidden; asked twice):' -ForegroundColor Cyan
    & (Join-Path $PgBin 'psql.exe') -h 127.0.0.1 -U postgres -d postgres -c '\password postgres'
    if ($LASTEXITCODE -ne 0) { throw 'Setting the postgres password failed.' }
}
finally {
    Write-Host '4/4  Restoring original pg_hba.conf (scram-sha-256) and restarting...' -ForegroundColor Cyan
    Copy-Item $Backup $Hba -Force
    Remove-Item $Backup -Force
    Restart-Service $Service
}
Write-Host 'Done. pg_hba.conf is back to scram-sha-256. Tell Claude to verify.' -ForegroundColor Green
