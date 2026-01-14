@echo off
REM Database Setup Script for Multibagger Finder (Windows)

echo Setting up Multibagger Finder Database...

REM Check if PostgreSQL is installed
where psql >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Error: PostgreSQL is not installed or not in PATH.
    echo Please install PostgreSQL and add it to your PATH.
    pause
    exit /b 1
)

REM Database configuration
set DB_NAME=multibagger_finder
set DB_USER=postgres

echo Creating database: %DB_NAME%
psql -U %DB_USER% -c "CREATE DATABASE %DB_NAME%;" 2>nul || echo Database may already exist

echo Running schema creation...
psql -U %DB_USER% -d %DB_NAME% -f database\schema.sql

if %ERRORLEVEL% EQU 0 (
    echo Database setup completed successfully!
    echo You can now run the data ingestion pipeline.
) else (
    echo Database setup failed. Please check the error messages above.
    pause
    exit /b 1
)

pause

