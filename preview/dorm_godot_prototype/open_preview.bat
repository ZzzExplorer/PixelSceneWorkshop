@echo off
setlocal
set "DORM_PREVIEW_GODOT=%~dp0..\..\..\..\001-game\00-yuanshan\godot.cmd"
if not exist "%~dp0.godot\imported\" (
  call "%DORM_PREVIEW_GODOT%" --headless --path "%~dp0." --import
  if errorlevel 1 exit /b 1
)
call "%DORM_PREVIEW_GODOT%" --path "%~dp0." %*

