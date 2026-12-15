@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Install Python 3.10+ from https://python.org/ & pause & exit /b 1)
python -m pip install gdown pillow
if errorlevel 1 (pause & exit /b 1)
python prepare_panorama.py
if errorlevel 1 (pause & exit /b 1)
call run.bat
