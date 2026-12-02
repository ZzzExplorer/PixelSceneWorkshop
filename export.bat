@echo off
setlocal
cd /d "%~dp0"

set SCENE=%1
if "%SCENE%"=="" set SCENE=example_house

if not exist "tiled\maps\%SCENE%.tmx" (
  echo [ERROR] map not found: tiled\maps\%SCENE%.tmx
  echo Usage: export.bat [scene_name]     e.g.  export.bat example_house
  pause
  exit /b 1
)

echo ============================================================
echo  Export scene: %SCENE%
echo ============================================================

echo [1/2] Building background / foreground / objects / scene.json ...
call python tools\export_scene.py --map tiled\maps\%SCENE%.tmx --out exports\%SCENE%
if errorlevel 1 goto :fail

echo.
echo [2/2] Validating exported data ...
call python tools\validate_scene.py --map tiled\maps\%SCENE%.tmx --scene exports\%SCENE%\scene.json
if errorlevel 1 goto :fail

echo.
echo ============================================================
echo  Done -^> exports\%SCENE%\
echo  Preview: refresh the browser with Ctrl+F5
echo ============================================================
pause
exit /b 0

:fail
echo.
echo [ERROR] export or validation failed, see above.
pause
exit /b 1
