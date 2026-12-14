<#
.SYNOPSIS
  Start the local dev stack (Windows, no Docker), each process in its own window:
    - API     uvicorn with reload on http://127.0.0.1:8000  (MCP at /mcp)
    - Worker  Celery with --pool=solo (Windows has no fork-based prefork pool)
    - Beat    Celery Beat (reaper + scheduled publishing)
  Worker and Beat start only once app/worker/celery_app.py exists (Phase 4).

  Prereqs: PostgreSQL 17 service running, .env filled in, `uv sync` done in server\,
  `npm run build` done in widget\. Memurai (Redis) running from Phase 4 on.

  Usage:  powershell -ExecutionPolicy Bypass -File scripts\dev.ps1 [-Tunnel]
          -Tunnel also opens a cloudflared quick tunnel window to port 8000.
#>
param([switch]$Tunnel)
$ErrorActionPreference = 'Stop'

$Repo   = Split-Path -Parent $PSScriptRoot
$Server = Join-Path $Repo 'server'
$uv     = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $uv) { throw 'uv not found on PATH. Open a new terminal after installing uv.' }

function Start-DevWindow([string]$Title, [string]$Command) {
    $script = "`$Host.UI.RawUI.WindowTitle = '$Title'; Set-Location '$Server'; $Command"
    Start-Process powershell -ArgumentList '-NoExit', '-NoProfile', '-Command', $script | Out-Null
    Write-Host "started: $Title"
}

Start-DevWindow 'studio: api' 'uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --proxy-headers'

if (Test-Path (Join-Path $Server 'app\worker\celery_app.py')) {
    Start-DevWindow 'studio: worker' 'uv run celery -A app.worker.celery_app worker --pool=solo --loglevel=INFO'
    Start-DevWindow 'studio: beat'   'uv run celery -A app.worker.celery_app beat --loglevel=INFO'
} else {
    Write-Host 'worker/beat: skipped (no Celery app yet; arrives in Phase 4)'
}

if ($Tunnel) {
    Start-Process powershell -ArgumentList '-NoExit', '-NoProfile', '-Command',
        "`$Host.UI.RawUI.WindowTitle = 'studio: tunnel'; cloudflared tunnel --url http://127.0.0.1:8000" | Out-Null
    Write-Host 'started: studio: tunnel  (copy the https://*.trycloudflare.com URL into PUBLIC_BASE_URL in .env)'
}
