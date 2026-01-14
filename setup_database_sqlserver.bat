@echo off
REM Database Setup Script for Multibagger Finder - SQL Server (Windows)

echo Setting up Multibagger Finder Database on SQL Server...

REM Check if sqlcmd is available
where sqlcmd >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Note: sqlcmd not found in PATH. You can:
    echo 1. Use SQL Server Management Studio (SSMS) to run database\schema_sqlserver.sql manually
    echo 2. Or install SQL Server Command Line Utilities
    echo.
    echo Opening schema file location...
    start database\schema_sqlserver.sql
    pause
    exit /b 0
)

REM Database configuration
set DB_SERVER=%COMPUTERNAME%\SQLEXPRESS
set DB_NAME=multibagger_finder

echo.
echo Database Server: %DB_SERVER%
echo Database Name: %DB_NAME%
echo.
echo Creating database (if it doesn't exist)...
sqlcmd -S %DB_SERVER% -E -Q "IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = '%DB_NAME%') CREATE DATABASE [%DB_NAME%];"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error: Could not connect to SQL Server.
    echo Please check:
    echo 1. SQL Server is running
    echo 2. Server name is correct (current: %DB_SERVER%)
    echo 3. You have permissions to create databases
    echo.
    echo You can manually run database\schema_sqlserver.sql in SSMS instead.
    pause
    exit /b 1
)

echo.
echo Running schema creation...
sqlcmd -S %DB_SERVER% -d %DB_NAME% -E -i database\schema_sqlserver.sql

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Database setup completed successfully!
    echo.
    echo Next steps:
    echo 1. Set DB_TYPE=sqlserver in your .env file
    echo 2. Set DB_SERVER=%DB_SERVER% in your .env file
    echo 3. Set DB_NAME=%DB_NAME% in your .env file
    echo 4. Run: python run_pipeline.py
) else (
    echo.
    echo Database setup failed. Please check the error messages above.
    echo You can also run database\schema_sqlserver.sql manually in SSMS.
)

pause

