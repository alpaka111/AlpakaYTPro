@echo off
setlocal

set ROOT_DIR=%~dp0
cd /d "%ROOT_DIR%"

if not exist "assets\icons\alpaka.ico" (
  echo [1/4] Generating icon assets...
  python scripts\generate_icon_assets.py
) else (
  echo [1/4] Icon assets ready.
)

where pyinstaller >nul 2>nul
if errorlevel 1 (
  echo Brak pyinstaller. Zainstaluj: pip install -r requirements-build.txt
  exit /b 1
)

echo [2/4] Cleaning old build...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist AlpakaYTPro.spec del /q AlpakaYTPro.spec

echo [3/4] Building Windows executable...
pyinstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "AlpakaYTPro" ^
  --icon "assets\icons\alpaka.ico" ^
  --version-file "windows_version_info.txt" ^
  app.py

echo [4/4] Done.
echo EXE: dist\AlpakaYTPro.exe
