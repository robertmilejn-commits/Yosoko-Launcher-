@echo off
chcp 65001 >nul
title Yosoko Launcher - Запуск
color 0B

echo ============================================================
echo  YOSOKO LAUNCHER - ЗАПУСК ЧЕРЕЗ PYTHON
echo ============================================================
echo.

:: ПРОВЕРКА PYTHON
echo [1/3] Проверяю Python...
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

:: УСТАНОВКА ЗАВИСИМОСТЕЙ
echo [2/3] Проверяю зависимости...
echo   Если что-то не установлено - поставлю автоматически.
python -m pip install --upgrade pip --quiet
pip install pywebview minecraft-launcher-lib keyring --quiet
if errorlevel 1 (
    color 0C
    echo ОШИБКА: не удалось установить зависимости.
    echo Попробуй вручную: pip install pywebview minecraft-launcher-lib keyring
    echo.
    pause
    exit /b 1
)
echo   Готово.
echo.

:: ЗАПУСК ЛАУНЧЕРА
echo [3/3] Запускаю Yosoko Launcher...
echo   Для остановки нажми Ctrl+C в этом окне.
echo.
echo ============================================================
echo.
python launcher.py

:: КОД ВЫХОДА
if errorlevel 1 (
    color 0C
    echo.
    echo ============================================================
    echo  ЛАУНЧЕР ЗАВЕРШЁН С ОШИБКОЙ
    echo ============================================================
    echo.
    echo Смотри вывод выше для деталей.
    echo Частые причины:
    echo   - порт уже занят (другой экземпляр лаунчера)
    echo   - ошибка в launcher.py
    echo   - не хватает файлов в папке ui
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  ЛАУНЧЕР ЗАВЕРШЁН НОРМАЛЬНО
echo ============================================================
echo.
pause
