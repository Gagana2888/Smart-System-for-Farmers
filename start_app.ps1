# Start the Starlette backend (port 8000) and React Vite frontend (port 3000) together.
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$WebDir = Join-Path $RepoRoot "web"

if (-not (Test-Path (Join-Path $WebDir "node_modules"))) {
    Write-Host "Installing frontend dependencies in web/..." -ForegroundColor Cyan
    Push-Location $WebDir
    try {
        npm install
        if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
    } finally {
        Pop-Location
    }
}

Write-Host "Starting Starlette backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backendProc = Start-Process -FilePath "py" `
    -ArgumentList "-m", "uvicorn", "backend.main:app", "--reload", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $RepoRoot `
    -PassThru

Start-Sleep -Seconds 2

try {
    Write-Host "Starting React frontend on http://localhost:3000 ..." -ForegroundColor Green
    Write-Host "Press Ctrl+C to stop both servers." -ForegroundColor Yellow
    Push-Location $WebDir
    try {
        npm run dev
    } finally {
        Pop-Location
    }
} finally {
    if ($backendProc -and -not $backendProc.HasExited) {
        Write-Host "Stopping backend server (PID $($backendProc.Id))..." -ForegroundColor Cyan
        Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
