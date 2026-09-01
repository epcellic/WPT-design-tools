# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

project_root = Path(SPECPATH)
icon_path = project_root / 'assets' / 'icon.png'
version_values = {}
exec((project_root / 'version.py').read_text(encoding='utf-8'), version_values)
build_name = version_values['BUILD_NAME']

datas = [(str(icon_path), 'assets')]
binaries = []
hiddenimports = ['pyvistaqt', 'vtkmodules', 'vtkmodules.all', 'PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets', 'core.language', 'core.calculator', 'core.material_model', 'core.parameter_model', 'core.inductance_formulas', 'core.visualizer', 'core.file_manager', 'core.model_validation', 'gui.splash_screen', 'gui.coil_panel', 'gui.coil_pair_preview', 'gui.system_panel', 'gui.main_window', 'gui.viewer_3d', 'gui.theme']
hiddenimports += collect_submodules('pyvista')
hiddenimports += collect_submodules('vtk')
tmp_ret = collect_all('pyvistaqt')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=2,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [('O', None, 'OPTION'), ('O', None, 'OPTION')],
    name=build_name,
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
    icon=[str(icon_path)],
)
