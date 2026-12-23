@echo off
setlocal
cd /d "%~dp0"
start "" "http://127.0.0.1:8018/preview/monastery.html"
python -m http.server 8018 --bind 127.0.0.1
endlocal
