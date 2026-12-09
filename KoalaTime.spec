# -*- mode: python ; coding: utf-8 -*-

import os

import PySide6


qt_translations = os.path.join(os.path.dirname(PySide6.__file__), 'translations')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        (os.path.join(qt_translations, 'qtbase_ru.qm'), 'PySide6/translations'),
        (os.path.join(qt_translations, 'qtbase_en.qm'), 'PySide6/translations'),
    ],
    hiddenimports=[],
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
    name='Koala Time',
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
    icon=['assets/koala.ico'],
)
