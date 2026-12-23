@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  PixelSceneWorkshop - environment check / asset build
echo ============================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] python not found. Install Python 3.9+ and enable "Add to PATH".
  pause
  exit /b 1
)
call python --version

echo.
echo [1/5] Checking Pillow / numpy / scipy ...
call python -c "import PIL, numpy, scipy" 2>nul
if errorlevel 1 (
  echo        Missing packages, installing requirements.txt ...
  call python -m pip install -r requirements.txt
  if errorlevel 1 (
    echo [ERROR] pip install failed. Run manually: python -m pip install -r requirements.txt
    pause
    exit /b 1
  )
)
call python -c "import PIL, numpy, scipy; print('      Pillow', PIL.__version__, '/ numpy', numpy.__version__, '/ scipy', scipy.__version__)"

echo.
echo Checking the source asset pack ...
call python -c "import sys; sys.path.insert(0, 'tools'); from psp import paths; p = paths.source_root(); print('      Source:', p); sys.exit(0 if (p / 'Interiors_free/16x16/Room_Builder_free_16x16.png').is_file() and (p / 'Interiors_free/16x16/Interiors_free_16x16.png').is_file() else 1)"
if errorlevel 1 goto :missing_source

echo.
echo [2/5] Scanning source assets ...
call python tools\scan_assets.py
if errorlevel 1 (
  echo [ERROR] scan failed. Check "sourceRoot" in configs\project.json
  pause
  exit /b 1
)

echo.
echo [3/5] Extracting sprites / building asset index ...
call python tools\extract_sprites.py
if errorlevel 1 goto :fail
call python tools\compose_prefabs.py
if errorlevel 1 goto :fail

echo.
echo [4/5] Building Tiled project / tilesets / object templates ...
call python tools\build_tilesets.py
if errorlevel 1 goto :fail
call python tools\import_all_tiles.py
if errorlevel 1 goto :fail

echo.
echo [5/5] Generating demo scene, exporting and validating ...
call python tools\make_demo_scene.py
if errorlevel 1 goto :fail
call python tools\export_scene.py
if errorlevel 1 goto :fail
call python tools\validate_scene.py --map tiled\maps\example_house.tmx --scene exports\example_house\scene.json
if errorlevel 1 goto :fail
call python tools\selfcheck.py

echo.
echo ============================================================
echo  Done.
echo   - Preview : double click start_preview.bat
echo   - Tiled   : open tiled\project.tiled-project
echo ============================================================
pause
exit /b 0

:missing_source
echo.
echo [NOTE] The original asset pack is unavailable, so rebuilding is skipped.
echo Existing scenes can still be previewed with start_preview.bat.
echo To rebuild, obtain Modern Interiors Free and set sourceRoot in
echo configs\project.json, or set the PSP_SOURCE_ROOT environment variable.
echo Expected folder: Interiors_free\16x16\ inside the source root.
echo Existing maps and exports have not been regenerated.
pause
exit /b 1

:fail
echo.
echo [ERROR] build failed, see the output above.
pause
exit /b 1
