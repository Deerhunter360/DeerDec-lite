@echo off
rem One-time setup for DeerNWR: installs the Python packages and makes a small settings file.
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Python was not found. Install Python 3.10 or newer from python.org ^(tick "Add python.exe to PATH"^), then run this again.
  pause
  exit /b 1
)
echo Installing packages...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo The install failed - see the message above.
  pause
  exit /b 1
)
if not exist nwr_config.json (
  > nwr_config.json echo {
  >> nwr_config.json echo   "voice": "Paul",
  >> nwr_config.json echo   "local_audio": true,
  >> nwr_config.json echo   "icecast": {"host": "", "port": 8000, "mount": "wxj85", "user": "source", "password": ""}
  >> nwr_config.json echo }
  echo.
  echo Made nwr_config.json. The station itself ^(WXJ85 Clarksburg WV^) is built in; this file only holds what you change.
  echo Opening it now: set your Icecast host and password to stream, or leave the host empty to play on this PC.
  notepad nwr_config.json
)
echo.
echo Setup finished. Run record-test.bat to hear a test, or start.bat to go on the air.
pause
