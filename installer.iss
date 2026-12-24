; Inno Setup script. Run build.ps1, which compiles the games first.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{308A5AA4-90E1-430F-A013-50D3D0876A38}
AppName=LED Games
AppVersion={#AppVersion}
AppVerName=LED Games {#AppVersion}
DefaultDirName={autopf}\LED Games
DefaultGroupName=LED Games
DisableProgramGroupPage=yes
; Installs for the current user, so no administrator password is needed.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=dist
OutputBaseFilename=LEDGamesSetup-{#AppVersion}
UninstallDisplayIcon={app}\LEDGames.exe
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Put a shortcut on the &desktop"

[InstallDelete]
; Clear the old version's libraries and games when upgrading.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\LEDGames\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\LED Games"; Filename: "{app}\LEDGames.exe"
Name: "{autodesktop}\LED Games"; Filename: "{app}\LEDGames.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LEDGames.exe"; Description: "&Open LED Games now"; Flags: nowait postinstall skipifsilent
