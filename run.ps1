<#
.SYNOPSIS
    One-command launcher for GrowthPilot AI (FastAPI + Streamlit).
.DESCRIPTION
    Verifies .venv, seeds & trains ML model if growth_ai.db is missing,
    and launches both FastAPI (port 8000) and Streamlit (port 8501).
#>

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Cyan
    python -m venv .venv
    & $Py -m pip install -r requirements.txt
}

if (-not (Test-Path (Join-Path $Root "growth_ai.db"))) {
    Write-Host "Seeding 6-month Indian SMB demo database..." -ForegroundColor Cyan
    & $Py scripts/seed_data.py --reset
}

if (-not (Test-Path (Join-Path $Root "ml\artifacts\lead_rf_model.joblib"))) {
    Write-Host "Training Random Forest lead scoring model..." -ForegroundColor Cyan
    & $Py ml/train_lead_scorer.py
}

Write-Host "`nStarting GrowthPilot AI — Capture. Score. Follow up. Grow." -ForegroundColor Green
Write-Host "  Backend API Docs : http://127.0.0.1:8000/docs" -ForegroundColor Yellow
Write-Host "  Streamlit Web UI : http://localhost:8501`n" -ForegroundColor Yellow

$apiProc = Start-Process -FilePath $Py -ArgumentList "-m","uvicorn","backend.main:app","--host","127.0.0.1","--port","8000" -PassThru -NoNewWindow

try {
    # Wait briefly for FastAPI health
    for ($i = 0; $i -lt 25; $i++) {
        Start-Sleep -Seconds 1
        try {
            $null = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2
            break
        } catch {}
    }
    & $Py -m streamlit run frontend/app.py --server.port 8501
} finally {
    if ($apiProc -and -not $apiProc.HasExited) {
        Write-Host "Stopping FastAPI backend..." -ForegroundColor Cyan
        Stop-Process -Id $apiProc.Id -Force
    }
}
