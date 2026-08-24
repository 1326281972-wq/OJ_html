# One-click start for OJ_html: backend (serves API + frontend page) and judge daemon.
# Usage (from repo root):
#   powershell -ExecutionPolicy Bypass -File scripts/start_all.ps1
$ErrorActionPreference = "Stop"
Write-Host "[1/2] starting backend (uvicorn on :8000) in a new window ..."
Start-Process powershell -ArgumentList "-ExecutionPolicy","Bypass","-File","$PSScriptRoot\start_backend.ps1"
Start-Sleep -Seconds 3
Write-Host "[2/2] starting judge daemon in a new window ..."
Start-Process powershell -ArgumentList "-ExecutionPolicy","Bypass","-File","$PSScriptRoot\start_judge.ps1"
Start-Sleep -Seconds 2
Write-Host ""
Write-Host "====================================================="
Write-Host "  OJ_html started."
Write-Host "  Open  http://localhost:8000  in your browser."
Write-Host "  Login: demo_user / demo123"
Write-Host "  Stop:  press Ctrl+C in the two new windows."
Write-Host "====================================================="
