@echo off
REM Automated Web Dashboard Startup
REM Checks prerequisites, starts servers, and opens browser

echo ========================================
echo Multibagger Finder - Auto Web Startup
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ and add it to PATH
    pause
    exit /b 1
)
echo [OK] Python found

REM Check dependencies
echo [CHECK] Verifying dependencies...
python -c "import fastapi, uvicorn" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [INSTALL] Installing missing dependencies...
    pip install -r requirements.txt
    if %ERRORLEVEL% NEQ 0 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
)
echo [OK] Dependencies ready

REM Check database connection
echo [CHECK] Testing database connection...
python -c "from src.db_adapter import get_database_adapter; db = get_database_adapter(); db.connect(); print('OK'); db.close()" 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Database connection failed
    echo Make sure:
    echo   1. SQL Server is running
    echo   2. .env file has correct database settings
    echo   3. Database multibagger_finder exists
    echo.
    echo Continuing anyway... (you may need to populate data)
) else (
    echo [OK] Database connection successful
)

REM Check if data exists
echo [CHECK] Checking for data...
python -c "from src.db_adapter import get_database_adapter; db = get_database_adapter(); db.connect(); result = db.execute_query('SELECT COUNT(*) as count FROM stocks'); count = result[0]['count'] if result and isinstance(result[0], dict) else (result[0][0] if result else 0); print('OK' if count > 0 else 'EMPTY'); db.close()" 2>nul | findstr /C:"EMPTY" >nul
if %ERRORLEVEL% EQU 0 (
    echo [WARNING] Database appears empty
    echo.
    set /p populate="Do you want to populate data now? (y/n): "
    if /i "%populate%"=="y" (
        echo [INFO] Starting data pipeline...
        python run_pipeline.py
        if %ERRORLEVEL% NEQ 0 (
            echo [ERROR] Data pipeline failed
            pause
            exit /b 1
        )
    ) else (
        echo [INFO] You can populate data later with: python run_pipeline.py
    )
) else (
    echo [OK] Data found in database
)

echo.
echo ========================================
echo Starting Web Dashboard...
echo ========================================
echo.

REM Start the web dashboard
python run_web.py

pause

