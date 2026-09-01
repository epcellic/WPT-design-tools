# 打包为Windows可执行文件

本项目包含打包脚本，可将应用程序打包成独立的Windows可执行文件（.exe）。

## 版本选择

项目提供三个打包脚本：

### 1. build_all.py（推荐）⭐
**交互式打包工具**，支持选择打包版本：
```powershell
py build_all.py
```

选项：
- `1` - 仅打包V1版本
- `2` - 仅打包V2版本（推荐）
- `3` - 同时打包V1和V2
- `q` - 退出

也可以命令行直接指定：
```powershell
py build_all.py 2    # 打包V2版本
py build_all.py 3    # 打包两个版本
```

### 2. build_exe_v2.py
**仅打包V2版本**（推荐版本）：
```powershell
py build_exe_v2.py
```

生成：`dist/WPT线圈设计工具_V2.exe`

### 3. build_exe.py
**仅打包V1版本**（原始版本）：
```powershell
py build_exe.py
```

生成：`dist/WPT线圈设计工具.exe`

---

## 完整打包步骤

### 步骤1：安装PyInstaller

```powershell
py -m pip install pyinstaller
```

### 步骤2：运行打包脚本

**推荐方式**（交互式）：
```powershell
py build_all.py
```

**或者直接打包V2**：
```powershell
py build_exe_v2.py
```

打包过程需要5-10分钟。完成后，可执行文件将位于 `dist/` 目录。

### 步骤3：测试EXE

```powershell
# 进入dist目录
cd dist

# 运行V2版本
.\WPT线圈设计工具_V2.exe

# 或运行V1版本
.\WPT线圈设计工具_V1.exe
```

### 步骤4：分发应用

打包完成后，您可以：
- 直接运行 `dist/WPT线圈设计工具_V2.exe`
- 将该exe文件复制到其他Windows计算机上运行（无需安装Python）
- 创建快捷方式到桌面或开始菜单

---

## 版本对比

| 特性 | V1版本 | V2版本 |
|------|--------|--------|
| 文件名 | WPT线圈设计工具_V1.exe | WPT线圈设计工具_V2.exe |
| 菜单栏 | ❌ | ✅ (File/View/Tools/Settings) |
| 3D预览 | 合并显示TX+RX | TX和RX各自独立预览 |
| 多语言 | ❌ 仅中文 | ✅ 中英文切换 |
| 推荐使用 | - | ⭐ 推荐 |

---

## 注意事项

### 1. 打包文件较大
- **文件大小**: 约200-300MB
- **原因**: 包含VTK、PyQt6和所有依赖库
- **优势**: 用户无需安装任何依赖

### 2. 首次运行较慢
- **首次启动**: 10-15秒（解压临时文件）
- **后续启动**: 5-8秒
- **正常现象**: PyInstaller单文件模式需要解压

### 3. 杀毒软件
- 某些杀毒软件可能误报
- 需要添加信任或临时禁用
- 这是PyInstaller打包的EXE常见问题

### 4. 图标
- 确保 `icon.png` 文件存在于项目根目录
- 图标将嵌入到EXE文件中

### 5. 清理临时文件
打包完成后，可以删除以下目录以节省空间：
```powershell
Remove-Item -Recurse -Force build
Remove-Item -Recurse -Force __pycache__
```

保留 `dist/` 目录，其中包含最终的EXE文件。

---

## 打包参数说明

### 关键参数

```python
'--windowed'            # 无控制台窗口（GUI应用）
'--onefile'             # 打包成单个EXE文件
'--clean'               # 清理临时文件
'--optimize=2'          # Python代码优化级别

# 数据文件
'--add-data=icon.png;.' # 包含图标

# 隐藏导入（确保依赖被包含）
'--hidden-import=pyvistaqt'
'--hidden-import=vtkmodules'
'--collect-submodules=pyvista'
'--collect-all=pyvistaqt'
```

### V2版本额外参数

```python
# V2特有的模块
'--hidden-import=core.language'
'--hidden-import=gui.coil_panel_v2'
'--hidden-import=gui.main_window_v2'
```

---

## 故障排除

### 问题1: 打包失败 - 找不到模块

**解决方案**:
```powershell
# 确保所有依赖已安装
py -m pip install -r requirements.txt

# 更新PyInstaller
py -m pip install --upgrade pyinstaller
```

### 问题2: EXE无法启动

**解决方案**:
1. 检查是否有杀毒软件拦截
2. 尝试以管理员身份运行
3. 查看 `dist/` 目录下是否有错误日志

### 问题3: 3D预览不显示

**原因**: VTK依赖可能缺失

**解决方案**:
```powershell
# 使用 --collect-all 确保所有VTK文件被包含
py build_all.py 2
```

### 问题4: 打包太慢

**优化**:
```powershell
# 使用目录模式（不打包成单文件）
# 修改脚本，将 '--onefile' 改为 '--onedir'
# 这样打包更快，但生成多个文件
```

---

## 高级选项

### 创建目录版本（而非单文件）

修改打包脚本中的参数：

```python
# 将此行
'--onefile',

# 改为
'--onedir',
```

**优势**:
- 打包速度更快
- 启动速度更快（无需解压）

**劣势**:
- 生成一个目录，包含多个文件
- 分发需要打包整个目录

### 添加版本信息

创建 `version_info.txt`:
```
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=(2, 0, 0, 0),
    prodvers=(2, 0, 0, 0),
    ...
  ),
  ...
)
```

在打包脚本中添加：
```python
'--version-file=version_info.txt',
```

---

## 可选：创建安装程序

如果需要创建专业的安装程序（installer），可以使用：

### 方案1: Inno Setup（推荐）

1. 下载安装 [Inno Setup](https://jrsoftware.org/isdl.php)

2. 创建 `installer.iss` 脚本：
```iss
[Setup]
AppName=WPT线圈设计工具
AppVersion=2.0
DefaultDirName={pf}\WPTCoilDesigner
DefaultGroupName=WPT线圈设计工具
OutputDir=installer
OutputBaseFilename=WPTCoilDesigner_V2_Setup

[Files]
Source: "dist\WPT线圈设计工具_V2.exe"; DestDir: "{app}"

[Icons]
Name: "{group}\WPT线圈设计工具"; Filename: "{app}\WPT线圈设计工具_V2.exe"
Name: "{commondesktop}\WPT线圈设计工具"; Filename: "{app}\WPT线圈设计工具_V2.exe"
```

3. 编译生成安装包

### 方案2: NSIS

使用Nullsoft Scriptable Install System创建安装程序。

### 方案3: WiX Toolset

创建Windows Installer (MSI) 格式的安装包。

---

## 文件清单

打包后的目录结构：

```
线圈电感设计工具/
├── dist/
│   ├── WPT线圈设计工具_V1.exe      # V1版本EXE
│   └── WPT线圈设计工具_V2.exe      # V2版本EXE ⭐
├── build/                          # 临时文件（可删除）
├── __pycache__/                    # 临时文件（可删除）
├── build_all.py                    # 交互式打包脚本 ⭐
├── build_exe_v2.py                 # V2打包脚本
└── build_exe.py                    # V1打包脚本
```

---

## 打包命令速查

```powershell
# 安装PyInstaller
py -m pip install pyinstaller

# 交互式打包（推荐）
py build_all.py

# 仅打包V2（推荐版本）
py build_exe_v2.py

# 仅打包V1
py build_exe.py

# 直接打包V2（无交互）
py build_all.py 2

# 同时打包V1和V2
py build_all.py 3

# 测试EXE
cd dist
.\WPT线圈设计工具_V2.exe

# 清理临时文件
Remove-Item -Recurse -Force build, __pycache__
```

---

## 分发建议

### 方式1: 直接分发EXE
- 复制 `dist/WPT线圈设计工具_V2.exe` 到目标计算机
- 创建快捷方式
- 首次运行需要10-15秒

### 方式2: 创建ZIP压缩包
```powershell
Compress-Archive -Path dist\WPT线圈设计工具_V2.exe -DestinationPath WPTCoilDesigner_V2.zip
```

### 方式3: 创建安装程序（推荐）
- 使用Inno Setup创建安装向导
- 支持开始菜单、桌面快捷方式
- 提供卸载功能

---

## 许可与分发

本项目仅供学习和研究使用。分发时请注意：
- 包含的开源库遵循各自的许可证
- PyQt6: GPL/商业双许可
- VTK: BSD许可
- NumPy, SciPy: BSD许可

---

**最后更新**: 2026-07-12  
**打包工具**: PyInstaller  
**支持平台**: Windows 10/11
