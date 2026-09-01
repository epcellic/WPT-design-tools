# 项目文件清单

## 📂 完整目录结构

```
线圈电感设计工具/
│
├── 📄 核心程序
│   ├── main.py                       # V1版本主程序
│   ├── main_v2.py                    # V2版本主程序 ⭐
│   ├── requirements.txt              # Python依赖包列表
│   └── icon.png                      # 应用图标
│
├── 📦 打包脚本
│   ├── build_all.py                  # 交互式打包工具 ⭐ 推荐
│   ├── build_exe_v2.py               # V2版本打包脚本
│   └── build_exe.py                  # V1版本打包脚本
│
├── 🧮 核心模块 (core/)
│   ├── __init__.py
│   ├── calculator.py                 # 电磁计算引擎
│   ├── visualizer.py                 # 3D几何建模
│   └── language.py                   # 多语言支持 [V2新增]
│
├── 🖥️ GUI模块 (gui/)
│   ├── __init__.py
│   ├── main_window.py                # V1主窗口
│   ├── main_window_v2.py             # V2主窗口（含菜单栏）[新增]
│   ├── coil_panel.py                 # V1线圈面板
│   ├── coil_panel_v2.py              # V2线圈面板（含3D预览）[新增]
│   ├── system_panel.py               # 系统参数与结果面板
│   └── viewer_3d.py                  # 3D查看器组件
│
├── 📚 文档
│   ├── README.md                     # 项目说明（用户手册）
│   ├── QUICK_START.md                # 快速启动指南
│   ├── BUILD_GUIDE.md                # 打包脚本使用指南 ⭐
│   ├── PACKAGING.md                  # 详细打包文档
│   ├── DEVELOPMENT_LOG.md            # 开发日志（技术细节）
│   ├── V2_UPDATE_NOTES.md            # V2版本更新说明
│   ├── PROJECT_SUMMARY.md            # V1项目总结
│   ├── FINAL_DELIVERY.md             # 最终交付总结
│   └── FILE_LIST.md                  # 本文档
│
└── 🗂️ 生成目录（打包后）
    ├── dist/                         # EXE输出目录
    │   ├── WPT线圈设计工具_V1.exe     # V1版本可执行文件
    │   └── WPT线圈设计工具_V2.exe     # V2版本可执行文件 ⭐
    ├── build/                        # PyInstaller临时文件（可删除）
    └── __pycache__/                  # Python缓存（可删除）
```

---

## 📊 文件统计

### 代码文件
- **Python源文件**: 13个
- **主程序**: 2个（main.py, main_v2.py）
- **核心模块**: 3个（calculator, visualizer, language）
- **GUI模块**: 6个
- **打包脚本**: 3个

### 文档文件
- **Markdown文档**: 9个
- **总文档页数**: 约50页（估算）
- **代码行数**: 约3500行（含注释）

### 资源文件
- **图标**: 1个（icon.png）
- **配置文件**: 1个（requirements.txt）

---

## 🎯 重要文件说明

### 用户必读
| 文件 | 说明 | 重要性 |
|------|------|--------|
| **README.md** | 项目概述和基本使用 | ⭐⭐⭐⭐⭐ |
| **QUICK_START.md** | 5分钟快速上手 | ⭐⭐⭐⭐⭐ |
| **BUILD_GUIDE.md** | 打包脚本使用 | ⭐⭐⭐⭐ |

### 开发者必读
| 文件 | 说明 | 重要性 |
|------|------|--------|
| **DEVELOPMENT_LOG.md** | 架构和技术细节 | ⭐⭐⭐⭐⭐ |
| **V2_UPDATE_NOTES.md** | V2新特性详解 | ⭐⭐⭐⭐ |
| **PACKAGING.md** | 完整打包文档 | ⭐⭐⭐⭐ |

### 项目管理
| 文件 | 说明 | 重要性 |
|------|------|--------|
| **FINAL_DELIVERY.md** | 项目交付总结 | ⭐⭐⭐⭐⭐ |
| **PROJECT_SUMMARY.md** | V1项目总结 | ⭐⭐⭐ |
| **FILE_LIST.md** | 本文档 | ⭐⭐⭐ |

---

## 🔑 关键文件详解

### 主程序

#### main_v2.py ⭐ 推荐
- **入口**: V2版本应用
- **特点**: 调用MainWindowV2
- **启动**: `py main_v2.py`

#### main.py
- **入口**: V1版本应用
- **特点**: 调用MainWindow
- **启动**: `py main.py`

### 核心计算

#### calculator.py
- **功能**: 所有电磁计算
- **包含**:
  - 电感计算（Modified Wheeler, Wheeler）
  - 内阻计算（趋肤效应、Dowell效应）
  - 品质因数、耦合系数
  - 互感、最大效率、最优负载
  - 参数信息字典

#### visualizer.py
- **功能**: 3D几何建模
- **包含**:
  - 螺旋线圈网格生成
  - 螺线管网格生成
  - PCB扁平走线模型
  - 支持z轴偏移

#### language.py [V2新增]
- **功能**: 多语言支持
- **包含**:
  - 中英文文本字典
  - Language类（管理当前语言）
  - tr()翻译函数

### GUI组件

#### main_window_v2.py [V2新增] ⭐
- **功能**: 主窗口控制器
- **特点**:
  - 标准菜单栏（File/View/Tools/Settings）
  - 三栏对称布局
  - 语言切换逻辑
  - 统一计算和3D更新

#### coil_panel_v2.py [V2新增]
- **功能**: 线圈参数面板
- **特点**:
  - 集成3D预览
  - 动态参数输入
  - 参数信息按钮
  - 支持语言切换

#### system_panel.py
- **功能**: 系统参数与结果
- **特点**:
  - 频率选择器
  - 间距输入
  - 结果网格显示

### 打包脚本

#### build_all.py ⭐ 推荐
- **功能**: 交互式打包工具
- **特点**:
  - 菜单选择版本
  - 支持命令行参数
  - 详细输出信息
- **使用**: `py build_all.py`

#### build_exe_v2.py
- **功能**: V2专用打包
- **生成**: WPT线圈设计工具_V2.exe
- **使用**: `py build_exe_v2.py`

#### build_exe.py
- **功能**: V1专用打包
- **生成**: WPT线圈设计工具.exe
- **使用**: `py build_exe.py`

---

## 📋 依赖文件

### requirements.txt
```
PyQt6>=6.6.0
PyQt6-WebEngine>=6.6.0
pyvista>=0.43.0
pyvistaqt>=0.11.0
vtk>=9.3.0
numpy>=1.24.0
matplotlib>=3.7.0
scipy>=1.10.0
```

**总大小**: 约500MB（安装后）

---

## 🗑️ 可删除的文件

打包完成后，以下文件/目录可以安全删除以节省空间：

### 临时文件
- `build/` - PyInstaller构建缓存
- `__pycache__/` - Python字节码缓存
- `*.pyc` - 编译的Python文件
- `*.spec` - PyInstaller配置（自动生成）

### 删除命令
```powershell
Remove-Item -Recurse -Force build, __pycache__
Remove-Item *.spec
```

**保留**: `dist/` 目录（包含最终EXE）

---

## 📦 打包后文件

### EXE文件

| 文件 | 大小 | 版本 | 推荐 |
|------|------|------|------|
| WPT线圈设计工具_V2.exe | ~250MB | V2 | ⭐ |
| WPT线圈设计工具_V1.exe | ~240MB | V1 | - |

**启动时间**: 
- 首次: 10-15秒（解压）
- 后续: 5-8秒

---

## 🔄 版本对应关系

### V1版本文件
```
main.py
├── gui/main_window.py
├── gui/coil_panel.py
├── gui/system_panel.py
├── gui/viewer_3d.py
├── core/calculator.py
└── core/visualizer.py
```

### V2版本文件
```
main_v2.py
├── gui/main_window_v2.py       [新增]
├── gui/coil_panel_v2.py        [新增]
├── gui/system_panel.py         [共用]
├── gui/viewer_3d.py            [共用]
├── core/calculator.py          [共用]
├── core/visualizer.py          [更新]
└── core/language.py            [新增]
```

---

## 📖 文档阅读顺序

### 新用户
1. **README.md** - 了解项目
2. **QUICK_START.md** - 快速上手
3. **V2_UPDATE_NOTES.md** - V2特性
4. **BUILD_GUIDE.md** - 打包EXE

### 开发者
1. **DEVELOPMENT_LOG.md** - 架构设计
2. **V2_UPDATE_NOTES.md** - 技术更新
3. **PACKAGING.md** - 高级打包

### 项目经理
1. **FINAL_DELIVERY.md** - 项目总览
2. **PROJECT_SUMMARY.md** - V1总结
3. **FILE_LIST.md** - 文件清单（本文档）

---

## 🎓 学习路径

### 路径1: 使用者
```
README.md → QUICK_START.md → 开始使用V2版本
```

### 路径2: 二次开发
```
DEVELOPMENT_LOG.md → 源码阅读 → 修改和扩展
```

### 路径3: 分发部署
```
BUILD_GUIDE.md → PACKAGING.md → 创建安装程序
```

---

## ✅ 完整性检查清单

### 源码完整性
- [x] 主程序（V1和V2）
- [x] 核心模块（calculator, visualizer, language）
- [x] GUI模块（所有面板和窗口）
- [x] 打包脚本（3个）
- [x] 依赖配置（requirements.txt）
- [x] 图标文件（icon.png）

### 文档完整性
- [x] 用户手册（README.md）
- [x] 快速指南（QUICK_START.md）
- [x] 打包指南（BUILD_GUIDE.md, PACKAGING.md）
- [x] 技术文档（DEVELOPMENT_LOG.md）
- [x] 版本说明（V2_UPDATE_NOTES.md）
- [x] 项目总结（FINAL_DELIVERY.md）

### 功能完整性
- [x] V1版本可运行
- [x] V2版本可运行
- [x] 打包脚本可用
- [x] 多语言支持
- [x] 3D可视化
- [x] 所有计算功能

---

## 🚀 快速命令

```powershell
# 运行V2版本
py main_v2.py

# 运行V1版本
py main.py

# 打包V2版本
py build_all.py 2

# 查看帮助
Get-Content README.md
Get-Content QUICK_START.md
```

---

**文档版本**: v1.0  
**最后更新**: 2026-07-12  
**项目状态**: ✅ 完成交付  
**文件总数**: 25+ 文件
