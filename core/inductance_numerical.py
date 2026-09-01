"""连续阿基米德螺旋的数值自感与互感模型。

本模块只处理空气芯、单层、圆形、同轴且平行的平面螺旋线圈。积分路径
直接来自 V0.11 四主动参数所定义的连续中心线，不复用逐匝等效圆环。

互感使用 Neumann 双线积分和复合四点 Gauss-Legendre 求积。自感使用相同
积分，但以导体截面的几何平均距离（GMD/GMR）正则化重合路径：圆形导体
采用表面电流的外半径，矩形 PCB 铜箔采用 Rosa/Grover 的矩形截面 GMD
近似 ``exp(-3/2) * (width + thickness)``。模型给出低频/准静态几何电感，
不包含磁芯、金属屏蔽、寄生电容和接线端结构。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np


MU_0 = 1.25663706127e-6
_GAUSS_NODES, _GAUSS_WEIGHTS = np.polynomial.legendre.leggauss(4)
_COARSE_STEP_RAD = math.pi / 8.0
_FINEST_STEP_RAD = math.pi / 256.0
_BLOCK_SIZE = 128


@dataclass(frozen=True)
class SpiralGeometry:
    """采用 SI 的连续阿基米德中心线参数。"""

    inner_center_radius_m: float
    outer_center_radius_m: float
    turns: float

    @property
    def radial_rate_m_per_rad(self) -> float:
        return (
            self.outer_center_radius_m - self.inner_center_radius_m
        ) / (2.0 * math.pi * self.turns)

    @property
    def fractional(self) -> bool:
        return not math.isclose(self.turns, round(self.turns), abs_tol=1e-9)


@dataclass(frozen=True)
class NumericalInductanceResult:
    value_h: float
    model_id: str
    convergence_change: float
    integration_step_rad: float


def _finite_positive(value: object, name: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise ValueError(f"{name}必须是大于 0 的有限 SI 数值")
    return result


def planar_spiral_geometry(params: dict) -> SpiralGeometry:
    """从正式 SI 参数恢复四主动参数定义的连续中心线。"""
    if params.get("geometry_type") != "planar_circular":
        raise ValueError("连续螺旋数值模型只支持平面圆形线圈")
    derived = params.get("derived_geometry") or {}
    if derived.get("legacy_explicit_diameters"):
        raise ValueError("旧内外径项目没有唯一连续螺旋路径，不能静默套用 V0.11 数值模型")

    turns = _finite_positive(params.get("turns"), "匝数")
    conductor_width_m = _finite_positive(
        params.get("conductor_width_m"), "导体宽度/外径"
    )
    outer_diameter_m = _finite_positive(params.get("outer_diameter_m"), "外包络直径")
    inner_diameter_m = _finite_positive(params.get("inner_diameter_m"), "内净空直径")
    outer_center_radius_m = outer_diameter_m / 2.0 - conductor_width_m / 2.0
    inner_center_radius_m = inner_diameter_m / 2.0 + conductor_width_m / 2.0
    if not 0 < inner_center_radius_m < outer_center_radius_m:
        raise ValueError("连续螺旋中心线必须满足外半径大于内半径且二者均大于 0")

    expected_pitch_m = conductor_width_m + _finite_nonnegative(
        params.get("spacing_m"), "边缘净间距"
    )
    actual_pitch_m = (outer_center_radius_m - inner_center_radius_m) / turns
    tolerance_m = max(1e-12, expected_pitch_m * 1e-8)
    if abs(actual_pitch_m - expected_pitch_m) > tolerance_m:
        raise ValueError(
            "四主动参数与推算内外径不一致，不能生成唯一连续阿基米德螺旋"
        )
    return SpiralGeometry(inner_center_radius_m, outer_center_radius_m, turns)


def _finite_nonnegative(value: object, name: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"{name}必须是大于或等于 0 的有限 SI 数值")
    return result


@lru_cache(maxsize=192)
def _quadrature_nodes(
    geometry: SpiralGeometry, maximum_step_rad: float
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """返回位置和已经乘入求积权重的切向微元。"""
    total_angle_rad = 2.0 * math.pi * geometry.turns
    interval_count = max(1, math.ceil(total_angle_rad / maximum_step_rad))
    edges = np.linspace(0.0, total_angle_rad, interval_count + 1)
    midpoints = (edges[:-1] + edges[1:]) / 2.0
    half_widths = np.diff(edges) / 2.0
    theta = (
        midpoints[:, None] + half_widths[:, None] * _GAUSS_NODES
    ).reshape(-1)
    quadrature_weights = (
        half_widths[:, None] * _GAUSS_WEIGHTS
    ).reshape(-1)

    radial_rate = geometry.radial_rate_m_per_rad
    radius = geometry.inner_center_radius_m + radial_rate * theta
    cosine = np.cos(theta)
    sine = np.sin(theta)
    x = radius * cosine
    y = radius * sine
    dx = (radial_rate * cosine - radius * sine) * quadrature_weights
    dy = (radial_rate * sine + radius * cosine) * quadrature_weights
    for array in (x, y, dx, dy):
        array.setflags(write=False)
    return x, y, dx, dy


@lru_cache(maxsize=256)
def _neumann_integral_h(
    first: SpiralGeometry,
    second: SpiralGeometry,
    axial_separation_m: float,
    maximum_step_rad: float,
) -> float:
    first_x, first_y, first_dx, first_dy = _quadrature_nodes(
        first, maximum_step_rad
    )
    second_x, second_y, second_dx, second_dy = _quadrature_nodes(
        second, maximum_step_rad
    )
    separation_squared = axial_separation_m**2
    total = 0.0
    for start in range(0, len(first_x), _BLOCK_SIZE):
        stop = min(start + _BLOCK_SIZE, len(first_x))
        delta_x = first_x[start:stop, None] - second_x[None, :]
        delta_y = first_y[start:stop, None] - second_y[None, :]
        distance = np.sqrt(delta_x**2 + delta_y**2 + separation_squared)
        numerator = (
            first_dx[start:stop, None] * second_dx[None, :]
            + first_dy[start:stop, None] * second_dy[None, :]
        )
        total += float(np.sum(numerator / distance, dtype=np.float64))
    result_h = MU_0 * total / (4.0 * math.pi)
    if not math.isfinite(result_h) or result_h <= 0:
        raise ValueError("连续螺旋 Neumann 积分得到非物理结果")
    return result_h


def _relative_change(first: float, second: float) -> float:
    return abs(second - first) / max(abs(second), np.finfo(float).tiny)


def _converged_neumann_h(
    first: SpiralGeometry,
    second: SpiralGeometry,
    axial_separation_m: float,
    tolerance: float,
) -> tuple[float, float, float]:
    previous_step = _COARSE_STEP_RAD
    previous_h = _neumann_integral_h(
        first, second, axial_separation_m, previous_step
    )
    last_change = math.inf
    while previous_step / 2.0 >= _FINEST_STEP_RAD - 1e-15:
        current_step = previous_step / 2.0
        current_h = _neumann_integral_h(
            first, second, axial_separation_m, current_step
        )
        change = _relative_change(previous_h, current_h)
        last_change = change
        if change <= tolerance:
            return current_h, change, current_step
        previous_step = current_step
        previous_h = current_h
    raise ValueError(
        "连续螺旋数值积分在最细步长 "
        f"{previous_step:.6g} rad 下仍未达到收敛要求："
        f"相邻细化结果相差 {last_change * 100:.3f}%，"
        f"要求不超过 {tolerance * 100:.3f}%。"
        "这不是输入参数冲突；请使用 PEEC/FEM 复核，或将该案例提交给开发者扩展数值范围。"
    )


def _self_gmd_m(params: dict) -> tuple[float, str]:
    conductor_type = params.get("conductor_type")
    conductor_width_m = _finite_positive(
        params.get("conductor_width_m"), "导体宽度/外径"
    )
    if conductor_type == "pcb_trace":
        thickness_m = _finite_positive(params.get("copper_thickness_m"), "PCB 铜厚")
        # Rosa/Grover 矩形截面 GMD 的 <0.5% 工程近似。
        return (
            math.exp(-1.5) * (conductor_width_m + thickness_m),
            "RECTANGULAR_GMD",
        )
    if conductor_type in {"solid_round", "copper_tube", "litz"}:
        # 高频表面电流圆导体的几何平均半径取外半径。铜管和利兹线束
        # 仍只按外包络处理，具体内部电流分布会在结果说明中降级。
        return conductor_width_m / 2.0, "ROUND_SURFACE_GMR"
    raise ValueError("当前导体截面没有可追溯的自感 GMD/GMR 模型")


def conductor_axial_half_extent_m(params: dict) -> float:
    conductor_type = params.get("conductor_type")
    if conductor_type == "pcb_trace":
        return _finite_positive(params.get("copper_thickness_m"), "PCB 铜厚") / 2.0
    return _finite_positive(params.get("conductor_width_m"), "导体宽度/外径") / 2.0


def calculate_planar_spiral_self_inductance_si(
    params: dict,
) -> NumericalInductanceResult:
    geometry = planar_spiral_geometry(params)
    gmd_m, cross_section_model = _self_gmd_m(params)
    value_h, change, step_rad = _converged_neumann_h(
        geometry,
        geometry,
        gmd_m,
        tolerance=2e-3,
    )
    model_id = (
        "PLANAR_ARCHIMEDEAN_NEUMANN_"
        f"{cross_section_model}_GL4_SI_V1"
    )
    if geometry.fractional:
        model_id += "_FRACTIONAL_CONTINUOUS"
    return NumericalInductanceResult(value_h, model_id, change, step_rad)


def calculate_planar_spiral_mutual_inductance_si(
    tx_params: dict,
    rx_params: dict,
    axial_separation_m: float,
) -> NumericalInductanceResult:
    separation_m = _finite_positive(axial_separation_m, "线圈轴向间距")
    minimum_center_distance_m = (
        conductor_axial_half_extent_m(tx_params)
        + conductor_axial_half_extent_m(rx_params)
    )
    if separation_m <= minimum_center_distance_m:
        raise ValueError(
            "TX/RX 导体截面在轴向上接触或重叠；当前连续细线互感模型不适用"
        )

    first = planar_spiral_geometry(tx_params)
    second = planar_spiral_geometry(rx_params)
    # 固定积分顺序，使 TX/RX 互换时得到完全相同的浮点累加顺序。
    first_key = (
        first.inner_center_radius_m,
        first.outer_center_radius_m,
        first.turns,
    )
    second_key = (
        second.inner_center_radius_m,
        second.outer_center_radius_m,
        second.turns,
    )
    if second_key < first_key:
        first, second = second, first

    magnitude_h, change, step_rad = _converged_neumann_h(
        first,
        second,
        separation_m,
        tolerance=1e-3,
    )
    direction = int(tx_params.get("winding_direction", 0)) * int(
        rx_params.get("winding_direction", 0)
    )
    if direction not in {-1, 1}:
        raise ValueError("TX/RX 绕向符号无效")
    model_id = "COAXIAL_ARCHIMEDEAN_NEUMANN_GL4_SI_V1"
    if first.fractional or second.fractional:
        model_id += "_FRACTIONAL_CONTINUOUS"
    return NumericalInductanceResult(
        direction * magnitude_h,
        model_id,
        change,
        step_rad,
    )
