# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('dictionaries/table_block_templates.json', 'dictionaries'),
        ('dictionaries/lint_reference.json', 'dictionaries'),
        ('dictionaries/conversion_rules.json', 'dictionaries'),
        ('dictionaries/block_templates.json', 'dictionaries'),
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
    name='wp-converter',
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
    name='wp-converter',
)
