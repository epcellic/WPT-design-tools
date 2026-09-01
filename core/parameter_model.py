"""界面参数校验和国际单位制（SI）规范化。

界面继续使用 mm、MHz、℃ 等工程常用单位。本模块是唯一的单位边界：
校验通过后，计算层只接收 m、Hz、K、H、Ω 和无量纲参数。
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any


MILLIMETRE_TO_METRE = 1e-3
MEGAHERTZ_TO_HERTZ = 1e6
CELSIUS_ZERO_K = 273.15


@dataclass(frozen=True)
class ValidationIssue:
    """一个可定位到多个输入框的参数问题。"""

    code: str
    fields: tuple[str, ...]
    message_zh: str
    message_en: str

    def message(self, language: str = "zh") -> str:
        return self.message_en if language == "en" else self.message_zh


@dataclass
class ValidationResult:
    """校验结果；只有 valid 为真时 si_params 才能用于计算。"""

    si_params: dict[str, Any] = field(default_factory=dict)
    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.issues


def _number(params: dict[str, Any], key: str) -> float | None:
    value = params.get(key)
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _issue(
    issues: list[ValidationIssue],
    code: str,
    fields: tuple[str, ...],
    zh: str,
    en: str,
) -> None:
    issues.append(ValidationIssue(code, fields, zh, en))


def _require_positive(
    params: dict[str, Any],
    key: str,
    label_zh: str,
    label_en: str,
    issues: list[ValidationIssue],
    *,
    allow_zero: bool = False,
) -> float | None:
    value = _number(params, key)
    invalid = value is None or value < 0 or (not allow_zero and value == 0)
    if invalid:
        relation_zh = "大于或等于 0" if allow_zero else "大于 0"
        relation_en = "greater than or equal to 0" if allow_zero else "greater than 0"
        _issue(
            issues,
            f"invalid_{key}",
            (key,),
            f"{label_zh}必须是有限数值且{relation_zh}。",
            f"{label_en} must be finite and {relation_en}.",
        )
        return None
    return value


def _conductor_type(material: str) -> str:
    return {
        "PCB": "pcb_trace",
        "铜线": "solid_round",
        "铜管": "copper_tube",
        "利兹线": "litz",
    }.get(material, "unknown")


def derive_planar_geometry(
    outer_radius_mm: float,
    turns: float,
    conductor_width_mm: float,
    spacing_mm: float,
) -> dict[str, Any]:
    """由四个主动约束推算连续阿基米德平面螺旋的几何。

    ``outer_radius_mm`` 是最外匝中心线到线圈中心的距离；
    ``spacing_mm`` 是相邻螺旋轨迹在同一径向方向上的边缘净距离。
    ``turns`` 明确定义为连续中心线绕中心实际旋转的圈数，允许小数；
    因而总角度为 ``2*pi*n``，中心线径向跨度为 ``n*(w+s)``。整数匝
    的起点和终点方向对齐，但半径不同，路径始终保持开放。
    """
    values = tuple(
        float(value)
        for value in (outer_radius_mm, turns, conductor_width_mm, spacing_mm)
    )
    outer_radius_mm, turns, conductor_width_mm, spacing_mm = values
    if not all(math.isfinite(value) for value in values):
        raise ValueError("平面线圈主动约束必须是有限数值")
    if outer_radius_mm <= 0 or turns <= 0 or conductor_width_mm <= 0:
        raise ValueError("最外匝中心线半径、匝数和线宽/导体外径必须大于 0")
    if spacing_mm < 0:
        raise ValueError("边缘净间距不能小于 0")

    nearest_integer = round(turns)
    is_fractional = not math.isclose(turns, nearest_integer, abs_tol=1e-9)
    radial_layers = math.ceil(turns - 1e-9)
    full_turns = math.floor(turns + 1e-9)
    fractional_turn = turns - full_turns if is_fractional else 0.0
    center_pitch_mm = conductor_width_mm + spacing_mm
    outer_center_radius_mm = outer_radius_mm
    inner_center_radius_mm = outer_center_radius_mm - turns * center_pitch_mm
    outer_edge_radius_mm = outer_center_radius_mm + conductor_width_mm / 2
    inner_radius_mm = inner_center_radius_mm - conductor_width_mm / 2
    radial_build_mm = outer_edge_radius_mm - inner_radius_mm
    outer_diameter_mm = 2 * outer_edge_radius_mm
    inner_diameter_mm = 2 * inner_radius_mm

    turn_radii_mm: list[float] = []
    turn_weights: list[float] = []
    turn_segment_lengths_mm: list[float] = []
    if inner_radius_mm > 0:
        turn_weights = [1.0] * full_turns
        if is_fractional:
            turn_weights.append(fractional_turn)

        radial_rate_mm_per_rad = center_pitch_mm / (2 * math.pi)

        def arc_primitive(radius_mm: float) -> float:
            root = math.hypot(radius_mm, radial_rate_mm_per_rad)
            return (
                radius_mm * root
                + radial_rate_mm_per_rad**2
                * math.asinh(radius_mm / radial_rate_mm_per_rad)
            ) / (2 * radial_rate_mm_per_rad)

        for index, weight in enumerate(turn_weights):
            segment_start_radius_mm = (
                inner_center_radius_mm + index * center_pitch_mm
            )
            segment_end_radius_mm = (
                segment_start_radius_mm + weight * center_pitch_mm
            )
            # 逐匝圆环只用于互感/邻近效应近似，取该实际旋转段的中点半径；
            # 电阻长度则保存连续阿基米德曲线的解析弧长，不再用圆周长代替。
            turn_radii_mm.append(
                (segment_start_radius_mm + segment_end_radius_mm) / 2
            )
            turn_segment_lengths_mm.append(
                arc_primitive(segment_end_radius_mm)
                - arc_primitive(segment_start_radius_mm)
            )

    turn_length_mm = math.fsum(turn_segment_lengths_mm)
    average_diameter_mm = (outer_diameter_mm + inner_diameter_mm) / 2
    fill_ratio = (
        (outer_diameter_mm - inner_diameter_mm)
        / (outer_diameter_mm + inner_diameter_mm)
        if inner_radius_mm > 0
        else None
    )
    return {
        # ``outer_radius_mm`` 保留为当前四主动参数的稳定字段名；从项目
        # 文件 1.4 起，它与明确命名的 outer_center_radius_mm 含义相同。
        "outer_radius_mm": outer_radius_mm,
        "outer_edge_radius_mm": outer_edge_radius_mm,
        "outer_diameter_mm": outer_diameter_mm,
        "inner_radius_mm": inner_radius_mm,
        "inner_diameter_mm": inner_diameter_mm,
        "average_diameter_mm": average_diameter_mm,
        "fill_ratio": fill_ratio,
        "center_pitch_mm": center_pitch_mm,
        "inner_center_radius_mm": inner_center_radius_mm,
        "outer_center_radius_mm": outer_center_radius_mm,
        "radial_layers": radial_layers,
        "fractional_turn": fractional_turn,
        "is_fractional_turns": is_fractional,
        "turn_radii_mm": turn_radii_mm,
        "turn_weights": turn_weights,
        "turn_segment_lengths_mm": turn_segment_lengths_mm,
        "turn_length_mm": turn_length_mm,
    }


def _legacy_planar_geometry(
    outer_diameter_mm: float,
    inner_diameter_mm: float,
    turns: float,
    conductor_width_mm: float,
    spacing_mm: float,
) -> dict[str, Any]:
    """保留旧项目明确给定的内外径，避免读取时产生无提示数值漂移。"""
    radial_layers = math.ceil(turns - 1e-9)
    is_fractional = not math.isclose(turns, round(turns), abs_tol=1e-9)
    fractional_turn = turns - math.floor(turns + 1e-9) if is_fractional else 0.0
    inner_center_mm = inner_diameter_mm / 2 + conductor_width_mm / 2
    center_pitch_mm = conductor_width_mm + spacing_mm
    # 历史正式链以明确给定的内径为起点，再按导体宽度+净间距逐匝展开。
    # 即便旧文件的外径有很小的舍入差，也要保持该计算语义以避免静默漂移。
    radii_mm = [
        inner_center_mm + index * center_pitch_mm
        for index in range(radial_layers)
    ]
    weights = [1.0] * radial_layers
    if is_fractional:
        weights[-1] = fractional_turn
    turn_length_mm = 2 * math.pi * sum(
        radius * weight for radius, weight in zip(radii_mm, weights)
    )
    average_diameter_mm = (outer_diameter_mm + inner_diameter_mm) / 2
    return {
        # 即使是旧显式直径项目，派生字典中的统一半径字段也使用当前
        # “最外匝中心线”语义；实体外缘另用明确字段保存。
        "outer_radius_mm": outer_diameter_mm / 2 - conductor_width_mm / 2,
        "outer_edge_radius_mm": outer_diameter_mm / 2,
        "outer_diameter_mm": outer_diameter_mm,
        "inner_radius_mm": inner_diameter_mm / 2,
        "inner_diameter_mm": inner_diameter_mm,
        "average_diameter_mm": average_diameter_mm,
        "fill_ratio": (
            (outer_diameter_mm - inner_diameter_mm)
            / (outer_diameter_mm + inner_diameter_mm)
        ),
        "center_pitch_mm": center_pitch_mm,
        "radial_layers": radial_layers,
        "fractional_turn": fractional_turn,
        "is_fractional_turns": is_fractional,
        "turn_radii_mm": radii_mm,
        "turn_weights": weights,
        "turn_segment_lengths_mm": [
            2 * math.pi * radius * weight
            for radius, weight in zip(radii_mm, weights)
        ],
        "turn_length_mm": turn_length_mm,
        "legacy_explicit_diameters": True,
    }


def validate_and_convert_coil(display: dict[str, Any]) -> ValidationResult:
    """校验一个 TX/RX 界面参数字典，并生成 SI 参数快照。"""

    issues: list[ValidationIssue] = []
    coil_type = display.get("coil_type")
    material = display.get("material")

    if coil_type not in {"spiral", "solenoid"}:
        _issue(
            issues,
            "invalid_coil_type",
            ("coil_type",),
            "线圈形式无效。",
            "The coil geometry is invalid.",
        )
    if material not in {"PCB", "铜线", "铜管", "利兹线"}:
        _issue(
            issues,
            "invalid_material",
            ("material",),
            "导体类型无效。",
            "The conductor type is invalid.",
        )
    if coil_type == "solenoid" and material == "PCB":
        _issue(
            issues,
            "unsupported_solenoid_pcb",
            ("coil_type", "material"),
            "当前版本不支持 PCB 螺线管。",
            "PCB solenoids are not supported by this version.",
        )

    turns_value = _number(display, "n")
    turns = float(turns_value) if turns_value is not None else 0.0
    turns_is_integer = math.isclose(turns, round(turns), abs_tol=1e-9)
    if turns_value is None or turns <= 0:
        _issue(
            issues,
            "invalid_turns",
            ("n",),
            "匝数必须是大于 0 的有限数值。",
            "Turns must be a positive finite value.",
        )
    elif coil_type == "solenoid" and not turns_is_integer:
        _issue(
            issues,
            "fractional_solenoid_turns_unsupported",
            ("n",),
            "当前小数匝约定只适用于平面圆形线圈；螺线管匝数仍须为整数。",
            "The fractional-turn convention currently applies only to planar circular coils; solenoid turns must remain integral.",
        )
    elif turns < 2:
        _issue(
            issues,
            "unsupported_single_turn_inductance",
            ("n",),
            "当前可追溯的电流片自感模型至少需要 2 匝；单匝线圈需要有限截面 PEEC/FEM 或实测模型。",
            "The current traceable current-sheet inductance models require at least 2 turns; a single-turn coil needs a finite-section PEEC/FEM or measured model.",
        )

    temperature_c = _number(display, "temperature_c")
    if temperature_c is None or not -50 <= temperature_c <= 250:
        _issue(
            issues,
            "invalid_temperature",
            ("temperature_c",),
            "当前铜电阻率线性模型只支持 -50～250 ℃；超出范围需要更完整的材料数据。",
            "The current linear copper-resistivity model supports -50 to 250 °C; temperatures outside this range need a more complete material model.",
        )

    lead_length_mm = _require_positive(
        display,
        "lead_length",
        "两端引线总长度",
        "Total lead length",
        issues,
        allow_zero=True,
    )

    winding_direction = display.get("winding_direction")
    try:
        winding_direction = int(winding_direction)
    except (TypeError, ValueError):
        winding_direction = 0
    if winding_direction not in {-1, 1}:
        _issue(
            issues,
            "invalid_winding_direction",
            ("winding_direction",),
            "绕向必须选择顺时针或逆时针。",
            "Winding direction must be clockwise or counter-clockwise.",
        )

    measured_resistance_input = display.get("R_override")
    has_measured_resistance_input = measured_resistance_input not in (None, "")
    measured_resistance = _number(display, "R_override")
    if has_measured_resistance_input and (
        measured_resistance is None or measured_resistance <= 0
    ):
        _issue(
            issues,
            "invalid_measured_resistance",
            ("R_override",),
            "实测交流电阻必须大于 0，或留空使用模型估算。",
            "Measured AC resistance must be positive, or left empty for estimation.",
        )
    measured_frequency_mhz = _number(display, "R_override_frequency")
    measured_temperature_c = _number(display, "R_override_temperature_c")
    measured_srf_mhz = _number(display, "measured_srf")

    if measured_resistance is not None and measured_resistance > 0:
        if measured_frequency_mhz is None or measured_frequency_mhz <= 0:
            _issue(
                issues,
                "missing_measured_resistance_frequency",
                ("R_override", "R_override_frequency"),
                "填写实测交流电阻时，必须同时填写该测量点的频率且频率大于 0 MHz。",
                "A positive measurement frequency is required when measured AC resistance is entered.",
            )
        if measured_temperature_c is None or not -50 <= measured_temperature_c <= 250:
            _issue(
                issues,
                "missing_measured_resistance_temperature",
                ("R_override", "R_override_temperature_c"),
                "填写实测交流电阻时，必须同时填写 -50～250 ℃ 范围内的测量温度。",
                "A measurement temperature from -50 to 250 °C is required when measured AC resistance is entered.",
            )
    elif not has_measured_resistance_input and (
        display.get("R_override_frequency") not in (None, "")
        or display.get("R_override_temperature_c") not in (None, "")
    ):
        _issue(
            issues,
            "measurement_metadata_without_resistance",
            ("R_override", "R_override_frequency", "R_override_temperature_c"),
            "测量频率和温度只用于实测交流电阻；请同时填写电阻值，或将三项全部留空。",
            "Measurement frequency and temperature require a measured resistance; enter all three or leave all three blank.",
        )

    if display.get("measured_srf") not in (None, "") and (
        measured_srf_mhz is None or measured_srf_mhz <= 0
    ):
        _issue(
            issues,
            "invalid_measured_srf",
            ("measured_srf",),
            "实测自谐振频率必须是大于 0 MHz 的有限值，或留空表示未知。",
            "Measured self-resonant frequency must be a positive finite value in MHz, or left blank if unknown.",
        )

    conductor_width_mm: float | None = None
    conductor_field = ""
    spacing_mm: float | None = None
    wall_thickness_mm: float | None = None
    strand_diameter_mm: float | None = None
    strand_count: int | None = None
    bundle_diameter_mm: float | None = None
    twist_pitch_mm: float | None = None
    length_factor: float | None = None

    if material == "PCB":
        conductor_field = "width"
        conductor_width_mm = _require_positive(display, "width", "PCB 走线宽度", "PCB trace width", issues)
        spacing_mm = _require_positive(
            display, "spacing", "走线边缘净间距", "PCB edge-to-edge spacing", issues
        )
        _require_positive(display, "thickness", "PCB 铜厚", "PCB copper thickness", issues)
    elif material == "铜线":
        conductor_field = "wire_diameter"
        conductor_width_mm = _require_positive(
            display, "wire_diameter", "裸铜线直径", "Bare copper wire diameter", issues
        )
        spacing_mm = _require_positive(
            display, "spacing", "匝间边缘净间距", "Turn edge-to-edge spacing", issues
        ) if coil_type == "spiral" else None
    elif material == "铜管":
        conductor_field = "tube_outer_diameter"
        conductor_width_mm = _require_positive(
            display, "tube_outer_diameter", "铜管外径", "Tube outer diameter", issues
        )
        wall_thickness_mm = _require_positive(
            display, "tube_wall_thickness", "铜管壁厚", "Tube wall thickness", issues
        )
        spacing_mm = _require_positive(
            display, "spacing", "匝间边缘净间距", "Turn edge-to-edge spacing", issues
        ) if coil_type == "spiral" else None
        if (
            conductor_width_mm is not None
            and wall_thickness_mm is not None
            and 2 * wall_thickness_mm >= conductor_width_mm
        ):
            _issue(
                issues,
                "tube_wall_conflict",
                ("tube_outer_diameter", "tube_wall_thickness"),
                "铜管壁厚必须小于外径的一半，否则内径为零或负数。",
                "Tube wall thickness must be less than half its outer diameter.",
            )
    elif material == "利兹线":
        conductor_field = "bundle_diameter"
        bundle_diameter_mm = _require_positive(
            display, "bundle_diameter", "利兹线束外径", "Litz bundle diameter", issues
        )
        conductor_width_mm = bundle_diameter_mm
        strand_diameter_mm = _require_positive(
            display, "d_strand", "单股裸铜直径", "Single strand bare diameter", issues
        )
        strand_count_value = _number(display, "n_strands")
        strand_count = int(strand_count_value) if strand_count_value is not None else 0
        if strand_count_value is None or strand_count <= 0 or strand_count_value != strand_count:
            _issue(
                issues,
                "invalid_n_strands",
                ("n_strands",),
                "利兹线股数必须是大于 0 的整数。",
                "Litz strand count must be a positive integer.",
            )
        twist_pitch_mm = _require_positive(
            display, "twist_pitch", "利兹线绞距", "Litz twist pitch", issues
        )
        length_factor = _require_positive(
            display, "length_factor", "绞合长度系数", "Twist length factor", issues
        )
        if length_factor is not None and length_factor < 1:
            _issue(
                issues,
                "invalid_length_factor",
                ("length_factor",),
                "绞合长度系数不能小于 1。",
                "Twist length factor cannot be less than 1.",
            )
        spacing_mm = _require_positive(
            display, "spacing", "匝间边缘净间距", "Turn edge-to-edge spacing", issues
        ) if coil_type == "spiral" else None
        if (
            bundle_diameter_mm is not None
            and strand_diameter_mm is not None
            and bundle_diameter_mm < strand_diameter_mm
        ):
            _issue(
                issues,
                "bundle_smaller_than_strand",
                ("bundle_diameter", "d_strand"),
                "利兹线束外径不能小于单股直径。",
                "Litz bundle diameter cannot be smaller than a strand diameter.",
            )
        if (
            bundle_diameter_mm is not None
            and strand_diameter_mm is not None
            and strand_count is not None
            and strand_count > 0
            and strand_count * strand_diameter_mm**2 > bundle_diameter_mm**2
        ):
            _issue(
                issues,
                "litz_packing_conflict",
                ("bundle_diameter", "d_strand", "n_strands"),
                "单股总铜截面积已经大于线束外包络截面积，这组股数、单股直径和束外径不可能同时成立。",
                "The total strand copper area exceeds the bundle envelope area; strand count, strand diameter and bundle diameter conflict.",
            )

    si: dict[str, Any] = {
        "geometry_type": "planar_circular" if coil_type == "spiral" else "solenoid_single_layer",
        "conductor_type": _conductor_type(material),
        "turns": turns if coil_type == "spiral" else int(round(turns)),
        "winding_direction": winding_direction,
        "temperature_k": (temperature_c + CELSIUS_ZERO_K) if temperature_c is not None else None,
        "lead_length_m": (lead_length_mm * MILLIMETRE_TO_METRE) if lead_length_mm is not None else None,
        "measured_resistance_ohm": measured_resistance,
        "measured_resistance_frequency_hz": (
            measured_frequency_mhz * MEGAHERTZ_TO_HERTZ
            if measured_frequency_mhz is not None else None
        ),
        "measured_resistance_temperature_k": (
            measured_temperature_c + CELSIUS_ZERO_K
            if measured_temperature_c is not None else None
        ),
        "measured_srf_hz": (
            measured_srf_mhz * MEGAHERTZ_TO_HERTZ
            if measured_srf_mhz is not None else None
        ),
    }

    if coil_type == "spiral":
        uses_active_constraints = display.get("outer_radius") not in (None, "")
        derived_geometry: dict[str, Any] | None = None
        if uses_active_constraints:
            outer_radius_mm = _require_positive(
                display,
                "outer_radius",
                "最外匝中心线半径",
                "Outermost-turn centerline radius",
                issues,
            )
            if (
                outer_radius_mm is not None
                and turns > 0
                and conductor_width_mm is not None
                and spacing_mm is not None
            ):
                derived_geometry = derive_planar_geometry(
                    outer_radius_mm, turns, conductor_width_mm, spacing_mm
                )
            inner_mm = (
                derived_geometry["inner_diameter_mm"]
                if derived_geometry is not None else None
            )
            outer_mm = (
                derived_geometry["outer_diameter_mm"]
                if derived_geometry is not None else None
            )
            if derived_geometry is not None and derived_geometry["inner_radius_mm"] <= 0:
                _issue(
                    issues,
                    "planar_inner_clearance_nonpositive",
                    ("outer_radius", "n", conductor_field, "spacing"),
                    (
                        "平面线圈强冲突：最外匝中心线半径不足以容纳当前匝数、导体尺寸和净间距，"
                        f"推算内侧净空半径为 {derived_geometry['inner_radius_mm']:.3f} mm。"
                    ),
                    (
                        "Planar-coil hard conflict: the outermost-turn centerline radius cannot contain the current turns, "
                        f"conductor size and gap; the derived inner-clear radius is {derived_geometry['inner_radius_mm']:.3f} mm."
                    ),
                )
        else:
            # 兼容 V0.10 及更早项目：旧文件仍可用外/内直径进入相同 SI 链。
            inner_mm = _require_positive(
                display, "d_in", "内侧净空直径", "Inner clear diameter", issues
            )
            outer_mm = _require_positive(
                display, "d_out", "外侧包络直径", "Outer envelope diameter", issues
            )
        if inner_mm is not None and outer_mm is not None and outer_mm <= inner_mm:
            _issue(
                issues,
                "diameter_order_conflict",
                ("d_in", "d_out"),
                "外侧包络直径必须大于内侧净空直径。",
                "Outer envelope diameter must be greater than inner clear diameter.",
            )

        if (
            spacing_mm is not None
            and conductor_width_mm is not None
            and spacing_mm > 3 * conductor_width_mm
            and (material == "PCB" or not uses_active_constraints)
        ):
            _issue(
                issues,
                "planar_current_sheet_spacing_ratio",
                ("spacing", conductor_field),
                "当前 PCB/旧项目采用的 Mohan 电流片模型要求匝间净间距不超过导体宽度的 3 倍；超出时请使用 PEEC/FEM 或实测值。",
                "The Mohan current-sheet model used for PCB and legacy geometry requires edge spacing no greater than three times the conductor width; use PEEC/FEM or measurement outside this range.",
            )

        if (
            not uses_active_constraints
            and inner_mm is not None
            and outer_mm is not None
            and turns > 0
            and conductor_width_mm is not None
            and spacing_mm is not None
        ):
            radial_layers = math.ceil(turns - 1e-9)
            expected_outer_mm = inner_mm + 2 * (
                radial_layers * conductor_width_mm
                + max(radial_layers - 1, 0) * spacing_mm
            )
            tolerance_mm = max(0.05, expected_outer_mm * 0.001)
            if abs(outer_mm - expected_outer_mm) > tolerance_mm:
                fields = ("d_out", "d_in", "n", conductor_field, "spacing")
                _issue(
                    issues,
                    "planar_envelope_conflict",
                    fields,
                    (
                        f"平面线圈几何冲突：按内径、匝数、导体尺寸和净间距推算，"
                        f"外径应为 {expected_outer_mm:.3f} mm，但当前输入为 {outer_mm:.3f} mm。"
                    ),
                    (
                        f"Planar geometry conflict: inner diameter, turns, conductor size and spacing imply "
                        f"an outer diameter of {expected_outer_mm:.3f} mm, but {outer_mm:.3f} mm was entered."
                    ),
                )

        if inner_mm is not None and inner_mm > 0:
            si["inner_diameter_m"] = inner_mm * MILLIMETRE_TO_METRE
        if outer_mm is not None:
            si["outer_diameter_m"] = outer_mm * MILLIMETRE_TO_METRE
        if conductor_width_mm is not None:
            si["conductor_width_m"] = conductor_width_mm * MILLIMETRE_TO_METRE
        if spacing_mm is not None:
            si["spacing_m"] = spacing_mm * MILLIMETRE_TO_METRE

        if (
            inner_mm is not None and inner_mm > 0 and turns > 0
            and conductor_width_mm is not None and spacing_mm is not None
        ):
            if derived_geometry is None:
                derived_geometry = _legacy_planar_geometry(
                    outer_mm,
                    inner_mm,
                    turns,
                    conductor_width_mm,
                    spacing_mm,
                )
            radii_m = [
                radius_mm * MILLIMETRE_TO_METRE
                for radius_mm in derived_geometry["turn_radii_mm"]
            ]
            turn_weights = list(derived_geometry["turn_weights"])
            turn_length_m = (
                derived_geometry["turn_length_mm"] * MILLIMETRE_TO_METRE
            )
            turn_segment_lengths_m = [
                length_mm * MILLIMETRE_TO_METRE
                for length_mm in derived_geometry.get(
                    "turn_segment_lengths_mm", ()
                )
            ]
            si["turn_radii_m"] = radii_m
            si["turn_weights"] = turn_weights
            if turn_segment_lengths_m:
                si["turn_segment_lengths_m"] = turn_segment_lengths_m
            si["turn_length_m"] = turn_length_m
            si["fractional_turns"] = bool(
                derived_geometry["is_fractional_turns"]
            )
            si["derived_geometry"] = dict(derived_geometry)
            if lead_length_mm is not None:
                si["total_length_m"] = turn_length_m + lead_length_mm * MILLIMETRE_TO_METRE
    else:
        diameter_mm = _require_positive(
            display, "diameter", "导体中心线直径", "Conductor center-line diameter", issues
        )
        envelope_length_mm = _require_positive(
            display, "length", "绕组轴向包络长度", "Winding axial envelope length", issues
        )
        pitch_mm = _require_positive(display, "pitch", "轴向中心节距", "Axial center pitch", issues)

        if pitch_mm is not None and conductor_width_mm is not None and pitch_mm < conductor_width_mm:
            _issue(
                issues,
                "solenoid_turn_overlap",
                ("pitch", conductor_field),
                (
                    f"螺线管相邻导体会重叠：轴向节距 {pitch_mm:.3f} mm 小于导体外径/宽度 "
                    f"{conductor_width_mm:.3f} mm。"
                ),
                (
                    f"Adjacent solenoid turns overlap: axial pitch {pitch_mm:.3f} mm is smaller than "
                    f"the conductor diameter/width {conductor_width_mm:.3f} mm."
                ),
            )

        if (
            envelope_length_mm is not None
            and pitch_mm is not None
            and conductor_width_mm is not None
            and turns > 0
        ):
            expected_length_mm = (turns - 1) * pitch_mm + conductor_width_mm
            tolerance_mm = max(0.05, expected_length_mm * 0.001)
            if abs(envelope_length_mm - expected_length_mm) > tolerance_mm:
                _issue(
                    issues,
                    "solenoid_envelope_conflict",
                    ("length", "pitch", "n", conductor_field),
                    (
                        f"螺线管几何冲突：按匝数、轴向节距和导体外径推算，包络长度应为 "
                        f"{expected_length_mm:.3f} mm，但当前输入为 {envelope_length_mm:.3f} mm。"
                    ),
                    (
                        f"Solenoid geometry conflict: turns, pitch and conductor diameter imply an envelope "
                        f"length of {expected_length_mm:.3f} mm, but {envelope_length_mm:.3f} mm was entered."
                    ),
                )

        if diameter_mm is not None:
            si["center_diameter_m"] = diameter_mm * MILLIMETRE_TO_METRE
        if envelope_length_mm is not None:
            si["envelope_length_m"] = envelope_length_mm * MILLIMETRE_TO_METRE
        if pitch_mm is not None:
            si["pitch_m"] = pitch_mm * MILLIMETRE_TO_METRE
            si["current_sheet_length_m"] = turns * pitch_mm * MILLIMETRE_TO_METRE
        if conductor_width_mm is not None:
            si["conductor_width_m"] = conductor_width_mm * MILLIMETRE_TO_METRE
        if diameter_mm is not None and pitch_mm is not None and turns > 0:
            turn_length_m = turns * math.sqrt(
                (math.pi * diameter_mm * MILLIMETRE_TO_METRE) ** 2
                + (pitch_mm * MILLIMETRE_TO_METRE) ** 2
            )
            si["turn_length_m"] = turn_length_m
            if lead_length_mm is not None:
                si["total_length_m"] = turn_length_m + lead_length_mm * MILLIMETRE_TO_METRE

    if material == "PCB":
        width_mm = _number(display, "width")
        thickness_mm = _number(display, "thickness")
        if width_mm is not None:
            si["trace_width_m"] = width_mm * MILLIMETRE_TO_METRE
        if thickness_mm is not None:
            si["copper_thickness_m"] = thickness_mm * MILLIMETRE_TO_METRE
    elif material == "铜线":
        diameter_value = _number(display, "wire_diameter")
        if diameter_value is not None:
            si["wire_diameter_m"] = diameter_value * MILLIMETRE_TO_METRE
    elif material == "铜管":
        if conductor_width_mm is not None:
            si["tube_outer_diameter_m"] = conductor_width_mm * MILLIMETRE_TO_METRE
        if wall_thickness_mm is not None:
            si["tube_wall_thickness_m"] = wall_thickness_mm * MILLIMETRE_TO_METRE
    elif material == "利兹线":
        if strand_diameter_mm is not None:
            si["strand_diameter_m"] = strand_diameter_mm * MILLIMETRE_TO_METRE
        si["strand_count"] = strand_count
        if bundle_diameter_mm is not None:
            si["bundle_diameter_m"] = bundle_diameter_mm * MILLIMETRE_TO_METRE
        if twist_pitch_mm is not None:
            si["twist_pitch_m"] = twist_pitch_mm * MILLIMETRE_TO_METRE
        si["length_factor"] = length_factor
        if "turn_length_m" in si and lead_length_mm is not None and length_factor is not None:
            si["total_length_m"] = (
                si["turn_length_m"] * length_factor
                + lead_length_mm * MILLIMETRE_TO_METRE
            )

    return ValidationResult(si_params=si if not issues else {}, issues=issues)


def validate_measured_resistance_applicability(
    coil_si: dict[str, Any], frequency_hz: float
) -> list[ValidationIssue]:
    """检查单点实测电阻能否用于当前工作点。

    V0.10 产品策略：频率相对偏差不超过 1%，测量温度与当前导体温度偏差
    不超过 5 K。超出时返回可定位到输入框的冲突，不做静默公式回退。
    """
    if coil_si.get("measured_resistance_ohm") is None:
        return []

    issues: list[ValidationIssue] = []
    measured_frequency_hz = coil_si.get("measured_resistance_frequency_hz")
    measured_temperature_k = coil_si.get("measured_resistance_temperature_k")
    operating_temperature_k = coil_si.get("temperature_k")
    if measured_frequency_hz is None or measured_temperature_k is None:
        return issues

    relative_frequency_difference = abs(measured_frequency_hz - frequency_hz) / frequency_hz
    if relative_frequency_difference > 0.01:
        _issue(
            issues,
            "measured_resistance_frequency_mismatch",
            ("R_override", "R_override_frequency"),
            (
                "实测电阻的测量频率与当前工作频率相差 "
                        f"{relative_frequency_difference * 100:.2f}%，超过 V0.10 单点实测允许的 1%。"
            ),
            (
                "The measured-resistance frequency differs from the operating frequency by "
                        f"{relative_frequency_difference * 100:.2f}%, exceeding the V0.10 1% single-point window."
            ),
        )

    temperature_difference_k = abs(measured_temperature_k - operating_temperature_k)
    if temperature_difference_k > 5.0:
        _issue(
            issues,
            "measured_resistance_temperature_mismatch",
            ("R_override", "R_override_temperature_c", "temperature_c"),
            (
                "实测电阻的测量温度与当前导体温度相差 "
                f"{temperature_difference_k:.2f} ℃，超过 V0.10 单点实测允许的 5 ℃。"
            ),
            (
                "The measured-resistance temperature differs from the conductor temperature by "
                f"{temperature_difference_k:.2f} °C, exceeding the V0.10 5 °C single-point window."
            ),
        )
    return issues


def validate_and_convert_system(frequency_mhz: Any, distance_mm: Any) -> ValidationResult:
    """校验系统输入并转换为 Hz、m。"""

    issues: list[ValidationIssue] = []
    display = {"frequency": frequency_mhz, "distance": distance_mm}
    frequency = _require_positive(display, "frequency", "工作频率", "Operating frequency", issues)
    distance = _require_positive(display, "distance", "线圈轴向间距", "Axial coil separation", issues)
    if issues:
        return ValidationResult(issues=issues)
    return ValidationResult(
        si_params={
            "frequency_hz": frequency * MEGAHERTZ_TO_HERTZ,
            "axial_separation_m": distance * MILLIMETRE_TO_METRE,
            "lateral_offset_x_m": 0.0,
            "lateral_offset_y_m": 0.0,
            "tilt_angle_rad": 0.0,
            "compensation_topology": "SS",
        }
    )
