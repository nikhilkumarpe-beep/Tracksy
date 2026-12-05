@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -m venv .venv || py -3.11 -m venv .venv || goto missing
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
".venv\Scripts\python.exe" run.py %*
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install Python 3.12 or 3.11 with the Windows Python launcher, then try again.
:failed
pause
exit /b 1
