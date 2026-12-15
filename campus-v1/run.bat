@echo off
cd /d "%~dp0"
where node >nul 2>nul || (echo Install Node.js 20 or later from https://nodejs.org/ & pause & exit /b 1)
if not exist node_modules\three\build\three.module.js call npm install --no-audit --no-fund
if errorlevel 1 (pause & exit /b 1)
start "" http://127.0.0.1:8765/
node server.mjs
pause
