@echo off
cd /d "%~dp0"
title SampleGrab
python --version >nul 2>&1 || (echo Python not found. Install it from python.org and tick "Add python.exe to PATH". & pause & exit /b)
echo Checking for SampleGrab updates...
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/supreme77g/samplegrab/main/server.py' -OutFile 'server.py.new'; if ((Get-Item 'server.py.new').Length -gt 5000) { Move-Item -Force 'server.py.new' 'server.py'; Write-Host 'SampleGrab is up to date.' } else { Remove-Item 'server.py.new'; Write-Host 'Update looked wrong, keeping the current version.' } } catch { Write-Host 'Could not check for updates (no internet?), using the current version.' }"
echo Updating yt-dlp...
python -m pip install -U --quiet yt-dlp
python server.py
pause
