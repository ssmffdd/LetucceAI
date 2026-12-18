@echo off
setlocal
cd /d "%~dp0"
title Lettuce AI - setup and run
echo.
echo ============================================
echo   LETTUCE AI - FIRST START
echo ============================================
echo.
if exist ".venv\Scripts\python.exe" goto install
echo [1/3] Creating Python environment...
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -m venv ".venv"
if exist ".venv\Scripts\python.exe" goto install
:use_python
where python >nul 2>nul
if errorlevel 1 goto no_python
python -m venv ".venv"
if exist ".venv\Scripts\python.exe" goto install
:no_python
echo.
echo ERROR: Python 3 is missing or virtual environment could not be created.
echo Install Python 3.11 or 3.12 from https://www.python.org/downloads/
echo Enable Add Python to PATH during installation.
pause
exit /b 1
:install
echo.
echo [2/3] Installing PySide6 and CPU model dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto install_error
echo.
echo [3/3] Starting Lettuce AI...
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto app_error
exit /b 0
:install_error
echo.
echo ERROR: Could not install dependencies. Check internet access and Python version.
pause
exit /b 1
:app_error
echo.
echo ERROR: Lettuce AI failed to start. Please share the message above.
pause
exit /b 1
