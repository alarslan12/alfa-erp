@echo off
pushd "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0ocr_kur.ps1"
set "ERR=%ERRORLEVEL%"
popd
pause
exit /b %ERR%
