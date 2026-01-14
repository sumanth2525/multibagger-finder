@echo off
REM Quick start script for Windows
REM For automated startup with checks, use: start_auto.bat

echo ========================================
echo Multibagger Finder - Web Dashboard
echo ========================================
echo.
echo Starting servers...
echo.

REM Check if run_web.py exists
if not exist "run_web.py" (
    echo [ERROR] run_web.py not found
    echo Make sure you're in the project root directory
    pause
    exit /b 1
)

python run_web.py

if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Failed to start web dashboard
    echo ========================================
    echo.
    echo Troubleshooting:
    echo 1. Check if Python is installed: python --version
    echo 2. Install dependencies: pip install -r requirements.txt
    echo 3. Check database connection in .env file
    echo 4. Ensure database has data: python run_pipeline.py
    echo.
    echo For automated startup with checks, use: start_auto.bat
    echo.
)
pause

