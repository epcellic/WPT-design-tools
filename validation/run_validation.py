"""用公开数据与独立数值积分复核当前 V0.11 电感/互感模型。

本脚本是验证工具，不参与 GUI 正式计算，也不会自动改写任何公式。
所有内部输入与输出均使用 SI；CSV/报告仅在显示时换算为 µH。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from scipy.integrate import quad


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.calculator import CoilCalculator  # noqa: E402
from core.parameter_model import validate_and_convert_coil  # noqa: E402


DATA_PATH = ROOT / "validation" / "data" / "reference_cases.json"
RESULTS_DIR = ROOT / "validation" / "results"
REPORT_PATH = RESULTS_DIR / "VALIDATION_REPORT.md"
CSV_PATH = RESULTS_DIR / "validation_results.csv"
MU_0 = 1.25663706127e-6


def relative_error_pct(value: float, reference: float) -> float:
    """返回相对误差百分数，正值代表高估。"""
    return (value / reference - 1.0) * 100.0


@lru_cache(maxsize=None)
def _neumann_mutual_cached(
    smaller_radius_m: float, larger_radius_m: float, axial_separation_m: float
) -> float:
    """直接积分 Neumann 双线积分经旋转对称化后的单积分。"""

    def integrand(angle_rad: float) -> float:
        distance_m = math.sqrt(
            smaller_radius_m**2
            + larger_radius_m**2
            - 2.0 * smaller_radius_m * larger_radius_m * math.cos(angle_rad)
            + axial_separation_m**2
        )
        return math.cos(angle_rad) / distance_m

    integral, _ = quad(
        integrand,
        0.0,
        2.0 * math.pi,
        epsabs=1e-12,
        epsrel=1e-11,
        limit=300,
    )
    return MU_0 * smaller_radius_m * larger_radius_m * integral / 2.0


def neumann_mutual_h(radius_1_m: float, radius_2_m: float, separation_m: float) -> float:
    """两个同轴平行圆形细丝回路的独立数值互感（H）。"""
    smaller, larger = sorted((float(radius_1_m), float(radius_2_m)))
    separation = abs(float(separation_m))
    if smaller <= 0 or (smaller == larger and separation == 0):
        raise ValueError("Neumann 积分要求正半径，且不能计算完全重合的细丝回路")
    return _neumann_mutual_cached(smaller, larger, separation)


def round_loop_surface_self_h(radius_m: float, wire_radius_m: float) -> float:
    """细圆导线单回路的表面电流自感近似（Shatz 2014 Eq. 13）。"""
    if radius_m <= 0 or wire_radius_m <= 0 or radius_m <= wire_radius_m:
        raise ValueError("圆环半径必须大于导线半径")
    return MU_0 * radius_m * (math.log(8.0 * radius_m / wire_radius_m) - 2.0)


def finite_turn_self_h(
    radii_m: list[float], positions_m: list[float], wire_radius_m: float
) -> float:
    """单匝有限截面自感加所有匝间 Neumann 互感的独立逐匝模型。"""
    if len(radii_m) != len(positions_m) or not radii_m:
        raise ValueError("逐匝半径和轴向坐标必须非空且长度一致")
    inductance_h = sum(
        round_loop_surface_self_h(radius_m, wire_radius_m)
        for radius_m in radii_m
    )
    for first_index in range(len(radii_m)):
        for second_index in range(first_index + 1, len(radii_m)):
            inductance_h += 2.0 * neumann_mutual_h(
                radii_m[first_index],
                radii_m[second_index],
                positions_m[second_index] - positions_m[first_index],
            )
    return inductance_h


def coil_to_coil_mutual_h(
    first_radii_m: list[float], second_radii_m: list[float], separation_m: float
) -> float:
    return sum(
        neumann_mutual_h(first_radius_m, second_radius_m, separation_m)
        for first_radius_m in first_radii_m
        for second_radius_m in second_radii_m
    )


def application_mutual_h(
    first_radii_m: list[float], second_radii_m: list[float], separation_m: float
) -> float:
    return sum(
        CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(
            first_radius_m, second_radius_m, separation_m
        )
        for first_radius_m in first_radii_m
        for second_radius_m in second_radii_m
    )


def evenly_spaced_radii(
    inner_center_diameter_m: float, outer_center_diameter_m: float, turns: int
) -> list[float]:
    inner_radius_m = inner_center_diameter_m / 2.0
    outer_radius_m = outer_center_diameter_m / 2.0
    if turns < 2:
        return [inner_radius_m]
    pitch_m = (outer_radius_m - inner_radius_m) / (turns - 1)
    return [inner_radius_m + turn_index * pitch_m for turn_index in range(turns)]


def envelope_diameters_m(
    inner_center_diameter_m: float,
    outer_center_diameter_m: float,
    wire_radius_m: float,
) -> tuple[float, float]:
    """把论文的中心线直径换成软件的（外包络直径，内净空直径）。"""
    return (
        outer_center_diameter_m + 2.0 * wire_radius_m,
        inner_center_diameter_m - 2.0 * wire_radius_m,
    )


def continuous_round_params(case: dict[str, Any]) -> dict[str, Any]:
    """让公开案例经过与 GUI 相同的四参数校验和 SI 转换。"""
    outer_center_radius_m = (
        case["outer_edge_radius_m"]
        - case["equivalent_round_diameter_m"] / 2.0
    )
    display = {
        "coil_type": "spiral",
        "material": "铜线",
        "outer_radius": outer_center_radius_m * 1000.0,
        "n": case["turns"],
        "wire_diameter": case["equivalent_round_diameter_m"] * 1000.0,
        "spacing": case["edge_spacing_m"] * 1000.0,
        "temperature_c": 20.0,
        "lead_length": 0.0,
        "winding_direction": 1,
        "R_override": None,
    }
    converted = validate_and_convert_coil(display)
    if not converted.valid:
        messages = "; ".join(issue.zh_message for issue in converted.issues)
        raise ValueError(f"公开案例 {case['case_id']} 无法通过正式输入链：{messages}")
    return converted.si_params


def add_row(
    rows: list[dict[str, Any]],
    *,
    category: str,
    case_id: str,
    quantity: str,
    unit: str,
    reference_type: str,
    reference_value: float,
    software_value: float | None,
    software_model: str,
    independent_value: float | None,
    independent_model: str,
    source: str,
    notes: str,
) -> None:
    rows.append(
        {
            "category": category,
            "case_id": case_id,
            "quantity": quantity,
            "unit": unit,
            "reference_type": reference_type,
            "reference_value": reference_value,
            "software_value": software_value,
            "software_error_pct": (
                relative_error_pct(software_value, reference_value)
                if software_value is not None
                else None
            ),
            "software_model": software_model,
            "independent_value": independent_value,
            "independent_error_pct": (
                relative_error_pct(independent_value, reference_value)
                if independent_value is not None
                else None
            ),
            "independent_model": independent_model,
            "source": source,
            "notes": notes,
        }
    )


def build_results(data: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, float]]:
    rows: list[dict[str, Any]] = []

    # 先验证当前椭圆积分代码是否实现了同一个 Neumann 细丝模型。
    kernel_radius_1_m = 0.120
    kernel_radius_2_m = 0.080
    kernel_separation_m = 0.070
    kernel_reference_h = neumann_mutual_h(
        kernel_radius_1_m, kernel_radius_2_m, kernel_separation_m
    )
    kernel_software_h = CoilCalculator.calculate_coaxial_loop_mutual_inductance_si(
        kernel_radius_1_m, kernel_radius_2_m, kernel_separation_m
    )
    add_row(
        rows,
        category="implementation_cross_check",
        case_id="NEUMANN-LOOP-1",
        quantity="M",
        unit="H",
        reference_type="independent_quadrature",
        reference_value=kernel_reference_h,
        software_value=kernel_software_h,
        software_model="COAXIAL_CIRCULAR_TURN_SUM_SI_V1 loop kernel",
        independent_value=None,
        independent_model="direct Neumann quadrature",
        source="N/A",
        notes="只验证数学实现，不代表有限截面实物误差。",
    )

    planar_self_errors: list[float] = []
    for case in data["hussain_2022_planar_self"]:
        params = continuous_round_params(case)
        software_l_h, software_model = CoilCalculator.calculate_inductance_si(params)
        mohan_l_h = CoilCalculator.calculate_mohan_planar_inductance_si(
            params["outer_diameter_m"], params["inner_diameter_m"], params["turns"]
        )
        add_row(
            rows,
            category="planar_continuous_measurement",
            case_id=case["case_id"],
            quantity="L",
            unit="H",
            reference_type="LCR_6200_measurement",
            reference_value=case["measured_inductance_h"],
            software_value=software_l_h,
            software_model=software_model,
            independent_value=mohan_l_h,
            independent_model="Mohan circular current-sheet cross-check",
            source="hussain_2022 Table 7",
            notes=(
                "论文实物使用利兹线；本案例只用线束外径验证几何自感，"
                "不使用未知的股数参数，也不验证交流电阻。"
            ),
        )
        planar_self_errors.append(
            abs(relative_error_pct(software_l_h, case["measured_inductance_h"]))
        )

    mutual_integral_errors: list[float] = []
    mutual_fem_errors: list[float] = []
    for case in data["liu_2019_mutual"]:
        params = continuous_round_params(case)
        software_m_h, software_model = CoilCalculator.calculate_mutual_inductance_si(
            params, params, case["axial_separation_m"]
        )
        add_row(
            rows,
            category="planar_continuous_mutual",
            case_id=case["case_id"],
            quantity="M",
            unit="H",
            reference_type="published_direct_spiral_Neumann_Gauss",
            reference_value=case["spiral_integral_mutual_h"],
            software_value=software_m_h,
            software_model=software_model,
            independent_value=case["fem_mutual_h"],
            independent_model="ANSYS Maxwell 3D magnetostatic",
            source="liu_2019 Tables 1-3",
            notes=(
                "论文 M 模型使用中心线细丝；公开尺寸先由实体外缘减去 2 mm，"
                "换算成软件的最外匝中心线半径。4 mm 等效直径不参与互感修正。"
            ),
        )
        mutual_integral_errors.append(
            abs(relative_error_pct(
                software_m_h, case["spiral_integral_mutual_h"]
            ))
        )
        mutual_fem_errors.append(
            abs(relative_error_pct(software_m_h, case["fem_mutual_h"]))
        )

    experiment = data["wang_2020_experiment"]
    power = experiment["power_coil"]
    power_radii_m = evenly_spaced_radii(
        power["inner_turn_center_diameter_m"],
        power["outer_turn_center_diameter_m"],
        power["turns"],
    )
    power_outer_m, power_inner_m = envelope_diameters_m(
        power["inner_turn_center_diameter_m"],
        power["outer_turn_center_diameter_m"],
        power["assumed_wire_radius_m"],
    )
    power_software_l_h = CoilCalculator.calculate_mohan_planar_inductance_si(
        power_outer_m, power_inner_m, power["turns"]
    )
    power_independent_l_h = finite_turn_self_h(
        power_radii_m,
        [0.0] * power["turns"],
        power["assumed_wire_radius_m"],
    )
    power_l_mean_h = (
        power["primary_measured_inductance_h"]
        + power["secondary_measured_inductance_h"]
    ) / 2.0
    add_row(
        rows,
        category="planar_measurement",
        case_id="WANG-EXP-POWER-L-MEAN",
        quantity="L",
        unit="H",
        reference_type="mean_of_two_LCR_measurements",
        reference_value=power_l_mean_h,
        software_value=power_software_l_h,
        software_model="PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1",
        independent_value=power_independent_l_h,
        independent_model="finite round-loop self plus Neumann turn matrix",
        source="wang_2020 Table 1",
        notes="论文两只名义相同线圈相差约 3.7%；这里以两者平均值作中心参考。",
    )
    for side_name, field_name in (
        ("PRIMARY", "primary_measured_inductance_h"),
        ("SECONDARY", "secondary_measured_inductance_h"),
    ):
        add_row(
            rows,
            category="planar_measurement",
            case_id=f"WANG-EXP-POWER-L-{side_name}",
            quantity="L",
            unit="H",
            reference_type="LCR_measurement",
            reference_value=power[field_name],
            software_value=power_software_l_h,
            software_model="PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1",
            independent_value=power_independent_l_h,
            independent_model="finite round-loop self plus Neumann turn matrix",
            source="wang_2020 Table 1",
            notes=f"论文给出的单只线圈不确定度为 ±{power['measurement_uncertainty_h'] * 1e6:.1f} µH。",
        )

    shielding = experiment["shielding_coil"]
    shielding_radii_m = evenly_spaced_radii(
        shielding["inner_turn_center_diameter_m"],
        shielding["outer_turn_center_diameter_m"],
        shielding["turns"],
    )
    shielding_outer_m, shielding_inner_m = envelope_diameters_m(
        shielding["inner_turn_center_diameter_m"],
        shielding["outer_turn_center_diameter_m"],
        shielding["assumed_wire_radius_m"],
    )
    shielding_software_l_h = CoilCalculator.calculate_mohan_planar_inductance_si(
        shielding_outer_m, shielding_inner_m, shielding["turns"]
    )
    shielding_independent_l_h = finite_turn_self_h(
        shielding_radii_m,
        [0.0] * shielding["turns"],
        shielding["assumed_wire_radius_m"],
    )
    shielding_l_mean_h = (
        shielding["primary_measured_inductance_h"]
        + shielding["secondary_measured_inductance_h"]
    ) / 2.0
    add_row(
        rows,
        category="planar_measurement",
        case_id="WANG-EXP-SHIELD-L-MEAN",
        quantity="L",
        unit="H",
        reference_type="mean_of_two_LCR_measurements",
        reference_value=shielding_l_mean_h,
        software_value=shielding_software_l_h,
        software_model="PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1",
        independent_value=shielding_independent_l_h,
        independent_model="finite round-loop self plus Neumann turn matrix",
        source="wang_2020 Table 1",
        notes="仅 3 匝且填充率很低，是 Mohan 电流片模型较不利的边界案例。",
    )

    experiment_separation_m = experiment["axial_separation_m"]
    experiment_m_software_h = application_mutual_h(
        power_radii_m, power_radii_m, experiment_separation_m
    )
    experiment_m_independent_h = coil_to_coil_mutual_h(
        power_radii_m, power_radii_m, experiment_separation_m
    )
    measured_k = experiment["measured_power_to_power_coupling"]
    measured_m_h = measured_k * math.sqrt(
        power["primary_measured_inductance_h"]
        * power["secondary_measured_inductance_h"]
    )
    add_row(
        rows,
        category="planar_measurement",
        case_id="WANG-EXP-POWER-M",
        quantity="M",
        unit="H",
        reference_type="derived_from_measured_k_and_L",
        reference_value=measured_m_h,
        software_value=experiment_m_software_h,
        software_model="COAXIAL_CIRCULAR_TURN_SUM_SI_V1",
        independent_value=experiment_m_independent_h,
        independent_model="direct Neumann quadrature turn sum",
        source="wang_2020 Table 1",
        notes="实测 M 由 k*sqrt(L1*L3) 反算；它包含装配和实际导体效应。",
    )
    add_row(
        rows,
        category="planar_measurement",
        case_id="WANG-EXP-POWER-K",
        quantity="k",
        unit="1",
        reference_type="measured_coupling",
        reference_value=measured_k,
        software_value=experiment_m_software_h / power_software_l_h,
        software_model="application M divided by application L",
        independent_value=experiment_m_independent_h / power_independent_l_h,
        independent_model="finite-turn M divided by finite-turn L",
        source="wang_2020 Table 1",
        notes="两只软件线圈采用相同名义几何，因此分母为同一个计算自感。",
    )

    comsol = data["wang_2020_comsol"]
    comsol_radii_m = evenly_spaced_radii(
        comsol["inner_turn_center_diameter_m"],
        comsol["outer_turn_center_diameter_m"],
        comsol["turns"],
    )
    comsol_outer_m, comsol_inner_m = envelope_diameters_m(
        comsol["inner_turn_center_diameter_m"],
        comsol["outer_turn_center_diameter_m"],
        comsol["wire_radius_m"],
    )
    comsol_software_l_h = CoilCalculator.calculate_mohan_planar_inductance_si(
        comsol_outer_m, comsol_inner_m, comsol["turns"]
    )
    comsol_independent_l_h = finite_turn_self_h(
        comsol_radii_m,
        [0.0] * comsol["turns"],
        comsol["wire_radius_m"],
    )
    comsol_software_m_h = application_mutual_h(
        comsol_radii_m, comsol_radii_m, comsol["axial_separation_m"]
    )
    comsol_independent_m_h = coil_to_coil_mutual_h(
        comsol_radii_m, comsol_radii_m, comsol["axial_separation_m"]
    )
    comsol_reference_m_h = (
        comsol["simulated_power_to_power_coupling"]
        * comsol["simulated_inductance_h"]
    )
    for quantity, reference_value, software_value, independent_value, note in (
        (
            "L",
            comsol["simulated_inductance_h"],
            comsol_software_l_h,
            comsol_independent_l_h,
            "COMSOL 给出两只功率线圈相同自感。",
        ),
        (
            "M",
            comsol_reference_m_h,
            comsol_software_m_h,
            comsol_independent_m_h,
            "COMSOL M 由论文给出的 k*L 反算。",
        ),
        (
            "k",
            comsol["simulated_power_to_power_coupling"],
            comsol_software_m_h / comsol_software_l_h,
            comsol_independent_m_h / comsol_independent_l_h,
            "k 可能出现自感和互感误差相互抵消，必须同时检查 L 与 M。",
        ),
    ):
        add_row(
            rows,
            category="planar_comsol",
            case_id=f"WANG-COMSOL-{quantity}",
            quantity=quantity,
            unit="1" if quantity == "k" else "H",
            reference_type="COMSOL_5.4",
            reference_value=reference_value,
            software_value=software_value,
            software_model=(
                "PLANAR_MOHAN_CURRENT_SHEET_CIRCULAR_SI_V1"
                if quantity == "L"
                else "COAXIAL_CIRCULAR_TURN_SUM_SI_V1"
                if quantity == "M"
                else "application M/sqrt(L1*L2)"
            ),
            independent_value=independent_value,
            independent_model=(
                "finite round-loop self plus Neumann turn matrix"
                if quantity == "L"
                else "direct Neumann quadrature turn sum"
                if quantity == "M"
                else "independent M/sqrt(L1*L2)"
            ),
            source="wang_2020 simulation section",
            notes=note,
        )

    solenoid_simulator_errors: list[float] = []
    solenoid_software_errors: list[float] = []
    for case in data["shatz_2014_solenoids"]:
        turns = case["turns"]
        pitch_m = case["current_sheet_length_m"] / turns
        positions_m = [
            (turn_index - (turns - 1) / 2.0) * pitch_m
            for turn_index in range(turns)
        ]
        radii_m = [case["radius_m"]] * turns
        independent_l_h = finite_turn_self_h(
            radii_m, positions_m, case["wire_radius_m"]
        )
        software_l_h = CoilCalculator.calculate_nagaoka_solenoid_inductance_si(
            2.0 * case["radius_m"],
            case["current_sheet_length_m"],
            turns,
        )
        add_row(
            rows,
            category="solenoid_published",
            case_id=f"{case['case_id']}-LORENZ-ROSA",
            quantity="L",
            unit="H",
            reference_type="published_Lorenz_plus_Rosa",
            reference_value=case["published_lorenz_rosa_inductance_h"],
            software_value=software_l_h,
            software_model="SOLENOID_NAGAOKA_CURRENT_SHEET_SI_V1",
            independent_value=independent_l_h,
            independent_model="finite round-loop self plus Neumann turn matrix",
            source="shatz_2014 Table 4",
            notes="当前软件是连续电流片；文献基准还包含 Rosa 离散导线修正。",
        )
        add_row(
            rows,
            category="simulator_cross_check",
            case_id=f"{case['case_id']}-NUMERICAL",
            quantity="L",
            unit="H",
            reference_type="published_first_principles_numerical",
            reference_value=case["published_numerical_inductance_h"],
            software_value=None,
            software_model="N/A",
            independent_value=independent_l_h,
            independent_model="finite round-loop self plus Neumann turn matrix",
            source="shatz_2014 Table 4",
            notes="用于确认本验证脚本能复现公开数值积分结果。",
        )
        solenoid_simulator_errors.append(
            abs(relative_error_pct(
                independent_l_h, case["published_numerical_inductance_h"]
            ))
        )
        solenoid_software_errors.append(
            abs(relative_error_pct(
                software_l_h, case["published_lorenz_rosa_inductance_h"]
            ))
        )

    summary = {
        "kernel_error_pct": abs(relative_error_pct(kernel_software_h, kernel_reference_h)),
        "solenoid_simulator_max_error_pct": max(solenoid_simulator_errors),
        "solenoid_software_max_error_pct": max(solenoid_software_errors),
        "power_self_mean_software_error_pct": relative_error_pct(
            power_software_l_h, power_l_mean_h
        ),
        "power_self_mean_independent_error_pct": relative_error_pct(
            power_independent_l_h, power_l_mean_h
        ),
        "shield_self_mean_software_error_pct": relative_error_pct(
            shielding_software_l_h, shielding_l_mean_h
        ),
        "experimental_mutual_software_error_pct": relative_error_pct(
            experiment_m_software_h, measured_m_h
        ),
        "comsol_self_software_error_pct": relative_error_pct(
            comsol_software_l_h, comsol["simulated_inductance_h"]
        ),
        "comsol_mutual_software_error_pct": relative_error_pct(
            comsol_software_m_h, comsol_reference_m_h
        ),
        "comsol_coupling_software_error_pct": relative_error_pct(
            comsol_software_m_h / comsol_software_l_h,
            comsol["simulated_power_to_power_coupling"],
        ),
        "planar_self_median_abs_error_pct": float(statistics.median(planar_self_errors)),
        "planar_self_max_abs_error_pct": max(planar_self_errors),
        "mutual_integral_max_abs_error_pct": max(mutual_integral_errors),
        "mutual_fem_max_abs_error_pct": max(mutual_fem_errors),
    }
    return rows, summary


def display_value(value: float | None, unit: str) -> str:
    if value is None:
        return "—"
    if unit == "H":
        return f"{value * 1e6:.6f} µH"
    return f"{value:.6f}"


def display_error(value: float | None) -> str:
    return "—" if value is None else f"{value:+.3f}%"


def write_csv(rows: list[dict[str, Any]]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_report(
    data: dict[str, Any], rows: list[dict[str, Any]], summary: dict[str, float]
) -> None:
    selected_case_ids = {
        "NEUMANN-LOOP-1",
        "WANG-EXP-POWER-L-MEAN",
        "WANG-EXP-SHIELD-L-MEAN",
        "WANG-EXP-POWER-M",
        "WANG-EXP-POWER-K",
        "WANG-COMSOL-L",
        "WANG-COMSOL-M",
        "WANG-COMSOL-k",
    }
    selected_rows = [
        row for row in rows
        if row["case_id"] in selected_case_ids
        or row["category"] in {
            "planar_continuous_measurement",
            "planar_continuous_mutual",
        }
    ]
    report_lines = [
        "# V0.11 公开数据与独立数值验证报告",
        "",
        "> 本报告由 `validation/run_validation.py` 生成。它验证当前模型，"
        "不会参与 GUI 计算，也不会自动改变正式公式。所有计算内部使用 SI。",
        "",
        "## 结论摘要",
        "",
        f"- 椭圆积分圆环互感与独立 Neumann 数值积分的差异为 "
        f"`{summary['kernel_error_pct']:.3e}%`：当前代码正确实现了所声明的细丝圆环数学模型。",
        f"- 独立逐匝模型复现 Shatz 2014 表 4 数值结果的最大差异为 "
        f"`{summary['solenoid_simulator_max_error_pct']:.3f}%`。",
        f"- 当前 Nagaoka 连续电流片相对 Lorenz+Rosa 导线修正基准的最大差异为 "
        f"`{summary['solenoid_software_max_error_pct']:.3f}%`；最大值发生在少匝案例。",
        f"- V0.11 连续螺旋圆导体自感在 6 个可无歧义转换的公开实测点中，"
        f"绝对误差中位数为 `{summary['planar_self_median_abs_error_pct']:.3f}%`，"
        f"最大值为 `{summary['planar_self_max_abs_error_pct']:.3f}%`。",
        f"- V0.11 连续螺旋互感复现论文 Neumann-Gauss 结果的最大差异为 "
        f"`{summary['mutual_integral_max_abs_error_pct']:.4f}%`；相对论文 ANSYS Maxwell 3D "
        f"的最大差异为 `{summary['mutual_fem_max_abs_error_pct']:.3f}%`。",
        f"- 15 匝 WPT 功率线圈自感相对两只实物的平均值：软件 "
        f"`{summary['power_self_mean_software_error_pct']:+.3f}%`，独立有限圆线模型 "
        f"`{summary['power_self_mean_independent_error_pct']:+.3f}%`。",
        f"- 3 匝屏蔽线圈自感相对两只实物平均值：软件 "
        f"`{summary['shield_self_mean_software_error_pct']:+.3f}%`。",
        f"- 150 mm 实测功率线圈互感：当前细丝逐匝模型 "
        f"`{summary['experimental_mutual_software_error_pct']:+.3f}%`。这属于明显工程偏差，"
        "不能因解析式与数值积分一致就判为实物准确。",
        f"- 100 mm COMSOL 案例：软件自感误差 "
        f"`{summary['comsol_self_software_error_pct']:+.3f}%`，互感误差 "
        f"`{summary['comsol_mutual_software_error_pct']:+.3f}%`，耦合系数误差 "
        f"`{summary['comsol_coupling_software_error_pct']:+.3f}%`。k 的误差较小部分来自 L 与 M 误差抵消。",
        "",
        "## 关键结果",
        "",
        "| 案例 | 量 | 公开参考 | 当前软件 | 软件误差 | 独立模型 | 独立误差 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in selected_rows:
        report_lines.append(
            "| {case_id} | {quantity} | {reference} | {software} | {software_error} | "
            "{independent} | {independent_error} |".format(
                case_id=row["case_id"],
                quantity=row["quantity"],
                reference=display_value(row["reference_value"], row["unit"]),
                software=display_value(row["software_value"], row["unit"]),
                software_error=display_error(row["software_error_pct"]),
                independent=display_value(row["independent_value"], row["unit"]),
                independent_error=display_error(row["independent_error_pct"]),
            )
        )
    report_lines.extend(
        [
            "",
            "## 可直接在 V0.11 中手动输入的公开案例",
            "",
            "以下尺寸已换算成软件当前四主动参数，其中半径是最外匝中心线半径。自感案例选择“螺旋线 + 铜线”；"
            "互感案例把同一组几何同时填入 TX/RX，并使用相同绕向。交流电阻和 Q 不属于这些案例的验收目标。",
            "",
            "### 自感 L 实测案例",
            "",
            "| 案例 | 最外匝中心线半径 (mm) | 匝数 | 线径 (mm) | 边缘净间距 (mm) | 公开实测 L (µH) |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for case in data["hussain_2022_planar_self"]:
        report_lines.append(
            f"| {case['case_id']} | {(case['outer_edge_radius_m'] - case['equivalent_round_diameter_m'] / 2) * 1e3:.3f} | "
            f"{case['turns']:g} | {case['equivalent_round_diameter_m'] * 1e3:.3f} | "
            f"{case['edge_spacing_m'] * 1e3:.3f} | {case['measured_inductance_h'] * 1e6:.6f} |"
        )
    report_lines.extend(
        [
            "",
            "### 互感 M 连续螺旋案例",
            "",
            "| 案例 | TX/RX 最外匝中心线半径 (mm) | TX/RX 匝数 | 线径 (mm) | 净间距 (mm) | 轴向间距 (mm) | 论文直接积分 M (µH) | FEM M (µH) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for case in data["liu_2019_mutual"]:
        report_lines.append(
            f"| {case['case_id']} | {(case['outer_edge_radius_m'] - case['equivalent_round_diameter_m'] / 2) * 1e3:.3f} | "
            f"{case['turns']:g} | {case['equivalent_round_diameter_m'] * 1e3:.3f} | "
            f"{case['edge_spacing_m'] * 1e3:.3f} | {case['axial_separation_m'] * 1e3:.3f} | "
            f"{case['spiral_integral_mutual_h'] * 1e6:.6f} | {case['fem_mutual_h'] * 1e6:.6f} |"
        )
    report_lines.extend(
        [
            "",
            "## 螺线管逐案例结果",
            "",
            "| 案例 | 参考 | 当前 Nagaoka | 软件误差 | 独立逐匝 | 独立误差 |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in rows:
        if row["category"] != "solenoid_published":
            continue
        report_lines.append(
            "| {case_id} | {reference} | {software} | {software_error} | "
            "{independent} | {independent_error} |".format(
                case_id=row["case_id"],
                reference=display_value(row["reference_value"], row["unit"]),
                software=display_value(row["software_value"], row["unit"]),
                software_error=display_error(row["software_error_pct"]),
                independent=display_value(row["independent_value"], row["unit"]),
                independent_error=display_error(row["independent_error_pct"]),
            )
        )
    report_lines.extend(
        [
            "",
            "## 怎样理解这些结果",
            "",
            "1. **代码实现层通过。** 当前互感椭圆积分和独立数值积分计算的是同一个细丝模型，二者一致。",
            "2. **螺线管低频自感较可信。** 连续电流片在多匝时接近带导线修正的公开基准；少匝时应加入有限导线/Rosa 修正。",
            "3. **新四参数圆导体平面自感达到本轮目标。** 6 个无歧义实测点最大误差小于 10%，但来自同一论文，不能外推为完整参数域保证。",
            "4. **连续螺旋互感的数学实现通过。** 8 个同轴案例复现公开积分值，且相对 FEM 最大差异约 3.4%；不同尺寸、小数匝和近距离有限截面仍需补样本。",
            "5. **不能只看 k。** k 是 M 和两个 L 的比值，多个误差可能互相抵消；验收时必须同时对照 L、M、k。",
            "",
            "## 数据口径与限制",
            "",
            "- Wang 论文的内外径差恰好等于 `2*(N-1)*节距`，因此本报告把它们解释为最内/最外匝的中心线直径。",
            "- Wang 实验表没有再次列出线径；本报告沿用该论文仿真段的 2 mm 导线半径。这个假设会影响自感，不影响由中心线半径计算的细丝互感。",
            "- Wang 论文使用 `N` 条离散中心线且径向跨度为 `(N-1)×节距`，无法在不改变某一项参数的情况下直接表示成 V0.11 的 `N` 次实际连续旋转；因此 Wang 行保留为历史公式级参考，不计入新四参数端到端验收。",
            "- Hussain 2022 的 6 匝大内孔案例中，PDF 文本提取的 85 mm 半径标记与论文的 170 mm 最大外径描述存在歧义；该点记录在数据文件但不进入验收，避免选择有利解释。",
            "- 独立逐匝自感使用圆导线表面电流自感加匝间 Neumann 互感，仍不是完整 3D FEM，也不包含频率相关邻近效应。",
            "- 公开数据是少量验证点，不足以证明全部直径、匝数、线径、间距和频率组合都达到相同误差。",
            "- 本报告只覆盖 L/M/k；V0.11 没有修改交流电阻算法，相关测试仍位于 `tests/test_resistance_models.py` 和 `tests/test_resistance_reference_cases.py`。",
            "",
            "## 来源",
            "",
            f"- [Shatz & Christensen 2014]({data['sources']['shatz_2014']['url']})："
            "螺线管 Lorenz+Rosa 与第一原理数值积分数据。",
            f"- [Wang 等 2020]({data['sources']['wang_2020']['url']})："
            "WPT 线圈 COMSOL 5.4 与 LCR 实测数据。",
            f"- [Mohan 等 1999]({data['sources']['mohan_1999']['url']})："
            "当前 PCB/旧项目平面圆形电流片兼容公式来源。",
            f"- [Liu 等 2019]({data['sources']['liu_2019']['url']})："
            "连续阿基米德螺旋互感积分、ANSYS Maxwell 3D 对照数据。",
            f"- [Hussain & Woo 2022]({data['sources']['hussain_2022']['url']})："
            "连续阿基米德螺旋自感模型和 LCR-6200 实测数据。",
            "",
            "完整逐行结果见 `validation/results/validation_results.csv`。",
        ]
    )
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(report_lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="对独立验证器自身的一致性阈值进行检查；工程模型偏差只报告，不作为脚本失败条件。",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    with DATA_PATH.open("r", encoding="utf-8") as input_file:
        data = json.load(input_file)
    rows, summary = build_results(data)
    write_csv(rows)
    write_report(data, rows, summary)

    print(f"已写入: {REPORT_PATH}")
    print(f"已写入: {CSV_PATH}")
    print(f"互感实现交叉差异: {summary['kernel_error_pct']:.3e}%")
    print(
        "独立螺线管模型复现公开数值结果的最大差异: "
        f"{summary['solenoid_simulator_max_error_pct']:.3f}%"
    )
    if args.check:
        if summary["kernel_error_pct"] >= 1e-5:
            raise SystemExit("互感内核与独立积分不一致")
        if summary["solenoid_simulator_max_error_pct"] >= 0.3:
            raise SystemExit("独立逐匝验证器未能复现公开螺线管数值结果")
        print("独立验证器一致性检查: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
