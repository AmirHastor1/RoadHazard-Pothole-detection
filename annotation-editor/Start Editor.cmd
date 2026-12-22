@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    py -3 editor.py %*
) else (
    python editor.py %*
)
if errorlevel 1 pause
