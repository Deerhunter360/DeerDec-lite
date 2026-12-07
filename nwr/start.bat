@echo off
rem Starts DeerNWR. Close this window or press Ctrl+C to stop it.
title DeerNWR
cd /d "%~dp0"
set PY=
where py >nul 2>nul && set PY=py
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (
  echo Python was not found - run setup.bat after installing Python.
  pause
  exit /b 1
)
%PY% nwr.py
echo.
echo DeerNWR stopped.
pause
