@echo off
REM Simple web server startup - Troubleshooting version

echo ========================================
echo Starting Web Dashboard (Simple Mode)
echo ========================================
echo.

REM Start API in new window
echo Starting API server in new window...
start "Multibagger API" cmd /k "cd /d %~dp0src\api && python main.py"
timeout /t 3 /nobreak >nul

REM Start web server in new window
echo Starting web server in new window...
start "Multibagger Web" cmd /k "cd /d %~dp0frontend && python -m http.server 8080"
timeout /t 3 /nobreak >nul

REM Open browser
echo Opening browser...
timeout /t 2 /nobreak >nul
start http://localhost:8080

echo.
echo ========================================
echo Servers started in separate windows
echo ========================================
echo.
echo Dashboard: http://localhost:8080
echo API: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Close the server windows to stop
echo.
pause

