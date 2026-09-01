"""当前正式版本的 PyInstaller 打包脚本。

版本号从 ``version.py`` 读取，升级版本时无需创建新的打包脚本。
"""

import PyInstaller.__main__
import os
import sys
from version import APP_VERSION, BUILD_NAME

# 设置输出编码为UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

# 获取当前目录
current_dir = os.path.dirname(os.path.abspath(__file__))
icon_path = os.path.join(current_dir, 'assets', 'icon.png')

# PyInstaller参数
args = [
    os.path.join(current_dir, 'main.py'),  # 正式主程序入口
    f'--name={BUILD_NAME}',             # 应用名称
    f'--icon={icon_path}',              # 应用图标
    '--windowed',                       # 无控制台窗口
    '--onefile',                        # 打包成单个exe文件
    '--clean',                          # 清理临时文件
    '--noconfirm',                      # 不询问确认

    # 添加数据文件
    f'--add-data={icon_path};assets',   # 保留 assets/icon.png 资源路径

    # 隐藏导入（确保所有依赖都被包含）
    '--hidden-import=pyvistaqt',
    '--hidden-import=vtkmodules',
    '--hidden-import=vtkmodules.all',
    '--hidden-import=PyQt6.QtCore',
    '--hidden-import=PyQt6.QtGui',
    '--hidden-import=PyQt6.QtWidgets',
    '--hidden-import=core.language',
    '--hidden-import=core.calculator',
    '--hidden-import=core.material_model',
    '--hidden-import=core.inductance_formulas',
    '--hidden-import=core.visualizer',
    '--hidden-import=core.file_manager',
    '--hidden-import=core.model_validation',
    '--hidden-import=gui.splash_screen',
    '--hidden-import=gui.coil_panel',
    '--hidden-import=gui.coil_pair_preview',
    '--hidden-import=gui.system_panel',
    '--hidden-import=gui.main_window',
    '--hidden-import=gui.viewer_3d',
    '--hidden-import=gui.theme',
    '--hidden-import=core.parameter_model',

    # 收集子包
    '--collect-submodules=pyvista',
    '--collect-submodules=vtk',
    '--collect-all=pyvistaqt',

    # 优化
    '--optimize=2',
]

# 运行PyInstaller
if __name__ == '__main__':
    os.chdir(current_dir)
    print("=" * 60)
    print(f"开始打包WPT线圈设计工具 {APP_VERSION}")
    print("=" * 60)
    print("\n这可能需要5-10分钟时间，请耐心等待...\n")

    PyInstaller.__main__.run(args)

    print("\n" + "=" * 60)
    print("✅ 打包完成！")
    print("=" * 60)
    print(f"\n可执行文件位于: dist/{BUILD_NAME}.exe")
    print("\n使用说明:")
    print(f"  1. 直接双击运行 {BUILD_NAME}.exe")
    print("  2. 首次启动需要10-15秒（解压临时文件），期间会显示启动页")
    print("  3. 可以复制到其他Windows电脑运行（无需安装Python）")
    print("\n快捷键:")
    print("  Ctrl+N  - 新建")
    print("  Ctrl+Q  - 退出")
    print("  F5      - 重新计算")
    print("\n切换语言:")
    print("  Settings → Language → 中文/English")
    print("\n文件大小: 约200-300MB（包含所有依赖库）")
    print("=" * 60)
