@echo off
cd /d "%~dp0"
wsl.exe -d Ubuntu-22.04 --exec bash start.sh probe
pause
