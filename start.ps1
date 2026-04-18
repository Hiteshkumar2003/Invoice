# Start the Invoice Processing System
# This script starts both FastAPI backend and Streamlit frontend

Write-Host "================================================" -ForegroundColor Cyan
Write-Host " Starting Invoice Processing System" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

# Get current directory
$CurrentDir = Get-Location

# Start FastAPI backend in new window
Write-Host "`nStarting FastAPI Backend..." -ForegroundColor Yellow
$backendCommand = "Set-Location '$CurrentDir'; & '.\venv\Scripts\Activate.ps1'; Write-Host 'FastAPI Backend Starting...' -ForegroundColor Green; uvicorn main:app --reload --reload-exclude ```"venv```" --reload-exclude ```"chroma_db```" --reload-exclude ```"__pycache__```" --reload-exclude ```"*.pyc```""
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $backendCommand

# Wait for backend to initialize
Write-Host "Waiting for backend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Start Streamlit frontend in new window
Write-Host "Starting Streamlit Frontend..." -ForegroundColor Yellow
$frontendCommand = "Set-Location '$CurrentDir'; & '.\venv\Scripts\Activate.ps1'; Write-Host 'Streamlit Frontend Starting...' -ForegroundColor Green; streamlit run streamlit_app.py"
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $frontendCommand

Write-Host "`n================================================" -ForegroundColor Green
Write-Host " Invoice Processing System Started!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host "  Backend API: http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host "  Frontend UI: http://localhost:8501" -ForegroundColor White
Write-Host "`n  Two new PowerShell windows should have opened." -ForegroundColor Cyan
Write-Host "  If not, run manually:" -ForegroundColor Cyan
Write-Host "    Terminal 1: .\venv\Scripts\Activate.ps1; uvicorn main:app --reload --reload-exclude ```"venv```" --reload-exclude ```"chroma_db```"" -ForegroundColor Gray
Write-Host "    Terminal 2: .\venv\Scripts\Activate.ps1; streamlit run streamlit_app.py" -ForegroundColor Gray
Write-Host "================================================`n" -ForegroundColor Green
