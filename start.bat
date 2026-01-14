@echo off
REM Simple one-click web startup
echo ========================================
echo Multibagger Finder Web Dashboard
echo ========================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if required files exist
if not exist "src\api\main.py" (
    echo ERROR: src\api\main.py not found
    pause
    exit /b 1
)

if not exist "frontend\index.html" (
    echo ERROR: frontend\index.html not found
    pause
    exit /b 1
)

echo Starting servers...
echo.

REM Start API in new window with full path
start "Multibagger API Server" cmd /k "cd /d %~dp0src\api && python main.py"

REM Wait for API to start
echo Waiting for API server to start...
timeout /t 5 /nobreak >nul

REM Start web server in new window  
start "Multibagger Web Server" cmd /k "cd /d %~dp0frontend && python -m http.server 8080"

REM Wait for web server to start
echo Waiting for web server to start...
timeout /t 3 /nobreak >nul

REM Open browser
echo Opening browser...
timeout /t 2 /nobreak >nul
start http://localhost:8080

echo.
echo ========================================
echo Web Dashboard Started!
echo ========================================
echo.
echo Dashboard: http://localhost:8080
echo API: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo IMPORTANT: Check the server windows for any errors!
echo.
echo If you see connection errors:
echo   1. Check database connection in .env file
echo   2. Run: python check_system.py
echo   3. Make sure ports 8000 and 8080 are not in use
echo.
echo Servers are running in separate windows.
echo Close those windows to stop the servers.
echo.
pause

