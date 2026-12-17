YOSOKO LAUNCHER v3.1

Launch: double-click Start.bat (Python installs itself if missing).
Profiles, Modrinth mods, servers, 3D skin, settings: all inside the window.

Microsoft sign-in: requires an Azure Client ID
 - portal.azure.com -> App registrations -> New registration
 - Accounts: Personal Microsoft accounts only
 - Redirect URI (Public client/native): https://login.live.com/oauth20_desktop.srf
 - Paste the Application (client) ID into Settings -> Account -> Microsoft
Offline mode works out of the box.

Game files and profiles live in the .yosoko folder in your home directory.

SKIN
 - Upload a 64x64 PNG on the main screen.
 - Microsoft account: the skin is sent to your Minecraft account and everyone sees it.
 - Offline: the skin is saved, and when launching a Fabric/Forge build the launcher
   installs the CustomSkinLoader mod automatically. The skin is visible only to you
   in your game; servers won't show it to others.
 - For a Vanilla profile the in-game skin is not applied.

CURSEFORGE
 - Get a free API key at console.curseforge.com and paste it into Settings, the "Launcher" section.
 - Mods tab: Modrinth / CurseForge switch.
 - If a mod author forbids launcher downloads, the mod page opens: download the file manually.

ELY.BY (login without a Minecraft license)
 - Settings -> Account -> Ely.by: login (or e-mail) and password from ely.by, plus a code if 2FA is on.
 - The launcher downloads authlib-injector itself and attaches it on launch. The password is not saved.
 - The Ely.by skin is visible in-game and is pulled into the launcher automatically; change it on ely.by.
 - Works in singleplayer and on servers with Ely.by support or without license checks.

THEMES
 - Settings -> Launcher -> Theme: Purple, Dark, Minimal (black-and-white),
   Prism (calm), Liquid Glass (frosted glass on a live background), Banana.
 - The choice is saved. The window title changes with the theme:
   Yosoko Launcher / Liquid Yosoko Launcher / Banana Launcher.

BANANA (new in v3.1)
 - Banana theme: yellow-brown palette, falling bananas on the background,
   banana animations for cards, the launch button turns banana-colored.
   Enable it in Settings -> Launcher -> Theme -> Banana.
 - Banana ID: a unique player identifier like Banana#XXXX
   (computed from the nickname, unique per player, shown next to the account).
 - Banana ID tab: a log analyzer. Click "Analyze logs" and the launcher,
   without the internet, reads latest.log and crash reports, finds the cause
   (out of RAM, wrong Java, mod conflict, Mixin error, GPU failure, network issue)
   and gives a Banana Score from 0 to 100 plus concrete advice: what to change and where.
   Not just a log, but a hint: "increase memory", "switch Java", "remove a mod".

INSTALLER (EXE)
 1. Double-click Build-installer.bat. After a few minutes dist\YosokoLauncher.exe appears (a ready program).
 2. To get an actual installer, install the free Inno Setup once (jrsoftware.org/isdl.php)
    and run Build-installer.bat again.
 3. The installer will be here: Output\YosokoLauncher_Setup.exe. You can send it to friends.
 4. ALTERNATIVE (no Python or PyInstaller on your PC):
    GitHub Actions is configured in the repo. Just commit to main —
    a couple of minutes later the Actions tab shows a ready exe archive (Artifacts).
    Download and run, without building anything locally.

MODS, RESOURCE PACKS, SHADERS, MAPS
 - Mods tab: categories on top (Mods / Resource packs / Shaders / Maps), source (Modrinth / CurseForge)
   and sorting (popular / new / recently updated).
 - Maps are only on CurseForge. Shaders need the Iris mod.
 - Everything goes into the selected build folder: mods, resourcepacks, shaderpacks, saves.

FRIENDS (the "Friends" tab)
 Host:
  1. Pick your build, in "Friends" enter the world address (IP:port) and click "Create code".
  2. Send the code to a friend in any messenger.
 Friend:
  1. "Add friend": name and paste the code.
  2. Click "Connect". The launcher creates a "Friend: name" build, downloads the same mods and resource packs
     (exact file versions) and launches the game on the right version with the world address.
 Important:
  - Only files found on Modrinth are taken. The rest are shown as "not found".
  - Resource packs are downloaded but must be enabled in-game (Settings -> Resource packs).
  - For a friend to join over the internet, the world must be reachable from outside (port forwarding, playit.gg, Radmin VPN, etc.).

CHECKING THE CURSEFORGE KEY
 Settings -> Launcher -> "Check key" shows the exact CurseForge response.

INTERFACE v2.1 (Prism style)
 - A grid of builds, on the right the panel of the selected build (Launch / Stop, edit, mods, friends, servers, folder, log, delete).
 - Bottom status bar: number of builds, memory, Minecraft and Java versions.

LOGS AND CRASHES
 - The game log streams in real time in the "Logs" tab.
 - On a crash the launcher opens the log, shows the "Possible cause" and reads crash-reports and latest.log.
 - "Copy log" and "Save to file" hide tokens and UUID: they are replaced with [HIDDEN].
 - The Banana ID tab does the same but nicer: it gives a Banana Score and step-by-step advice.

TOKEN SECURITY (v3.0)
 - Microsoft and Ely.by tokens and the CurseForge key are stored in the Windows Credential Manager, not in config.json.
 - Old tokens from config.json are migrated to the store automatically on first launch.
 - If the store is unavailable, the launcher warns in Settings and tokens stay in config.json.
 - To view entries: Control Panel -> Credential Manager -> Windows Credentials (YosokoLauncher).

RELIABILITY (v3.0)
 - Settings are written safely (via a temp file) and copied to config.json.bak.
   If config.json gets damaged, the launcher restores the backup and reports it.
 - Mods, resource packs, maps and authlib-injector are downloaded to a temp file, checked by checksum
   and only then placed into the folder. Network is retried up to 3 times.
 - Friend: before the first connection the launcher shows the mod list and asks for confirmation.
   A changed friend code requires confirmation again.
 - Before launch mods are checked: wrong loader, duplicates, broken and partially downloaded files.
 - A second launcher instance won't open (protection against corrupting settings).
 - New builds get Latin-named folders; renaming a build no longer touches the folder.
 - Logs -> "Report: copy / save": a safe report for support (tokens hidden).
 - A warning if more than 75% of PC memory is allocated.

LANGUAGES (v3.0)
 - Russian and English. Switcher: Settings -> Launcher -> Language. The choice is saved.
 - On first launch the language is picked from the Windows language.
 - Build, friend, server and mod names are not translated. Game logs stay in the game's language.

NEW IN v3.1
 - Banana theme: a full banana palette with falling bananas and banana animations.
 - Banana ID: a unique player identifier + a log-analyzer tab with a Banana Score
   and advice (switch Java, clear memory, find a mod conflict) — works offline.
 - The window title changes with the theme (Yosoko / Liquid Yosoko / Banana Launcher).
 - Building via GitHub Actions: commit to main -> a ready exe in the Actions tab -> Artifacts,
   without installing Python or PyInstaller on your computer.

NEW IN v3.0
 - Modrinth modpacks: Mods tab -> "Modpacks" -> "Install as build". The build is created itself
   (game version, loader, mods and settings), files are checked by checksums.
 - Import and export: "+ Add build" -> "Import from file (.mrpack)", and on the right "Export to file (.mrpack)".
   The .mrpack format opens in other launchers (e.g. Prism). Worlds are included in export only with a checkbox.
 - Update check: Settings -> Launcher -> specify a GitHub repository (owner/repository) after the first release.
   If a new version comes out, a banner with a download link appears at the top.
 - NeoForge (game versions 1.20.2 and newer) in all sections: builds, mods, friends, export.
 - Old versions: for games below 1.17 the launcher downloads Java 8 (jre-legacy) itself. Fabric is available from 1.14.
   Snapshots and old betas are enabled in Settings -> Launcher. Very old versions (pre-1.6) may need manual setup.
 - New launcher and exe icon.

NEW IN v3.0 (part 2)
 - Icon: the new icon is now on both the exe and the launcher window (including when launched via Start.bat).
   If Windows shows the old icon: rebuild the exe (Build-installer.bat) and run Fix-icon.bat.
 - Mods -> "Installed": a list of the build's mods, resource packs and shaders, with "Disable / Enable / Delete" buttons.
 - Mod updates: "Check mod updates" finds new versions on Modrinth. Worlds are copied before updating (can be disabled).
 - Mods -> "Worlds and backups": world backups and restore. Restore creates a new world and doesn't touch the old one.
 - Servers: status (online, players, version, ping) and a "Refresh status" button.
 - Screenshots: a tab in the top bar, opening and deleting.
 - Builds: "Duplicate build", search, sorting and groups (the "Group" field in "Edit").
 - Each build can have its own Java path and JVM arguments.

NEW IN v3.0: LIQUID GLASS THEME
 - Settings -> Launcher -> Theme: Prism (calm) or Liquid Glass (frosted glass on a live background).
 - Glass panels with blur, a highlight that follows the cursor, a smoothly "moving" build selection,
   bouncy window appearance. The background is in ui\bg.jpg; replace it with your own image (same filename).
 - The "Enhanced glass effects" switch enables refraction on the launch button and windows and slow background motion.
   If the launcher lags, turn it off.
