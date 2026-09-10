# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

block_cipher = None

# Collect dynamic extensions and data files for native packages
sqlite_vec_datas = collect_data_files('sqlite_vec')
sqlite_vec_binaries = collect_dynamic_libs('sqlite_vec')
playwright_datas = collect_data_files('playwright')
browserforge_datas = collect_data_files('browserforge')
apify_datas = collect_data_files('apify_fingerprint_datapoints')

# Determine console mode: headless in production, terminal in development
is_production = os.environ.get("MEIKO_PRODUCTION_BUILD", "0") == "1"
show_console = not is_production

a = Analysis(
    ['main.py'],
    pathex=['.', 'config'],
    binaries=sqlite_vec_binaries,
    datas=[
        ('Tenglish.md', '.'),
        ('prompt.md', '.'),
        ('config/defaults.json', 'config'),
        ('personality/personalities', 'personality/personalities'),
    ] + sqlite_vec_datas + playwright_datas + browserforge_datas + apify_datas,
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'pydantic',
        'sqlite3',
        'config_manager',
        'path_utils',
        'sqlite_vec',
        'apscheduler',
        'apscheduler.schedulers.background',
        'playwright',
        'playwright.sync_api',
        'google.auth',
        'google.auth.transport.requests',
        'google_auth_oauthlib',
        'googleapiclient',
        'googleapiclient.discovery',
        'scrapling',
        'bs4',
        'readability',
        'readability.readability',
        'lxml',
        'lxml.html',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='meiko-backend',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=show_console, # console=False when MEIKO_PRODUCTION_BUILD=1
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='meiko-backend',
)
