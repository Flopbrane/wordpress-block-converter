# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from pathlib import Path

dictionary_data = [
    (str(load_file_path), str(load_file_path.parent.relative_to(Path(SPECPATH))))
    for load_file_path in sorted((Path(SPECPATH) / 'dictionaries').rglob('*.json'))
]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=dictionary_data + [
        ('config.example.json', '.'),
        ('correct_data.json', '.'),
    ],
    hiddenimports=collect_submodules('blocks'),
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
    [],
    exclude_binaries=True,
    name='wp-converter314',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    contents_directory='_internal',
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='wp-converter314',
)
