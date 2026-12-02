@echo off
setlocal
cd /d "%~dp0"

set PORT=8017

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] python not found, cannot start the local HTTP server.
  pause
  exit /b 1
)

if not exist "exports\index.json" (
  echo [NOTE] No exported scene yet. Run setup.bat or tools\export_scene.py first.
)

echo ============================================================
echo  Preview: http://127.0.0.1:%PORT%/preview/index.html
echo  Close this window to stop the server.
echo ============================================================
echo.

start "" "http://127.0.0.1:%PORT%/preview/index.html"
call python -m http.server %PORT% --bind 127.0.0.1

endlocal
