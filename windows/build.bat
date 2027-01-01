@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1"
if errorlevel 1 exit /b %errorlevel%
echo.
echo Build completed. The executable is in dist\ImageToSecurePDF.exe
