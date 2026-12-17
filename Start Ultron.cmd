@echo off
setlocal
title Ultron Launcher
cd /d "%~dp0"

echo ==========================================
echo   ULTRON LAUNCHER
echo ==========================================
echo.

if not exist ".venv\Scripts\pythonw.exe" (
    echo [ERROR] Virtual environment not found at .venv\Scripts\pythonw.exe
    echo         Run: uv sync --python 3.12 --extra desktop --extra voice --extra ultron-desktop --extra browser
    echo.
    pause
    exit /b 1
)

powershell -NoProfile -Command "if (Test-Path \"$env:USERPROFILE\.openjarvis\cloud-keys.env\") { $line = Get-Content \"$env:USERPROFILE\.openjarvis\cloud-keys.env\" | Where-Object { $_ -match '^FREELLMAPI_URL=' } | Select-Object -First 1; if ($line) { try { $null = (New-Object System.Net.Sockets.TcpClient('127.0.0.1', 31415)).Close(); Write-Host '[OK]   FreeLLMAPI gateway detected on 127.0.0.1:31415' -ForegroundColor Green } catch { Write-Host '[WARN] FreeLLMAPI is NOT running on 127.0.0.1:31415 (start it for cloud replies)' -ForegroundColor Yellow } } }"

powershell -NoProfile -Command "$p8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; $p5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue; if ($p8000 -and $p5173) { exit 0 } else { exit 1 }"
if %errorlevel%==0 (
    echo [OK]   Ultron is ALREADY RUNNING!
    echo        - API Server : http://127.0.0.1:8000
    echo        - HUD        : http://localhost:5173/ultron
    echo        - System Tray: Ultron icon near the clock
    echo.
    echo Opening Ultron Windows app...
    start "" ".venv\Scripts\pythonw.exe" -m ultron.hud_window "http://localhost:5173/ultron"
    echo.
    echo Press any key to close this status window ^(Ultron stays running in the tray^)...
    pause >nul
    exit /b 0
)

echo [INFO] Cleaning up any partial/stale Ultron processes...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -like 'python*' -or $_.Name -eq 'node.exe' -or $_.Name -eq 'ultron.exe') -and ($_.CommandLine -like '*OpenUltron*' -or $_.CommandLine -like '*ultron*' -or $_.CommandLine -like '*5173*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; Start-Sleep -Seconds 1"

echo [INFO] Starting Ultron desktop app, API server, and HUD...
start "" ".venv\Scripts\pythonw.exe" -m ultron.ultron_desktop --open

echo [WAIT] Waiting for services to come online ^(up to 45s^)...
powershell -NoProfile -Command "$ok = $false; for ($i = 0; $i -lt 45; $i++) { $p8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; $p5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue; if ($p8000 -and $p5173) { $ok = $true; break }; Start-Sleep -Seconds 1 }; if ($ok) { Write-Host '[OK]   Ultron is RUNNING!' -ForegroundColor Green; Write-Host '       - API Server : http://127.0.0.1:8000'; Write-Host '       - HUD        : http://localhost:5173/ultron'; Write-Host '       - System Tray: Ultron icon near the clock'; exit 0 } else { Write-Host '[WARN] Still starting or failed to bind ports 8000/5173.' -ForegroundColor Yellow; Write-Host '       Check logs: %USERPROFILE%\.openjarvis\desktop.log'; exit 1 }"

echo.
echo You can close this window anytime ^(Ultron keeps running in the system tray^).
echo To stop Ultron completely: right-click the Ultron tray icon -^> Quit.
echo.
pause
