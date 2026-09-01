# WPT线圈设计工具 - 开发日志

## 项目信息

- **项目名称**: WPT线圈设计工具 (Wireless Power Transfer Coil Design Tool)
- **版本**: v1.0
- **开发日期**: 2026年7月
- **开发语言**: Python 3.12.6
- **目标平台**: Windows 10/11

---

## 技术栈详解

### 核心依赖包

#### 1. PyQt6 (v6.11.0)
**用途**: GUI框架  
**选择原因**:
- 成熟稳定的跨平台GUI框架
- 丰富的控件库和信号槽机制
- 优秀的布局管理器（QSplitter, QFormLayout, QGridLayout）
- 原生外观和性能

**主要使用模块**:
- `PyQt6.QtWidgets` - 所有UI控件
- `PyQt6.QtCore` - 信号槽机制、数据验证
- `PyQt6.QtGui` - 验证器、字体、图标

#### 2. PyVista (v0.48.4) + PyVistaQt (v0.12.0)
**用途**: 3D可视化  
**选择原因**:
- 基于VTK的高级Python接口，API简洁易用
- PyVistaQt提供与PyQt的无缝集成
- 支持复杂3D几何体的创建和渲染
- 交互式相机控制（旋转、缩放、平移）

**核心功能**:
- `pv.PolyData` - 创建线圈几何模型
- `BackgroundPlotter` - Qt嵌入式3D渲染器
- `Tube` filter - 将线条转换为3D管状几何体

#### 3. VTK (v9.6.2)
**用途**: 底层可视化引擎  
**说明**: PyVista的底层依赖，提供强大的3D图形渲染能力

#### 4. NumPy (v2.2.6)
**用途**: 数值计算  
**应用场景**:
- 生成螺旋线和螺线管的3D坐标点
- 矩阵运算和向量计算
- 三角函数计算（线圈路径生成）

#### 5. SciPy (v1.17.1)
**用途**: 科学计算  
**应用场景**:
- 特殊数学函数
- 数值积分（用于复杂电感计算）
- 物理常数库

#### 6. Matplotlib (v3.10.9)
**用途**: 绘图库（预留）  
**说明**: 当前版本未直接使用，为未来频率响应曲线等功能预留

---

## 架构设计

### 整体架构

项目采用**MVC模式**的变体设计：

```
┌─────────────────────────────────────────┐
│         GUI Layer (View)                │
│  ┌─────────────────────────────────┐   │
│  │      MainWindow                  │   │
│  │  ┌──────┐ ┌──────┐ ┌──────────┐ │   │
│  │  │ Coil │ │ Coil │ │  System  │ │   │
│  │  │Panel │ │Panel │ │  Panel   │ │   │
│  │  │ (TX) │ │ (RX) │ │          │ │   │
│  │  └──────┘ └──────┘ └──────────┘ │   │
│  │           ┌──────────┐           │   │
│  │           │ Viewer3D │           │   │
│  │           └──────────┘           │   │
│  └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
               ↕ (signals/slots)
┌─────────────────────────────────────────┐
│      Business Logic Layer               │
│  ┌─────────────────────────────────┐   │
│  │    CoilCalculator (Model)        │   │
│  │  - 电感计算                        │   │
│  │  - 内阻计算                        │   │
│  │  - 品质因数                        │   │
│  │  - 耦合系数                        │   │
│  │  - 效率计算                        │   │
│  └─────────────────────────────────┘   │
│  ┌─────────────────────────────────┐   │
│  │   CoilVisualizer (Model)         │   │
│  │  - 螺旋线3D建模                    │   │
│  │  - 螺线管3D建模                    │   │
│  │  - 场景组装                        │   │
│  └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
```

### 模块说明

#### `main.py` - 应用入口
- 创建QApplication实例
- 设置应用图标和名称
- 启动主窗口
- 进入事件循环

#### `gui/main_window.py` - 主窗口控制器
**职责**:
- 协调各个子面板
- 监听参数变化信号
- 触发计算和可视化更新
- 管理应用生命周期

**关键设计**:
```python
# 信号槽连接模式
self.tx_panel.params_changed.connect(self.on_params_changed)
self.rx_panel.params_changed.connect(self.on_params_changed)
self.system_panel.params_changed.connect(self.on_params_changed)

# 统一的更新入口
def on_params_changed(self):
    # 1. 收集所有参数
    # 2. 调用计算引擎
    # 3. 更新结果显示
    # 4. 更新3D视图
```

#### `gui/coil_panel.py` - 线圈参数面板
**设计亮点**:
1. **动态UI生成**: 根据线圈类型和材料自动调整输入框
   ```python
   def update_parameter_inputs(self):
       # 清空现有控件
       # 根据coil_type和material决定需要哪些参数
       # 动态创建对应的输入框
   ```

2. **参数信息系统**: 每个输入框配有ℹ按钮
   ```python
   def create_input_with_info(self, param_key, label, unit):
       # 创建输入框 + 单位标签 + 信息按钮
       # 点击信息按钮显示公式和说明
   ```

3. **输入验证**: 使用QDoubleValidator和QIntValidator实时验证

#### `gui/system_panel.py` - 系统参数与结果面板
**设计特点**:
- 频率选择器（预设 + 自定义）
- 结果显示采用等宽字体便于对齐
- 使用QGridLayout整齐排列结果

#### `gui/viewer_3d.py` - 3D查看器
**技术实现**:
```python
# PyVistaQt集成
self.plotter = BackgroundPlotter(
    window_size=(800, 600),
    show=False
)
layout.addWidget(self.plotter.app_window)

# 场景更新
def update_scene(self, tx_mesh, rx_mesh):
    self.plotter.clear()
    self.plotter.add_mesh(tx_mesh, color='orange')
    self.plotter.add_mesh(rx_mesh, color='cyan')
    self.plotter.reset_camera()
```

#### `core/calculator.py` - 计算引擎
**职责**: 所有电磁计算逻辑

**核心算法**:

1. **螺旋线电感** (Modified Wheeler公式):
```python
def calculate_spiral_inductance(d_out, d_in, n, w, s):
    d_avg = (d_out + d_in) / 2  # 平均直径
    rho = (d_out - d_in) / (d_out + d_in)  # 填充因子
    L = (mu_0 * n**2 * d_avg) / (2 * (1 + 2.46*rho + 3.95*rho**2))
    return L * 1e6  # 转换为μH
```

2. **趋肤效应内阻**:
```python
def calculate_skin_depth(freq, material):
    rho = MATERIAL_RESISTIVITY[material]
    delta = sqrt(rho / (pi * mu_0 * freq))
    return delta

def calculate_spiral_resistance_pcb(d_out, d_in, n, w, t, freq):
    # 计算总长度
    l_total = ...
    
    # 趋肤深度
    delta = calculate_skin_depth(freq, "PCB")
    
    # 有效厚度（Dowell效应）
    t_eff = min(t, 2*delta)
    
    # DC阻抗
    R_dc = rho * l_total / (w * t)
    
    # AC修正因子
    xi = t / delta
    k_ac = xi * (sinh(xi) + sin(xi)) / (cosh(xi) - cos(xi))
    
    R_ac = R_dc * k_ac
    return R_ac
```

3. **耦合系数**:
```python
def calculate_coupling_coefficient(d1, d2, distance, coil_type):
    r = max(d1, d2) / 2
    h = distance
    
    # 同轴线圈近似公式
    k = 1 / (1 + (h/r)**2)**(3/2)
    return k
```

4. **最大效率** (区分弱耦合/强耦合):
```python
def calculate_maximum_efficiency(Q1, Q2, k):
    k_critical = 1 / sqrt(Q1 * Q2)
    
    if k < k_critical:  # 弱耦合
        eta = (k**2 * Q1 * Q2) / (1 + k**2 * Q1 * Q2 / 2)**2
    else:  # 强耦合
        eta = (k**2 * Q1 * Q2) / (k**2 * Q1 * Q2 + 2)
    
    return eta * 100  # 百分比
```

#### `core/visualizer.py` - 3D建模器
**职责**: 生成线圈的3D几何模型

**螺旋线建模**:
```python
def create_spiral_coil(d_out, d_in, n, wire_diameter, color):
    # 计算螺距
    pitch = (d_out - d_in) / (2 * n)
    
    # 生成螺旋线路径
    theta = np.linspace(0, n * 2 * np.pi, n * 100)
    r = np.linspace(d_out/2, d_in/2, len(theta))
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    z = np.zeros_like(x)
    
    # 创建3D路径
    points = np.column_stack([x, y, z])
    poly = pv.PolyData(points)
    
    # 生成管状几何体
    poly["scalars"] = np.arange(poly.n_points)
    tube = poly.tube(radius=wire_diameter/2)
    
    return tube
```

**螺线管建模**:
```python
def create_solenoid_coil(diameter, length, n, wire_diameter, color):
    # 生成螺旋路径
    theta = np.linspace(0, n * 2 * np.pi, n * 100)
    r = diameter / 2
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    z = np.linspace(-length/2, length/2, len(theta))
    
    # 创建管状几何体
    ...
```

---

## 设计亮点

### 1. 响应式参数面板
**问题**: 不同线圈类型和材料需要不同的参数输入  
**解决方案**: 动态UI生成

当用户切换线圈类型或材料时，参数面板自动：
- 清除不相关的输入框
- 添加新的必需参数
- 保留默认值便于快速测试
- 维护输入验证器

**优势**:
- 用户界面简洁，不显示无关参数
- 避免参数混淆
- 易于扩展新的线圈类型

### 2. 置信内阻功能
**背景**: 理论计算的内阻可能与实测值有偏差

**实现**:
```python
# 在CoilPanel中提供可选的R_override输入
if params['R_override'] is not None:
    R = params['R_override']  # 使用实测值
else:
    R = calculate_resistance(...)  # 使用计算值
```

**价值**:
- 允许用户使用实测数据提高精度
- 计算值作为估算基准
- 支持工程验证流程

### 3. 参数信息系统
**设计**:
- 每个参数旁边有ℹ按钮
- 点击显示弹窗，包含：
  - 参数名称和单位
  - 物理意义说明
  - 计算公式（如适用）

**实现**:
```python
INFO_DICT = {
    "d_out": {
        "name": "外径",
        "unit": "mm",
        "description": "螺旋线圈最外圈的直径",
        "formula": "由设计要求确定"
    },
    ...
}

def show_parameter_info(self, param_key):
    info = CoilCalculator.get_parameter_info(param_key)
    # 显示QMessageBox
```

**优势**:
- 降低学习曲线
- 用户无需查阅文档
- 公式透明，增强可信度

### 4. 模块化架构
**设计原则**: 单一职责

- `calculator.py` - 纯计算，无UI依赖
- `visualizer.py` - 纯建模，无计算逻辑
- `gui/*` - 纯界面，调用核心模块

**优势**:
- 易于单元测试
- 核心算法可复用于其他项目
- 维护和扩展友好

### 5. 信号槽驱动的更新机制
**模式**: 观察者模式

```python
# 任何参数改变都触发统一的更新流程
[User Input] → params_changed signal → on_params_changed()
                                       ↓
                                   collect_params()
                                       ↓
                                   calculate_all()
                                       ↓
                              ┌────────┴────────┐
                              ↓                 ↓
                       update_results()  update_3d_view()
```

**优势**:
- 实时响应
- 避免手动协调更新
- 易于添加新的监听器

### 6. 工程化的电阻计算
**特点**: 考虑实际物理效应

- **趋肤效应**: 高频下电流集中在导体表面
- **Dowell效应**: PCB多层走线的邻近效应
- **材料差异**: 铜、利兹线的不同电阻率
- **几何修正**: 环形截面的有效面积

**公式示例** (PCB走线):
```
δ = √(ρ/(πμ₀f))              # 趋肤深度
t_eff = min(t, 2δ)           # 有效厚度
R_dc = ρL/(wt)               # DC阻抗
ξ = t/δ                      # 无量纲参数
k_ac = ξ(sinh(ξ)+sin(ξ))/... # AC修正因子
R_ac = R_dc × k_ac           # AC阻抗
```

### 7. 3D可视化的即时反馈
**特点**:
- 参数改变时3D模型实时更新
- 颜色区分TX（橙色）和RX（青色）
- 交互式相机（用户可旋转查看）
- 坐标轴辅助空间理解

**实现细节**:
```python
# 高效更新策略
def update_scene(self, tx_mesh, rx_mesh):
    self.plotter.clear()  # 清空旧对象
    # 添加新对象
    self.plotter.add_mesh(tx_mesh, ...)
    self.plotter.add_mesh(rx_mesh, ...)
    self.plotter.reset_camera()  # 自适应视角
```

---

## 性能优化

### 1. 延迟计算
- 不在输入时立即计算，而是等待信号
- 避免频繁的重复计算

### 2. 3D模型简化
- 使用合理的点数（n × 100）
- 在精度和性能间平衡

### 3. 验证器过滤
- 输入验证器阻止非法输入
- 减少错误处理开销

---

## 可扩展性设计

### 1. 易于添加新线圈类型
在`update_parameter_inputs()`中添加新分支：
```python
elif coil_type == "新类型":
    inputs = [...]  # 定义所需参数
```

在`calculator.py`中添加对应计算函数。

### 2. 易于添加新材料
在`MATERIAL_RESISTIVITY`字典中添加新材料及其电阻率。

### 3. 易于国际化
当前所有文本为中文硬编码，可重构为：
```python
# 使用字典或i18n库
STRINGS = {
    "zh": {"coil_type": "线圈形式", ...},
    "en": {"coil_type": "Coil Type", ...}
}
```

---

## 测试策略

### 单元测试（未实现，建议）
```python
# 测试电感计算
def test_spiral_inductance():
    L = CoilCalculator.calculate_spiral_inductance(
        d_out=100, d_in=50, n=10, w=2, s=2
    )
    assert 10 < L < 50  # μH范围检查

# 测试趋肤深度
def test_skin_depth():
    delta = CoilCalculator.calculate_skin_depth(6.78e6, "PCB")
    assert 0.02 < delta < 0.03  # mm
```

### 集成测试（手动）
- [x] 修改参数后3D视图更新
- [x] 切换线圈类型后参数面板更新
- [x] 计算结果数值合理
- [x] 信息按钮显示正确

---

## 依赖关系图

```
main.py
  └─ gui.main_window
       ├─ gui.coil_panel
       │    └─ core.calculator (get_parameter_info)
       ├─ gui.system_panel
       ├─ gui.viewer_3d
       │    └─ pyvistaqt.BackgroundPlotter
       ├─ core.calculator (所有计算方法)
       └─ core.visualizer (3D建模方法)
              └─ pyvista.PolyData

PyQt6 ←─ 所有gui模块
NumPy ←─ core.visualizer, core.calculator
SciPy ←─ core.calculator
```

---

## 开发经验总结

### 成功经验

1. **模块化设计**: 核心计算和UI分离，便于测试和维护
2. **信号槽机制**: 简化组件间通信
3. **动态UI**: 提升用户体验
4. **工程化公式**: 使用实际工程公式提高精度

### 遇到的挑战

1. **PyVistaQt集成**: window_size参数类型要求（需要tuple而非list）
2. **中文路径**: Windows下Python对中文路径的支持
3. **依赖安装**: VTK等大型包下载较慢

### 改进建议

1. **添加单元测试**: 确保计算精度
2. **配置文件**: 保存用户上次的参数设置
3. **导出功能**: 支持PDF报告生成
4. **参数扫描**: 批量计算和优化
5. **多语言支持**: 英文界面

---

## 参考资料

### 电磁理论
- Modified Wheeler Formula for Planar Spiral Inductors
- Wheeler's Formula for Solenoid Inductance
- Skin Effect and AC Resistance in RF Circuits
- Dowell's Method for Transformer Winding Loss

### Python库文档
- [PyQt6 Documentation](https://www.riverbankcomputing.com/static/Docs/PyQt6/)
- [PyVista Documentation](https://docs.pyvista.org/)
- [VTK User Guide](https://vtk.org/documentation/)

### 工程经验
- WPT系统设计指南
- Qi标准 (6.78MHz)
- AirFuel标准 (6.78MHz)
- NFC标准 (13.56MHz)

---

**文档版本**: v1.0  
**最后更新**: 2026-07-12  
**作者**: Claude (Anthropic)
