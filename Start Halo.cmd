@echo off
setlocal
cd /d "%~dp0"
set "PY=py -3.12"
%PY% -c "import tkinter" >nul 2>&1 && goto ready
set "PY=py -3"
%PY% -c "import tkinter" >nul 2>&1 && goto ready
set "PY=python"
%PY% -c "import tkinter" >nul 2>&1 && goto ready
echo Install Python 3.12 with Tcl/Tk from python.org and try again.
pause
exit /b 1
:ready
%PY% -c "import anyascii" >nul 2>&1 || %PY% -m pip install --user anyascii
%PY% -c "from PIL import Image,ImageTk,ImageDraw; assert hasattr(ImageDraw.ImageDraw,'rounded_rectangle')" >nul 2>&1 && goto launch
echo Installing the Pillow graphics library...
%PY% -m pip install --user "Pillow>=10.4" || goto failed
:launch
%PY% -c "import yaml" >nul 2>&1 || %PY% -m pip install --user "PyYAML>=6.0.2"
%PY% -c "import winrt.windows.media.control" >nul 2>&1 && goto run
echo Installing Windows playback support...
%PY% -m pip install --user winrt-Windows.Media.Control winrt-Windows.Media
if errorlevel 1 echo Auto detection unavailable. Use Search for manual lyrics.
:run
%PY% -c "import pygame._sdl2" >nul 2>&1 || %PY% -m pip install --user --only-binary=:all: "pygame-ce>=2.5.6"
%PY% -c "import av" >nul 2>&1 || %PY% -m pip install --user --only-binary=:all: "av>=15"
if errorlevel 1 echo Movie backgrounds need PyAV. Photos and built-in scenes still work.
%PY% halo.py || goto failed
exit /b 0
:failed
echo Halo could not start. See the error above.
pause
