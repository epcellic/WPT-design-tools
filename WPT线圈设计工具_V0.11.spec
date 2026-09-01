# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

datas = [('c:\\Users\\admin\\Desktop\\线圈电感设计工具\\assets\\icon.png', 'assets')]
binaries = []
hiddenimports = ['pyvistaqt', 'vtkmodules', 'vtkmodules.all', 'PyQt6.QtCore', 'PyQt6.QtGui', 'PyQt6.QtWidgets', 'core.language', 'core.calculator', 'core.material_model', 'core.inductance_formulas', 'core.visualizer', 'core.file_manager', 'core.model_validation', 'gui.splash_screen', 'gui.coil_panel', 'gui.coil_pair_preview', 'gui.system_panel', 'gui.main_window', 'gui.viewer_3d', 'gui.theme', 'core.parameter_model']
hiddenimports += collect_submodules('pyvista')
hiddenimports += collect_submodules('vtk')
tmp_ret = collect_all('pyvistaqt')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['c:\\Users\\admin\\Desktop\\线圈电感设计工具\\main.py'],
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
    name='WPT线圈设计工具_V0.11',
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
    icon=['c:\\Users\\admin\\Desktop\\线圈电感设计工具\\assets\\icon.png'],
)
