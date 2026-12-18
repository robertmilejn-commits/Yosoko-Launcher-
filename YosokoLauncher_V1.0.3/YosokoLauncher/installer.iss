[Setup]
AppName=Yosoko Launcher
AppVersion=1.0.3
AppPublisher=Yosoko
DefaultDirName={autopf}\Yosoko Launcher
DefaultGroupName=Yosoko Launcher
OutputBaseFilename=YosokoLauncher_Setup
OutputDir=Output
Compression=lzma2
SolidCompression=yes
SetupIconFile=yosoko.ico
UninstallDisplayIcon={app}\YosokoLauncher.exe
PrivilegesRequired=lowest
WizardStyle=modern

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Ярлыки:"

[Files]
Source: "dist\YosokoLauncher.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Yosoko Launcher"; Filename: "{app}\YosokoLauncher.exe"
Name: "{autodesktop}\Yosoko Launcher"; Filename: "{app}\YosokoLauncher.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\YosokoLauncher.exe"; Description: "Запустить Yosoko Launcher"; Flags: nowait postinstall skipifsilent
