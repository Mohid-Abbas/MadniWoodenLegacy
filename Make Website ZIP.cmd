@echo off
setlocal
cd /d "%~dp0"
if exist "tools\runtime\patched\PIL" set "PYTHONPATH=%~dp0tools\runtime\patched;%PYTHONPATH%"
python tools\release.py "..\Madni Wooden Legacy - website.zip"
pause
