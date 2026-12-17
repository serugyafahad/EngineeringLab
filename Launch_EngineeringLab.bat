@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Existing .venv not found. Restore the original EngineeringLab environment first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" DesktopApps\engineering_lab.py
if errorlevel 1 pause
