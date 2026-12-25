@echo off
rem Starts Verse Display Server, setting it up first if needed.
rem Double-click this file or init.exe, which runs it.
setlocal
title Verse Display Server
cd /d "%~dp0"

echo Starting Verse Display Server...

set "VENV_PYTHON=venv\Scripts\python.exe"

rem Create the virtual environment if it is missing or no longer works
"%VENV_PYTHON%" -c "" >nul 2>nul
if not errorlevel 1 goto dependencies

set "PYTHON="
call :try_python py -3
call :try_python python
call :try_python python3
if not defined PYTHON goto no_python

echo First run: creating virtual environment...
%PYTHON% -m venv --clear venv
if errorlevel 1 goto failed

:dependencies
rem Install dependencies only when they change, so later starts work offline
fc /b requirements.txt venv\installed-requirements.txt >nul 2>nul
if not errorlevel 1 goto start
echo Installing dependencies (needs internet)...
"%VENV_PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed
copy /y requirements.txt venv\installed-requirements.txt >nul

:start
if not exist tmp mkdir tmp
if "%PORT%"=="" set "PORT=5050"
if "%WEBSOCKET_PORT%"=="" set "WEBSOCKET_PORT=5051"

echo.
echo Ready!
echo Open http://localhost:%PORT% in your browser (WebSocket: %WEBSOCKET_PORT%)
echo Keep this window open. Press Ctrl+C to stop the server.
echo.

rem Start Flask and its companion WebSocket server
"%VENV_PYTHON%" app.py
if errorlevel 1 goto failed
exit /b 0

:try_python
if defined PYTHON exit /b 0
%* -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 set "PYTHON=%*"
exit /b 0

:no_python
echo.
echo Python 3.10 or newer is required.
echo Install it from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH" in the installer, then start this again.

:failed
echo.
echo Verse Display Server stopped because of the error above.
pause
exit /b 1
