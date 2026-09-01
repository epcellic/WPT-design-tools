"""
文件管理模块 - 处理.mp格式的导入和导出
"""
import json
import math
from typing import Dict, Any


class FileManager:
    """WPT项目文件管理器"""

    # 1.4 将平面主动参数 outer_radius 的定义由导体外缘改为最外匝中心线；
    # 读取 1.3 及更早文件时会显式换算，保持原实体外包络不变。
    FILE_VERSION = "1.4"
    PLANAR_RADIUS_DEFINITION = "outermost_turn_centerline"

    @staticmethod
    def _planar_conductor_width_mm(coil: Dict[str, Any]) -> float:
        """返回旧项目换算半径所需的导体径向宽度。"""
        field = {
            "PCB": "width",
            "铜线": "wire_diameter",
            "铜管": "tube_outer_diameter",
            "利兹线": "bundle_diameter",
        }.get(coil.get("material"))
        value = coil.get(field) if field else None
        if value in (None, ""):
            # 兼容早期铜管把外径写入 wire_diameter，以及更老的通用字段。
            for fallback in (
                "width",
                "tube_outer_diameter",
                "wire_diameter",
                "bundle_diameter",
            ):
                if coil.get(fallback) not in (None, ""):
                    value = coil[fallback]
                    break
        try:
            width_mm = float(value)
        except (TypeError, ValueError):
            width_mm = math.nan
        if not math.isfinite(width_mm) or width_mm <= 0:
            raise ValueError(
                "旧平面线圈项目缺少有效的导体宽度/外径，无法把旧外缘半径安全换算为最外匝中心线半径"
            )
        return width_mm

    @staticmethod
    def _migrate_planar_radius_definition(data: Dict[str, Any]) -> None:
        """就地迁移旧半径定义，并附加只在本次导入中显示的说明。"""
        definition = data.get("planar_radius_definition")
        if definition == FileManager.PLANAR_RADIUS_DEFINITION:
            return
        if definition not in (None, "outer_conductor_edge"):
            raise ValueError(f"不支持的平面半径定义：{definition}")

        notes = []
        for coil_key, coil_name in (("tx_coil", "TX"), ("rx_coil", "RX")):
            coil = data.get(coil_key)
            if not isinstance(coil, dict) or coil.get("coil_type") != "spiral":
                continue

            source = None
            old_value_mm = None
            if coil.get("outer_radius") not in (None, ""):
                source = "outer_radius"
                old_value_mm = float(coil["outer_radius"])
            elif coil.get("d_out") not in (None, ""):
                source = "d_out"
                old_value_mm = float(coil["d_out"])
            else:
                continue

            width_mm = FileManager._planar_conductor_width_mm(coil)
            new_value_mm = (
                old_value_mm - width_mm / 2.0
                if source == "outer_radius"
                else old_value_mm / 2.0 - width_mm / 2.0
            )

            if not math.isfinite(new_value_mm) or new_value_mm <= 0:
                raise ValueError(
                    f"旧 {coil_name} 平面线圈的外尺寸无法换算为有效的最外匝中心线半径"
                )
            coil["outer_radius"] = new_value_mm
            # 旧快照中的 outer_radius_mm 使用旧语义，必须由当前内核重算。
            coil.pop("derived_geometry", None)
            half_width_mm = width_mm / 2.0
            if source == "outer_radius":
                zh = (
                    f"{coil_name}：旧外缘半径 {old_value_mm:.6g} mm 已减去半个导体宽度/外径 "
                    f"{half_width_mm:.6g} mm，换算为最外匝中心线半径 {new_value_mm:.6g} mm；"
                    "实体几何保持不变。"
                )
                en = (
                    f"{coil_name}: the legacy outer-edge radius {old_value_mm:.6g} mm was reduced by "
                    f"half the conductor width/diameter ({half_width_mm:.6g} mm), giving an outermost-turn "
                    f"centerline radius of {new_value_mm:.6g} mm; the physical geometry is preserved."
                )
            else:
                zh = (
                    f"{coil_name}：旧外侧包络直径 {old_value_mm:.6g} mm 已换算为最外匝中心线半径 "
                    f"{new_value_mm:.6g} mm；内侧净空将按当前四项主动约束重新推算。"
                )
                en = (
                    f"{coil_name}: the legacy outer envelope diameter {old_value_mm:.6g} mm was converted "
                    f"to an outermost-turn centerline radius of {new_value_mm:.6g} mm; the inner clearance "
                    "will be re-derived from the current four active constraints."
                )
            notes.append({"zh": zh, "en": en})

        data["planar_radius_definition"] = FileManager.PLANAR_RADIUS_DEFINITION
        if notes:
            data["_migration_notes"] = notes
            data.pop("calculation_snapshot_si", None)

    @staticmethod
    def export_project(tx_params: Dict[str, Any], rx_params: Dict[str, Any],
                      system_params: Dict[str, Any], filepath: str,
                      calculation_si: Dict[str, Any] | None = None) -> bool:
        """
        导出项目到.mp文件

        参数：
        tx_params: TX线圈参数
        rx_params: RX线圈参数
        system_params: 系统参数（频率、间距）
        filepath: 保存路径

        返回：
        bool: 是否成功
        """
        try:
            data = {
                "version": FileManager.FILE_VERSION,
                "planar_radius_definition": FileManager.PLANAR_RADIUS_DEFINITION,
                "tx_coil": tx_params,
                "rx_coil": rx_params,
                "system": system_params,
                "display_units": {
                    "length": "mm",
                    "frequency": "MHz",
                    "temperature": "degC",
                    "resistance": "ohm"
                },
                "calculation_units": "SI"
            }
            if calculation_si is not None:
                data["calculation_snapshot_si"] = calculation_si

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            return True
        except Exception as e:
            print(f"导出失败: {e}")
            return False

    @staticmethod
    def import_project(filepath: str) -> Dict[str, Any]:
        """
        从.mp文件导入项目

        参数：
        filepath: 文件路径

        返回：
        dict: {"tx_coil": {}, "rx_coil": {}, "system": {}}
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 验证版本
            if "version" not in data:
                raise ValueError("无效的项目文件：缺少版本信息")

            # 验证必需字段
            required_keys = ["tx_coil", "rx_coil", "system"]
            for key in required_keys:
                if key not in data:
                    raise ValueError(f"无效的项目文件：缺少 {key} 字段")

            FileManager._migrate_planar_radius_definition(data)

            return data
        except json.JSONDecodeError:
            raise ValueError("文件格式错误：不是有效的JSON格式")
        except Exception as e:
            raise ValueError(f"导入失败: {str(e)}")
