; DeerDec installer script for Inno Setup (free: https://jrsoftware.org/isinfo.php)
; Build:  run build-exe.bat first, then build-installer.bat  ->  installer\DeerDec-Setup.exe
#ifndef AppName
  #define AppName "DeerDec"
#endif
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6F1D3C52-5E0B-4B8E-9C1A-DEE2DEC00001}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
OutputDir=installer
OutputBaseFilename={#AppName}-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\DeerDec.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startupicon"; Description: "Start {#AppName} when I sign in to Windows"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
; the whole PyInstaller folder (exe + _internal + assets); config.json is never shipped, so upgrades keep yours
Source: "dist\DeerDec\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\data"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\DeerDec.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\DeerDec.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\DeerDec.exe"; WorkingDir: "{app}"; Tasks: startupicon

[Run]
Filename: "{app}\DeerDec.exe"; Description: "Start {#AppName} now"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
