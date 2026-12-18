@echo off
setlocal
cd /d "%~dp0"
title Lettuce AI
if not exist ".venv\Scripts\python.exe" goto no_env
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto app_error
exit /b 0
:no_env
echo Please run install_and_run.bat first.
pause
exit /b 1
:app_error
echo ERROR: Lettuce AI did not start. Please share the message above.
pause
exit /b 1
