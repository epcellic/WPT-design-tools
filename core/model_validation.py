"""把公开验证结果转换为可直接显示的模型误差说明。

本模块描述 V0.11 当前模型和公开验证点。正式结果始终由当前输入
代入理论模型计算，验证样本不参与计算、拟合或结果修正，也不把样本
范围冒充成任意输入的误差保证。统计来源见
``validation/results/VALIDATION_REPORT.md``。
"""

from __future__ import annotations


VALIDATION_REPORT_PATH = "validation/results/VALIDATION_REPORT.md"


def _is_zh(language: str) -> bool:
    return language != "en"


def _fractional_turn_note(params: dict, language: str) -> str:
    if not params.get("fractional_turns"):
        return ""
    if params.get("conductor_type") == "pcb_trace":
        if _is_zh(language):
            return (
                " 当前为小数匝：3D、导体长度和 M 使用相同实际终止角；PCB 自感仍以连续有效匝数"
                "进入 Mohan 模型。尚无独立小数匝实测样本。"
            )
        return (
            " Fractional turns are active: 3D geometry, conductor length, and M use the same physical end angle; "
            "PCB self-inductance still uses the continuous effective turn count in the Mohan model. No independent "
            "fractional-turn measurement sample is available."
        )
    if _is_zh(language):
        return (
            " 当前为小数匝：3D、导体长度和连续螺旋 L/M 数值模型使用同一个实际终止角；"
            "尚无独立小数匝实测样本，仍需场仿真或样机复核。"
        )
    return (
        " Fractional turns are active: 3D geometry, conductor length, and the continuous-spiral L/M numerical model "
        "use the same physical end angle. No independent fractional-turn measurement sample is available; field "
        "simulation or prototype measurement is still required."
    )


def build_inductance_validation_warning(
    params: dict, coil_id: str, language: str = "zh"
) -> str:
    """按几何和导体类型说明单个线圈自感的已有误差证据。"""
    geometry = params.get("geometry_type")
    conductor = params.get("conductor_type")
    derived = params.get("derived_geometry") or {}
    continuous_geometry = bool(derived) and not derived.get(
        "legacy_explicit_diameters", False
    )

    if geometry == "solenoid_single_layer":
        if _is_zh(language):
            suffix = (
                "该公开基准使用圆导线；当前导体只能把此范围作为几何模型参考。"
                if conductor != "solid_round"
                else ""
            )
            return (
                f"{coil_id} 自感计算：软件将当前输入参数代入 Lorenz/Nagaoka 理论模型；"
                "公开样本不参与计算。外部验证：在 6 组公开螺线管基准中，软件结果"
                "相对 Lorenz+Rosa 导线修正值约偏高 +0.3%～+4.1%，少匝案例更接近上限。"
                "不包含磁芯、附近金属、高频寄生和实际绕制误差。"
                + suffix
            )
        suffix = (
            " The published benchmarks use round wire, so this range is only a geometry-model reference for the current conductor."
            if conductor != "solid_round"
            else ""
        )
        return (
            f"{coil_id} inductance calculation: the current inputs are evaluated by the "
            "Lorenz/Nagaoka theoretical model; published samples are not used in the calculation. "
            "External validation: across six published solenoid benchmarks, the software result "
            "was about +0.3% to +4.1% above the Lorenz+Rosa "
            "wire-corrected values; few-turn cases were nearer the upper end. This excludes "
            "cores, nearby metal, high-frequency parasitics, and winding tolerances."
            + suffix
        )

    if (
        geometry == "planar_circular"
        and continuous_geometry
        and conductor in {"solid_round", "copper_tube", "litz"}
    ):
        if _is_zh(language):
            conductor_note = {
                "solid_round": "圆线按外半径进行表面电流 GMR 正则化。",
                "copper_tube": "铜管只按外包络表面电流处理，管内场分布仍需 FEM/实测复核。",
                "litz": "利兹线只按线束外包络处理，束内电流分布仍需 FEM/实测复核。",
            }[conductor]
            return (
                f"{coil_id} 自感计算：软件对当前连续阿基米德中心线执行 Neumann-GMR 数值积分；"
                "公开样本不参与计算或修正。外部验证：在 6 个可无歧义转换的公开圆形利兹线束几何实测点中，"
                "当前模型偏差约为 -4.2%～+9.8%；样本来自同一论文，不能视为任意尺寸保证。"
                + conductor_note
            ) + _fractional_turn_note(params, language)
        conductor_note = {
            "solid_round": " Round wire is regularized with the outer radius as the surface-current GMR.",
            "copper_tube": " Copper tube uses only its outer surface envelope; internal field distribution still requires FEM or measurement.",
            "litz": " Litz wire uses only the bundle envelope; internal bundle current distribution still requires FEM or measurement.",
        }[conductor]
        return (
            f"{coil_id} inductance calculation: the current continuous Archimedean centerline is evaluated by "
            "Neumann-GMR numerical integration; published samples do not alter the calculation. Across six unambiguous "
            "published measured circular litz-bundle geometries, the current model error spans about -4.2% to +9.8%. "
            "All samples come from one paper and are not a guaranteed bound for arbitrary geometry."
            + conductor_note
        ) + _fractional_turn_note(params, language)

    if geometry == "planar_circular" and conductor == "solid_round":
        if _is_zh(language):
            return (
                f"{coil_id} 自感计算：软件将当前输入参数代入 Mohan 平面圆线圈理论模型；"
                "下述样本不参与计算。外部验证：软件结果在现有 3 个公开圆线 WPT 参考点中的偏差约为 "
                "-8.6%～+5.4%（正值表示软件偏高）。样本很少，此区间不是当前尺寸的误差保证；"
                "仍未计入真实连续螺旋、有限截面、附近材料和高频寄生。"
            ) + _fractional_turn_note(params, language)
        return (
            f"{coil_id} inductance calculation: the current inputs are evaluated by the Mohan "
            "planar-circular-coil theoretical model; the samples below are not used in the calculation. "
            "External validation: software errors at the three available published round-wire "
            "WPT reference points span about -8.6% to +5.4% (positive means the software is high). "
            "The sample is small, so this is not a guaranteed bound for the current "
            "geometry; continuous-spiral, finite-section, nearby-material, and parasitic effects remain omitted."
        ) + _fractional_turn_note(params, language)

    if geometry == "planar_circular" and conductor in {"copper_tube", "litz"}:
        conductor_zh = "铜管" if conductor == "copper_tube" else "利兹线"
        conductor_en = "copper-tube" if conductor == "copper_tube" else "litz-wire"
        if _is_zh(language):
            return (
                f"{coil_id} 自感计算：软件将当前输入参数代入 Mohan 平面圆线圈理论模型；"
                "验证样本不参与计算。外部验证限制：只有圆线平面 WPT 的 3 个公开参考点"
                "（-8.6%～+5.4%），"
                f"尚无同类{conductor_zh}样本，因此该范围只能参考，当前输入的实际误差未知。"
            ) + _fractional_turn_note(params, language)
        return (
            f"{coil_id} inductance calculation: the current inputs are evaluated by the Mohan "
            "planar-circular-coil theoretical model; validation samples are not used in the calculation. "
            "External-validation limit: only three round-wire planar WPT reference "
            f"points are available (-8.6% to +5.4%); no comparable {conductor_en} sample is "
            "available, so the range is indicative only and the actual error is unknown."
        ) + _fractional_turn_note(params, language)

    if geometry == "planar_circular" and conductor == "pcb_trace":
        if _is_zh(language):
            return (
                f"{coil_id} 自感计算：软件将当前输入参数代入 Mohan 平面圆线圈理论模型；"
                "验证数据不参与计算。外部验证限制：当前没有相同尺寸 PCB WPT 线圈的独立实测误差统计；"
                "Mohan 原论文主要验证片上平面线圈，因此这里不提供无依据的百分比承诺，需用场仿真或实测复核。"
            ) + _fractional_turn_note(params, language)
        return (
            f"{coil_id} inductance calculation: the current inputs are evaluated by the Mohan "
            "planar-circular-coil theoretical model; validation data are not used in the calculation. "
            "External-validation limit: no independent error statistics are available "
            "for a comparable PCB WPT coil. Mohan's original validation mainly covered on-chip "
            "spirals, so no unsupported percentage is claimed here; use field simulation or measurement."
        ) + _fractional_turn_note(params, language)

    if _is_zh(language):
        return (
            f"{coil_id} 自感计算：结果由当前输入参数和理论模型直接计算；验证样本不参与计算。"
            "外部验证限制：当前几何或导体没有同类公开验证样本，实际误差未知。"
        )
    return (
        f"{coil_id} inductance calculation: the result is calculated directly from the current inputs "
        "and theoretical model; validation samples are not used in the calculation. "
        "External-validation limit: no comparable published sample is available, so the actual error is unknown."
    )


def build_resistance_validation_warning(
    params: dict,
    coil_id: str,
    language: str = "zh",
    runtime: dict | None = None,
) -> str:
    """说明交流电阻及其下游结果尚无可信误差百分比。"""
    measured = params.get("measured_resistance_ohm") is not None
    conductor = params.get("conductor_type")
    if measured:
        details = (runtime or {}).get("resistance_details", {})
        model_value = details.get("estimated_r_ac_ohm")
        comparison_zh = (
            f" 同一输入下 V0.10 损耗模型估算为 {model_value:.6g} Ω，供比较但不覆盖实测值。"
            if model_value is not None else ""
        )
        comparison_en = (
            f" The V0.10 loss model estimates {model_value:.6g} Ω for the same inputs; this is retained for comparison and does not override the measurement."
            if model_value is not None else ""
        )
        if _is_zh(language):
            return (
                f"{coil_id} 电阻/Q 计算：R 采用用户输入的校准单点实测值，Q 再由公式计算。"
                "V0.10 已校验测量频率与工作频率相差不超过 1%、测量温度与导体温度相差不超过 5 ℃；"
                "夹具去嵌和仪器校准仍需用户自行保证。"
                + comparison_zh
            )
        return (
            f"{coil_id} resistance/Q calculation: R uses the calibrated single-point measurement, "
            "and Q is then calculated by formula. V0.10 has checked that measurement frequency is within "
            "1% of the operating point and measurement temperature is within 5 °C of conductor temperature; "
            "fixture de-embedding and instrument calibration remain the user's responsibility."
            + comparison_en
        )

    details = (runtime or {}).get("resistance_details", {})
    model_note_zh = {
        "pcb_trace": "PCB 已按矩形趋肤面积计算，但邻近项仍是等铜面积圆柱近似",
        "solid_round": "圆线已改用 Bessel 趋肤解和逐匝磁场邻近项，但紧密绕组的截面非均匀场尚未迭代求解",
        "copper_tube": "铜管只给出外表面趋肤损耗下界，尚未计入邻近效应",
        "litz": "利兹线只给出绞合长度和单股趋肤损耗下界，尚未计入束内/股间邻近效应",
    }.get(conductor, "当前交流电阻模型仍是工程估算")
    model_note_en = {
        "pcb_trace": "PCB skin loss uses a rectangular surface area, but proximity loss still uses an equal-copper-area round-wire approximation",
        "solid_round": "round wire now uses the Bessel skin solution and turn-by-turn field proximity loss, but nonuniform cross-section fields in tight windings are not iterated",
        "copper_tube": "the tube result is an outer-surface skin-loss lower bound and omits proximity effect",
        "litz": "the litz result is a twist-length and strand-skin lower bound and omits bundle/strand proximity effects",
    }.get(conductor, "the current AC-resistance model remains an engineering estimate")
    if _is_zh(language):
        return (
            f"{coil_id} 电阻/Q 计算：R 由当前输入参数代入交流电阻模型计算，Q 再由公式计算；"
            f"验证样本不参与计算。外部验证限制：{model_note_zh}；目前没有成体系实测误差统计，"
            "所以 R 和 Q 暂无可靠百分比，效率与最佳负载也继承此不确定性。"
        )
    return (
        f"{coil_id} resistance/Q calculation: R is evaluated from the current inputs by the AC-resistance "
        "model, and Q is then calculated by formula; validation samples are not used in the calculation. "
        f"External-validation limit: {model_note_en}; no systematic measurement error "
        "statistics are available, so R and Q have no reliable percentage bound, and efficiency "
        "and optimum load inherit this uncertainty."
    )


def build_srf_warning(
    params: dict,
    coil_id: str,
    language: str = "zh",
    runtime: dict | None = None,
) -> str:
    """说明几何 L / 集总 RL / 链路公式相对实测 SRF 的有效性。"""
    srf = (runtime or {}).get("srf", {})
    status = srf.get("status", "UNKNOWN")
    ratio = srf.get("frequency_ratio")
    if status == "VALID":
        return ""
    if status == "WARNING" and ratio is not None:
        if _is_zh(language):
            return (
                f"{coil_id} 自谐振检查：工作频率为实测 SRF 的 {ratio * 100:.1f}%，处于 20%～50% 警告区。"
                "几何 L 和串联 RL 仍可作趋势参考，但寄生电容开始影响 Q 与链路结果。"
            )
        return (
            f"{coil_id} self-resonance check: operating frequency is {ratio * 100:.1f}% of measured SRF, "
            "inside the 20%-50% warning band. Geometric L and the series RL model remain trend references, "
            "but parasitic capacitance is beginning to affect Q and link results."
        )
    if status == "REJECT_LINK" and ratio is not None:
        if _is_zh(language):
            return (
                f"{coil_id} 自谐振检查：工作频率为实测 SRF 的 {ratio * 100:.1f}%，已达到 50% 拒绝区；"
                "V0.10 不输出该工作点的集总 Q、理论效率和最佳负载。"
            )
        return (
            f"{coil_id} self-resonance check: operating frequency is {ratio * 100:.1f}% of measured SRF, "
            "at or above the 50% rejection boundary. V0.10 suppresses lumped Q, theoretical efficiency, "
            "and optimum load at this operating point."
        )
    if _is_zh(language):
        return (
            f"{coil_id} 未输入实测自谐振频率；软件无法确认当前工作频率是否远低于 SRF。"
            "L/Q/效率仍按集总模型计算，但频率有效性未知。"
        )
    return (
        f"No measured SRF is entered for {coil_id}; the software cannot confirm that operating frequency "
        "is far below self resonance. L/Q/efficiency are still evaluated with the lumped model, but frequency validity is unknown."
    )


def build_link_validation_warning(
    tx_params: dict, rx_params: dict, language: str = "zh"
) -> str:
    """按 TX/RX 几何组合说明 M/k 的验证范围。"""
    tx_geometry = tx_params.get("geometry_type")
    rx_geometry = rx_params.get("geometry_type")
    both_planar = tx_geometry == rx_geometry == "planar_circular"
    both_round_wire = (
        tx_params.get("conductor_type") == "solid_round"
        and rx_params.get("conductor_type") == "solid_round"
    )
    has_fractional_turns = bool(
        tx_params.get("fractional_turns") or rx_params.get("fractional_turns")
    )
    tx_derived = tx_params.get("derived_geometry") or {}
    rx_derived = rx_params.get("derived_geometry") or {}
    both_continuous = (
        both_planar
        and bool(tx_derived)
        and bool(rx_derived)
        and not tx_derived.get("legacy_explicit_diameters", False)
        and not rx_derived.get("legacy_explicit_diameters", False)
    )
    fractional_link_note = ""
    if has_fractional_turns:
        if both_continuous:
            fractional_link_note = (
                " 小数匝会直接改变连续积分路径的终点角度；目前尚无独立小数匝实测样本。"
                if _is_zh(language)
                else " Fractional turns directly change the endpoint angle of the continuous integration path; no independent fractional-turn measurement is available yet."
            )
        else:
            fractional_link_note = (
                " 小数匝在旧圆环兼容模型中按外侧部分圆弧权重累加，该近似尚无独立样本验证。"
                if _is_zh(language)
                else " In the legacy loop-compatible model, a fractional turn is accumulated as a weighted partial outer arc; this approximation has no independent validation sample."
            )
    if both_continuous:
        if _is_zh(language):
            return (
                "M/k 计算：软件直接对当前 TX/RX 连续阿基米德中心线执行 Neumann 双重积分，"
                "再由 k=M/√(L₁L₂) 计算耦合系数；公开样本不参与计算。外部验证：8 个公开同轴"
                "连续螺旋 FEM 点中，M 偏差约为 +1.1%～+3.4%；目前仍缺少不同尺寸 TX/RX、"
                "小数匝和近距离有限截面的系统实测集。"
                + fractional_link_note
            )
        return (
            "M/k calculation: the current TX/RX continuous Archimedean centerlines are evaluated directly by "
            "the Neumann double integral, then k=M/sqrt(L1*L2); published samples do not alter the calculation. "
            "Across eight published coaxial continuous-spiral FEM points, M error spans about +1.1% to +3.4%. "
            "Systematic measurements for unequal TX/RX sizes, fractional turns, and close finite sections remain unavailable."
            + fractional_link_note
        )

    if both_planar:
        if _is_zh(language):
            material_note = (
                "当前材料并非两端都为圆线，因此这些数值只能作为风险参考。"
                if not both_round_wire
                else ""
            )
            return (
                "M/k 计算：软件根据当前 TX/RX 输入，使用逐匝同轴圆环电磁模型计算 M，"
                "再由公式计算 k；下述样本不参与计算。外部验证（按绝对值）："
                "在两个公开同轴平面—平面参考中，软件的 M 约偏高 "
                "+9.1%（COMSOL）和 +21.2%（实测），k 约偏高 +3.6% 和 +17.2%。"
                "目前只覆盖 100 mm、150 mm 两个间距，不能外推为通用修正系数。"
                + material_note
                + fractional_link_note
            )
        material_note = (
            " The current conductors are not both round wire, so these figures are risk indicators only."
            if not both_round_wire
            else ""
        )
        return (
            "M/k calculation: M is evaluated from the current TX/RX inputs by the turn-by-turn coaxial-loop "
            "electromagnetic model, and k is then calculated by formula; the samples below are not used in "
            "the calculation. External validation (magnitudes): in two published coaxial planar-to-planar "
            "references, the software M was about +9.1% high versus COMSOL and +21.2% high versus measurement; k was about "
            "+3.6% and +17.2% high. Only 100 mm and 150 mm gaps are covered, so these values must "
            "not be used as a universal correction factor."
            + material_note
            + fractional_link_note
        )

    geometry_name_zh = (
        "平面—螺线管"
        if {tx_geometry, rx_geometry} == {"planar_circular", "solenoid_single_layer"}
        else "螺线管—螺线管"
    )
    geometry_name_en = (
        "planar-to-solenoid"
        if {tx_geometry, rx_geometry} == {"planar_circular", "solenoid_single_layer"}
        else "solenoid-to-solenoid"
    )
    if _is_zh(language):
        return (
            "M/k 计算：软件根据当前 TX/RX 输入，使用逐匝同轴圆环电磁模型计算 M，"
            f"再由公式计算 k；验证样本不参与计算。外部验证限制：当前没有同类{geometry_name_zh}"
            "完整线圈的公开实测样本；"
            "细丝圆环内核虽与独立 Neumann 积分一致，但有限截面和真实绕制带来的工程误差仍未知。"
        ) + fractional_link_note
    return (
        "M/k calculation: M is evaluated from the current TX/RX inputs by the turn-by-turn coaxial-loop "
        "electromagnetic model, and k is then calculated by formula; validation samples are not used in "
        f"the calculation. External-validation limit: no comparable published measurement is available for a complete "
        f"{geometry_name_en} pair. The filament-loop kernel agrees with independent Neumann "
        "integration, but finite-section and real-winding engineering errors remain unknown."
    ) + fractional_link_note


def build_efficiency_validation_warning(language: str = "zh") -> str:
    if _is_zh(language):
        return (
            "效率/最佳负载计算：软件把当前 L、R、M 和频率代入 SS 补偿链路公式；验证样本不参与计算。"
            "外部验证限制：尚无完整 SS 功率级的实测误差百分比；当前效率是线圈链路理论上限，"
            "不含逆变器、补偿电容 ESR、整流器、DC/DC、频率分裂和寄生损耗，实际整机效率通常更低。"
        )
    return (
        "Efficiency/optimum-load calculation: the current L, R, M, and frequency are evaluated by the "
        "SS compensated-link formulas; validation samples are not used in the calculation. "
        "External-validation limit: no measured percentage is available for a complete "
        "SS power stage. The displayed efficiency is a theoretical coil-link upper bound and omits "
        "inverter, capacitor ESR, rectifier, DC/DC, frequency-splitting, and parasitic losses; actual system efficiency is normally lower."
    )


def build_error_definition_warning(language: str = "zh") -> str:
    if _is_zh(language):
        return (
            f"误差口径：误差=(软件结果-参考结果)/参考结果，正值表示软件偏高；"
            "验证样本只用于评估偏差，不参与计算、拟合或结果修正；"
            f"样本、尺寸假设和来源见 {VALIDATION_REPORT_PATH}。"
        )
    return (
        "Error convention: error=(software-reference)/reference; positive means the software is high. "
        "Validation samples are used only to assess error; they do not participate in calculation, "
        "fitting, or result correction. "
        f"Samples, geometry assumptions, and sources are documented in {VALIDATION_REPORT_PATH}."
    )


def _unique_warnings(*warnings: str) -> list[str]:
    """按原顺序去除空文本和重复说明。"""
    return list(dict.fromkeys(text.strip() for text in warnings if text and text.strip()))


def build_result_validation_warnings(
    tx_params: dict,
    rx_params: dict,
    language: str = "zh",
    *,
    tx_runtime: dict | None = None,
    rx_runtime: dict | None = None,
) -> dict[str, list[str]]:
    """把验证说明映射到具体结果键，供结果行的黄色警告按钮使用。

    下游量会继承其实际输入量的不确定性。例如 Q 继承 L 与 R，理想效率和
    最佳负载继承 TX/RX 电阻以及 M/k 链路模型。没有说明的结果键不会出现在
    返回字典中，GUI 因而不会显示黄色按钮。
    """
    tx_inductance = build_inductance_validation_warning(tx_params, "TX", language)
    tx_resistance = build_resistance_validation_warning(
        tx_params, "TX", language, tx_runtime
    )
    rx_inductance = build_inductance_validation_warning(rx_params, "RX", language)
    rx_resistance = build_resistance_validation_warning(
        rx_params, "RX", language, rx_runtime
    )
    tx_srf = build_srf_warning(tx_params, "TX", language, tx_runtime)
    rx_srf = build_srf_warning(rx_params, "RX", language, rx_runtime)
    link = build_link_validation_warning(tx_params, rx_params, language)
    efficiency = build_efficiency_validation_warning(language)
    error_definition = build_error_definition_warning(language)

    result_warnings = {
        "L1": _unique_warnings(tx_inductance, tx_srf, error_definition),
        "R1": _unique_warnings(tx_resistance),
        "Q1": _unique_warnings(tx_inductance, tx_resistance, tx_srf, error_definition),
        "L2": _unique_warnings(rx_inductance, rx_srf, error_definition),
        "R2": _unique_warnings(rx_resistance),
        "Q2": _unique_warnings(rx_inductance, rx_resistance, rx_srf, error_definition),
        "M": _unique_warnings(link, error_definition),
        "k": _unique_warnings(link, error_definition),
        "eta_max": _unique_warnings(
            tx_resistance,
            rx_resistance,
            link,
            efficiency,
            tx_srf,
            rx_srf,
            error_definition,
        ),
        "R_opt": _unique_warnings(
            tx_resistance,
            rx_resistance,
            link,
            efficiency,
            tx_srf,
            rx_srf,
            error_definition,
        ),
    }
    return {key: items for key, items in result_warnings.items() if items}
