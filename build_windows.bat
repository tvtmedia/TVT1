@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Owlhouse Studio - Windows EXE Builder
echo ======================================================
echo OWLHOUSE STUDIO - BUILD WINDOWS EXE
echo ======================================================
echo Project: %CD%
echo.
where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python Launcher py was not found.
  echo Install Python 3.11 x64 and enable Add Python to PATH.
  pause
  exit /b 1
)
py -3.11 --version
if errorlevel 1 (
  echo [ERROR] Python 3.11 is not installed.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo [1/5] Creating virtual environment...
  py -3.11 -m venv .venv
  if errorlevel 1 goto failed
)
echo [2/5] Installing packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo [3/5] Installing Chromium for Playwright...
".venv\Scripts\python.exe" -m playwright install chromium
if errorlevel 1 echo [WARNING] Chromium setup failed; Web mode may require browser setup later.
echo [4/5] Checking Python source...
".venv\Scripts\python.exe" -m compileall -q main.py owlhouse
if errorlevel 1 goto failed
echo [5/5] Building EXE...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --onefile ^
  --name OwlhouseStudio ^
  --collect-all PySide6 ^
  --collect-all playwright ^
  --collect-all keyring ^
  --hidden-import=keyring.backends.Windows ^
  --hidden-import=playwright.sync_api ^
  main.py
if errorlevel 1 goto failed
if not exist "dist\OwlhouseStudio.exe" goto failed
echo.
echo BUILD SUCCESS!
echo EXE: %CD%\dist\OwlhouseStudio.exe
explorer "%CD%\dist"
pause
exit /b 0
:failed
echo.
echo BUILD FAILED. Send a screenshot or copy the error above.
pause
exit /b 1
