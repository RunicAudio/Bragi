; Bragi Windows installer
; Compiled by GitHub Actions after the Flet Windows build.
; Installs once under Program Files for every Windows user on the device.

#define AppId "{{com.runicaudio.bragi}}"
#define AppName "Bragi"
#define AppExe "bragi.exe"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Arthur Belanger (RunicAudio)
AppCopyright=Copyright (C) 2026 Arthur Belanger. All rights reserved.
AppPublisherURL=https://github.com/RunicAudio
AppSupportURL=https://github.com/RunicAudio/Bragi/issues
AppUpdatesURL=https://github.com/RunicAudio/Bragi/releases
AppComments=Developed and owned by Arthur Belanger under RunicAudio. All rights reserved.
DefaultDirName={autopf}\Bragi
DefaultGroupName=Bragi
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=build\flutter\windows\runner\resources\app_icon.ico
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=build\installer
OutputBaseFilename=Bragi-{#AppVersion}-setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "build\windows\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Bragi"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Bragi"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch Bragi"; Flags: nowait postinstall skipifsilent
