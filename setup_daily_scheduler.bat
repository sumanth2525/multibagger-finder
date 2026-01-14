@echo off
REM Windows Task Scheduler Setup for Daily Data Updates
REM This script helps set up Windows Task Scheduler to run daily updates

echo ========================================
echo Daily Data Update Scheduler Setup
echo ========================================
echo.

REM Get the current directory
set SCRIPT_DIR=%~dp0
set PYTHON_SCRIPT=%SCRIPT_DIR%run_daily_update.py

echo Script location: %PYTHON_SCRIPT%
echo.

REM Check if Python is available
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and add it to your PATH
    pause
    exit /b 1
)

echo Python found!
echo.

REM Create a batch file for Task Scheduler
set BATCH_FILE=%SCRIPT_DIR%daily_update_task.bat
echo Creating task batch file: %BATCH_FILE%

(
echo @echo off
echo cd /d "%SCRIPT_DIR%"
echo python run_daily_update.py
echo if errorlevel 1 ^(
echo     echo Update failed!
echo     pause
echo ^)
) > "%BATCH_FILE%"

echo.
echo ========================================
echo Task Scheduler Setup Instructions
echo ========================================
echo.
echo 1. Open Task Scheduler (taskschd.msc)
echo 2. Click "Create Basic Task"
echo 3. Name: "Multibagger Finder Daily Update"
echo 4. Trigger: Daily at 6:00 PM (or your preferred time)
echo 5. Action: Start a program
echo 6. Program: %BATCH_FILE%
echo 7. Finish
echo.
echo The task will run daily and update stock data automatically.
echo.
echo To test the update manually, run:
echo   python run_daily_update.py
echo.
pause

