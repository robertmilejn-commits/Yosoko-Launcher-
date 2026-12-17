# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

# Явно указываем все файлы
datas = [
    ('ui/index.html', 'ui'),
    ('ui/bg.jpg', 'ui'),
    ('ui/three.min.js', 'ui'),
    ('yosoko.ico', '.'),
]
binaries = []
hiddenimports = ['keyring.backends.Windows']

# Собираем данные из minecraft_launcher_lib
datas += collect_data_files('minecraft_launcher_lib')

# Собираем все подмодули keyring
hiddenimports += collect_submodules('keyring')

# Собираем всё из webview (pywebview)
tmp_ret = collect_all('webview')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

a = Analysis(
    ['launcher.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='YosokoLauncher',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['yosoko.ico'],
    # Метаданные для свойств exe
    version='3.0.0.0',
)
