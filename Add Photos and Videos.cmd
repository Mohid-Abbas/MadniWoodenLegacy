@echo off
setlocal
cd /d "%~dp0"
if exist "tools\runtime\patched\PIL" set "PYTHONPATH=%~dp0tools\runtime\patched;%PYTHONPATH%"
python tools\studio.py
if errorlevel 1 pause
