# WPT线圈设计工具 - V2版本更新说明

## 版本信息
- **版本号**: v2.0
- **更新日期**: 2026-07-12
- **主要更新**: 界面重构、多语言支持、独立3D预览

---

## 主要更新内容

### 1. 界面布局重构 ✨

#### 新布局特点
- **三栏等宽布局**: TX线圈 | RX线圈 | 系统参数
- **TX/RX面板各含3D预览**: 每个线圈面板下方显示独立的3D预览窗口
- **标准菜单栏**: File、View、Tools、Settings菜单位于窗口顶部
- **更专业的UI**: 符合标准桌面应用设计规范

#### 对比V1版本
| 特性 | V1 | V2 |
|------|----|----|
| 3D预览位置 | 单独第三栏 | 嵌入TX/RX面板 |
| 菜单栏 | 无 | 标准菜单栏 |
| 语言支持 | 仅中文 | 中英文切换 |
| 布局 | 不对称 | 对称三栏 |

### 2. 多语言支持 🌍

新增完整的中英文双语支持：

#### 支持的语言
- **中文** (zh)
- **English** (en)

#### 切换方法
1. 点击菜单栏 **Settings** → **Language**
2. 选择 **中文** 或 **English**
3. 界面立即切换语言

#### 翻译覆盖范围
- ✅ 所有菜单项
- ✅ 所有面板标题
- ✅ 所有参数标签
- ✅ 所有按钮文本
- ✅ 信息提示框

#### 技术实现
```python
# 语言配置模块 core/language.py
Language.set_language("en")  # 切换到英文
tr("menu_file")  # 返回 "File" 或 "文件"
```

### 3. 标准菜单栏 📋

#### File 菜单
- **New** (Ctrl+N): 新建项目
- **Open** (Ctrl+O): 打开保存的配置
- **Save** (Ctrl+S): 保存当前配置
- **Save As** (Ctrl+Shift+S): 另存为
- **Export**: 导出计算结果（PDF/Excel）
- **Exit** (Ctrl+Q): 退出应用

#### View 菜单
- **Reset Camera**: 重置3D相机视角
- **Camera Views** 子菜单:
  - Top View: 俯视图
  - Bottom View: 仰视图
  - Front View: 前视图
  - Back View: 后视图
  - Left View: 左视图
  - Right View: 右视图
  - Isometric View: 等轴测图

#### Tools 菜单
- **Calculate** (F5): 手动触发计算
- **Optimize**: 参数优化工具
- **Compare**: 对比不同设计

#### Settings 菜单
- **Language** 子菜单:
  - 中文 (Chinese)
  - English
- **Preferences**: 偏好设置

### 4. 独立3D预览 👁️

#### TX线圈3D预览
- 位置：TX线圈参数面板下方
- 颜色：橙色
- 功能：
  - 实时显示TX线圈几何形状
  - 支持鼠标旋转、缩放
  - 显示坐标轴

#### RX线圈3D预览
- 位置：RX线圈参数面板下方
- 颜色：青色
- 功能：
  - 实时显示RX线圈几何形状
  - 支持鼠标旋转、缩放
  - 显示坐标轴

#### 优势
- **独立预览**: TX和RX线圈可分别查看
- **更大视野**: 每个预览窗口有更多空间
- **更清晰**: 不需要同时显示两个线圈，避免遮挡

### 5. 改进的代码架构 🏗️

#### 新增模块
1. **core/language.py** - 多语言支持
   - Language类：管理当前语言
   - tr()函数：翻译文本
   - 支持轻松添加新语言

2. **gui/coil_panel_v2.py** - 重构的线圈面板
   - 集成3D预览
   - 支持语言切换
   - 更清晰的代码结构

3. **gui/main_window_v2.py** - 重构的主窗口
   - 标准菜单栏
   - 新布局管理
   - 语言切换逻辑

4. **main_v2.py** - 新主程序入口

#### 向后兼容
- V1版本文件保留（main.py, gui/main_window.py等）
- 可通过运行`py main.py`使用V1版本
- V2版本通过`py main_v2.py`启动

---

## 使用指南

### 启动V2版本
```powershell
py main_v2.py
```

### 快捷键
- **Ctrl+N**: 新建
- **Ctrl+O**: 打开
- **Ctrl+S**: 保存
- **Ctrl+Shift+S**: 另存为
- **Ctrl+Q**: 退出
- **F5**: 重新计算

### 语言切换示例
1. 启动应用（默认中文）
2. **Settings** → **Language** → **English**
3. 界面切换为英文
4. **设置** → **语言** → **中文** （切换回中文）

---

## 文件清单

### V2版本核心文件
```
线圈电感设计工具/
├── main_v2.py                    # V2主程序
├── core/
│   └── language.py               # 语言支持模块 [新增]
├── gui/
│   ├── coil_panel_v2.py          # 带3D预览的线圈面板 [新增]
│   └── main_window_v2.py         # 带菜单栏的主窗口 [新增]
└── DEVELOPMENT_LOG.md            # 开发日志 [新增]
```

### V1版本文件（保留）
```
├── main.py
├── gui/
│   ├── coil_panel.py
│   ├── main_window.py
│   ├── system_panel.py
│   └── viewer_3d.py
```

---

## 技术细节

### 语言系统实现

#### 文本存储
```python
TEXTS = {
    "zh": {
        "app_name": "WPT线圈设计工具",
        "menu_file": "文件",
        ...
    },
    "en": {
        "app_name": "WPT Coil Design Tool",
        "menu_file": "File",
        ...
    }
}
```

#### 使用方法
```python
from core.language import tr

# 在UI代码中
label = QLabel(tr("outer_diameter"))  # 自动返回当前语言的文本

# 切换语言
Language.set_language("en")
window.retranslate_ui()  # 重新翻译所有UI
```

### 3D预览集成

#### CoilPanelV2结构
```python
QSplitter(Vertical)
├── 上半部分：参数输入 (60%)
│   ├── 线圈类型
│   ├── 材料选择
│   └── 参数输入框
└── 下半部分：3D预览 (40%)
    └── Viewer3D widget
```

#### 更新机制
```python
# 参数改变时
def on_params_changed(self):
    # 1. 收集参数
    tx_params = self.tx_panel.get_parameters()
    
    # 2. 生成网格
    tx_mesh = self.create_coil_mesh(tx_params, z_offset=0)
    
    # 3. 更新预览
    self.tx_panel.update_3d_preview(tx_mesh)
```

### 菜单栏实现

#### 菜单结构
```python
MenuBar
├── File
│   ├── New
│   ├── Open
│   ├── Save
│   ├── Save As
│   ├── Export
│   └── Exit
├── View
│   ├── Reset Camera
│   └── Camera Views (子菜单)
├── Tools
│   ├── Calculate
│   ├── Optimize
│   └── Compare
└── Settings
    ├── Language (子菜单)
    │   ├── 中文
    │   └── English
    └── Preferences
```

---

## 已知限制

### 功能待实现 (标注 "功能待实现")
以下菜单项目前显示提示信息，完整功能将在后续版本实现：
- [ ] File → New/Open/Save/Save As/Export
- [ ] View → Camera Views (具体视角切换)
- [ ] Tools → Optimize/Compare
- [ ] Settings → Preferences

### 当前可用功能
- [x] 完整的参数输入和计算
- [x] 实时3D预览
- [x] 语言切换
- [x] View → Reset Camera
- [x] Tools → Calculate (F5)
- [x] File → Exit

---

## 对比截图说明

### V1版本布局
```
┌──────────────────────────────────────────────┐
│         WPT线圈设计工具 v1.0                   │
├───────────┬────────────┬─────────────────────┤
│  TX参数   │  RX参数    │  系统参数           │
│           │            │  ┌───────────────┐  │
│           │            │  │               │  │
│           │            │  │  3D预览窗口   │  │
│           │            │  │               │  │
│           │            │  └───────────────┘  │
│           │            │  计算结果            │
└───────────┴────────────┴─────────────────────┘
```

### V2版本布局
```
┌──────────────────────────────────────────────┐
│  File  View  Tools  Settings                 │
├───────────┬────────────┬─────────────────────┤
│  TX参数   │  RX参数    │  系统参数           │
│  ┌──────┐ │  ┌──────┐  │  ┌───────────────┐  │
│  │3D预览│ │  │3D预览│  │  │  计算结果     │  │
│  └──────┘ │  └──────┘  │  └───────────────┘  │
└───────────┴────────────┴─────────────────────┘
```

---

## 升级建议

### 从V1迁移到V2
1. 使用V2版本启动：`py main_v2.py`
2. V1保存的配置文件暂不兼容（保存/加载功能待实现）
3. 重新输入参数进行计算

### 保留V1的情况
如果您需要以下特性，可以继续使用V1：
- 同时查看TX和RX线圈的3D模型
- 更简洁的界面（无菜单栏）

---

## 未来计划

### V2.1 (计划)
- [ ] 实现保存/加载功能
- [ ] 实现导出PDF报告
- [ ] 实现参数优化工具
- [ ] 实现设计对比功能

### V2.2 (计划)
- [ ] 添加更多语言（日语、德语等）
- [ ] 实现自定义相机视角
- [ ] 添加动画演示功能
- [ ] 支持批量计算

### V3.0 (规划中)
- [ ] 频率扫描和S参数分析
- [ ] 热分析功能
- [ ] 云端协作
- [ ] 插件系统

---

## 反馈与支持

如果您遇到问题或有建议，请：
1. 检查本文档的"已知限制"部分
2. 查看 `DEVELOPMENT_LOG.md` 了解技术细节
3. 参考 `README.md` 了解基本使用

---

**版本**: V2.0  
**最后更新**: 2026-07-12  
**开发**: Claude (Anthropic)
