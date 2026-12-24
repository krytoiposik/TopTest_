@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 goto python
py -3.12 -m venv .venv
if not errorlevel 1 goto deps
:python
python -m venv .venv
if errorlevel 1 goto fail
:deps
set "PYTHON=.venv\Scripts\python.exe"
if exist ".venv\installed.txt" (
  fc /b requirements.txt .venv\installed.txt >nul
  if not errorlevel 1 goto run
)
"%PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
copy /y requirements.txt .venv\installed.txt >nul
:run
"%PYTHON%" run.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Check Python 3.12 x64, network on first run, and free ports. See README.md.
pause
exit /b 1
