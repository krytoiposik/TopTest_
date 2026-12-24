@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist ".local\showcase\app.pass" goto fail
if not exist ".venv\Lib\site-packages\pgserver\pginstall\bin\psql.exe" goto fail
set /p PGPASSWORD=<".local\showcase\app.pass"
set "PGCLIENTENCODING=UTF8"
".venv\Lib\site-packages\pgserver\pginstall\bin\psql.exe" -X -w -h 127.0.0.1 -p 55433 -U toptest -d toptest -P pager=off -f docs\show.sql
if errorlevel 1 goto fail
".venv\Lib\site-packages\pgserver\pginstall\bin\psql.exe" -X -w -h 127.0.0.1 -p 55433 -U toptest -d toptest -P pager=off
if errorlevel 1 goto fail
exit /b 0
:fail
echo Start demo.cmd first and wait for Application startup complete.
pause
exit /b 1
