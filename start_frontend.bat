
@echo off
set "NODE_PORTABLE=%LOCALAPPDATA%\node-portable\node-v22.14.0-win-x64"
if exist "%NODE_PORTABLE%\node.exe" set "PATH=%NODE_PORTABLE%;%PATH%"
cd /d "%~dp0frontend"
call npm.cmd run dev
