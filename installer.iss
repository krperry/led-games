; Inno Setup script. Run build.ps1, which compiles the games first.
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

; A version with a dash is a beta. It installs beside the normal one.
#if Pos("-", AppVersion) > 0
  #define Name "LED Games Beta"
  #define Id "{{6E0C1B52-3F0B-4C7E-9C55-0D6B1E7A42F9}"
#else
  #define Name "LED Games"
  #define Id "{{308A5AA4-90E1-430F-A013-50D3D0876A38}"
#endif

[Setup]
AppId={#Id}
AppName={#Name}
AppVersion={#AppVersion}
AppVerName={#Name} {#AppVersion}
DefaultDirName={autopf}\{#Name}
DefaultGroupName={#Name}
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
Name: "{autoprograms}\{#Name}"; Filename: "{app}\LEDGames.exe"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\LEDGames.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LEDGames.exe"; Description: "&Open {#Name} now"; Flags: nowait postinstall skipifsilent
Filename: "{app}\LEDGames.exe"; Flags: nowait; Check: Reopen

[Code]
{ When the program itself starts this installer to update, it gives its
  number. Wait until it has closed, then open the new version. }
function OpenProcess(Access: Cardinal; Inherit: Boolean;
  Process: Cardinal): THandle; external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(Handle: THandle;
  Milliseconds: Cardinal): Cardinal;
  external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(Handle: THandle): Boolean;
  external 'CloseHandle@kernel32.dll stdcall';

function InitializeSetup: Boolean;
var
  Process: THandle;
begin
  Process := OpenProcess($100000, False,
    StrToIntDef(ExpandConstant('{param:WAITFOR|0}'), 0));
  if Process <> 0 then
  begin
    WaitForSingleObject(Process, 30000);
    CloseHandle(Process);
  end;
  Result := True;
end;

function Reopen: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:REOPEN|0}') = '1');
end;
