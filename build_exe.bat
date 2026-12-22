@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python 3.11+ is required.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto :error
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt pyinstaller
if errorlevel 1 goto :error
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name "PortPlease" --icon "assets\port-please.ico" --add-data "assets;assets" --collect-all psutil --collect-all PySide6 main.py
if errorlevel 1 goto :error
echo.
echo Build complete: dist\PortPlease.exe
pause
exit /b 0
:error
echo.
echo Build failed. Review the error above.
pause
exit /b 1
