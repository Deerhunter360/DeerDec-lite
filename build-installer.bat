@echo off
rem Makes installer\DeerDec-Setup.exe from dist\DeerDec.  Needs Inno Setup (free, https://jrsoftware.org/isdl.php).
rem Run build-exe.bat first.
cd /d "%~dp0"
if not exist "dist\DeerDec\DeerDec.exe" (echo Run build-exe.bat first. & pause & exit /b 1)
set ISCC=
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe") do if exist %%P set ISCC=%%~P
if "%ISCC%"=="" (echo Inno Setup 6 was not found. Install it from https://jrsoftware.org/isdl.php and run this again. & pause & exit /b 1)
"%ISCC%" installer.iss || (echo BUILD FAILED & pause & exit /b 1)
echo.
echo Done:  installer\DeerDec-Setup.exe
pause
