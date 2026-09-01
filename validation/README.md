# 公开数据与独立数值验证

这里是与正式 GUI 隔离的“验证实验室”。它用于回答两个不同问题：

1. 当前代码有没有正确实现所声明的数学模型；
2. 这个数学模型与公开仿真或实物测量相差多少。

验证脚本不会修改 `core/` 中的公式，也不会参与软件打包后的正常计算。

当前公开数据脚本验证 L/M/k。V0.11 没有修改的交流电阻模型由
`tests/test_resistance_models.py` 检查数学实现和物理趋势；`tests/test_resistance_reference_cases.py`
另对 Chen 2022 圆线和 Park 2022 PCB 的 4 个公开实测电阻点做回归比较。
这 4 个点均显示当前模型低估，样本量也远不足以建立通用误差统计；数据不参与运行计算、拟合或结果修正。

## 快速运行

在项目根目录执行：

```powershell
py -3.12 validation/run_validation.py --check
```

脚本会生成：

- `validation/results/VALIDATION_REPORT.md`：中文结论和关键结果；
- `validation/results/validation_results.csv`：全部逐行数据，Excel 可直接打开。

项目本身已经依赖 SciPy。若提示没有 SciPy，请先执行：

```powershell
py -3.12 -m pip install -r requirements.txt
```

## 验证层次

- **实现交叉检查：**不用软件的椭圆积分表达式，直接对 Neumann 积分做数值求积。
- **连续螺旋端到端：**公开案例先经过与 GUI 相同的四主动参数校验和 SI 转换，再调用 V0.11 正式 L/M 模型。
- **独立旧模型：**保留有限圆导线逐匝复算，用于检查历史 Nagaoka/Mohan 和论文尺寸口径。
- **公开仿真：**对照论文给出的 ANSYS Maxwell 3D、COMSOL 5.4 和直接 Neumann-Gauss 结果。
- **公开实测：**对照论文用 LCR/RCL 分析仪测得的自感和互感。

V0.11 连续模型和独立逐匝模型仍是低频、空气芯近似，不是完整有限截面 FEM。它们的作用是发现实现错误和系统偏差，而不是代替最终样机测试。

## 文件说明

| 路径 | 中文用途 |
|---|---|
| `validation/data/reference_cases.json` | 公开案例的 SI 数据、来源和尺寸解释 |
| `validation/data/resistance_reference_cases.json` | 4 个公开实测 AC 电阻点的 SI 输入、论文 DOI、实测值和已知偏差回归输出 |
| `validation/run_validation.py` | 可复现的独立数值积分和批量比较脚本 |
| `validation/results/VALIDATION_REPORT.md` | 自动生成的中文验证报告 |
| `validation/results/validation_results.csv` | 自动生成的完整对比数据 |

## 当前数据源

- Shatz & Christensen (2014)：螺线管 Lorenz+Rosa 基准及第一原理数值积分。
- Wang 等 (2020)：圆形 WPT 线圈的 COMSOL 5.4 和 LCR 实测结果。
- Mohan 等 (1999)：软件当前 PCB/旧项目平面圆形电流片兼容模型的原始来源。
- Liu 等 (2019)：8 个可唯一转换的连续阿基米德螺旋互感点，含直接 Neumann-Gauss 和 ANSYS Maxwell 3D 结果。
- Hussain 与 Woo (2022)：6 个可无歧义转换的圆形利兹线平面线圈自感实测点；另 1 个半径口径矛盾点明确排除。
- Chen 等 (2022)：紧密圆导线平面绕组损耗实测对照，当前 TX/RX 两点低估约 57%～58%。
- Park 等 (2022)：MHz 单层 PCB 平面线圈实测对照，当前 TX/RX 两点低估约 43%～50%。

每条来源的 DOI/官方链接保存在 `reference_cases.json` 和生成报告中。

## 重要限制

- 论文中的尺寸定义必须先转换成软件的“最外匝中心线半径、匝数、导体宽度/外径、边缘净间距”，不能直接照抄。若论文给的是实体外缘半径，软件输入值应再减去半个导体宽度/外径。
- `--check` 只检查独立验证器是否能复现公开数值基准；它不会因为当前软件与实测有偏差就失败，否则会掩盖真正需要修正的问题。
- 数据点数量仍然有限。当前 6 个 L 实测点的绝对误差中位数约 2.41%、最大约 9.81%；8 个 M 点相对有限元最大约 3.34%。这些统计不能外推成所有场景的误差保证。
