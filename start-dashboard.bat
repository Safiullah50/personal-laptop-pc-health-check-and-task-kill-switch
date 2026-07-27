@echo off
cd /d "%~dp0"
title PC Health Check
echo Starting PC Health Check...
echo Press Ctrl+C in this window to quit.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-dashboard.ps1"
if errorlevel 1 pause
