@echo off
cd /d "%~dp0"
where node >nul 2>nul || (echo Install Node.js 20 or later from https://nodejs.org/ & pause & exit /b 1)
call npm install --no-audit --no-fund
if errorlevel 1 (pause & exit /b 1)
if not exist assets\manifest.json node acquire.mjs
if errorlevel 1 echo Some resources failed. See assets\acquisition-report.json.
where python >nul 2>nul || goto launch
if not exist assets\osm.json python acquire_osm.py
if not exist assets\osm.json goto launch
python -m pip install overturemaps "shapely>=2"
if errorlevel 1 goto launch
python fuse_overture.py
:launch
call run.bat
