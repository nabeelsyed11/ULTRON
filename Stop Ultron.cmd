@echo off
setlocal
title Stop Ultron
cd /d "%~dp0"

echo ==========================================
echo   STOP ULTRON
echo ==========================================
echo.
echo [INFO] Stopping all Ultron desktop, server, and HUD processes...

powershell -NoProfile -Command "$procs = Get-CimInstance Win32_Process | Where-Object { ($_.Name -like 'python*' -or $_.Name -eq 'node.exe' -or $_.Name -eq 'ultron.exe') -and ($_.CommandLine -like '*OpenUltron*' -or $_.CommandLine -like '*ultron*' -or $_.CommandLine -like '*5173*') }; if ($procs) { foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }; Start-Sleep -Seconds 1; Write-Host ('[OK]   Stopped ' + $procs.Count + ' process(es).') -ForegroundColor Green } else { Write-Host '[OK]   No running Ultron processes found.' -ForegroundColor Green }; $ports = Get-NetTCPConnection -LocalPort 5173,8000 -State Listen -ErrorAction SilentlyContinue; if ($ports) { Write-Host '[WARN] Port 5173 or 8000 is still in use.' -ForegroundColor Yellow } else { Write-Host '[OK]   Ports 5173 and 8000 are free.' -ForegroundColor Green }"

echo.
pause
