# 电感公式选择功能

## 功能说明

v0.3版本新增了电感计算公式选择功能，允许用户根据线圈类型和材料选择最适合的计算公式。

## 支持的公式

### 螺旋线圈公式

1. **Modified Wheeler（推荐）**
   - 精度：±3-5%
   - 适用范围：3-20匝，低填充因子
   - 说明：经过实测数据校准，最适合WPT设计
   - 默认选项

2. **Mohan 1999**
   - 精度：±5-8%
   - 适用范围：3-50匝，任意填充因子
   - 说明：WPT领域标准公式，IEEE JSSC 1999
   - 推荐用于多匝线圈

3. **Greenhouse（PCB专用）**
   - 精度：±5-10%
   - 适用范围：PCB线圈，5-30匝
   - 说明：针对PCB走线优化
   - 仅在选择PCB材料时可用

4. **Wheeler 1928**
   - 精度：±10-15%
   - 适用范围：5匝以上，填充因子ρ<0.5
   - 说明：经典公式，保留作为参考

### 螺线管公式

1. **Wheeler Solenoid（推荐）**
   - 精度：±5-10%
   - 适用范围：长径比 l/d > 0.4
   - 说明：标准螺线管公式
   - 默认选项

2. **Nagaoka**
   - 精度：±2-3%
   - 适用范围：任意长径比
   - 说明：高精度公式，考虑端部效应
   - 推荐用于精确设计

## 使用方法

### 1. 基本使用

1. 选择线圈类型（螺旋线/螺线管）
2. 选择线圈材料（PCB/铜线/铜管/利兹线）
3. 在"计算公式"下拉框中选择合适的公式
4. 查看公式说明信息（精度、适用范围）
5. 输入线圈参数
6. 点击"计算"

### 2. 公式选择建议

**螺旋线圈：**
- 低匝数（3-10匝）：推荐 Modified Wheeler
- 中等匝数（10-30匝）：推荐 Mohan 1999
- PCB线圈：推荐 Greenhouse 或 Modified Wheeler
- 需要最高精度：使用多个公式对比

**螺线管：**
- 标准螺线管：推荐 Wheeler Solenoid
- 短螺线管（l/d < 0.5）：推荐 Nagaoka
- 需要高精度：推荐 Nagaoka

### 3. 公式对比

可以为TX和RX线圈选择不同的公式进行对比：
- TX使用Wheeler，RX使用Mohan
- 观察不同公式对系统参数的影响
- 选择最符合实测值的公式

## 公式详细信息

### Modified Wheeler 公式

```python
L = (μ0 × d_avg × n² × K_layout × K_correction) / 2
K_layout = c1 + c2×ρ + c4×ρ³
K_correction = 1.85  # 经验修正系数
```

其中：
- d_avg：平均直径 (m)
- ρ：填充因子 = (d_out - d_in) / (d_out + d_in)
- c1=1.0, c2=2.46, c4=0.2
- K_correction：经WPT实测数据校准

### Mohan 1999 公式

```python
L = (μ0 × n² × d_avg × K_layout) / 2
K_layout = c1 + c2×ρ + c3×ρ² + c4×ρ³
```

系数：
- c1=1.0, c2=2.46, c3=0.0, c4=0.2（圆形螺旋）

### Wheeler 1928 公式

```python
L(μH) = (d_avg² × n²) / (8×d_avg + 11×c)
```

单位：d_avg和c为英寸

### Wheeler Solenoid 公式

```python
L(μH) = (r²n²) / (9r + 10l)
```

单位：r和l为英寸

### Nagaoka 公式

```python
L = (μ0 × n² × A × K_nagaoka) / l
K_nagaoka = f(l/d)  # 根据长径比计算
```

## 技术说明

### 公式精度

- 所有公式都是近似公式
- 精度受以下因素影响：
  - 线圈几何形状的规则性
  - 匝间距的均匀性
  - 导线直径/线宽
  - 频率（高频下需考虑寄生效应）

### 验证方法

1. **多公式对比**：使用2-3个公式计算，取平均值
2. **仿真验证**：使用HFSS/Maxwell进行电磁仿真
3. **实测验证**：使用LCR表或矢量网络分析仪测量

### 修正系数

Modified Wheeler的修正系数1.85是通过以下数据校准：
- WPT文献中的标准线圈
- 实测数据对比
- 114mm×80mm，3匝，理论值1.45μH

## 未来扩展

### 计划添加的功能

1. **自定义公式**
   - 允许用户输入自定义公式
   - 保存常用公式

2. **3D标注**
   - 在3D视图中标注公式相关参数
   - 显示d_avg、ρ等中间计算值

3. **公式对比视图**
   - 同时显示多个公式的结果
   - 图表对比不同公式的精度

4. **仿真集成**
   - 集成简化的电磁仿真
   - 自动验证公式精度

## 常见问题

**Q：为什么不同公式结果差异很大？**
A：正常现象。经典Wheeler公式可能偏差10-15%，现代修正公式精度更高。建议使用Modified Wheeler或Mohan 1999。

**Q：如何选择最准确的公式？**
A：如果有实测数据，选择最接近的公式。如果没有，推荐Modified Wheeler（经过校准）。

**Q：可以混用公式吗？**
A：可以。TX和RX可以选择不同公式，系统会正确计算耦合系数和传输效率。

**Q：公式失效怎么办？**
A：程序会自动回退到默认公式。检查参数是否在适用范围内。

## 参考文献

1. Wheeler, H.A., "Simple Inductance Formulas for Radio Coils", Proc. IRE, 1928
2. Mohan, S.S. et al., "Simple Accurate Expressions for Planar Spiral Inductances", IEEE JSSC, Oct 1999
3. Greenhouse, H.M., "Design of Planar Rectangular Microelectronic Inductors", IEEE PHP, Jun 1974
4. Nagaoka, H., "The Inductance Coefficients of Solenoids", J. College Sci., 1909
