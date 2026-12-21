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
if not exist ".venv\Scripts\activate.bat" (
  echo Missing Python environment. Follow Installation in README.md.
  goto fail
)
call ".venv\Scripts\activate.bat"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" scripts\launcher.py start
if errorlevel 1 goto fail
exit /b 0
:fail
echo SigmaForge startup failed. Check the message above and README.md.
pause
exit /b 1
