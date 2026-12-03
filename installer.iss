; Script Inno Setup cho ung dung Download video by LucTrung
; Tac gia: Luc Bao Trung (luctrung0808 / LucTrung)

#define MyAppName "Download video by LucTrung"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "LucTrung (luctrung0808)"
#define MyAppURL "https://github.com/luctrung0808"
#define MyAppRepoURL "https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung"
#define MyAppExeName "Download video by LucTrung.exe"

[Setup]
AppId={{9C2E7B1E-8C24-4D3E-9C1B-080810002026}
AppName=Download video by LucTrung
AppVersion={#MyAppVersion}
AppPublisher=LucTrung (luctrung0808)
AppPublisherURL=https://github.com/luctrung0808
AppSupportURL=https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung
AppUpdatesURL=https://github.com/luctrung0808/File-Exe-DownloadVideoByLucTrung/releases
AppCopyright=Copyright (C) 2026 LucTrung (luctrung0808)
VersionInfoVersion=1.0.0.0
VersionInfoCompany=LucTrung (luctrung0808)
VersionInfoDescription=Download video by LucTrung
VersionInfoCopyright=Copyright (C) 2026 LucTrung
LicenseFile=LICENSE
DefaultDirName={autopf}\Download video by LucTrung
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=dist\installer
OutputBaseFilename=Setup_Download_video_by_LucTrung
SetupIconFile=assets\app_icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startupicon"; Description: "Khoi dong cung Windows (chay ngam o khay he thong)"; GroupDescription: "Tuy chon khoi dong:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Go cai dat {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DownloadVideoByLucTrung"; ValueData: """{app}\{#MyAppExeName}"" --minimized"; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
