@echo off
cd /d "%~dp0"
python tools\studio.py
if errorlevel 1 pause
