# 打包脚本使用指南

## 快速开始

### 最简单的方式（推荐）⭐

```powershell
# 1. 安装PyInstaller
py -m pip install pyinstaller

# 2. 运行交互式打包工具
py build_all.py

# 3. 按提示选择版本
```

---

## 打包脚本说明

### 1️⃣ build_all.py - 交互式打包（推荐）

**功能**: 提供菜单选择要打包的版本

**使用**:
```powershell
py build_all.py
```

然后选择：
- `1` → 仅V1版本
- `2` → 仅V2版本（推荐）
- `3` → 同时打包V1和V2
- `q` → 退出

**命令行直接指定**:
```powershell
py build_all.py 2    # 直接打包V2
```

---

### 2️⃣ build_exe_v2.py - V2版本专用

**功能**: 直接打包V2版本（带菜单栏和多语言）

**使用**:
```powershell
py build_exe_v2.py
```

**生成**: `dist/WPT线圈设计工具_V2.exe`

---

### 3️⃣ build_exe.py - V1版本专用

**功能**: 直接打包V1版本（原始版本）

**使用**:
```powershell
py build_exe.py
```

**生成**: `dist/WPT线圈设计工具.exe`

---

## 版本对比

| 特性 | V1版本 | V2版本 ⭐ |
|------|--------|----------|
| **EXE文件名** | WPT线圈设计工具_V1.exe | WPT线圈设计工具_V2.exe |
| **打包脚本** | build_exe.py | build_exe_v2.py |
| **界面布局** | 三栏不对称 | 三栏对称 |
| **3D预览** | 合并显示 | 独立预览 |
| **菜单栏** | ❌ | ✅ File/View/Tools/Settings |
| **多语言** | ❌ 仅中文 | ✅ 中英文切换 |
| **推荐** | - | ⭐ 推荐使用 |

---

## 完整打包流程

### 步骤1: 准备环境

```powershell
# 安装PyInstaller
py -m pip install pyinstaller

# 确认依赖已安装
py -m pip install -r requirements.txt
```

### 步骤2: 选择打包方式

**方式A - 交互式（最简单）**:
```powershell
py build_all.py
# 然后选择 2（打包V2版本）
```

**方式B - 直接打包V2**:
```powershell
py build_exe_v2.py
```

**方式C - 打包两个版本**:
```powershell
py build_all.py 3
```

### 步骤3: 等待完成

打包时间约 **5-10分钟**，请耐心等待。

### 步骤4: 测试EXE

```powershell
cd dist
.\WPT线圈设计工具_V2.exe
```

---

## 生成的文件

打包完成后，在 `dist/` 目录下：

```
dist/
├── WPT线圈设计工具_V1.exe    # V1版本（如果打包了）
└── WPT线圈设计工具_V2.exe    # V2版本（推荐）⭐
```

**文件大小**: 约200-300MB  
**首次启动**: 10-15秒（需要解压）  
**后续启动**: 5-8秒

---

## 打包参数说明

所有打包脚本使用的关键参数：

```python
'--windowed'         # GUI应用，无控制台窗口
'--onefile'          # 打包成单个EXE文件
'--clean'            # 清理之前的临时文件
'--optimize=2'       # Python代码优化

# 数据文件
'--add-data=icon.png;.'

# 确保依赖被包含
'--hidden-import=pyvistaqt'
'--collect-submodules=pyvista'
'--collect-all=pyvistaqt'
```

---

## 故障排除

### ❌ 问题: 打包失败

**解决**:
```powershell
# 更新PyInstaller
py -m pip install --upgrade pyinstaller

# 重新安装依赖
py -m pip install --force-reinstall -r requirements.txt
```

### ❌ 问题: EXE无法启动

**检查**:
1. 杀毒软件是否拦截
2. 尝试以管理员身份运行
3. 检查是否有错误日志

### ❌ 问题: 3D预览不显示

**解决**: 使用 build_all.py 重新打包，确保VTK完整包含

---

## 清理临时文件

打包完成后，可以删除临时目录：

```powershell
Remove-Item -Recurse -Force build
Remove-Item -Recurse -Force __pycache__
```

**保留** `dist/` 目录，其中包含最终的EXE文件。

---

## 分发建议

### 方式1: 直接分发EXE ✅
直接复制 `WPT线圈设计工具_V2.exe` 给用户

### 方式2: 压缩为ZIP
```powershell
Compress-Archive -Path dist\WPT线圈设计工具_V2.exe -DestinationPath WPT_V2.zip
```

### 方式3: 创建安装程序（高级）
使用 Inno Setup 创建专业安装向导

---

## 命令速查表

```powershell
# 安装打包工具
py -m pip install pyinstaller

# 交互式打包（推荐）
py build_all.py

# 直接打包V2
py build_exe_v2.py

# 直接打包V1
py build_exe.py

# 命令行打包V2（无交互）
py build_all.py 2

# 同时打包两个版本
py build_all.py 3

# 测试EXE
cd dist
.\WPT线圈设计工具_V2.exe

# 清理
Remove-Item -Recurse -Force build, __pycache__
```

---

## 推荐配置

### 普通用户
```powershell
py build_all.py    # 选择 2（V2版本）
```

### 开发者
```powershell
py build_all.py 3  # 打包两个版本对比测试
```

### CI/CD自动化
```powershell
py build_all.py 2  # 自动打包V2版本
```

---

## 详细文档

查看 [PACKAGING.md](PACKAGING.md) 获取完整打包文档，包括：
- 高级打包选项
- 创建安装程序
- 版本信息配置
- 详细故障排除

---

**最后更新**: 2026-07-12  
**推荐版本**: V2（含菜单栏和多语言）  
**打包工具**: PyInstaller
