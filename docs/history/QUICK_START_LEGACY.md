# 快速启动指南

## 选择版本

项目包含两个版本：

### V1版本（原始版本）
```powershell
py main.py
```
**特点**：
- 简洁界面
- 合并3D视图（TX和RX同时显示）
- 仅中文界面

### V2版本（推荐） ⭐
```powershell
py main_v2.py
```
**特点**：
- 标准菜单栏（File/View/Tools/Settings）
- 独立3D预览（TX和RX各自预览）
- 中英文双语支持
- 专业应用布局

---

## 首次运行

### 1. 安装依赖
```powershell
py -m pip install -r requirements.txt
```

### 2. 启动应用
```powershell
# 推荐使用V2版本
py main_v2.py
```

### 3. 基本操作

#### 设置TX线圈
1. 左侧面板选择线圈类型（螺旋线/螺线管）
2. 选择材料（PCB/铜线/铜管/利兹线）
3. 输入参数（外径、内径、匝数等）
4. 查看下方3D预览

#### 设置RX线圈
1. 中间面板重复上述步骤
2. 可以与TX线圈使用不同配置

#### 查看结果
1. 右侧面板设置工作频率和线圈间距
2. 自动计算并显示所有结果
3. 包括L、R、Q、k、M、η_max、R_opt

---

## 快捷键（V2版本）

- **Ctrl+N**: 新建项目
- **Ctrl+Q**: 退出应用
- **F5**: 重新计算

---

## 切换语言（V2版本）

1. 点击 **Settings** → **Language**
2. 选择 **English** 或 **中文**
3. 界面立即切换

---

## 常见问题

**Q: 如何使用实测内阻？**  
A: 在"置信内阻"输入框中输入实测值，将覆盖计算值。

**Q: 3D预览不显示？**  
A: 检查是否输入了有效参数（非零值）。

**Q: 如何保存设计？**  
A: V2版本：File → Save（功能开发中）

---

## 打包为EXE

```powershell
# 安装PyInstaller
py -m pip install pyinstaller

# 运行打包脚本
py build_exe.py
```

生成的exe文件位于：`dist/WPT线圈设计工具.exe`

---

## 文档

- **README.md** - 完整使用说明
- **DEVELOPMENT_LOG.md** - 技术细节和架构
- **V2_UPDATE_NOTES.md** - V2版本更新内容
- **PACKAGING.md** - 打包指南

---

需要帮助？查看上述文档或检查参数输入的信息按钮（ℹ）。
