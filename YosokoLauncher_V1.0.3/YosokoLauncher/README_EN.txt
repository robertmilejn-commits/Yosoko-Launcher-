YOSOKO LAUNCHER V1.0.3 (English guide)

START
 Double-click Start.bat. Python and the required libraries are installed automatically.
 Windows may show "Windows protected your PC": click "More info" -> "Run anyway".

LANGUAGE
 Settings -> Launcher -> Language (Русский / English). On the first start the language follows Windows.

BUILD AN EXE / INSTALLER
 Double-click Build-installer.bat. The program appears in dist\YosokoLauncher.exe.
 For a setup wizard install Inno Setup (https://jrsoftware.org/isdl.php) and run the file again:
 the installer will be in Output\YosokoLauncher_Setup.exe.
 Automatic GitHub releases: see INSTRUCTION_EXE.txt (Russian) and .github\workflows\release.yml.

FEATURES
 - Instances (own folder per instance), Fabric / Forge / Vanilla, offline, Microsoft and Ely.by sign-in.
 - Mods, resource packs, shaders and maps from Modrinth and CurseForge (CurseForge needs your own API key).
 - Friends: share an instance code, your friend confirms the mod list and gets the same version and files.
 - Live game log, crash cause detection, safe log copy (tokens are hidden), support report.
 - Tokens are stored in the Windows Credential Manager. Settings are written safely with a backup.

SKIN
 Upload a 64x64 PNG in Settings -> Skin. Microsoft: sent to your account. Offline: applied via CustomSkinLoader
 (Fabric/Forge instances, visible only to you). Ely.by: change the skin on ely.by.

NEW IN v3.0
 - Modrinth modpacks: Mods -> "Modpacks" -> "Install as instance". Files are verified by checksums.
 - Import / export: "+ Add instance" -> "Import from file (.mrpack)" and "Export to file (.mrpack)" on the right.
   Worlds are included only if you tick the box. The .mrpack format also works in other launchers (e.g. Prism).
 - Update check: Settings -> Launcher -> set your GitHub repository (owner/repository) after the first release.
 - NeoForge (Minecraft 1.20.2+). Old versions: Java 8 is downloaded automatically for versions below 1.17; Fabric needs 1.14+.
 - New launcher and exe icon.

NEW IN v3.0
 - New icon on the exe and on the launcher window. If Windows still shows the old icon: rebuild the exe and run Fix-icon.bat.
 - Mods -> "Installed": list, disable / enable / delete. "Check mod updates" finds new versions on Modrinth (worlds are backed up first).
 - Mods -> "Worlds and backups": world backups and restore (restoring creates a new world, the old one is untouched).
 - Servers: status (online, players, version, ping). Screenshots tab. Duplicate instance, search, sort, groups.
 - Per-instance Java path and JVM arguments.

NEW IN v3.0: LIQUID GLASS THEME
 - Settings -> Launcher -> Theme: Prism (calm) or Liquid Glass (frosted glass on a living background).
 - Blurred glass panels, a highlight that follows the cursor, a selection that glides between instances, springy dialogs.
   The background is ui\bg.jpg: replace it with your own picture (same file name).
 - "Enhanced glass effects" adds refraction on the launch button and dialogs and a slowly moving background. Turn it off if it lags.

BANANA ID (tab at the top)
 - Checks the profile and logs without AI, using a rule set: Java, memory, mods, dependencies, conflicts, versions, GPU driver.
 - Every finding has advice and a fix button: switch Java, set memory, disable a mod, find the missing mod.
 - "Support report" copies a report with tokens hidden. A link to get a CurseForge key is there too.

THEMES
 - Settings -> Launcher -> Theme: Yosoko (default), Liquid Glass, Banana.
 - The launcher name follows the theme: Yosoko Launcher, Liquid Yosoko Launcher, Banana Launcher.
 - Banana: dark style with a banana accent, pixel logo and the Monocraft font (Cyrillic supported), calm animations.

LAUNCH ANIMATION
 - While the game starts or files download, a frame-by-frame pixel icon spins above the progress bar: the Y logo, or a banana in the Banana theme.

STARTUP SPLASH
 - When the launcher opens, a frame-by-frame splash plays for about two seconds (Y logo, or a banana in the Banana theme), then the window appears.
