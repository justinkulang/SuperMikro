# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Collect data files for various packages
datas = []
datas += collect_data_files('weasyprint')
datas += collect_data_files('reportlab')
datas += collect_data_files('babel')
datas += collect_data_files('flask_babel')

# Add HTML templates and static files
datas += [
    ('login.html', '.'),
    ('mikrotik_userman_dashboard.html', '.'),
    ('config.json', '.'),
    ('.env.example', '.'),
]

# Add translations if they exist
if os.path.exists('translations'):
    datas += [('translations', 'translations')]

# Collect hidden imports
hiddenimports = []
hiddenimports += collect_submodules('weasyprint')
hiddenimports += collect_submodules('reportlab')
hiddenimports += collect_submodules('babel')
hiddenimports += collect_submodules('flask_babel')
hiddenimports += [
    'librouteros',
    'qrcode',
    'qrcode.image.styledpil',
    'qrcode.image.styles.moduledrawers',
    'PIL',
    'PIL._tkinter_finder',
    'cffi',
    'cryptography',
    'dns',
    'dns.resolver',
    'dns.reversename',
    'flask_cors',
    'werkzeug.security',
    'email.mime.multipart',
    'email.mime.text',
    'email.mime.base',
    'email.encoders',
]

a = Analysis(
    ['launcher.py'],
    pathex=[],
    binaries=[],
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
    [],
    exclude_binaries=True,
    name='MikrotikHotspotManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico' if os.path.exists('icon.ico') else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='MikrotikHotspotManager',
)