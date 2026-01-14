@echo off
REM Start API server with visible output
cd /d %~dp0src\api
echo Starting API Server...
echo.
python main.py
pause

