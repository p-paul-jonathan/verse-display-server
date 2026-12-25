@echo off
rem Runs the tests on Windows, setting them up first if needed.
rem Anything added is passed to pytest, for example: test_suite.bat -m "not browser"
rem Set NO_PAUSE=1 to close without waiting for a key.
setlocal
cd /d "%~dp0"

set "TEST_PYTHON=venv-test\Scripts\python.exe"
set "RESULT=1"

rem Create the test environment if it is missing or no longer works
"%TEST_PYTHON%" -c "" >nul 2>nul
if not errorlevel 1 goto dependencies

set "PYTHON="
call :try_python py -3
call :try_python python
call :try_python python3
if not defined PYTHON goto no_python

echo First run: creating test environment...
%PYTHON% -m venv --clear venv-test
if errorlevel 1 goto finish

:dependencies
rem Install dependencies only when they change, so later runs work offline
copy /b /y requirements.txt+requirements-test.txt venv-test\wanted-requirements.txt >nul
fc /b venv-test\wanted-requirements.txt venv-test\installed-requirements.txt >nul 2>nul
if not errorlevel 1 goto browser
echo Installing test dependencies (needs internet)...
"%TEST_PYTHON%" -m pip install --disable-pip-version-check -r requirements-test.txt
if errorlevel 1 goto finish
copy /y venv-test\wanted-requirements.txt venv-test\installed-requirements.txt >nul

:browser
rem Download the test browser if it is missing
"%TEST_PYTHON%" -m playwright install chromium
if errorlevel 1 goto finish

echo Running tests...
"%TEST_PYTHON%" -m pytest %*
set "RESULT=%ERRORLEVEL%"
goto finish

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

:finish
if not defined NO_PAUSE pause
exit /b %RESULT%
