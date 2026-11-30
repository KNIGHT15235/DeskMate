; Target compiler: Inno Setup 7.1.1 x64. Invoked by build_installer.ps1.
; Bundle and version values come from the audited EXE build, never private config.
#ifndef BundleDir
  #error Build with scripts/build_installer.ps1
#endif

[Setup]
AppId={{1D63E7C6-2AF9-4A78-B3C7-8D6AFD7B07F0}
AppName=DeskMate（桌伴）
AppVersion={#DesktopVersion}
AppVerName=DeskMate（桌伴）{#DesktopVersion}
AppPublisher=DeskMate contributors
AppPublisherURL=https://github.com/KNIGHT15235/DeskMate
DefaultDirName={localappdata}\Programs\DeskMate
DefaultGroupName=DeskMate
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible and not arm64
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19045
OutputDir={#OutputDir}
OutputBaseFilename=DeskMate-Setup-{#DesktopVersion}
VersionInfoVersion={#WindowsVersion}
VersionInfoTextVersion={#DesktopVersion}
VersionInfoProductVersion={#WindowsVersion}
VersionInfoProductTextVersion={#DesktopVersion}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\DeskMate.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
RestartApplications=no
Uninstallable=yes
; No InstallDelete/UninstallDelete or workspace migration. Only files recorded
; by this installer are removed. Preferences, logs and workspaces are external.

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\DeskMate"; Filename: "{app}\DeskMate.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\DeskMate"; Filename: "{app}\DeskMate.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\DeskMate.exe"; Description: "Open DeskMate"; Flags: postinstall nowait skipifsilent unchecked
