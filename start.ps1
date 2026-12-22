$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$UvicornExe = Join-Path $Root ".venv\Scripts\uvicorn.exe"
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"

function Test-PortListening([int]$Port) {
    try {
        $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        return $null -ne $conn
    } catch {
        return $false
    }
}

Write-Host "Starting SkillVista AI (Backend + Database + Frontend)..." -ForegroundColor Cyan

# Ensure local dev database tables & seeds exist
$DevDb = Join-Path $Root "database\skillvista_dev.db"
if (-not (Test-Path $DevDb)) {
    Write-Host "Initializing local SQLite dev database..." -ForegroundColor Yellow
    & $VenvPython (Join-Path $Root "database\init_dev_db.py")
}

# Start FastAPI backend on port 8000 in a separate persistent terminal if not running
if (-not (Test-PortListening 8000)) {
    Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
    $BackendCmd = "Set-Location '$BackendDir'; & '$UvicornExe' app.main:app --host 127.0.0.1 --port 8000"
    Start-Process powershell -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $BackendCmd)

    # Wait briefly for FastAPI health check
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health" -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -eq 200) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if ($ready) {
        Write-Host "Backend is ready (HTTP 200)." -ForegroundColor Green
    } else {
        Write-Host "Backend is still initializing; check the FastAPI window if errors appear." -ForegroundColor Yellow
    }
} else {
    Write-Host "FastAPI backend already running on port 8000." -ForegroundColor Green
}

# Start Vite frontend on port 5173 if not already running
if (-not (Test-PortListening 5173)) {
    Write-Host "Starting Vite frontend on http://localhost:5173 ..." -ForegroundColor Green
    Start-Process "http://localhost:5173"
    Set-Location $FrontendDir
    npm run dev
} else {
    Write-Host "Frontend already running on http://localhost:5173." -ForegroundColor Green
    Start-Process "http://localhost:5173"
}
