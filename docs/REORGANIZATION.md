# 文件重命名与分类记录

本次整理的目标是把“产品发布版本”和“内部界面迭代代号”分开。当前正式源码版本是 **V0.9**，正式源码不再用 `_v2`、`_v3` 作为文件名后缀。

## 当前正式版本

| 整理前 | 整理后 | 说明 |
|---|---|---|
| `main_v3.py` | `main.py` | V0.5 唯一启动入口 |
| `gui/main_window_v3.py` | `gui/main_window.py` | 当前主窗口 |
| `gui/coil_panel_v3.py` | `gui/coil_panel.py` | 当前线圈面板 |
| `gui/system_panel_v3.py` | `gui/system_panel.py` | 当前系统参数面板 |
| `build_exe_v0.5.py` | `build.py` | 当前统一打包入口 |
| `WPT线圈设计工具_V0.5.spec` | `WPT线圈设计工具.spec` | 当前统一打包配置 |
| `icon.png` | `assets/icon.png` | 运行资源归入资源目录 |

应用显示版本和打包名称现统一读取根目录的 `version.py`。

## 历史源码

| 整理前 | 整理后 |
|---|---|
| 旧 `main.py` | `legacy/v1/main.py` |
| `gui/main_window.py`（旧版） | `legacy/v1/gui/main_window.py` |
| `gui/coil_panel.py`（旧版） | `legacy/v1/gui/coil_panel.py` |
| `gui/system_panel.py`（旧版） | `legacy/v1/gui/system_panel.py` |
| `main_v2.py` | `legacy/v2/main.py` |
| `gui/main_window_v2.py` | `legacy/v2/gui/main_window.py` |
| `gui/coil_panel_v2.py` | `legacy/v2/gui/coil_panel.py` |
| 旧版打包脚本和 `.spec` | `legacy/build/` |

## 文档与资料

- 当前计算规范：`docs/specs/`
- 需求、界面图和 PSD：`docs/design/`
- 旧版说明、更新记录、日志和对话：`docs/history/`

`docs/history/` 中的文件名和启动命令是历史记录，不代表当前工程结构。
