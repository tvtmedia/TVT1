#define MyAppName "Owlhouse Studio"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Owlhouse Studio"
#define MyAppExeName "OwlhouseStudio.exe"

[Setup]
AppId={{9FBD5A4B-3A9B-4D83-9C20-8A1E0A1E0101}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Owlhouse Studio
DefaultGroupName=Owlhouse Studio
OutputDir=Output
OutputBaseFilename=OwlhouseStudio-Setup-{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\OwlhouseStudio.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Owlhouse Studio"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Owlhouse Studio"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Khởi chạy Owlhouse Studio"; Flags: postinstall nowait skipifsilent
