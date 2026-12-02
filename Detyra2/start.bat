@echo off
cd /d "%~dp0"
echo Detyra 2 - po niset serveri ne http://localhost:8000 ...
python web\server.py
if errorlevel 1 py web\server.py
pause
