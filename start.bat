@echo off
cd /d "%~dp0"
title SampleGrab
python --version >nul 2>&1 || (echo Python not found. Install it from python.org and tick "Add python.exe to PATH". & pause & exit /b)
echo Updating yt-dlp...
python -m pip install -U --quiet yt-dlp
python server.py
pause
