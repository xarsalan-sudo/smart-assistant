[Setup]
AppId={{B7A1C9E4-3F52-4D8A-9C1E-6A2D5F0B8E31}
AppName=Smart Assistant
AppVersion=1.0.0
AppPublisher=Arsalan Ashraf
AppPublisherURL=https://github.com/xarsalan-sudo/smart-assistant
AppSupportURL=mailto:mymsac113@hotmail.com
DefaultDirName={autopf}\Smart Assistant
DefaultGroupName=Smart Assistant
PrivilegesRequired=lowest
SetupIconFile=icon.ico
LicenseFile=LICENSE.txt
InfoBeforeFile=INFO.txt
OutputDir=installer
OutputBaseFilename=SmartAssistant-Setup-1.0.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\SmartAssistant.exe

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\SmartAssistant\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Smart Assistant"; Filename: "{app}\SmartAssistant.exe"
Name: "{autodesktop}\Smart Assistant"; Filename: "{app}\SmartAssistant.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SmartAssistant.exe"; Description: "Open Smart Assistant"; Flags: nowait postinstall skipifsilent
