"""WPT 线圈电气参数计算模块。

V0.11 当前正式计算链全部使用 SI：四主动参数定义的圆导体平面线圈
自感使用连续阿基米德 Neumann-GMR 数值模型，PCB 和旧内外径项目仍使用
可追溯的 Mohan 电流片模型；螺线管使用 Lorenz/Nagaoka 模型；同轴平行
平面 TX/RX 互感直接对连续螺旋求积，再由互感反算耦合系数。交流电阻
继续委托给 ``core.material_model``，不在本次精度升级范围内。

文件后半部仍保留部分 mm/µH 历史接口，仅供旧调用兼容；
当前 GUI 不再通过这些历史接口计算链路参数。
"""
import numpy as np
from typing import Dict, Tuple
from scipy.special import ellipk, ellipe
from core.material_model import (
    PCBModel, WireModel, TubeModel, LitzModel,
    spiral_turn_length_mm, solenoid_turn_length_mm,
    calculate_resistance_si,
)
from core.inductance_numerical import (
    calculate_planar_spiral_mutual_inductance_si,
    calculate_planar_spiral_self_inductance_si,
)

class CoilCalculator:
    """线圈参数计算器"""

    # 物理常数
    MU_0 = 1.25663706127e-6  # 2022 CODATA 真空磁导率 H/m
    RHO_CU = 1.68e-8  # 铜电阻率 Ω·m (20°C)

    # 材料电阻率字典
    MATERIAL_RESISTIVITY = {
        'PCB': 1.72e-8,      # PCB铜箔
        '铜线': 1.68e-8,     # 标准铜线
        '铜管': 1.68e-8,     # 铜管
        '利兹线': 1.60e-8    # 利兹线(略低由于绞合)
    }

    @staticmethod
    def calculate_mohan_planar_inductance_si(
            outer_diameter_m: float, inner_diameter_m: float, turns: float) -> float:
        """Mohan 1999 圆形平面螺旋电流片模型，返回低频几何自感（H）。

        公式使用圆形布局系数 ``c1=1, c2=2.46, c3=0, c4=0.2``。
        它不包含有限导体截面、频率相关内部电感、寄生电容或附近材料。
        """
        outer_diameter_m = float(outer_diameter_m)
        inner_diameter_m = float(inner_diameter_m)
        turns = float(turns)
        if not all(np.isfinite(value) for value in (
            outer_diameter_m, inner_diameter_m
        )):
            raise ValueError("平面线圈直径必须是有限 SI 数值")
        if inner_diameter_m <= 0 or outer_diameter_m <= inner_diameter_m:
            raise ValueError("平面线圈必须满足外径 > 内径 > 0 m")
        if turns < 2:
            raise ValueError("Mohan 电流片自感模型至少需要 2 匝")

        average_diameter_m = (outer_diameter_m + inner_diameter_m) / 2
        fill_ratio = (
            (outer_diameter_m - inner_diameter_m)
            / (outer_diameter_m + inner_diameter_m)
        )
        geometry_factor = np.log(2.46 / fill_ratio) + 0.20 * fill_ratio**2
        inductance_h = (
            CoilCalculator.MU_0 * turns**2 * average_diameter_m
            * geometry_factor / 2
        )
        if not np.isfinite(inductance_h) or inductance_h <= 0:
            raise ValueError("Mohan 平面电流片模型得到非物理结果")
        return float(inductance_h)

    @staticmethod
    def calculate_nagaoka_coefficient_si(
            center_diameter_m: float, current_sheet_length_m: float) -> float:
        """计算有限长圆柱电流片的精确 Nagaoka 端部修正系数。

        SciPy 完全椭圆积分接收参数 ``m=kappa**2``。极长或极短线圈使用
        同一解析式的渐近展开，以避免浮点相消；这不是经验公式回退。
        """
        center_diameter_m = float(center_diameter_m)
        current_sheet_length_m = float(current_sheet_length_m)
        if not all(np.isfinite(value) for value in (
            center_diameter_m, current_sheet_length_m
        )):
            raise ValueError("螺线管直径和电流片长度必须是有限 SI 数值")
        if center_diameter_m <= 0 or current_sheet_length_m <= 0:
            raise ValueError("螺线管直径和电流片长度必须大于 0 m")

        aspect_ratio = current_sheet_length_m / center_diameter_m
        normalization = np.hypot(1.0, aspect_ratio)
        kappa = 1.0 / normalization
        kappa_prime = aspect_ratio / normalization
        elliptic_parameter = kappa**2

        if elliptic_parameter < 1e-6:
            # K(m)-E(m) 在 m -> 0 时相消；展开到 m^3。
            bracket = (
                3 * np.pi / 4
                - kappa
                - 9 * np.pi * elliptic_parameter / 32
                - 15 * np.pi * elliptic_parameter**2 / 256
                - 105 * np.pi * elliptic_parameter**3 / 4096
            )
            coefficient = 4 * bracket / (3 * np.pi * kappa_prime)
        elif kappa_prime < 1e-5:
            # kappa' -> 0 的 Lorenz/Nagaoka 短线圈渐近式。
            coefficient = (
                2 * kappa_prime / np.pi
                * (np.log(4 / kappa_prime) - 0.5)
            )
        else:
            first_kind = ellipk(elliptic_parameter)
            second_kind = ellipe(elliptic_parameter)
            bracket = (
                (kappa_prime**2 / kappa**2)
                * (first_kind - second_kind)
                + second_kind
                - kappa
            )
            coefficient = 4 * bracket / (3 * np.pi * kappa_prime)

        if not np.isfinite(coefficient) or not 0 < coefficient <= 1:
            raise ValueError("Nagaoka 端部修正系数超出 0 < K_N <= 1")
        return float(coefficient)

    @staticmethod
    def calculate_nagaoka_solenoid_inductance_si(
            center_diameter_m: float, current_sheet_length_m: float,
            turns: int) -> float:
        """Lorenz/Nagaoka 有限长圆柱电流片自感，输入输出均为 SI。"""
        turns = int(turns)
        if turns < 2:
            raise ValueError("Nagaoka 电流片自感模型至少需要 2 匝")
        coefficient = CoilCalculator.calculate_nagaoka_coefficient_si(
            center_diameter_m, current_sheet_length_m
        )
        radius_m = float(center_diameter_m) / 2
        area_m2 = np.pi * radius_m**2
        inductance_h = (
            CoilCalculator.MU_0 * turns**2 * area_m2
            / float(current_sheet_length_m) * coefficient
        )
        if not np.isfinite(inductance_h) or inductance_h <= 0:
            raise ValueError("Nagaoka 螺线管电流片模型得到非物理结果")
        return float(inductance_h)

    @staticmethod
    def calculate_inductance_si(params: dict) -> Tuple[float, str]:
        """按几何自动选择可追溯的解析自感模型，输入和输出均为 SI。"""
        geometry_type = params["geometry_type"]
        turns = float(params["turns"])
        if geometry_type == "planar_circular":
            derived = params.get("derived_geometry") or {}
            conductor_type = params.get("conductor_type")
            uses_continuous_geometry = bool(derived) and not derived.get(
                "legacy_explicit_diameters", False
            )
            if (
                uses_continuous_geometry
                and conductor_type in {"solid_round", "copper_tube", "litz"}
            ):
                numerical = calculate_planar_spiral_self_inductance_si(params)
                return numerical.value_h, numerical.model_id

            d_out_m = float(params["outer_diameter_m"])
            d_in_m = float(params["inner_diameter_m"])
            conductor_width_m = float(params["conductor_width_m"])
            spacing_m = float(params["spacing_m"])
            if spacing_m > 3 * conductor_width_m:
                raise ValueError(
                    "Mohan 电流片模型要求匝间净间距不超过导体宽度的 3 倍"
                )
            inductance_h = CoilCalculator.calculate_mohan_planar_inductance_si(
                d_out_m, d_in_m, turns
            )
            model_id = "PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1"
            if params.get("fractional_turns"):
                model_id += "_FRACTIONAL_EFFECTIVE_TURNS"
            return inductance_h, model_id

        if geometry_type == "solenoid_single_layer":
            inductance_h = CoilCalculator.calculate_nagaoka_solenoid_inductance_si(
                float(params["center_diameter_m"]),
                float(params["current_sheet_length_m"]),
                int(round(turns)),
            )
            return inductance_h, "SOLENOID_NAGAOKA_CURRENT_SHEET_SI_V1"

        raise ValueError(f"不支持的线圈几何: {geometry_type}")

    @staticmethod
    def calculate_resistance_si(params: dict, frequency_hz: float):
        """调用 SI 材料模型。"""
        return calculate_resistance_si(params, frequency_hz)

    @staticmethod
    def calculate_quality_factor_si(inductance_h: float, resistance_ohm: float,
                                    frequency_hz: float) -> float:
        if resistance_ohm <= 0:
            raise ValueError("交流电阻必须大于 0 Ω")
        return float(2 * np.pi * frequency_hz * inductance_h / resistance_ohm)

    @staticmethod
    def calculate_coaxial_loop_mutual_inductance_si(
            radius_1_m: float, radius_2_m: float, axial_separation_m: float) -> float:
        """计算两个同轴平行细丝圆环的互感（H）。

        使用 Grover/Maxwell 完全椭圆积分核。SciPy ``ellipk`` 和
        ``ellipe`` 接受的是参数 ``m = kappa**2``，不是模数 ``kappa``。
        """
        radius_1_m = float(radius_1_m)
        radius_2_m = float(radius_2_m)
        axial_separation_m = abs(float(axial_separation_m))
        values = (radius_1_m, radius_2_m, axial_separation_m)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("圆环半径和轴向间距必须是有限 SI 数值")
        if radius_1_m <= 0 or radius_2_m <= 0:
            raise ValueError("圆环半径必须大于 0 m")

        denominator = (radius_1_m + radius_2_m) ** 2 + axial_separation_m**2
        elliptic_parameter = 4 * radius_1_m * radius_2_m / denominator
        if elliptic_parameter <= 0:
            raise ValueError("圆环互感椭圆积分参数必须大于 0")
        if elliptic_parameter >= 1.0 - 1e-14:
            raise ValueError(
                "TX/RX 中存在几乎重合的同半径细丝圆环；"
                "逐匝细丝模型在该几何下奇异，需要有限截面 PEEC/FEM。"
            )

        # m 很小时，(2-m)K(m)-2E(m) 会发生灾难性相消。
        # 此处使用同一椭圆积分核的小 m 渐近展开，不是回退到经验式。
        if elliptic_parameter < 1e-4:
            kernel = (
                np.pi * elliptic_parameter**1.5 / 16
                * (1 + 0.75 * elliptic_parameter)
            )
        else:
            kappa = np.sqrt(elliptic_parameter)
            kernel = (
                (2 / kappa - kappa) * ellipk(elliptic_parameter)
                - (2 / kappa) * ellipe(elliptic_parameter)
            )

        mutual_h = CoilCalculator.MU_0 * np.sqrt(radius_1_m * radius_2_m) * kernel
        if not np.isfinite(mutual_h) or mutual_h <= 0:
            raise ValueError("逐匝圆环互感模型得到非物理结果")
        return float(mutual_h)

    @staticmethod
    def _turn_circles_si(
            params: dict) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """返回圆环近似的半径、局部轴向位置和有效圆周权重。"""
        turns = float(params["turns"])
        geometry_type = params["geometry_type"]
        if turns <= 0:
            raise ValueError("匝数必须是正数")

        if geometry_type == "planar_circular":
            radii_m = np.asarray(params["turn_radii_m"], dtype=float)
            positions_m = np.zeros(len(radii_m), dtype=float)
            weights = np.asarray(
                params.get("turn_weights", np.ones(len(radii_m))), dtype=float
            )
        elif geometry_type == "solenoid_single_layer":
            integer_turns = int(round(turns))
            radius_m = float(params["center_diameter_m"]) / 2
            pitch_m = float(params["pitch_m"])
            radii_m = np.full(integer_turns, radius_m, dtype=float)
            positions_m = (
                np.arange(integer_turns, dtype=float) - (integer_turns - 1) / 2
            ) * pitch_m
            weights = np.ones(integer_turns, dtype=float)
        else:
            raise ValueError(f"不支持的线圈几何: {geometry_type}")

        if (
            len(radii_m) != len(weights)
            or not np.all(np.isfinite(radii_m))
            or not np.all(np.isfinite(positions_m))
            or not np.all(np.isfinite(weights))
            or np.any(radii_m <= 0)
            or np.any(weights <= 0)
            or np.any(weights > 1)
        ):
            raise ValueError("逐匝圆环几何或有效权重无效")
        return radii_m, positions_m, weights

    @staticmethod
    def calculate_mutual_inductance_si(
            tx_params: dict, rx_params: dict, axial_separation_m: float) -> Tuple[float, str]:
        """按 TX/RX 正式几何计算互感，返回（H，模型 ID）。"""
        axial_separation_m = float(axial_separation_m)
        if not np.isfinite(axial_separation_m) or axial_separation_m < 0:
            raise ValueError("线圈轴向间距必须是大于或等于 0 m 的有限值")

        tx_derived = tx_params.get("derived_geometry") or {}
        rx_derived = rx_params.get("derived_geometry") or {}
        both_continuous_planar = (
            tx_params.get("geometry_type") == "planar_circular"
            and rx_params.get("geometry_type") == "planar_circular"
            and bool(tx_derived)
            and bool(rx_derived)
            and not tx_derived.get("legacy_explicit_diameters", False)
            and not rx_derived.get("legacy_explicit_diameters", False)
        )
        if both_continuous_planar:
            numerical = calculate_planar_spiral_mutual_inductance_si(
                tx_params, rx_params, axial_separation_m
            )
            return numerical.value_h, numerical.model_id

        tx_radii_m, tx_positions_m, tx_weights = CoilCalculator._turn_circles_si(
            tx_params
        )
        rx_radii_m, rx_positions_m, rx_weights = CoilCalculator._turn_circles_si(
            rx_params
        )
        pair_values = []
        for tx_radius_m, tx_position_m, tx_weight in zip(
            tx_radii_m, tx_positions_m, tx_weights
        ):
            for rx_radius_m, rx_position_m, rx_weight in zip(
                rx_radii_m, rx_positions_m, rx_weights
            ):
                separation_m = axial_separation_m + rx_position_m - tx_position_m
                pair_values.append(
                    tx_weight * rx_weight
                    * CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(
                        tx_radius_m, rx_radius_m, separation_m
                    )
                )

        direction_sign = int(tx_params["winding_direction"]) * int(
            rx_params["winding_direction"]
        )
        mutual_h = direction_sign * float(np.sum(pair_values, dtype=np.float64))
        if not np.isfinite(mutual_h):
            raise ValueError("逐匝互感累加得到非有限结果")
        model_id = "COAXIAL_CIRCULAR_TURN_SUM_SI_V1"
        if tx_params.get("fractional_turns") or rx_params.get("fractional_turns"):
            model_id += "_FRACTIONAL_WEIGHTED_OUTER_ARC"
        return mutual_h, model_id

    @staticmethod
    def calculate_coupling_coefficient_si(mutual_h: float, inductance_1_h: float,
                                          inductance_2_h: float) -> float:
        """在已经计算出互感 M 后，由 k=M/sqrt(L1*L2) 反算耦合系数。"""
        mutual_h = float(mutual_h)
        inductance_1_h = float(inductance_1_h)
        inductance_2_h = float(inductance_2_h)
        if not all(np.isfinite(value) for value in (mutual_h, inductance_1_h, inductance_2_h)):
            raise ValueError("互感和自感必须是有限 SI 数值")
        if inductance_1_h <= 0 or inductance_2_h <= 0:
            raise ValueError("反算耦合系数时，TX/RX 自感必须大于 0 H")
        coupling = mutual_h / np.sqrt(inductance_1_h * inductance_2_h)
        if not np.isfinite(coupling) or abs(coupling) > 1:
            raise ValueError("逐匝互感与自感不自洽：反算得到 |k| > 1")
        return float(coupling)

    @staticmethod
    def calculate_ss_link_performance_si(
            frequency_hz: float, mutual_h: float, resistance_1_ohm: float,
            resistance_2_ohm: float) -> Tuple[float, float, float]:
        """计算理想 SS 谐振线圈链路的最大效率、对应负载和 chi。

        返回 ``(eta_link_max, load_opt_ohm, chi)``。这是线圈到线圈的
        理论上限，不包含逆变器、补偿电容 ESR、整流器和 DC/DC 损耗。
        """
        frequency_hz = float(frequency_hz)
        mutual_h = float(mutual_h)
        resistance_1_ohm = float(resistance_1_ohm)
        resistance_2_ohm = float(resistance_2_ohm)
        values = (frequency_hz, mutual_h, resistance_1_ohm, resistance_2_ohm)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("SS 链路参数必须是有限 SI 数值")
        if frequency_hz <= 0 or resistance_1_ohm <= 0 or resistance_2_ohm <= 0:
            raise ValueError("SS 链路的频率和 TX/RX 交流电阻必须大于 0")

        omega = 2 * np.pi * frequency_hz
        link_quality = omega**2 * mutual_h**2 / (
            resistance_1_ohm * resistance_2_ohm
        )
        root = np.sqrt(1 + link_quality)
        eta_link_max = link_quality / (1 + root) ** 2
        optimal_load_ohm = resistance_2_ohm * root
        if (
            not all(np.isfinite(value) for value in (
                link_quality, eta_link_max, optimal_load_ohm
            ))
            or link_quality < 0
            or not 0 <= eta_link_max < 1
            or optimal_load_ohm <= 0
        ):
            raise ValueError("SS 链路效率模型得到非物理结果")
        return float(eta_link_max), float(optimal_load_ohm), float(link_quality)

    @staticmethod
    def calculate_spiral_inductance(d_out: float, d_in: float, n: float,
                                    w: float = None, s: float = None) -> float:
        """
        计算平面螺旋线圈电感（Modified Wheeler - 适配实测数据）

        参数：
        d_out: 外径 (mm)
        d_in: 内径 (mm)
        n: 匝数
        w: 线宽 (mm) - 用于PCB
        s: 线间距 (mm) - 用于PCB

        返回：
        L: 电感值 (μH)

        公式说明：
        基于Wheeler公式的修正版本，系数经过WPT实测数据校准
        适用于低匝数（3-20匝）的圆形平面螺旋线圈
        """
        # 计算平均直径（m）
        d_avg_m = (d_out + d_in) / 2 / 1000

        # 计算填充因子
        rho = (d_out - d_in) / (d_out + d_in)

        # 布局系数（Neumann积分重拟合系数，WPT典型参数范围MAE≈1.6%）
        # 系数通过Neumann精确积分在rho∈[0.1,0.8], n∈[3,20]范围拟合得到
        # 参考: Mohan et al. 1999框架，系数重新针对WPT线圈优化
        c1 = 3.8014
        c2 = -9.1703
        c3 = 14.3697
        c4 = -8.9281
        K_layout = c1 + c2*rho + c3*rho**2 + c4*rho**3

        mu0 = 4 * np.pi * 1e-7
        L_H = (mu0 * d_avg_m * n**2 * K_layout) / 2

        return L_H * 1e6  # 转换为μH

    @staticmethod
    def calculate_solenoid_inductance(d: float, l: float, n: float) -> float:
        """
        计算螺线管电感（Wheeler公式）

        参数：
        d: 线圈直径 (mm)
        l: 线圈长度 (mm)
        n: 匝数

        返回：
        L: 电感值 (μH)

        公式来源：Wheeler's formula for solenoid
        """
        # 转换为英寸（Wheeler原始公式使用英寸）
        r_inch = (d / 2) / 25.4
        l_inch = l / 25.4

        # Wheeler公式: L = (r²n²)/(9r + 10l) 单位μH
        L = (r_inch**2 * n**2) / (9*r_inch + 10*l_inch)

        return L

    @staticmethod
    def calculate_spiral_resistance_pcb(d_out: float, d_in: float, n: float,
                                        w: float, t: float, freq: float,
                                        s: float = None) -> float:
        """
        计算PCB螺旋线圈交流电阻（趋肤效应 + 邻近效应，统一管线见core/material_model.py）

        参数：
        d_out: 外径 (mm)
        d_in: 内径 (mm)
        n: 匝数
        w: 线宽 (mm)
        t: 铜厚度 (mm，常见35μm=0.035mm, 70μm=0.070mm)
        freq: 工作频率 (Hz)
        s: 线间距 (mm)，可选，用于邻近效应修正

        返回：
        R_ac: 交流电阻 (Ω)
        """
        l_total = spiral_turn_length_mm(d_out, d_in, n)
        model = PCBModel()
        return model.calculate_ac_resistance(l_total_mm=l_total, w=w, t=t, freq=freq, s=s)

    @staticmethod
    def calculate_spiral_resistance_wire(d_out: float, d_in: float, n: float,
                                         d_wire: float, freq: float,
                                         material: str = '铜线') -> float:
        """
        计算铜线/铜管螺旋线圈交流电阻（统一管线见core/material_model.py）

        参数：
        d_out: 外径 (mm)
        d_in: 内径 (mm)
        n: 匝数
        d_wire: 导线直径 (mm)
        freq: 工作频率 (Hz)
        material: 材料类型（'铜线'或'铜管'，二者的AC有效截面模型不同）

        返回：
        R_ac: 交流电阻 (Ω)
        """
        l_total = spiral_turn_length_mm(d_out, d_in, n)
        model = TubeModel() if material == '铜管' else WireModel()
        return model.calculate_ac_resistance(l_total_mm=l_total, d_wire=d_wire, freq=freq)

    @staticmethod
    def calculate_solenoid_resistance_wire(d: float, l: float, n: float,
                                           d_wire: float, freq: float,
                                           material: str = '铜线') -> float:
        """
        计算螺线管线圈交流电阻（统一管线见core/material_model.py）

        参数：
        d: 线圈直径 (mm)
        l: 线圈长度 (mm)
        n: 匝数
        d_wire: 导线直径 (mm)
        freq: 工作频率 (Hz)
        material: 材料类型（'铜线'或'铜管'）

        返回：
        R_ac: 交流电阻 (Ω)
        """
        l_total = solenoid_turn_length_mm(d, n)
        model = TubeModel() if material == '铜管' else WireModel()
        return model.calculate_ac_resistance(l_total_mm=l_total, d_wire=d_wire, freq=freq)

    @staticmethod
    def calculate_litz_resistance(d_out: float, d_in: float, n: float,
                                  n_strands: int, d_strand: float,
                                  freq: float, coil_type: str = 'spiral') -> float:
        """
        计算利兹线线圈电阻（统一管线见core/material_model.py）

        Rac = Rdc × kskin × 1.08，kskin = max(1, d_strand/(2δ))（每股趋肤修正）
        升级路径：Sullivan Litz Wire Model (IEEE)

        参数：
        d_out, d_in: 外径、内径 (mm) - 螺旋线用
        n: 匝数
        n_strands: 股数
        d_strand: 单股直径 (mm)
        freq: 频率 (Hz)
        coil_type: 'spiral' 或 'solenoid'

        返回：
        R_ac: 交流电阻 (Ω)
        """
        if coil_type == 'spiral':
            l_total = spiral_turn_length_mm(d_out, d_in, n)
        else:  # solenoid（此处d_out作为螺线管直径传入，见calculate_solenoid_litz_resistance）
            l_total = solenoid_turn_length_mm(d_out, n)

        model = LitzModel()
        return model.calculate_ac_resistance(l_total_mm=l_total, n_strands=n_strands,
                                             d_strand=d_strand, freq=freq)

    @staticmethod
    def calculate_solenoid_litz_resistance(d: float, l: float, n: float,
                                          n_strands: int, d_strand: float,
                                          freq: float) -> float:
        """
        计算螺线管利兹线电阻（包装函数）

        参数：
        d: 螺线管直径 (mm)
        l: 螺线管长度 (mm)
        n: 匝数
        n_strands: 股数
        d_strand: 单股直径 (mm)
        freq: 频率 (Hz)

        返回：
        R_ac: 交流电阻 (Ω)
        """
        # 调用通用函数，使用螺线管模式（d_out参数位传入螺线管直径d）
        return CoilCalculator.calculate_litz_resistance(
            d, 0, n, n_strands, d_strand, freq, coil_type='solenoid'
        )

    @staticmethod
    def calculate_solenoid_resistance_pcb(d: float, l: float, n: float,
                                         t: float, freq: float) -> float:
        """
        计算螺线管PCB电阻（统一管线见core/material_model.py）

        参数：
        d: 螺线管直径 (mm)
        l: 螺线管长度 (mm)
        n: 匝数
        t: 铜厚度 (mm)
        freq: 频率 (Hz)

        返回：
        R_ac: 交流电阻 (Ω)
        """
        l_total = solenoid_turn_length_mm(d, n)

        # PCB螺线管通常是单层，线宽约等于螺距（无独立线宽/间距输入，沿用既有几何假设）
        pitch = l / n if n > 0 else 1.0  # 螺距 (mm)
        w = pitch * 0.8  # 线宽约为螺距的80%
        s = pitch * 0.2  # 间距约为螺距的20%，用于邻近效应修正

        model = PCBModel()
        return model.calculate_ac_resistance(l_total_mm=l_total, w=w, t=t, freq=freq, s=s)

    @staticmethod
    def calculate_quality_factor(L: float, R: float, freq: float) -> float:
        """
        计算品质因数 Q

        参数：
        L: 电感 (μH)
        R: 电阻 (Ω)
        freq: 频率 (Hz)

        返回：
        Q: 品质因数
        """
        omega = 2 * np.pi * freq
        L_H = L * 1e-6  # 转换为H
        Q = omega * L_H / R
        return Q

    @staticmethod
    def calculate_mutual_inductance(L1: float, L2: float, k: float) -> float:
        """
        计算互感

        参数：
        L1, L2: 两线圈电感 (μH)
        k: 耦合系数

        返回：
        M: 互感 (μH)
        """
        return k * np.sqrt(L1 * L2)

    @staticmethod
    def calculate_coupling_coefficient(d1: float, d2: float, distance: float,
                                      coil_type: str = 'spiral') -> float:
        """
        计算耦合系数（使用Neumann公式的近似）

        参数：
        d1, d2: 两线圈的平均直径 (mm)
        distance: 线圈间距 (mm)
        coil_type: 线圈类型

        返回：
        k: 耦合系数 (0-1)
        """
        r1 = d1 / 2 / 1000  # 转换为米
        r2 = d2 / 2 / 1000
        h = distance / 1000

        # 同轴圆形线圈耦合系数公式（Neumann积分简化）
        # k ≈ 1 / [1 + (h/r_avg)²]^(3/2)
        r_avg = (r1 + r2) / 2

        if h < 1e-6:  # 距离极小（<1μm）
            return 0.95  # 完全贴合时的最大耦合

        # 计算耦合系数
        ratio = h / r_avg
        k = 1.0 / ((1.0 + ratio ** 2) ** 1.5)

        # 考虑尺寸不匹配的影响
        size_mismatch = min(r1, r2) / max(r1, r2)
        k *= (0.85 + 0.15 * size_mismatch)  # 尺寸差异越大，耦合越弱

        return min(k, 0.95)  # 限制最大值

    @staticmethod
    def calculate_maximum_efficiency(Q1: float, Q2: float, k: float) -> Tuple[float, float]:
        """
        兼容接口：由 Q1、Q2、k 计算理想 SS 最大线圈链路效率。

        参数：
        Q1, Q2: 两线圈的品质因数
        k: 耦合系数

        返回：
        eta_max: 最大效率
        k_critical: 临界耦合系数
        """
        # 临界耦合
        k_critical = 1 / np.sqrt(Q1 * Q2)

        # χ = k²Q1Q2；弱/强耦合都使用同一个理想 SS 表达式。
        link_quality = k**2 * Q1 * Q2
        eta_max = link_quality / (1 + np.sqrt(1 + link_quality))**2

        return eta_max, k_critical

    @staticmethod
    def calculate_optimal_load(L2: float, R2: float, M: float, Q2: float,
                               freq: float) -> float:
        """
        计算最优负载电阻（效率最大时）

        参数：
        L2: 接收线圈电感 (μH)
        R2: 接收线圈内阻 (Ω)
        M: 互感 (μH)
        Q2: 接收线圈品质因数
        freq: 频率 (Hz)

        返回：
        R_opt: 最优负载电阻 (Ω)
        """
        omega = 2 * np.pi * freq
        L2_H = L2 * 1e-6
        M_H = M * 1e-6

        # 最优负载公式
        # R_opt = sqrt(R2² + (ω²M²)/R1) 简化为：
        R_opt = R2 * np.sqrt(1 + Q2**2 * (M / L2)**2)

        return R_opt

    @staticmethod
    def get_parameter_info(param_name: str) -> Dict[str, str]:
        """
        获取参数说明信息

        返回：包含'name', 'unit', 'description', 'formula'的字典
        """
        info_dict = {
            'outer_radius': {
                'name': '最外匝中心线半径',
                'unit': 'mm',
                'description': '从线圈几何中心到连续螺旋最外端导体中心线的距离，是平面线圈四项主动几何约束之一。',
                'formula': '直接设计或测量值；实体外缘半径 = 最外匝中心线半径 + 导体宽度/外径 ÷ 2'
            },
            'd_out': {
                'name': '外侧包络直径',
                'unit': 'mm',
                'description': '平面线圈最外侧导体外边缘形成的总直径；由最外匝中心线半径和导体宽度/外径推算，只读显示。',
                'formula': '外侧包络直径 = 2 × (最外匝中心线半径 + 导体宽度/外径 ÷ 2)'
            },
            'd_in': {
                'name': '内侧净空直径',
                'unit': 'mm',
                'description': '最内侧导体内边缘围成的净空直径，不包含导体本身；简化输入模式下由四项主动约束推算。',
                'formula': '由最外匝中心线半径、匝数、导体宽度和边缘净间距推算'
            },
            'n': {
                'name': '匝数',
                'unit': '匝',
                'description': '平面线圈允许小数匝，直接改变连续阿基米德螺旋的终点角度；螺线管仍要求整数匝。',
                'formula': '直接设计或计数'
            },
            'w': {
                'name': '线宽',
                'unit': 'mm',
                'description': 'PCB走线的宽度',
                'formula': 'PCB设计参数',
                'formula_source': '公式来源：邻近效应工程近似 kp=1+0.25(w/s)²'
            },
            's': {
                'name': '边缘净间距',
                'unit': 'mm',
                'description': '相邻两匝导体边缘之间的最短净距离，不是中心距。',
                'formula': 'PCB设计参数',
                'formula_source': '公式来源：邻近效应工程近似 kp=1+0.25(w/s)²'
            },
            't': {
                'name': '铜厚',
                'unit': 'mm',
                'description': 'PCB铜箔厚度，常见值：1oz=0.035mm, 2oz=0.070mm',
                'formula': 'PCB工艺参数',
                'formula_source': '公式来源：趋肤深度方程 t_eff=min(t,2δ)，δ=√(ρ/(πμ₀f))'
            },
            'd_wire': {
                'name': '裸铜线直径',
                'unit': 'mm',
                'description': '实心铜线的裸铜直径，不包含绝缘层；铜管应另外输入外径和壁厚。',
                'formula': '线规参数，AWG或直接测量',
                'formula_source': '公式来源：趋肤深度工程修正（铜线：r>3δ时Rac=Rdc·r/2δ；铜管：A_eff=外周长×δ）'
            },
            'd': {
                'name': '导体中心线直径',
                'unit': 'mm',
                'description': '螺线管每一匝导体中心线所在圆柱的直径，不是骨架外径或线圈外径。',
                'formula': '骨架设计参数'
            },
            'l': {
                'name': '绕组轴向包络长度',
                'unit': 'mm',
                'description': '从第一匝导体外缘到最后一匝导体外缘的轴向总长度。',
                'formula': '骨架设计参数'
            },
            'L': {
                'name': '电感',
                'unit': 'μH',
                'description': '线圈的自感值',
                'formula': '四参数圆导体平面线圈：沿连续阿基米德中心线执行 Neumann-GMR 双线积分，并检查步长减半收敛。\n\nPCB/旧内外径项目：Mohan 圆形电流片模型。\n\n螺线管：Lorenz/Nagaoka有限长电流片模型\nL = μ₀N²πr²K_N/l_cs，0<K_N≤1',
                'formula_source': '公式来源：Liu 2019/Hussain & Woo 2022 连续螺旋路线与 Rosa/Grover GMR；Mohan 1999（PCB/旧项目）；Lorenz/Nagaoka（螺线管）'
            },
            'R': {
                'name': '电阻',
                'unit': 'Ω',
                'description': '线圈在工作频率下的交流电阻（含趋肤效应与邻近效应）',
                'formula': '统一分项：Rac = Rskin + Rproximity\n\n实心圆线：Rskin 使用圆柱 Bessel/Kelvin 复阻抗；Rproximity 使用逐匝圆环磁场和圆导体邻近损耗解。\n\nPCB：Rskin 使用矩形截面周边趋肤面积；Rproximity 暂用等铜面积圆柱近似。\n\n铜管/利兹线：当前为未计邻近效应的损耗下界。',
                'formula_source': '公式来源：Ferreira 圆导体损耗分解；Chen 等 2022 逐匝横向磁场模型；实现见 core/material_model.py'
            },
            'Q': {
                'name': '品质因数',
                'unit': '无',
                'description': '线圈的品质因数，表征损耗程度',
                'formula': 'Q = ωL/R = 2πfL/R'
            },
            'M': {
                'name': '互感',
                'unit': 'μH',
                'description': '发射与接收线圈之间的互感',
                'formula': '四参数平面 TX/RX：沿两条连续阿基米德中心线执行 Neumann 双线积分。\n旧项目/螺线管：逐匝 Grover/Maxwell 圆环互感累加。'
            },
            'k': {
                'name': '耦合系数',
                'unit': '无',
                'description': '两线圈间的耦合程度（0-1）',
                'formula': 'k = M/√(L₁L₂)，M 必须先由当前 TX/RX 实际几何求得'
            },
            'eta_max': {
                'name': '理论最大线圈链路效率',
                'unit': '%',
                'description': '理论最大传输效率（匹配负载时）',
                'formula': 'χ=ω²M²/(R₁R₂)\nη_link,max=χ/(1+√(1+χ))²'
            },
            'R_opt': {
                'name': '最佳效率负载',
                'unit': 'Ω',
                'description': '达到最大效率时的负载电阻',
                'formula': 'χ=ω²M²/(R₁R₂)\nR_load,opt=R₂√(1+χ)'
            },
            'freq': {
                'name': '工作频率',
                'unit': 'MHz',
                'description': '系统的工作频率',
                'formula': '标准值：6.78MHz (ISM频段) 或 13.56MHz (NFC频段)'
            },
            'distance': {
                'name': '线圈间距',
                'unit': 'mm',
                'description': 'TX与RX线圈之间的轴向距离',
                'formula': '系统安装参数，影响耦合系数'
            },
            'R_override': {
                'name': '实测交流电阻',
                'unit': 'Ω',
                'description': '相同线圈在指定频率和温度下测得的串联等效电阻；V0.10 只在频率偏差≤1%、温度偏差≤5℃时采用。',
                'formula': '通过完成夹具去嵌的阻抗分析仪测量获得'
            },
            'R_override_frequency': {
                'name': '电阻测量频率',
                'unit': 'MHz',
                'description': '阻抗分析仪得到该实测交流电阻时使用的频率；进入内核前转换为 Hz。',
                'formula': '必须与当前工作频率相差不超过 1%'
            },
            'R_override_temperature_c': {
                'name': '电阻测量温度',
                'unit': '℃',
                'description': '获得实测交流电阻时线圈导体的温度。',
                'formula': '必须与当前导体温度相差不超过 5 ℃'
            },
            'measured_srf': {
                'name': '实测自谐振频率',
                'unit': 'MHz',
                'description': '由阻抗扫频找到的线圈第一自谐振频率；未知时留空，不由软件伪造。',
                'formula': 'f≤0.2·SRF 正常；0.2～0.5·SRF 警告；f≥0.5·SRF 不输出集总链路结果'
            },
            'n_strands': {
                'name': '利兹线股数',
                'unit': '股',
                'description': '利兹线内部单股导线的数量，股数越多趋肤效应影响越小',
                'formula': '直接计数（线规参数）',
                'formula_source': '公式来源：总铜面积 A=n×(πd²/4)，用于利兹线直流电阻计算'
            },
            'd_strand': {
                'name': '利兹线单股裸铜直径',
                'unit': 'mm',
                'description': '利兹线内部单根导线的直径',
                'formula': '线规参数，直接测量',
                'formula_source': '公式来源：单股趋肤修正 kskin=max(1, d_strand/(2δ))'
            },
            'tube_outer_diameter': {
                'name': '铜管外径',
                'unit': 'mm',
                'description': '铜管最外侧直径，与壁厚一起确定真实铜截面积。',
                'formula': '直接测量值或管材规格'
            },
            'tube_wall_thickness': {
                'name': '铜管壁厚',
                'unit': 'mm',
                'description': '铜管单侧壁厚，必须小于外径的一半。',
                'formula': '直接测量值或管材规格'
            },
            'bundle_diameter': {
                'name': '利兹线束外径',
                'unit': 'mm',
                'description': '包含单股绝缘和成束结构的线束外包络直径，用于几何和装填校验。',
                'formula': '厂家规格或直接测量值'
            },
            'twist_pitch': {
                'name': '利兹线绞距',
                'unit': 'mm',
                'description': '绞线旋转一周对应的轴向长度；当前版本记录该值供后续邻近效应模型使用，当前电阻估算主要使用绞合长度系数。',
                'formula': '厂家规格'
            },
            'length_factor': {
                'name': '绞合长度系数',
                'unit': '',
                'description': '实际铜丝路径长度与线束轴向长度之比，必须大于或等于1，当前版本用于修正利兹线直流和交流电阻。',
                'formula': '厂家数据或由绞合结构计算'
            },
            'pitch': {
                'name': '轴向中心节距',
                'unit': 'mm',
                'description': '螺线管相邻两匝导体中心之间的轴向距离，必须不小于导体外径。',
                'formula': '直接设计参数'
            },
            'temperature_c': {
                'name': '导体温度',
                'unit': '℃',
                'description': '计算铜电阻率时使用的导体工作温度；进入内核前转换为K。',
                'formula': '实测或设计工况'
            },
            'lead_length': {
                'name': '两端引线总长度',
                'unit': 'mm',
                'description': '未包含在线圈主体几何中的两端引出导体总长度。',
                'formula': '两端引线长度之和'
            }
        }

        aliases = {
            "width": "w",
            "spacing": "s",
            "thickness": "t",
            "wire_diameter": "d_wire",
            "diameter": "d",
            "length": "l",
        }
        param_name = aliases.get(param_name, param_name)
        return info_dict.get(param_name, {
            'name': param_name,
            'unit': '',
            'description': '参数说明',
            'formula': '计算公式'
        })
