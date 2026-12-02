@echo off
cd /d "%~dp0"
title Do AI update build
powershell -NoProfile -ExecutionPolicy Bypass -File "build\update.ps1"
echo.
pause
