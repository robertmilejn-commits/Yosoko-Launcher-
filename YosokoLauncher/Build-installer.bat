@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=
py --version >nul 2>nul && set PY=py
if not defined PY python --version >nul 2>nul && set PY=python
if not defined PY goto nopy
echo Собираю программу, это займёт несколько минут...
%PY% -m pip install -q pywebview "minecraft-launcher-lib>=6.0" pyinstaller
%PY% -m PyInstaller --noconfirm --onefile --noconsole --name YosokoLauncher --icon yosoko.ico --add-data "ui;ui" --collect-data minecraft_launcher_lib --collect-all webview launcher.py
if not exist dist\YosokoLauncher.exe goto fail
set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" goto noinno
"%ISCC%" installer.iss
echo.
echo Готово! Установщик: Output\YosokoLauncher_Setup.exe
goto end
:noinno
echo.
echo Программа готова: dist\YosokoLauncher.exe
echo Чтобы сделать установщик, поставь Inno Setup (бесплатно): https://jrsoftware.org/isdl.php
echo Потом запусти этот файл ещё раз.
goto end
:nopy
echo Python не найден. Сначала один раз запусти файл Start.bat.
goto end
:fail
echo Не получилось собрать exe. Сделай скриншот окна и пришли мне.
:end
pause
