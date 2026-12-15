@echo off
setlocal
cd /d "%~dp0"
if not exist data\index.json (echo Run setup.bat first. & pause & exit /b 1)
set /p I=Intersection ID ^(0-7, default 0^): 
if not defined I set I=0
for %%i in (0 1 2 3 4 5 6 7) do if "%%i"=="%I%" goto valid
echo Invalid intersection ID.
pause
exit /b 1
:valid
set "OUT=reconstruction\intersection-%I%-%RANDOM%-%RANDOM%"
python -m pip install pycolmap==4.0.4 opencv-python-headless==4.11.0.86 numpy
if errorlevel 1 (echo Install Python 3.12 x64 if no compatible wheel is found. & pause & exit /b 1)
python -c "from pathlib import Path; p=Path('data'); (p/'data_campus_all.txt').write_text('\n'.join((p/n).read_text(encoding='utf8') for n in ['data_campus_train.txt','data_campus_test.txt','data_campus_new.txt']),encoding='utf8')"
if errorlevel 1 (pause & exit /b 1)
python panorama_sfm.py data\image --labels data\data_campus_all.txt --out "%OUT%" --intersection %I% --per-group 2
if errorlevel 1 (pause & exit /b 1)
if exist dense_stereo.py python dense_stereo.py "%OUT%"
echo Results: %OUT%
echo Use the PLY file import in the reality viewer. Coordinates are relative, not metric.
pause
