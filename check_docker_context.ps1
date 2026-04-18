# Debug script to check what will be uploaded to Azure ACR
Write-Host "=== Checking files in current directory ===" -ForegroundColor Cyan
Write-Host ""

$totalSize = 0
$venvSize = 0
$appSize = 0

Write-Host "Analyzing directory sizes..." -ForegroundColor Yellow

# Get venv size if exists
if (Test-Path "venv") {
    $venvSize = (Get-ChildItem -Path "venv" -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB
    Write-Host "venv directory size: $([math]::Round($venvSize, 2)) MB" -ForegroundColor Red
}

# Get application files size
$appFiles = @("agents", "api", "config", "models", "utils", "main.py", "streamlit_app.py", "start.sh", "requirements.txt")
foreach ($item in $appFiles) {
    if (Test-Path $item) {
        $size = (Get-ChildItem -Path $item -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB
        $appSize += $size
    }
}
Write-Host "Application files size: $([math]::Round($appSize, 2)) MB" -ForegroundColor Green

# Get total directory size
$totalSize = (Get-ChildItem -Path "." -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum / 1MB
Write-Host "Total directory size: $([math]::Round($totalSize, 2)) MB" -ForegroundColor Yellow

Write-Host ""
Write-Host "=== Files in root directory ===" -ForegroundColor Cyan
Get-ChildItem -Path "." -Force | Select-Object Name, @{Name="Type";Expression={if($_.PSIsContainer){"Directory"}else{"File"}}}, @{Name="Size";Expression={if(!$_.PSIsContainer){"{0:N2} KB" -f ($_.Length / 1KB)}else{"-"}}}

Write-Host ""
Write-Host "=== Current .dockerignore contents ===" -ForegroundColor Cyan
Get-Content .dockerignore

Write-Host ""
Write-Host "=== Testing .dockerignore patterns ===" -ForegroundColor Cyan
Write-Host "Checking if venv would be excluded..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "⚠️  venv directory EXISTS in project root" -ForegroundColor Red
    Write-Host "   Make sure .dockerignore excludes it properly!" -ForegroundColor Red
} else {
    Write-Host "✓ venv directory not found" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Recommended: Run this in WSL to test actual context ===" -ForegroundColor Magenta
Write-Host "wsl bash check_docker_context.sh" -ForegroundColor White
