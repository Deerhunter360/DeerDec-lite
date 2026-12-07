@echo off
rem Builds DeerDec.exe  ->  dist\DeerDec\DeerDec.exe   (run on Windows; needs Python + internet for pip)
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
%PY% -m pip install -r requirements.txt pyinstaller || goto :fail
%PY% -m PyInstaller --noconfirm --clean --windowed --name DeerDec --icon assets\icon.ico ^
  --add-data "assets;assets" --add-data "fonts;fonts" ^
  --collect-all pyttsx3 --collect-all imageio_ffmpeg --collect-all sounddevice ^
  --hidden-import PySide6.QtWebEngineWidgets --hidden-import PySide6.QtWebEngineCore --hidden-import PySide6.QtWebChannel --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 --hidden-import win32com --hidden-import comtypes --collect-all cryptography --hidden-import truststore ^
  --exclude-module tkinter --exclude-module matplotlib --exclude-module scipy --exclude-module PIL ^
  --exclude-module PySide6.Qt3DCore --exclude-module PySide6.Qt3DRender --exclude-module PySide6.Qt3DInput --exclude-module PySide6.Qt3DLogic --exclude-module PySide6.Qt3DAnimation --exclude-module PySide6.Qt3DExtras --exclude-module PySide6.QtCharts --exclude-module PySide6.QtDataVisualization --exclude-module PySide6.QtGraphsWidgets --exclude-module PySide6.QtSql --exclude-module PySide6.QtTest --exclude-module PySide6.QtBluetooth --exclude-module PySide6.QtNfc --exclude-module PySide6.QtSensors --exclude-module PySide6.QtSerialPort --exclude-module PySide6.QtSerialBus --exclude-module PySide6.QtRemoteObjects --exclude-module PySide6.QtScxml --exclude-module PySide6.QtStateMachine --exclude-module PySide6.QtVirtualKeyboard --exclude-module PySide6.QtTextToSpeech --exclude-module PySide6.QtLocation --exclude-module PySide6.QtSpatialAudio --exclude-module PySide6.QtHttpServer --exclude-module PySide6.QtNetworkAuthWidgets ^
  app.py || goto :fail
rem things you can edit live NEXT to the exe (config.json is created on first run - never share it)
copy /y EASData.json dist\DeerDec\ >nul
if exist pronunciations.txt copy /y pronunciations.txt dist\DeerDec\ >nul
if exist data xcopy /e /i /y data dist\DeerDec\data >nul
echo.
echo Done:  dist\DeerDec\DeerDec.exe   (keep the whole DeerDec folder together)
pause
exit /b 0
:fail
echo.
echo BUILD FAILED - see the messages above.
pause
exit /b 1
