@echo off
setlocal
cd /d "%~dp0" || (
  echo Could not open the project directory.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Missing Python interpreter. Follow Windows installation in README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" scripts\launcher.py stop
if errorlevel 1 (
  echo Could not stop SigmaForge. Check the launcher window.
  pause
  exit /b 1
)
exit /b 0
