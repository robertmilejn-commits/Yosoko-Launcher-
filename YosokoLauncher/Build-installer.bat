@echo off
chcp 65001 >nul
title Yosoko Launcher - Сборка
color 0A

echo ============================================================
echo  YOSOKO LAUNCHER - СБОРКА EXE
echo ============================================================
echo.

:: ПРОВЕРКА PYTHON
echo [1/5] Проверяю Python...
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo ОШИБКА: Python не найден.
    echo Установи Python 3.10+ с python.org и добавь в PATH.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo   Найдено: %PYVER%
echo.

:: ОЧИСТКА СТАРЫХ АРТЕФАКТОВ
echo [2/5] Чищу старые файлы сборки...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist YosokoLauncher.spec.bak del /q YosokoLauncher.spec.bak
echo   Готово.
echo.

:: УСТАНОВКА ЗАВИСИМОСТЕЙ
echo [3/5] Устанавливаю зависимости...
echo   Это может занять несколько минут при первом запуске.
python -m pip install --upgrade pip --quiet
pip install pywebview minecraft-launcher-lib keyring pyinstaller --quiet
if errorlevel 1 (
    color 0C
    echo ОШИБКА: не удалось установить зависимости.
    echo Попробуй: pip install pywebview minecraft-launcher-lib keyring pyinstaller
    echo.
    pause
    exit /b 1
)
echo   Готово.
echo.

:: СБОРКА ЧЕРЕЗ PYINSTALLER
echo [4/5] Собираю YosokoLauncher.exe через PyInstaller...
echo   Это займёт 1-3 минуты.
echo.
pyinstaller YosokoLauncher.spec --noconfirm --log-level INFO
if errorlevel 1 (
    color 0C
    echo.
    echo ОШИБКА: сборка не удалась.
    echo Смотри вывод выше для деталей.
    echo Частые причины:
    echo   - не хватает файлов в папке ui (index.html, bg.jpg, three.min.js)
    echo   - не хватает yosoko.ico в корне папки
    echo   - ошибка в launcher.py (синтаксис)
    echo.
    pause
    exit /b 1
)
echo.

:: ПРОВЕРКА РЕЗУЛЬТАТА
echo [5/5] Проверяю результат...
if not exist dist\YosokoLauncher.exe (
    color 0C
    echo ОШИБКА: dist\YosokoLauncher.exe не найден после сборки.
    echo.
    pause
    exit /b 1
)

for %%A in (dist\YosokoLauncher.exe) do set EXESIZE=%%~zA
echo   dist\YosokoLauncher.exe создан.
echo   Размер: %EXESIZE% байт.
echo.

:: ОПЦИОНАЛЬНО: ЗАПУСК INNO SETUP
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
    echo ============================================================
    echo  Inno Setup найден. Собрать установщик? (Y/N)
    echo ============================================================
    set /p BUILDSETUP="Введи Y для сборки установщика: "
    if /i "%BUILDSETUP%"=="Y" (
        echo.
        echo Собираю установщик через Inno Setup...
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
        if errorlevel 1 (
            color 0E
            echo Предупреждение: установщик не собрался.
            echo Но exe готов и работает.
        ) else (
            echo Установщик создан: Output\YosokoLauncher_Setup.exe
        )
        echo.
    )
) else (
    echo Inno Setup не найден - установщик не собирается.
    echo Если нужен установщик, установи Inno Setup 6:
    echo   https://jrsoftware.org/isdl.php
    echo.
)

color 0A
echo ============================================================
echo  СБОРКА ЗАВЕРШЕНА УСПЕШНО
echo ============================================================
echo.
echo  Готовый файл: dist\YosokoLauncher.exe
echo  Запусти его двойным кликом для проверки.
echo.
echo  АЛЬТЕРНАТИВА: в репозитории настроен GitHub Actions.
echo  Коммит в main -> вкладка Actions -> Artifacts -> скачай zip.
echo  Это не требует Python и PyInstaller на твоём ПК.
echo.
pause
