@echo off
rem Writes one trip round the broadcast cycle to test.wav (no real time) so you can hear the wording and the voice.
title DeerNWR test recording
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
%PY% nwr.py --record test.wav
echo.
if exist test.wav (echo Done - opening test.wav & start "" test.wav) else (echo No test.wav was made - see the messages above.)
pause
