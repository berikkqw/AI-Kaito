#define AppVersion "0.49.0"
[Setup]
AppId={{830BFA69-2F8B-4C74-A351-9143B6D124F1}
AppName=Do AI Island
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\DoAI
DefaultGroupName=Do AI
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=DoAI-0.49.0-Setup
Compression=lzma2/fast
LZMANumBlockThreads=2
LZMADictionarySize=16384
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\DoAI.exe
[Files]
Source: "..\dist\companion-048\DoAI\*"; DestDir: "{app}"; Excludes: "__pycache__\*,*.pyc,*.log,*.lib,*.pdb,*.h,*.hpp,*.a"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Do AI"; Filename: "{app}\DoAI.exe"
Name: "{autodesktop}\Do AI"; Filename: "{app}\DoAI.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Run]
Filename: "{app}\DoAI.exe"; Description: "Launch Do AI"; Flags: nowait postinstall skipifsilent
; User data and Claude settings are deliberately retained on uninstall.

