"""
多语言支持模块
"""

from version import APP_VERSION

class Language:
    """语言配置类"""

    # 当前语言
    current = "zh"  # "zh" 或 "en"

    # 文本字典
    TEXTS = {
        "zh": {
            # 应用
            "app_name": "WPT线圈设计工具",
            "version": APP_VERSION,

            # 菜单栏
            "menu_file": "文件",
            "menu_view": "视图",
            "menu_tools": "工具",
            "menu_settings": "设置",
            "menu_formula": "公式",
            "menu_language": "语言",
            "menu_appearance": "外观",
            "menu_new": "新建",
            "menu_import": "导入",
            "menu_export": "导出",
            "menu_export_project": "导出项目 (.mp)",
            "menu_export_3d": "导出3D线圈",
            "menu_exit": "退出",

            # 文件菜单
            "file_new": "新建",
            "file_open": "打开",
            "file_save": "保存",
            "file_save_as": "另存为",
            "file_export": "导出",
            "file_exit": "退出",

            # 视图菜单
            "view_reset_camera": "重置相机",
            "view_top": "俯视图",
            "view_bottom": "仰视图",
            "view_front": "前视图",
            "view_back": "后视图",
            "view_left": "左视图",
            "view_right": "右视图",
            "view_isometric": "等轴测图",

            # 工具菜单
            "tools_calculate": "计算",
            "tools_optimize": "优化",
            "tools_compare": "对比",

            # 设置菜单
            "settings_language": "语言",
            "settings_chinese": "中文",
            "settings_english": "English",
            "theme_dark": "深色",
            "theme_light": "浅色",
            "theme_system": "跟随系统",
            "settings_preferences": "偏好设置",

            # TX/RX面板
            "tx_coil": "TX线圈参数",
            "rx_coil": "RX线圈参数",
            "sync_rx_parameters": "同步RX参数",
            "sync_tx_parameters": "同步TX参数",
            "sync_rx_parameters_tooltip": "将RX设计参数复制到当前TX；保留TX实测数据",
            "sync_tx_parameters_tooltip": "将TX设计参数复制到当前RX；保留RX实测数据",
            "coil_type": "线圈形式",
            "coil_material": "线圈材料",
            "coil_params": "输入参数",
            "confidence_resistance": "实测数据（可选）",
            "more_measurement_params": "更多实测参数",
            "view_derived_params": "查看推算参数",
            "preview_3d": "3D预览",
            "pair_preview_3d": "TX / RX 线圈空间关系 3D预览",
            "pair_preview_assumption": "当前计算模型：TX/RX 同轴、平行、正对",
            "preview_pair": "双线圈",
            "preview_tx_only": "仅 TX",
            "preview_rx_only": "仅 RX",
            "preview_show_annotations": "显示标注",
            "preview_show_coordinates": "显示坐标系",
            "tx_preview_label": "TX 发送线圈",
            "rx_preview_label": "RX 接收线圈",
            "axial_distance_label": "轴向间距 d = {distance:.1f} mm",
            "preview_invalid_geometry": "当前输入无法生成双线圈预览",

            # 线圈类型
            "spiral": "螺旋线",
            "solenoid": "螺线管",

            # 材料
            "material_pcb": "PCB",
            "material_wire": "铜线",
            "material_tube": "铜管",
            "material_litz": "利兹线",

            # 参数名称
            "outer_diameter": "外侧包络直径",
            "outer_radius": "最外匝中心线半径",
            "inner_clear_radius": "内侧净空半径",
            "inner_diameter": "内侧净空直径",
            "average_diameter": "平均直径",
            "center_pitch": "相邻中心节距",
            "fill_ratio": "填充率",
            "derived_conductor_length": "线圈导体长度",
            # VTK 三维标签不可靠支持中文字体，使用不会缺字的工程短标签。
            "annotation_outer_radius": "R_center = {value:.3f} mm",
            "annotation_turns": "N_turns = {value}",
            "annotation_conductor_width": "b_width = {value:.3f} mm",
            "annotation_edge_spacing": "s_gap = {value:.3f} mm",
            "turns": "匝数",
            "trace_width": "线宽",
            "trace_spacing": "边缘净间距",
            "copper_thickness": "铜厚",
            "wire_diameter": "裸铜线直径",
            "tube_outer_diameter": "铜管外径",
            "tube_wall_thickness": "铜管壁厚",
            "bundle_diameter": "利兹线束外径",
            "twist_pitch": "利兹线绞距",
            "length_factor": "绞合长度系数",
            "strand_count": "股数",
            "strand_diameter": "单股裸铜直径",
            "coil_diameter": "导体中心线直径",
            "coil_length": "绕组轴向包络长度",
            "axial_pitch": "轴向中心节距",
            "temperature": "导体温度",
            "lead_length": "两端引线总长度",
            "winding_direction": "绕向",
            "winding_clockwise": "顺时针",
            "winding_counterclockwise": "逆时针",
            "override_resistance": "实测交流电阻",
            "override_frequency": "电阻测量频率",
            "override_temperature": "电阻测量温度",
            "measured_srf": "实测自谐振频率",
            "validation_issues": "输入参数冲突",
            "fix_issues_before_calculation": "请先修正标红的输入参数，再执行计算。",

            # 单位
            "unit_mm": "mm",
            "unit_turns": "匝",
            "unit_strands": "股",
            "unit_ohm": "Ω",
            "unit_uh": "μH",
            "unit_mhz": "MHz",
            "unit_celsius": "℃",
            "unit_dimensionless": "—",

            # 系统参数
            "system_params": "系统参数与计算结果",
            "working_frequency": "工作频率",
            "frequency_select": "频率选择",
            "custom_frequency": "自定义频率",
            "coil_distance": "线圈间距",
            "distance": "间距",
            "common_freq": "常用频率:",
            "select_common_freq": "-- 选择常用频率 --",
            "freq_placeholder": "输入工作频率",
            "auto_update": "自动更新:",

            # 计算结果
            "tx_results": "TX线圈计算结果",
            "rx_results": "RX线圈计算结果",
            "system_results": "系统参数计算结果",
            "inductance": "电感",
            "resistance": "内阻",
            "quality_factor": "品质因数",
            "mutual_inductance": "互感",
            "coupling_coefficient": "耦合系数",
            "max_efficiency": "最大效率",
            "optimal_load": "最优负载",
            # 结果标签（带下标）
            "tx_inductance": "TX电感 (L₁)",
            "tx_resistance": "TX交流电阻 (R₁)",
            "tx_quality": "TX品质因数 (Q₁)",
            "rx_inductance": "RX电感 (L₂)",
            "rx_resistance": "RX交流电阻 (R₂)",
            "rx_quality": "RX品质因数 (Q₂)",
            "mutual_inductance_m": "互感 (M)",
            "coupling_k": "耦合系数 (k)",
            "max_eff_eta": "理论最大线圈链路效率 (η)",
            "optimal_load_r": "最佳效率负载 (R_load)",
            "result_info_tooltip": "查看固定公式与参数说明",
            "result_warning_tooltip": "查看当前结果的误差与可信度说明",
            "result_warning_title": "误差与可信度说明",
            "result_details": "详情",
            "result_details_tooltip": "查看当前电阻采用值、模型分项和实测对比",
            "resistance_details_title": "电阻详细分析",
            "source_measured": "实测",
            "source_model": "模型·{level}",
            "source_lower_bound": "损耗下界",
            "sanity_warning_prefix": "当前数值提示",
            "sanity_q_too_high": "当前Q值异常偏高，请检查材料模型或导线参数",
            "sanity_q_low": "当前线圈品质因数较低",
            "sanity_k_limit": "耦合系数接近理论极限，请确认线圈间距",
            "sanity_efficiency_limit": "此效率为线圈到线圈的理论最大值，未包含功率器件、补偿网络及其他整机损耗，实际效率通常更低",

            # 按钮
            "btn_calculate": "计算",
            "btn_reset": "重置",
            "btn_ok": "确定",
            "btn_cancel": "取消",

            # 提示信息
            "info_title": "参数说明",
            "info_name": "名称",
            "info_unit": "单位",
            "info_description": "说明",
            "info_formula": "计算公式",
            "confirm_new_design": "确定要新建设计吗？这将清除所有当前输入。",
            "import_success": "导入成功！",
            "import_error": "导入失败",
            "project_migration_notice": "旧项目几何已按新的中心线半径定义换算：",
            "export_success": "导出成功！",
            "export_error": "导出失败",
            "export_3d_title": "导出3D线圈",
            "export_3d_which": "选择要导出的线圈",
            "export_3d_tx": "仅TX线圈",
            "export_3d_rx": "仅RX线圈",
            "export_3d_both": "TX+RX（含间距）",
            "export_3d_success": "3D模型导出成功！",
            "export_3d_error": "3D模型导出失败",
            "export_3d_no_mesh": "当前线圈参数无效，无法生成3D模型",

            # 占位符
            "placeholder_input": "输入",
            "placeholder_resistance": "输入同频率、同温度下的实测值",
            "placeholder_measurement_frequency": "留空则采用填写电阻时的工作频率",
            "placeholder_measurement_temperature": "留空则采用填写电阻时的导体温度",
            "placeholder_measured_srf": "阻抗扫频得到；未知可留空",
        },

        "en": {
            # Application
            "app_name": "WPT Coil Design Tool",
            "version": APP_VERSION,

            # Menu bar
            "menu_file": "File",
            "menu_view": "View",
            "menu_tools": "Tools",
            "menu_settings": "Settings",
            "menu_formula": "Formula",
            "menu_language": "Language",
            "menu_appearance": "Appearance",
            "menu_new": "New",
            "menu_import": "Import",
            "menu_export": "Export",
            "menu_export_project": "Export Project (.mp)",
            "menu_export_3d": "Export 3D Coil",
            "menu_exit": "Exit",

            # File menu
            "file_new": "New",
            "file_open": "Open",
            "file_save": "Save",
            "file_save_as": "Save As",
            "file_export": "Export",
            "file_exit": "Exit",

            # View menu
            "view_reset_camera": "Reset Camera",
            "view_top": "Top View",
            "view_bottom": "Bottom View",
            "view_front": "Front View",
            "view_back": "Back View",
            "view_left": "Left View",
            "view_right": "Right View",
            "view_isometric": "Isometric View",

            # Tools menu
            "tools_calculate": "Calculate",
            "tools_optimize": "Optimize",
            "tools_compare": "Compare",

            # Settings menu
            "settings_language": "Language",
            "settings_chinese": "中文",
            "settings_english": "English",
            "theme_dark": "Dark",
            "theme_light": "Light",
            "theme_system": "Follow System",
            "settings_preferences": "Preferences",

            # TX/RX panels
            "tx_coil": "TX Coil Parameters",
            "rx_coil": "RX Coil Parameters",
            "sync_rx_parameters": "Sync RX Parameters",
            "sync_tx_parameters": "Sync TX Parameters",
            "sync_rx_parameters_tooltip": "Copy RX design parameters to the current TX while preserving TX measurements",
            "sync_tx_parameters_tooltip": "Copy TX design parameters to the current RX while preserving RX measurements",
            "coil_type": "Coil Type",
            "coil_material": "Coil Material",
            "coil_params": "Input Parameters",
            "confidence_resistance": "Measured Data (Optional)",
            "more_measurement_params": "More Measurement Parameters",
            "view_derived_params": "View Derived Parameters",
            "preview_3d": "3D Preview",
            "pair_preview_3d": "TX / RX Spatial 3D Preview",
            "pair_preview_assumption": "Current model: coaxial, parallel and face-to-face TX/RX coils",
            "preview_pair": "Both Coils",
            "preview_tx_only": "TX Only",
            "preview_rx_only": "RX Only",
            "preview_show_annotations": "Show annotations",
            "preview_show_coordinates": "Show coordinates",
            "tx_preview_label": "TX Coil",
            "rx_preview_label": "RX Coil",
            "axial_distance_label": "Axial distance d = {distance:.1f} mm",
            "preview_invalid_geometry": "The current inputs cannot produce a paired-coil preview",

            # Coil types
            "spiral": "Spiral",
            "solenoid": "Solenoid",

            # Materials
            "material_pcb": "PCB",
            "material_wire": "Copper Wire",
            "material_tube": "Copper Tube",
            "material_litz": "Litz Wire",

            # Parameter names
            "outer_diameter": "Outer Envelope Diameter",
            "outer_radius": "Outermost-turn Centerline Radius",
            "inner_clear_radius": "Inner Clear Radius",
            "inner_diameter": "Inner Clear Diameter",
            "average_diameter": "Average Diameter",
            "center_pitch": "Center-to-center Pitch",
            "fill_ratio": "Fill Ratio",
            "derived_conductor_length": "Coil Conductor Length",
            "annotation_outer_radius": "R_center = {value:.3f} mm",
            "annotation_turns": "N_turns = {value}",
            "annotation_conductor_width": "b_width = {value:.3f} mm",
            "annotation_edge_spacing": "s_gap = {value:.3f} mm",
            "turns": "Turns",
            "trace_width": "Trace Width",
            "trace_spacing": "Edge-to-edge Spacing",
            "copper_thickness": "Copper Thickness",
            "wire_diameter": "Bare Copper Diameter",
            "tube_outer_diameter": "Tube Outer Diameter",
            "tube_wall_thickness": "Tube Wall Thickness",
            "bundle_diameter": "Litz Bundle Diameter",
            "twist_pitch": "Litz Twist Pitch",
            "length_factor": "Twist Length Factor",
            "strand_count": "Strand Count",
            "strand_diameter": "Bare Strand Diameter",
            "coil_diameter": "Conductor Center-line Diameter",
            "coil_length": "Winding Axial Envelope Length",
            "axial_pitch": "Axial Center Pitch",
            "temperature": "Conductor Temperature",
            "lead_length": "Total Lead Length",
            "winding_direction": "Winding Direction",
            "winding_clockwise": "Clockwise",
            "winding_counterclockwise": "Counter-clockwise",
            "override_resistance": "Measured AC Resistance",
            "override_frequency": "Resistance Test Frequency",
            "override_temperature": "Resistance Test Temperature",
            "measured_srf": "Measured Self-Resonant Frequency",
            "validation_issues": "Input Parameter Conflicts",
            "fix_issues_before_calculation": "Fix the red-highlighted parameters before calculating.",

            # Units
            "unit_mm": "mm",
            "unit_turns": "turns",
            "unit_strands": "strands",
            "unit_ohm": "Ω",
            "unit_uh": "μH",
            "unit_mhz": "MHz",
            "unit_celsius": "°C",
            "unit_dimensionless": "—",

            # System parameters
            "system_params": "System Parameters & Results",
            "working_frequency": "Working Frequency",
            "frequency_select": "Frequency Selection",
            "custom_frequency": "Custom Frequency",
            "coil_distance": "Coil Distance",
            "distance": "Distance",
            "common_freq": "Common Frequencies:",
            "select_common_freq": "-- Select Common Frequency --",
            "freq_placeholder": "Enter working frequency",
            "auto_update": "Auto Update:",

            # Calculation results
            "tx_results": "TX Coil Results",
            "rx_results": "RX Coil Results",
            "system_results": "System Results",
            "inductance": "Inductance",
            "resistance": "Resistance",
            "quality_factor": "Quality Factor",
            "mutual_inductance": "Mutual Inductance",
            "coupling_coefficient": "Coupling Coefficient",
            "max_efficiency": "Max Efficiency",
            "optimal_load": "Optimal Load",
            # Result labels (with subscripts)
            "tx_inductance": "TX Inductance (L₁)",
            "tx_resistance": "TX AC Resistance (R₁)",
            "tx_quality": "TX Quality Factor (Q₁)",
            "rx_inductance": "RX Inductance (L₂)",
            "rx_resistance": "RX AC Resistance (R₂)",
            "rx_quality": "RX Quality Factor (Q₂)",
            "mutual_inductance_m": "Mutual Inductance (M)",
            "coupling_k": "Coupling Coefficient (k)",
            "max_eff_eta": "Theoretical Maximum Coil-Link Efficiency (η)",
            "optimal_load_r": "Maximum-Efficiency Load (R_load)",
            "result_info_tooltip": "View fixed formula and parameter information",
            "result_warning_tooltip": "View error and confidence notes for this result",
            "result_warning_title": "Error and Confidence Notes",
            "result_details": "Details",
            "result_details_tooltip": "View the resistance used, model breakdown and measurement comparison",
            "resistance_details_title": "Resistance Details",
            "source_measured": "Measured",
            "source_model": "Model · {level}",
            "source_lower_bound": "Loss lower bound",
            "sanity_warning_prefix": "Current-value note",
            "sanity_q_too_high": "The current Q is unusually high; check the material model and conductor inputs",
            "sanity_q_low": "The current coil quality factor is low",
            "sanity_k_limit": "The coupling coefficient is near its theoretical limit; check the coil spacing",
            "sanity_efficiency_limit": "This is a theoretical coil-to-coil maximum and omits power-device, compensation-network, and other system losses; actual efficiency is normally lower",

            # Buttons
            "btn_calculate": "Calculate",
            "btn_reset": "Reset",
            "btn_ok": "OK",
            "btn_cancel": "Cancel",

            # Info messages
            "info_title": "Parameter Info",
            "info_name": "Name",
            "info_unit": "Unit",
            "info_description": "Description",
            "info_formula": "Formula",
            "confirm_new_design": "Are you sure you want to create a new design? This will clear all current inputs.",
            "import_success": "Import successful!",
            "import_error": "Import failed",
            "project_migration_notice": "Legacy geometry was converted to the new centerline-radius definition:",
            "export_success": "Export successful!",
            "export_error": "Export failed",
            "export_3d_title": "Export 3D Coil",
            "export_3d_which": "Select coil(s) to export",
            "export_3d_tx": "TX coil only",
            "export_3d_rx": "RX coil only",
            "export_3d_both": "TX+RX (with spacing)",
            "export_3d_success": "3D model exported successfully!",
            "export_3d_error": "3D model export failed",
            "export_3d_no_mesh": "Current coil parameters are invalid, cannot generate 3D model",

            # Placeholders
            "placeholder_input": "Input",
            "placeholder_resistance": "Measured at the same frequency and temperature",
            "placeholder_measurement_frequency": "Defaults to working frequency when resistance is entered",
            "placeholder_measurement_temperature": "Defaults to conductor temperature when resistance is entered",
            "placeholder_measured_srf": "From an impedance sweep; leave blank if unknown",
        }
    }

    @classmethod
    def get(cls, key: str) -> str:
        """
        获取当前语言的文本

        参数：
            key: 文本键名

        返回：
            对应的文本，如果键不存在则返回键名本身
        """
        try:
            return cls.TEXTS[cls.current][key]
        except KeyError:
            return key

    @classmethod
    def set_language(cls, lang: str):
        """
        设置语言

        参数：
            lang: "zh" 或 "en"
        """
        if lang in cls.TEXTS:
            cls.current = lang

    @classmethod
    def get_current(cls) -> str:
        """获取当前语言代码"""
        return cls.current


# 便捷函数
def tr(key: str) -> str:
    """翻译函数的简写"""
    return Language.get(key)
