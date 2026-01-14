@echo off
REM View recent terminal output and check for common issues
echo ========================================
echo Terminal Issue Checker
echo ========================================
echo.

echo Checking for common issues...
echo.

REM Check if ports are in use
echo 1. Checking ports...
netstat -ano | findstr ":8000" >nul
if %errorlevel% == 0 (
    echo    WARNING: Port 8000 (API) is in use
    echo    Run: netstat -ano | findstr ":8000" to see which process
) else (
    echo    OK: Port 8000 is available
)

netstat -ano | findstr ":8080" >nul
if %errorlevel% == 0 (
    echo    WARNING: Port 8080 (Web) is in use
    echo    Run: netstat -ano | findstr ":8080" to see which process
) else (
    echo    OK: Port 8080 is available
)

echo.
echo 2. Checking Python...
python --version
if errorlevel 1 (
    echo    ERROR: Python not found
) else (
    echo    OK: Python is installed
)

echo.
echo 3. Checking required files...
if exist "src\api\main.py" (
    echo    OK: API file exists
) else (
    echo    ERROR: src\api\main.py not found
)

if exist "frontend\index.html" (
    echo    OK: Frontend file exists
) else (
    echo    ERROR: frontend\index.html not found
)

if exist ".env" (
    echo    OK: .env file exists
) else (
    echo    WARNING: .env file not found - database may not connect
)

echo.
echo 4. Common Error Solutions:
echo.
echo If you see "Connection refused":
echo   - Check if API server window shows any errors
echo   - Verify database connection in .env
echo   - Run: python check_system.py
echo.
echo If you see "Module not found":
echo   - Run: pip install -r requirements.txt
echo.
echo If you see "Port already in use":
echo   - Close other instances of the servers
echo   - Or kill the process using the port
echo.
echo ========================================
pause

