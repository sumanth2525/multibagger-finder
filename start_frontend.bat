@echo off
REM Start frontend server with visible output
cd /d %~dp0frontend
echo Starting Web Server...
echo.
python -m http.server 8080
pause

