; DVSynq AI - per-user installer (no admin rights needed).
; Same AppId as DheerTerm, so installing DVSynq AI replaces DheerTerm cleanly (data is migrated by the app).
#define AppVer "1.15.1"
[Setup]
CloseApplications=force
RestartApplications=no
AppId={{6E0C3D5B-8D1A-4C59-9B6E-DHEERTERM100}
AppName=DVSynq AI
AppVersion={#AppVer}
AppVerName=DVSynq AI {#AppVer}
AppPublisher=Dheeraj Vishwakarma
AppPublisherURL=https://www.linkedin.com/in/dheeraj-vishwakarma-61350918
AppSupportURL=https://www.linkedin.com/in/dheeraj-vishwakarma-61350918
AppComments=Think. Connect. Command.
DefaultDirName={localappdata}\Programs\DVSynq
UsePreviousAppDir=no
DefaultGroupName=DVSynq AI
UsePreviousGroup=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
VersionInfoVersion={#AppVer}
VersionInfoProductName=DVSynq AI
VersionInfoDescription=DVSynq AI setup
SetupLogging=yes
ChangesEnvironment=yes
OutputDir=..\dist
OutputBaseFilename=DVSynq-Setup-{#AppVer}
SetupIconFile=..\assets\dvsynq.ico
UninstallDisplayIcon={app}\DVSynq.exe
UninstallDisplayName=DVSynq AI
WizardImageFile=..\assets\wizard_large.bmp
WizardSmallImageFile=..\assets\wizard_small.bmp
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\dist\DVSynq\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\installer\dvsynq.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Smoke_Test.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\DVSynq_Debug.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
; versioned icon file: shortcuts point at a NEW path each release, so Windows cannot keep showing a cached old icon
Source: "..\assets\dvsynq.ico"; DestDir: "{app}\icons"; DestName: "dvsynq-{#AppVer}.ico"; Flags: ignoreversion

[InstallDelete]
Type: filesandordirs; Name: "{app}\icons"
; earlier single-file builds unpacked to %TEMP%; the folder build replaces them
Type: filesandordirs; Name: "{app}\_internal"
; DheerTerm leftovers (DVSynq AI replaces it)
Type: files; Name: "{localappdata}\Programs\DheerTerm\DheerTerm.exe"
Type: files; Name: "{group}\..\DheerTerm\*.lnk"
Type: dirifempty; Name: "{group}\..\DheerTerm"
Type: files; Name: "{userdesktop}\DheerTerm.lnk"

[Icons]
Name: "{group}\DVSynq AI"; Filename: "{app}\DVSynq.exe"; Comment: "Think. Connect. Command."; IconFilename: "{app}\icons\dvsynq-{#AppVer}.ico"; AppUserModelID: "Dheeraj.DVSynqAI"
Name: "{group}\DVSynq AI (browser window)"; Filename: "{app}\DVSynq.exe"; Parameters: "--browser"; IconFilename: "{app}\icons\dvsynq-{#AppVer}.ico"
Name: "{group}\DVSynq AI self test"; Filename: "{app}\Smoke_Test.bat"
Name: "{group}\DVSynq AI (debug start - shows errors)"; Filename: "{app}\DVSynq_Debug.bat"
Name: "{userdesktop}\DVSynq AI"; Filename: "{app}\DVSynq.exe"; Tasks: desktopicon; IconFilename: "{app}\icons\dvsynq-{#AppVer}.ico"; AppUserModelID: "Dheeraj.DVSynqAI"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
Name: "addpath"; Description: "Add the dvsynq command to PATH (use dvsynq in cmd / PowerShell)"

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; Tasks: addpath; Check: NeedsAddPath(ExpandConstant('{app}'))

[Run]
; refresh Windows' icon cache so the taskbar, Start menu and desktop show the new icon at once
Filename: "{sys}\ie4uinit.exe"; Parameters: "-show"; Flags: runhidden skipifdoesntexist
Filename: "{app}\DVSynq.exe"; Parameters: "--gui"; Description: "Launch DVSynq AI"; Flags: nowait postinstall skipifsilent

[Code]
function NeedsAddPath(Dir: string): boolean;
var
  OrigPath: string;
begin
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', OrigPath) then
  begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(OrigPath) + ';') = 0;
end;

// an update ends open connections: ask first, unless it was started with /SILENT or /VERYSILENT
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID <> wpReady) or WizardSilent then
    exit;
  if FileExists(ExpandConstant('{userappdata}\DVSynq\runtime.json')) then
    Result := MsgBox('DVSynq seems to be open. Setup closes it now: open connections, tunnels and transfers end.' + #13#10#13#10 + 'Your sessions and settings stay.' + #13#10#13#10 + 'Continue?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
end;

// the folder that this setup added to PATH goes away with the program
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  P, Dir: string;
  N: Integer;
begin
  if CurUninstallStep <> usPostUninstall then
    exit;
  if not RegQueryStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', P) then
    exit;
  Dir := ExpandConstant('{app}');
  N := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(P) + ';');
  if N = 0 then
    exit;
  Delete(P, N, Length(Dir) + 1);
  if (Length(P) > 0) and (P[Length(P)] = ';') then
    Delete(P, Length(P), 1);
  RegWriteExpandStringValue(HKEY_CURRENT_USER, 'Environment', 'Path', P);
end;

// end every running DVSynq / DheerTerm copy (a hidden one would otherwise keep the old version in charge)
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  rc: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM DVSynq.exe', '', SW_HIDE, ewWaitUntilTerminated, rc);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM DheerTerm.exe', '', SW_HIDE, ewWaitUntilTerminated, rc);
  DeleteFile(ExpandConstant('{userappdata}\DVSynq\runtime.json'));
  Result := '';
end;
