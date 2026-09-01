"""
统一交流电阻计算框架 - V0.10（沿用 V0.8 模型）

设计目标：
为PCB、铜线、铜管、利兹线四种材料提供统一的计算管线：
    几何输入 -> 直流电阻 -> 趋肤效应修正 -> 邻近效应修正 -> 材料修正 -> 交流电阻

本模块不负责自感和互感模型；它们由 core/calculator.py 的正式 SI 计算链管理。

各材料类继承MaterialModel并实现：
    calculate_dc_resistance() / apply_skin_effect() / apply_proximity_effect()
    apply_material_correction() / calculate_ac_resistance()

预留扩展点（未来可替换为更高精度模型，无需改动调用方）：
    - Sullivan Litz Wire Model (IEEE)
    - PCB 矩形截面 PEEC/2D 场模型
    - 空心圆柱和利兹线的完整邻近效应模型
    - FastHenry/PEEC数值验证接口
    - ANSYS Maxwell仿真数据导入
    - 实测LCR数据误差分析
"""
import numpy as np
from dataclasses import dataclass
from typing import Optional
from scipy.special import ellipk, ellipe, jve


# ---- 物理常数 ----
MU_0 = 4 * np.pi * 1e-7  # 真空磁导率 H/m

# 材料电阻率 (Ω·m, 20°C)，与core/calculator.py保持一致
RESISTIVITY = {
    'PCB': 1.72e-8,
    '铜线': 1.68e-8,
    '铜管': 1.68e-8,
    '利兹线': 1.60e-8,
}

# 新 SI 计算路径统一使用退火铜 20 ℃ 电阻率。旧 MATERIAL 模型的常量保留，
# 仅用于兼容历史版本；当前正式计算通过 calculate_resistance_si()。
COPPER_RESISTIVITY_20C = 1.7241e-8
COPPER_TEMPERATURE_COEFFICIENT = 3.93e-3
REFERENCE_TEMPERATURE_K = 293.15


@dataclass(frozen=True)
class ResistanceResult:
    """SI 电阻计算结果和模型说明。"""

    r_dc_ohm: float
    r_skin_ohm: float
    r_ac_ohm: float
    model_id: str
    warning: str
    r_proximity_ohm: float = 0.0
    skin_factor: float = 1.0
    proximity_factor: float = 1.0
    validation_level: str = "C"
    assumptions: tuple[str, ...] = ()


def copper_resistivity_at_temperature(temperature_k: float) -> float:
    """返回指定绝对温度下的铜电阻率（Ω·m）。"""
    if not np.isfinite(temperature_k) or temperature_k <= 0:
        raise ValueError("导体温度必须是大于 0 K 的有限值")
    return COPPER_RESISTIVITY_20C * (
        1 + COPPER_TEMPERATURE_COEFFICIENT * (temperature_k - REFERENCE_TEMPERATURE_K)
    )


def _round_skin_factor(radius_m: float, skin_depth_m: float) -> float:
    """精确圆柱导体趋肤电阻与直流电阻之比。

    采用圆柱扩散方程的 Bessel/Kelvin 解。无量纲参数
    ``x=sqrt(2)*a/delta``；极低频时使用同一解析解的级数，避免数值相消。
    """
    if radius_m <= 0 or skin_depth_m <= 0:
        raise ValueError("圆导体半径和趋肤深度必须大于 0 m")
    x = np.sqrt(2.0) * radius_m / skin_depth_m
    if x < 1e-3:
        return float(1.0 + x**4 / 192.0)

    argument = x * np.exp(3j * np.pi / 4)
    kelvin_0 = jve(0, argument)
    kelvin_1 = jve(1, argument)
    kelvin_0_derivative = -np.exp(3j * np.pi / 4) * kelvin_1
    denominator = abs(kelvin_0_derivative) ** 2
    if denominator == 0 or not np.isfinite(denominator):
        raise ValueError("圆导体 Bessel 趋肤模型发生数值失败")
    gamma_skin = np.imag(np.conj(kelvin_0) * kelvin_0_derivative) / denominator
    factor = x * gamma_skin / 2.0
    if not np.isfinite(factor) or factor < 1.0:
        raise ValueError("圆导体 Bessel 趋肤模型得到非物理电阻因子")
    return float(factor)


def _loop_field_per_ampere(
    source_radius_m: float,
    observation_radius_m: float,
    axial_offset_m: float,
) -> tuple[float, float]:
    """圆环在柱坐标观测点产生的 ``(H_r, H_z)``，单位 A/m/A。

    公式是圆电流环 Biot-Savart 场的完全椭圆积分形式。调用方会排除
    自身圆环，因此这里不处理 ``a=r,z=0`` 的细丝奇点。
    """
    a = float(source_radius_m)
    r = float(observation_radius_m)
    z = float(axial_offset_m)
    if a <= 0 or r <= 0 or not all(np.isfinite(value) for value in (a, r, z)):
        raise ValueError("逐匝磁场几何必须是有限正半径和有限轴向距离")

    distance_sum = (a + r) ** 2 + z**2
    distance_difference = (a - r) ** 2 + z**2
    if distance_difference <= 0:
        raise ValueError("逐匝磁场模型遇到重合细丝圆环")
    parameter = 4 * a * r / distance_sum
    if not 0 < parameter < 1:
        raise ValueError("逐匝磁场椭圆积分参数超出 0<m<1")

    first_kind = ellipk(parameter)
    second_kind = ellipe(parameter)
    root = np.sqrt(distance_sum)
    radial_h = (
        z
        / (2 * np.pi * r * root)
        * (
            -first_kind
            + (a**2 + r**2 + z**2) / distance_difference * second_kind
        )
    )
    axial_h = (
        1
        / (2 * np.pi * root)
        * (
            first_kind
            + (a**2 - r**2 - z**2) / distance_difference * second_kind
        )
    )
    if not np.isfinite(radial_h) or not np.isfinite(axial_h):
        raise ValueError("逐匝磁场模型得到非有限结果")
    return float(radial_h), float(axial_h)


def _turn_geometry(
    params: dict,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """返回圆环近似的半径、轴向位置、有效匝长和圆周权重（SI）。"""
    turns = float(params["turns"])
    geometry_type = params["geometry_type"]
    if geometry_type == "planar_circular":
        radii_m = np.asarray(params["turn_radii_m"], dtype=float)
        positions_m = np.zeros(len(radii_m), dtype=float)
        weights = np.asarray(
            params.get("turn_weights", np.ones(len(radii_m))), dtype=float
        )
        lengths_m = np.asarray(
            params.get(
                "turn_segment_lengths_m",
                2 * np.pi * radii_m * weights,
            ),
            dtype=float,
        )
    elif geometry_type == "solenoid_single_layer":
        integer_turns = int(round(turns))
        radius_m = float(params["center_diameter_m"]) / 2
        pitch_m = float(params["pitch_m"])
        radii_m = np.full(integer_turns, radius_m, dtype=float)
        positions_m = (
            np.arange(integer_turns, dtype=float) - (integer_turns - 1) / 2
        ) * pitch_m
        lengths_m = np.full(
            integer_turns, np.hypot(2 * np.pi * radius_m, pitch_m)
        )
        weights = np.ones(integer_turns, dtype=float)
    else:
        raise ValueError(f"不支持的逐匝损耗几何: {geometry_type}")
    if (
        len(radii_m) != len(weights)
        or len(lengths_m) != len(weights)
        or not np.all(np.isfinite(radii_m))
        or not np.all(np.isfinite(positions_m))
        or not np.all(np.isfinite(lengths_m))
        or not np.all(np.isfinite(weights))
        or np.any(radii_m <= 0)
        or np.any(lengths_m <= 0)
        or np.any(weights <= 0)
        or np.any(weights > 1)
    ):
        raise ValueError("逐匝损耗模型的半径数量、数值或有效权重无效")
    return radii_m, positions_m, lengths_m, weights


def _external_field_per_turn(params: dict) -> tuple[np.ndarray, np.ndarray]:
    """计算单位线圈电流下，每匝中心处由其余匝产生的横向磁场。"""
    radii_m, positions_m, lengths_m, weights = _turn_geometry(params)
    field_magnitudes = np.zeros(len(radii_m), dtype=float)
    for observation_index, (observation_radius_m, observation_z_m) in enumerate(
        zip(radii_m, positions_m)
    ):
        radial_h = 0.0
        axial_h = 0.0
        for source_index, (source_radius_m, source_z_m) in enumerate(
            zip(radii_m, positions_m)
        ):
            if source_index == observation_index:
                continue
            pair_radial_h, pair_axial_h = _loop_field_per_ampere(
                source_radius_m,
                observation_radius_m,
                observation_z_m - source_z_m,
            )
            radial_h += weights[source_index] * pair_radial_h
            axial_h += weights[source_index] * pair_axial_h
        field_magnitudes[observation_index] = np.hypot(radial_h, axial_h)
    return field_magnitudes, lengths_m


def _round_proximity_resistance(
    params: dict,
    equivalent_radius_m: float,
    rho_ohm_m: float,
    skin_depth_m: float,
) -> float:
    """按 Ferreira/Chen 圆导体解和实际逐匝场计算邻近损耗（Ω）。

    外部场只来自同一线圈的其余匝；不把另一只线圈的工作电流计入单线圈
    ESR。圆柱截面内把匝中心处的场视作均匀，因此结果仍标记为 C 级估算。
    """
    x = np.sqrt(2.0) * equivalent_radius_m / skin_depth_m
    if x < 1e-3:
        gamma_proximity = -(x**3) / 16.0
    else:
        argument = x * np.exp(3j * np.pi / 4)
        kelvin_0 = jve(0, argument)
        kelvin_1 = jve(1, argument)
        kelvin_2 = jve(2, argument)
        kelvin_0_derivative = -np.exp(3j * np.pi / 4) * kelvin_1
        denominator = abs(kelvin_0) ** 2
        if denominator == 0 or not np.isfinite(denominator):
            raise ValueError("圆导体 Bessel 邻近效应模型发生数值失败")
        gamma_proximity = (
            np.real(kelvin_2 * np.conj(kelvin_0_derivative)) / denominator
        )

    loss_coefficient_ohm_m = -4 * np.pi * x * rho_ohm_m * gamma_proximity
    if not np.isfinite(loss_coefficient_ohm_m) or loss_coefficient_ohm_m < 0:
        raise ValueError("圆导体邻近效应模型得到非物理损耗系数")
    field_magnitudes, turn_lengths_m = _external_field_per_turn(params)
    resistance_ohm = float(
        np.sum(loss_coefficient_ohm_m * field_magnitudes**2 * turn_lengths_m)
    )
    if not np.isfinite(resistance_ohm) or resistance_ohm < 0:
        raise ValueError("逐匝邻近效应累加得到非物理电阻")
    return resistance_ohm


def calculate_resistance_si(params: dict, frequency_hz: float) -> ResistanceResult:
    """使用 SI 参数计算工作频率下的导体电阻。

    这是 V0.10 正式 SI 电阻计算入口。实心圆线使用圆柱 Bessel 趋肤解和
    逐匝横向磁场邻近损耗；PCB 使用矩形表面导电面积并把邻近损耗映射到
    等铜面积圆柱。有限截面场分布尚未求解，因此结果不得描述成精确值。
    """
    if not np.isfinite(frequency_hz) or frequency_hz <= 0:
        raise ValueError("工作频率必须是大于 0 Hz 的有限值")

    length_m = float(params["total_length_m"])
    temperature_k = float(params["temperature_k"])
    if not np.isfinite(length_m) or length_m <= 0:
        raise ValueError("导体总长度必须大于 0 m")
    rho = copper_resistivity_at_temperature(temperature_k)
    delta_m = skin_depth(rho, frequency_hz)
    conductor_type = params["conductor_type"]

    if conductor_type == "pcb_trace":
        width_m = float(params["trace_width_m"])
        thickness_m = float(params["copper_thickness_m"])
        spacing_m = float(params["spacing_m"])
        area_m2 = width_m * thickness_m
        r_dc = rho * length_m / area_m2
        inner_width_m = max(width_m - 2 * delta_m, 0.0)
        inner_thickness_m = max(thickness_m - 2 * delta_m, 0.0)
        effective_area_m2 = area_m2 - inner_width_m * inner_thickness_m
        r_skin = rho * length_m / effective_area_m2
        equivalent_radius_m = np.sqrt(area_m2 / np.pi)
        r_proximity = _round_proximity_resistance(
            params, equivalent_radius_m, rho, delta_m
        )
        r_ac = r_skin + r_proximity
        return ResistanceResult(
            r_dc_ohm=float(r_dc),
            r_skin_ohm=float(r_skin),
            r_ac_ohm=float(r_ac),
            model_id="PCB_RECTANGULAR_SKIN_EQUIV_ROUND_PROXIMITY_SI_V2",
            warning=(
                "PCB 趋肤电阻按矩形截面表面导电面积计算；邻近损耗使用等铜面积圆柱"
                "和实际逐匝磁场近似，尚不是矩形截面 PEEC/2D 场解。"
            ),
            r_proximity_ohm=float(r_proximity),
            skin_factor=float(r_skin / r_dc),
            proximity_factor=float(r_ac / r_skin),
            assumptions=("矩形截面电流按趋肤深度形成周边导电壳层", "邻近效应使用等铜面积圆柱"),
        )

    if conductor_type == "solid_round":
        diameter_m = float(params["wire_diameter_m"])
        radius_m = diameter_m / 2
        area_m2 = np.pi * radius_m**2
        r_dc = rho * length_m / area_m2
        skin_factor = _round_skin_factor(radius_m, delta_m)
        r_skin = r_dc * skin_factor
        r_proximity = _round_proximity_resistance(params, radius_m, rho, delta_m)
        r_ac = r_skin + r_proximity
        return ResistanceResult(
            r_dc_ohm=float(r_dc),
            r_skin_ohm=float(r_skin),
            r_ac_ohm=float(r_ac),
            model_id="SOLID_ROUND_BESSEL_TURN_FIELD_SI_V2",
            warning=(
                "圆线趋肤项使用精确圆柱 Bessel 解；邻近项按其余各匝在导体中心产生的"
                "横向磁场计算。紧密绕组中的截面非均匀场仍需 2D/FEM 或实测复核。"
            ),
            r_proximity_ohm=float(r_proximity),
            skin_factor=float(skin_factor),
            proximity_factor=float(r_ac / r_skin),
            assumptions=("每匝近似为圆环", "导体截面内外部横向磁场近似均匀"),
        )

    if conductor_type == "copper_tube":
        outer_diameter_m = float(params["tube_outer_diameter_m"])
        wall_m = float(params["tube_wall_thickness_m"])
        inner_diameter_m = outer_diameter_m - 2 * wall_m
        dc_area_m2 = np.pi * (outer_diameter_m**2 - inner_diameter_m**2) / 4
        r_dc = rho * length_m / dc_area_m2
        skin_inner_diameter_m = max(outer_diameter_m - 2 * delta_m, inner_diameter_m)
        effective_area_m2 = np.pi * (
            outer_diameter_m**2 - skin_inner_diameter_m**2
        ) / 4
        r_skin = rho * length_m / effective_area_m2
        return ResistanceResult(
            r_dc_ohm=float(r_dc),
            r_skin_ohm=float(r_skin),
            r_ac_ohm=float(r_skin),
            model_id="COPPER_TUBE_OUTER_SKIN_LOWER_BOUND_SI_V2",
            warning=(
                "铜管已计入壁厚和外表面趋肤层，但尚未计算邻近效应；当前交流电阻是"
                "导体损耗下界，不能作为紧密绕组的最终 ESR。"
            ),
            skin_factor=float(r_skin / r_dc),
            assumptions=("管内无轴向回流，单导体趋肤电流主要位于外表面", "邻近损耗未计入"),
        )

    if conductor_type == "litz":
        strand_count = int(params["strand_count"])
        strand_diameter_m = float(params["strand_diameter_m"])
        actual_length_m = length_m  # 参数规范化阶段已经应用绞合长度系数
        copper_area_m2 = strand_count * np.pi * (strand_diameter_m / 2) ** 2
        r_dc = rho * actual_length_m / copper_area_m2
        strand_radius_m = strand_diameter_m / 2
        skin_factor = _round_skin_factor(strand_radius_m, delta_m)
        r_skin = r_dc * skin_factor
        return ResistanceResult(
            r_dc_ohm=float(r_dc),
            r_skin_ohm=float(r_skin),
            r_ac_ohm=float(r_skin),
            model_id="LITZ_STRAND_SKIN_LOWER_BOUND_SI_V2",
            warning=(
                "已计入绞合长度系数和单股精确趋肤项，但尚未计算束内、股间及外部"
                "邻近效应；当前交流电阻是下界，需厂家数据或实测阻抗复核。"
            ),
            skin_factor=float(skin_factor),
            assumptions=("各股均匀分流", "束内、股间和外部邻近损耗未计入"),
        )

    raise ValueError(f"不支持的导体类型: {conductor_type}")


def skin_depth(rho: float, freq: float, mu: float = MU_0) -> float:
    """
    计算趋肤深度 (m)

    δ = sqrt(ρ / (π·f·μ)) ，等价于 δ = sqrt(2ρ/(ωμ)) （ω=2πf）

    参数：
        rho: 电阻率 (Ω·m)
        freq: 频率 (Hz)
        mu: 磁导率 (H/m)，默认真空磁导率
    """
    if freq <= 0:
        raise ValueError("频率必须大于0")
    return np.sqrt(rho / (np.pi * mu * freq))


class MaterialModel:
    """
    材料AC电阻计算基类（策略模式）

    统一管线：calculate_ac_resistance() 依次调用：
        calculate_dc_resistance -> apply_skin_effect
        -> apply_proximity_effect -> apply_material_correction
    子类通过重写对应步骤来实现各自的物理修正。
    """

    RHO: float = 0.0  # 子类覆盖：材料电阻率 (Ω·m)
    FORMULA_SOURCE = "通用材料模型"

    def calculate_dc_resistance(self, **kwargs) -> float:
        raise NotImplementedError

    def apply_skin_effect(self, R_dc: float, **kwargs) -> float:
        return R_dc

    def apply_proximity_effect(self, R_skin: float, **kwargs) -> float:
        return R_skin

    def apply_material_correction(self, R: float, **kwargs) -> float:
        return R

    def calculate_ac_resistance(self, **kwargs) -> float:
        R_dc = self.calculate_dc_resistance(**kwargs)
        R_skin = self.apply_skin_effect(R_dc, **kwargs)
        R_prox = self.apply_proximity_effect(R_skin, **kwargs)
        R_ac = self.apply_material_correction(R_prox, **kwargs)
        return R_ac


def spiral_turn_length_mm(d_out: float, d_in: float, n: float) -> float:
    """螺旋线圈总导线长度 (mm)，取内外径平均值为中心线周长"""
    d_avg = (d_out + d_in) / 2
    return np.pi * d_avg * n


def solenoid_turn_length_mm(d: float, n: float) -> float:
    """螺线管总导线长度 (mm)"""
    return np.pi * d * n


class PCBModel(MaterialModel):
    """PCB走线交流电阻模型"""

    RHO = RESISTIVITY['PCB']
    PROXIMITY_ALPHA = 0.25  # kp = 1 + α(w/s)²，内部始终启用（无UI开关）
    FORMULA_SOURCE = "PCB：趋肤深度方程 δ=√(ρ/(πfμ)) + 工程邻近效应近似 kp=1+α(w/s)²"

    def calculate_dc_resistance(self, l_total_mm: float, w: float, t: float, **kwargs) -> float:
        if w <= 0:
            raise ValueError("PCB走线宽度必须大于0")
        if t <= 0:
            raise ValueError("PCB铜厚必须大于0")
        A_mm2 = w * t
        return self.RHO * (l_total_mm / 1000) / (A_mm2 / 1e6)

    def apply_skin_effect(self, R_dc: float, freq: float, t: float, **kwargs) -> float:
        delta_mm = skin_depth(self.RHO, freq) * 1000
        t_eff = min(t, 2 * delta_mm)
        return R_dc * (t / t_eff)

    def apply_proximity_effect(self, R_skin: float, w: float, s: Optional[float] = None, **kwargs) -> float:
        if s is None:
            return R_skin
        if s < 0:
            raise ValueError("PCB线间距不能为负")
        if s == 0:
            return R_skin
        kp = 1 + self.PROXIMITY_ALPHA * (w / s) ** 2
        return R_skin * kp


class WireModel(MaterialModel):
    """铜线交流电阻模型"""

    RHO = RESISTIVITY['铜线']
    # 邻近效应经验修正（可升级为Dowell/Ferreira模型）
    PROXIMITY_FACTOR = 1.10
    FORMULA_SOURCE = "铜线：趋肤深度工程修正 r>3δ时Rac=Rdc·r/(2δ) + 经验邻近效应修正(10%)"

    def calculate_dc_resistance(self, l_total_mm: float, d_wire: float, **kwargs) -> float:
        if d_wire <= 0:
            raise ValueError("导线直径必须大于0")
        r_m = (d_wire / 2) / 1000
        A = np.pi * r_m ** 2
        return self.RHO * (l_total_mm / 1000) / A

    def apply_skin_effect(self, R_dc: float, freq: float, d_wire: float, **kwargs) -> float:
        delta_m = skin_depth(self.RHO, freq)
        r_m = (d_wire / 2) / 1000
        if r_m > 3 * delta_m:
            return R_dc * (r_m / (2 * delta_m))
        return R_dc  # r<=3δ时避免过度修正，近似为直流电阻

    def apply_proximity_effect(self, R_skin: float, **kwargs) -> float:
        return R_skin * self.PROXIMITY_FACTOR


class TubeModel(WireModel):
    """铜管交流电阻模型

    注：现有UI未提供管壁厚度参数（本次优化不修改界面），因此按
    "壁厚>3δ"的厚壁假设处理——在WPT常用频率(百kHz~数十MHz)下，
    趋肤深度通常远小于常见铜管壁厚，此假设在工程上是合理的。
    """

    RHO = RESISTIVITY['铜管']
    FORMULA_SOURCE = "铜管：趋肤深度有效面积 A_eff=外周长×δ（厚壁假设 t_wall>3δ）+ 经验邻近效应修正(10%)"

    def apply_skin_effect(self, R_dc: float, freq: float, d_wire: float,
                          l_total_mm: float, **kwargs) -> float:
        delta_m = skin_depth(self.RHO, freq)
        r_m = (d_wire / 2) / 1000
        perimeter_m = 2 * np.pi * r_m
        A_eff = perimeter_m * delta_m
        return self.RHO * (l_total_mm / 1000) / A_eff


class LitzModel(MaterialModel):
    """利兹线交流电阻模型

    Rac = Rdc × kskin × 1.08（绞合/成束经验修正）
    kskin = max(1, d_strand / (2δ))（每股趋肤修正）
    升级路径：Sullivan Litz Wire Model (IEEE)
    """

    RHO = RESISTIVITY['利兹线']
    TWIST_FACTOR = 1.08
    FORMULA_SOURCE = "利兹线：单股趋肤修正 kskin=max(1,d/2δ) + 绞合修正×1.08（可升级为Sullivan模型）"

    def calculate_dc_resistance(self, l_total_mm: float, n_strands: int,
                                d_strand: float, **kwargs) -> float:
        if n_strands <= 0:
            raise ValueError("利兹线股数必须大于0")
        if d_strand <= 0:
            raise ValueError("利兹线单股直径必须大于0")
        A_strand_m2 = np.pi * (d_strand / 2 / 1000) ** 2
        A_total = A_strand_m2 * n_strands
        if A_total <= 0:
            raise ValueError("利兹线总铜面积异常")
        return self.RHO * (l_total_mm / 1000) / A_total

    def apply_skin_effect(self, R_dc: float, freq: float, d_strand: float, **kwargs) -> float:
        delta_mm = skin_depth(self.RHO, freq) * 1000
        kskin = max(1.0, (d_strand / 2) / delta_mm)
        return R_dc * kskin

    def apply_material_correction(self, R: float, **kwargs) -> float:
        return R * self.TWIST_FACTOR
