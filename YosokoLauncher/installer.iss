; ---------------------------------------------------------------
; Yosoko Launcher - Inno Setup script
; Собирает установщик из dist\YosokoLauncher.exe
; ---------------------------------------------------------------

[Setup]
AppName=Yosoko Launcher
AppVersion=3.1
AppVerName=Yosoko Launcher 3.1
AppPublisher=Yosoko
AppPublisherURL=https://github.com/robertmilejn-commits/Yosoko-Launcher-
DefaultDirName={autopf}\Yosoko
DefaultGroupName=Yosoko Launcher
OutputBaseFilename=YosokoLauncher_Setup
SetupIconFile=yosoko.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\YosokoLauncher.exe
UninstallDisplayName=Yosoko Launcher
LicenseFile=

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; onefile-режим (как в твоём spec): один exe
Source: "dist\YosokoLauncher.exe"; DestDir: "{app}"; Flags: ignoreversion
; если переключишь spec на onedir - раскомментируй строку ниже и закомментируй верхнюю:
; Source: "dist\YosokoLauncher\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Yosoko Launcher"; Filename: "{app}\YosokoLauncher.exe"
Name: "{autodesktop}\Yosoko Launcher"; Filename: "{app}\YosokoLauncher.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\YosokoLauncher.exe"; Description: "{cm:LaunchProgram,Yosoko Launcher}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; удаляем только сам лаунчер, папку .yosoko (миры, профили, настройки) НЕ трогаем -
; это данные пользователя, их лаунчер чистит сам или юзер руками
Type: files; Name: "{app}\YosokoLauncher.exe"
