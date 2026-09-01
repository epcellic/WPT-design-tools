"""
当前正式版主窗口。
包含参数实时更新 3D、无边框结果显示、验证误差提示和运行时外观切换。
"""
import sys
import os

# 添加项目根目录到路径
current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QSplitter, QMenuBar, QMenu, QMessageBox, QFileDialog)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup
from gui.coil_panel import CoilPanel
from gui.coil_pair_preview import CoilPairPreview
from gui.system_panel import SystemPanel
from core.calculator import CoilCalculator
from core.visualizer import CoilVisualizer
from core.language import tr, Language
from core.file_manager import FileManager
from core.model_validation import build_result_validation_warnings
from core.parameter_model import (
    ValidationIssue,
    validate_measured_resistance_applicability,
)
from gui.theme import (
    THEME_DARK,
    THEME_LIGHT,
    THEME_SYSTEM,
    get_theme_controller,
)
from version import APP_VERSION


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self, theme_controller=None):
        super().__init__()
        self.theme_controller = theme_controller or get_theme_controller()
        self.tx_panel = None
        self.rx_panel = None
        self.system_panel = None
        self.current_file = None  # 当前打开的文件路径
        self.init_ui()
        self.setup_menubar()
        self.connect_signals()

        # 启用拖拽
        self.setAcceptDrops(True)

        # 启动时执行一次初始计算
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(500, self.on_params_changed)  # 延迟500ms后计算

    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle(f"{tr('app_name')} {APP_VERSION}")
        self.setGeometry(100, 100, 1600, 900)

        # 设置窗口图标
        import os
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
            "icon.png",
        )
        if os.path.exists(icon_path):
            from PyQt6.QtGui import QIcon
            self.setWindowIcon(QIcon(icon_path))

        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 主布局：左侧共用双线圈预览与 TX/RX 参数，右侧系统结果。
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)

        root_splitter = QSplitter(Qt.Orientation.Horizontal)
        design_widget = QWidget()
        design_layout = QVBoxLayout(design_widget)
        design_layout.setContentsMargins(0, 0, 0, 0)
        design_splitter = QSplitter(Qt.Orientation.Vertical)

        self.pair_preview = CoilPairPreview()
        design_splitter.addWidget(self.pair_preview)

        coil_inputs_widget = QWidget()
        coil_inputs_layout = QHBoxLayout(coil_inputs_widget)
        coil_inputs_layout.setContentsMargins(0, 0, 0, 0)
        coil_splitter = QSplitter(Qt.Orientation.Horizontal)

        # TX线圈面板
        self.tx_panel = CoilPanel(tr("tx_coil"), "TX", show_preview=False)
        coil_splitter.addWidget(self.tx_panel)

        # RX线圈面板
        self.rx_panel = CoilPanel(tr("rx_coil"), "RX", show_preview=False)
        coil_splitter.addWidget(self.rx_panel)
        coil_splitter.setSizes([533, 533])
        coil_inputs_layout.addWidget(coil_splitter)
        design_splitter.addWidget(coil_inputs_widget)
        design_splitter.setSizes([360, 540])
        design_layout.addWidget(design_splitter)
        root_splitter.addWidget(design_widget)

        # 系统参数面板
        self.system_panel = SystemPanel()
        root_splitter.addWidget(self.system_panel)
        root_splitter.setSizes([1066, 534])

        self.tx_panel.set_working_frequency_provider(self.system_panel.get_frequency)
        self.rx_panel.set_working_frequency_provider(self.system_panel.get_frequency)

        main_layout.addWidget(root_splitter)
        self.refresh_pair_preview()

    def setup_menubar(self):
        """设置菜单栏。"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu(tr("menu_file"))

        new_action = QAction(tr("menu_new"), self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self.on_new_design)
        file_menu.addAction(new_action)

        file_menu.addSeparator()

        # 导入动作
        import_action = QAction(tr("menu_import"), self)
        import_action.setShortcut("Ctrl+O")
        import_action.triggered.connect(self.on_import)
        file_menu.addAction(import_action)

        # 导出子菜单：导出项目(.mp) / 导出3D线圈
        export_menu = file_menu.addMenu(tr("menu_export"))

        export_project_action = QAction(tr("menu_export_project"), self)
        export_project_action.setShortcut("Ctrl+S")
        export_project_action.triggered.connect(self.on_export)
        export_menu.addAction(export_project_action)

        export_3d_action = QAction(tr("menu_export_3d"), self)
        export_3d_action.triggered.connect(self.on_export_3d)
        export_menu.addAction(export_3d_action)

        file_menu.addSeparator()

        exit_action = QAction(tr("menu_exit"), self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 设置菜单
        settings_menu = menubar.addMenu(tr("menu_settings"))

        # 语言子菜单
        language_menu = settings_menu.addMenu(tr("menu_language"))

        language_group = QActionGroup(self)
        language_group.setExclusive(True)

        # 中文选项
        chinese_action = QAction(tr("settings_chinese"), self, checkable=True)
        chinese_action.setData("zh")
        chinese_action.setChecked(Language.current == "zh")
        chinese_action.triggered.connect(lambda: self.change_language("zh"))
        language_group.addAction(chinese_action)
        language_menu.addAction(chinese_action)

        # 英文选项
        english_action = QAction(tr("settings_english"), self, checkable=True)
        english_action.setData("en")
        english_action.setChecked(Language.current == "en")
        english_action.triggered.connect(lambda: self.change_language("en"))
        language_group.addAction(english_action)
        language_menu.addAction(english_action)

        # 外观子菜单。主题只保存在当前进程内，不写配置文件。
        appearance_menu = settings_menu.addMenu(tr("menu_appearance"))
        appearance_group = QActionGroup(self)
        appearance_group.setExclusive(True)
        for mode, text_key in (
            (THEME_DARK, "theme_dark"),
            (THEME_LIGHT, "theme_light"),
            (THEME_SYSTEM, "theme_system"),
        ):
            action = QAction(tr(text_key), self, checkable=True)
            action.setData(mode)
            action.setChecked(self.theme_controller.current_mode == mode)
            action.triggered.connect(
                lambda checked=False, selected_mode=mode: (
                    self.change_theme(selected_mode) if checked else None
                )
            )
            appearance_group.addAction(action)
            appearance_menu.addAction(action)

    def connect_signals(self):
        """连接信号"""
        # 普通参数改变 - 受自动更新开关控制
        self.tx_panel.params_changed.connect(self.on_coil_params_changed)
        self.rx_panel.params_changed.connect(self.on_coil_params_changed)
        self.system_panel.params_changed.connect(self.on_system_params_changed)

        # 关键参数改变（线圈类型/材料）- 强制计算
        self.tx_panel.critical_changed.connect(self.on_coil_critical_changed)
        self.rx_panel.critical_changed.connect(self.on_coil_critical_changed)

        # 标题旁的按钮按来源命名：“同步RX参数”表示把 RX 复制到当前 TX。
        self.tx_panel.sync_requested.connect(
            lambda: self.sync_coil_parameters(self.rx_panel, self.tx_panel)
        )
        self.rx_panel.sync_requested.connect(
            lambda: self.sync_coil_parameters(self.tx_panel, self.rx_panel)
        )

        # 强制计算按钮
        self.system_panel.force_calculate.connect(self.do_calculation)

    def refresh_pair_preview(self):
        """用当前工程单位输入刷新同轴、平行、正对的共享预览。"""
        if not getattr(self, "pair_preview", None):
            return
        self.pair_preview.set_inputs(
            self.tx_panel.get_parameters(),
            self.rx_panel.get_parameters(),
            self.system_panel.get_distance(),
        )

    def on_coil_params_changed(self):
        self.refresh_pair_preview()
        self.on_params_changed()

    def on_system_params_changed(self):
        self.refresh_pair_preview()
        self.on_params_changed()

    def on_coil_critical_changed(self):
        self.refresh_pair_preview()
        self.do_calculation()

    def sync_coil_parameters(self, source_panel: CoilPanel, target_panel: CoilPanel):
        """复制一侧的设计输入，并沿用现有参数变化与自动计算流程。"""
        source_panel.copy_design_parameters_to(target_panel)
        target_panel.params_changed.emit()

    def collect_validated_si_inputs(self, show_dialog: bool = True):
        """一次性校验全部输入，并在失败时显示单个汇总窗口。"""
        tx_validation = self.tx_panel.validate_inputs(show_dialog=False)
        rx_validation = self.rx_panel.validate_inputs(show_dialog=False)
        system_validation = self.system_panel.validate_inputs(show_dialog=False)
        validations = [
            ("TX", tx_validation),
            ("RX", rx_validation),
            (tr("system_params"), system_validation),
        ]
        if all(result.valid for _, result in validations):
            frequency_hz = system_validation.si_params["frequency_hz"]
            tx_extra = validate_measured_resistance_applicability(
                tx_validation.si_params, frequency_hz
            )
            rx_extra = validate_measured_resistance_applicability(
                rx_validation.si_params, frequency_hz
            )
            for coil_params, extra in (
                (tx_validation.si_params, tx_extra),
                (rx_validation.si_params, rx_extra),
            ):
                measured_srf_hz = coil_params.get("measured_srf_hz")
                if measured_srf_hz is not None and frequency_hz >= measured_srf_hz:
                    extra.append(
                        ValidationIssue(
                            "operating_at_or_above_measured_srf",
                            ("measured_srf",),
                            (
                                "工作频率已经达到或超过实测自谐振频率；当前空气芯集总 RL 模型无效，"
                                "请降低工作频率或重新核对阻抗扫频结果。"
                            ),
                            (
                                "The operating frequency is at or above the measured self-resonant frequency; "
                                "the present lumped air-core RL model is invalid. Lower the frequency or recheck the sweep."
                            ),
                        )
                    )
            if tx_extra or rx_extra:
                tx_validation = self.tx_panel.validate_inputs(
                    show_dialog=False, extra_issues=tx_extra
                )
                rx_validation = self.rx_panel.validate_inputs(
                    show_dialog=False, extra_issues=rx_extra
                )
                validations = [
                    ("TX", tx_validation),
                    ("RX", rx_validation),
                    (tr("system_params"), system_validation),
                ]
            else:
                return (
                    tx_validation.si_params,
                    rx_validation.si_params,
                    system_validation.si_params,
                )

        if show_dialog:
            messages = []
            for section, result in validations:
                for issue in result.issues:
                    messages.append(f"[{section}] {issue.message(Language.current)}")
            QMessageBox.warning(
                self,
                tr("validation_issues"),
                tr("fix_issues_before_calculation") + "\n\n• " + "\n• ".join(messages),
            )
        return None

    def on_new_design(self):
        """新建设计"""
        reply = QMessageBox.question(
            self, tr("menu_new"),
            tr("confirm_new_design"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            # 重置所有输入
            self.tx_panel.coil_type_combo.setCurrentIndex(0)
            self.tx_panel.material_combo.setCurrentIndex(0)
            self.tx_panel.update_parameter_inputs()

            self.rx_panel.coil_type_combo.setCurrentIndex(0)
            self.rx_panel.material_combo.setCurrentIndex(0)
            self.rx_panel.update_parameter_inputs()

            # 新建设计不能沿用上一个项目的测量校准点或 SRF。
            for panel in (self.tx_panel, self.rx_panel):
                for widget_dict in (
                    panel.r_override_input,
                    panel.r_override_frequency_input,
                    panel.r_override_temperature_input,
                    panel.measured_srf_input,
                ):
                    widget_dict["input"].clear()

            self.system_panel.freq_input.setText("6.78")
            self.system_panel.distance_input.setText("50")

            # 触发计算
            self.refresh_pair_preview()
            self.on_params_changed()

    def on_params_changed(self):
        """参数改变时重新计算，并检查自动更新状态。"""
        # 输入一旦改变，旧结果即失效。校验通过且开启自动更新时才重新计算。
        self.system_panel.update_results({})
        self.system_panel.last_results = {}
        if self.collect_validated_si_inputs(show_dialog=False) is None:
            return
        if not self.system_panel.auto_calc_enabled:
            print("Auto-update disabled, skipping calculation")
            return

        # 自动更新开启，执行计算
        self.do_calculation()

    def do_calculation(self):
        """执行计算。"""
        print("=== Performing calculation ===")
        try:
            # 所有界面输入先校验，再一次性转换到 SI。任一输入冲突时停止计算，
            # 不保留或显示上一轮结果。
            validated = self.collect_validated_si_inputs(show_dialog=True)
            if validated is None:
                self.system_panel.update_results({})
                self.system_panel.last_results = {}
                return False
            tx_params, rx_params, system_params = validated

            # 计算所有参数
            results = self.calculate_all_parameters(tx_params, rx_params, system_params)

            # 不把包含 µ、下标等字符的整份结果字典写入 Windows GBK 控制台；
            # 这条输出只表示正式 SI 计算链已经返回。
            print("Calculation results ready")

            # 更新结果显示
            self.system_panel.update_results(results)
            self.system_panel.last_results = results  # 供结果详情弹窗做合理性检查

            print("=== Calculation completed ===")  # 调试

            self.refresh_pair_preview()
            return True
        except Exception as e:
            print(f"Error in on_params_changed: {e}")
            import traceback
            traceback.print_exc()
            self.system_panel.update_results({})
            self.system_panel.last_results = {}
            QMessageBox.critical(
                self,
                tr("validation_issues"),
                f"计算失败，未保留上一轮结果：\n{e}",
            )
            return False

    def calculate_all_parameters(self, tx_params: dict, rx_params: dict,
                                 system_params: dict) -> dict:
        """使用 SI 参数计算 TX、RX 和链路结果。"""
        freq = system_params['frequency_hz']
        distance = system_params['axial_separation_m']

        # 计算TX参数
        tx_results = self.calculate_coil_parameters(tx_params, freq, "TX")

        # 计算RX参数
        rx_results = self.calculate_coil_parameters(rx_params, freq, "RX")

        # 计算系统参数
        L1 = tx_results['L']
        L2 = rx_results['L']
        R1 = tx_results['R']
        R2 = rx_results['R']
        Q1 = tx_results['Q']
        Q2 = rx_results['Q']

        # 必须先由正式 TX/RX 几何计算 M，再反算 k；新四参数平面线圈
        # 使用连续阿基米德路径，旧项目和螺线管保留明确标注的圆环模型。
        M, mutual_model = CoilCalculator.calculate_mutual_inductance_si(
            tx_params, rx_params, distance
        )
        k = CoilCalculator.calculate_coupling_coefficient_si(M, L1, L2)

        # 理想 SS 谐振线圈链路：最大效率、对应的最佳效率负载和 χ。
        link_model_valid = all(
            coil_results["srf_status"] != "REJECT_LINK"
            for coil_results in (tx_results, rx_results)
        )
        if link_model_valid:
            eta_max, R_opt, link_quality = CoilCalculator.calculate_ss_link_performance_si(
                freq, M, R1, R2
            )
        else:
            eta_max = None
            R_opt = None
            link_quality = None

        # 汇总结果
        results = {
            'L1': L1,
            'R1': R1,
            'Q1': Q1,
            'L2': L2,
            'R2': R2,
            'Q2': Q2,
            'M': M,
            'k': k,
            'eta_max': eta_max,
            'R_opt': R_opt,
            'link_quality': link_quality,
            'unit_system': 'SI',
            'tx_model': tx_results['model'],
            'rx_model': rx_results['model'],
            'tx_resistance_details': tx_results['resistance_details'],
            'rx_resistance_details': rx_results['resistance_details'],
            'tx_srf': tx_results['srf'],
            'rx_srf': rx_results['srf'],
            'mutual_model': mutual_model,
            'link_model': 'SS_IDEAL_RESONANT_MAX_EFFICIENCY_SI_V1',
            'result_warnings': build_result_validation_warnings(
                tx_params,
                rx_params,
                Language.current,
                tx_runtime=tx_results,
                rx_runtime=rx_results,
            ),
        }

        return results

    def calculate_coil_parameters(self, params: dict, freq: float, coil_id: str) -> dict:
        """自动选择模型并用 SI 计算单个线圈参数；失败时显式抛错。"""
        inductance_h, inductance_model = CoilCalculator.calculate_inductance_si(params)
        estimated_resistance = CoilCalculator.calculate_resistance_si(params, freq)
        measured_resistance = params.get('measured_resistance_ohm')
        if measured_resistance is not None:
            resistance_ohm = float(measured_resistance)
            resistance_model = 'MEASURED_RESISTANCE_CALIBRATED_POINT_V2'
            resistance_level = "MEASURED"
            resistance_source = "measured"
        else:
            resistance_ohm = estimated_resistance.r_ac_ohm
            resistance_model = estimated_resistance.model_id
            resistance_level = estimated_resistance.validation_level
            resistance_source = "model"

        measured_srf_hz = params.get("measured_srf_hz")
        if measured_srf_hz is None:
            srf_ratio = None
            srf_status = "UNKNOWN"
        else:
            srf_ratio = freq / measured_srf_hz
            if srf_ratio <= 0.2:
                srf_status = "VALID"
            elif srf_ratio < 0.5:
                srf_status = "WARNING"
            else:
                srf_status = "REJECT_LINK"

        quality = (
            None
            if srf_status == "REJECT_LINK"
            else CoilCalculator.calculate_quality_factor_si(
                inductance_h, resistance_ohm, freq
            )
        )
        return {
            'L': inductance_h,
            'R': resistance_ohm,
            'Q': quality,
            'model': {
                'inductance': inductance_model,
                'resistance': resistance_model,
            },
            'resistance_details': {
                'used_value_ohm': resistance_ohm,
                'used_model': resistance_model,
                'used_source': resistance_source,
                'validation_level': resistance_level,
                'estimated_model': estimated_resistance.model_id,
                'estimated_validation_level': estimated_resistance.validation_level,
                'estimated_r_dc_ohm': estimated_resistance.r_dc_ohm,
                'estimated_r_skin_ohm': estimated_resistance.r_skin_ohm,
                'estimated_r_proximity_ohm': estimated_resistance.r_proximity_ohm,
                'estimated_r_ac_ohm': estimated_resistance.r_ac_ohm,
                'skin_factor': estimated_resistance.skin_factor,
                'proximity_factor': estimated_resistance.proximity_factor,
                'model_warning': estimated_resistance.warning,
                'assumptions': estimated_resistance.assumptions,
                'total_length_m': params.get('total_length_m'),
                'conductor_temperature_k': params.get('temperature_k'),
                'measured_value_ohm': measured_resistance,
                'measurement_frequency_hz': params.get(
                    'measured_resistance_frequency_hz'
                ),
                'measurement_temperature_k': params.get(
                    'measured_resistance_temperature_k'
                ),
            },
            'srf': {
                'measured_srf_hz': measured_srf_hz,
                'frequency_ratio': srf_ratio,
                'status': srf_status,
            },
            'srf_status': srf_status,
        }

    def change_language(self, lang: str):
        """切换语言"""
        if Language.current != lang:
            Language.current = lang

            # 重新翻译UI
            self.setWindowTitle(f"{tr('app_name')} {APP_VERSION}")

            # 重新创建菜单栏
            self.menuBar().clear()
            self.setup_menubar()

            # 重新翻译各个面板
            self.tx_panel.retranslate_ui()
            self.rx_panel.retranslate_ui()
            self.system_panel.retranslate_ui()
            self.pair_preview.retranslate_ui()

            # 触发重新计算以更新显示
            self.on_params_changed()

    def change_theme(self, mode: str):
        """切换本次运行的外观；不持久化到配置文件。"""
        self.theme_controller.apply(mode)

    def on_export_3d(self):
        """导出3D线圈模型（STL/OBJ/PLY等，由文件后缀决定）"""
        from PyQt6.QtWidgets import QInputDialog

        options = [tr("export_3d_tx"), tr("export_3d_rx"), tr("export_3d_both")]
        choice, ok = QInputDialog.getItem(
            self, tr("export_3d_title"), tr("export_3d_which"),
            options, 0, False
        )
        if not ok:
            return

        filepath, _ = QFileDialog.getSaveFileName(
            self,
            tr("menu_export_3d"),
            "",
            "STL (*.stl);;OBJ (*.obj);;PLY (*.ply);;VTK (*.vtk)"
        )
        if not filepath:
            return

        try:
            tx_params = self.tx_panel.get_parameters()
            rx_params = self.rx_panel.get_parameters()
            if self.collect_validated_si_inputs(show_dialog=True) is None:
                return
            distance = self.system_panel.get_distance()

            tx_color = CoilVisualizer.material_color(tx_params.get('material'))
            rx_color = CoilVisualizer.material_color(rx_params.get('material'))
            meshes = []
            if choice == tr("export_3d_tx"):
                meshes.append(CoilVisualizer.create_mesh_from_params(tx_params, tx_color, 0))
            elif choice == tr("export_3d_rx"):
                meshes.append(CoilVisualizer.create_mesh_from_params(rx_params, rx_color, 0))
            else:  # both
                tx_mesh, rx_mesh = CoilVisualizer.create_coil_pair_scene(
                    tx_params, rx_params, distance
                )
                meshes.extend((tx_mesh, rx_mesh))

            success = CoilVisualizer.export_meshes_to_file(meshes, filepath)

            if success:
                QMessageBox.information(self, tr("menu_export_3d"), tr("export_3d_success"))
            else:
                QMessageBox.warning(self, tr("menu_export_3d"), tr("export_3d_no_mesh"))

        except Exception as e:
            QMessageBox.critical(
                self, tr("menu_export_3d"), f"{tr('export_3d_error')}: {str(e)}"
            )

    def on_import(self):
        """导入项目文件"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            tr("menu_import"),
            "",
            "MegaPower Files (*.mp);;All Files (*.*)"
        )

        if filepath:
            self.load_project(filepath)

    def on_export(self):
        """导出项目文件"""
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            tr("menu_export"),
            "",
            "MegaPower Files (*.mp);;All Files (*.*)"
        )

        if filepath:
            # 确保文件扩展名为.mp
            if not filepath.endswith('.mp'):
                filepath += '.mp'

            self.save_project(filepath)

    def load_project(self, filepath: str):
        """加载项目文件"""
        try:
            data = FileManager.import_project(filepath)

            # 先加载系统工作点，旧项目若只有实测 R，测量 f/T 才能按正确值快照。
            system_data = data['system']
            self.system_panel.freq_input.setText(str(system_data.get('frequency', 6.78)))
            self.system_panel.distance_input.setText(str(system_data.get('distance', 50)))

            self.tx_panel.load_parameters(data['tx_coil'])
            self.rx_panel.load_parameters(data['rx_coil'])
            self.refresh_pair_preview()

            self.current_file = filepath

            # 立即校验并计算；导入不受“自动更新”开关限制。
            calculation_ok = self.do_calculation()

            if calculation_ok:
                migration_notes = data.get("_migration_notes", ())
                language = Language.current if Language.current in {"zh", "en"} else "zh"
                message = tr("import_success")
                if migration_notes:
                    note_text = "\n".join(
                        f"• {note.get(language, note.get('zh', ''))}"
                        for note in migration_notes
                    )
                    message += f"\n\n{tr('project_migration_notice')}\n{note_text}"
                QMessageBox.information(
                    self,
                    tr("menu_import"),
                    message,
                )

        except Exception as e:
            QMessageBox.critical(
                self,
                tr("menu_import"),
                f"{tr('import_error')}: {str(e)}"
            )

    def save_project(self, filepath: str):
        """保存项目文件"""
        try:
            # 收集参数
            tx_params = self.tx_panel.get_parameters()
            rx_params = self.rx_panel.get_parameters()
            validated = self.collect_validated_si_inputs(show_dialog=True)
            if validated is None:
                return
            tx_si, rx_si, system_si = validated
            system_params = {
                'frequency': self.system_panel.get_frequency(),
                'distance': self.system_panel.get_distance()
            }

            # 导出
            success = FileManager.export_project(
                tx_params,
                rx_params,
                system_params,
                filepath,
                calculation_si={"tx_coil": tx_si, "rx_coil": rx_si, "system": system_si},
            )

            if success:
                self.current_file = filepath
                QMessageBox.information(
                    self,
                    tr("menu_export"),
                    tr("export_success")
                )
            else:
                QMessageBox.critical(
                    self,
                    tr("menu_export"),
                    tr("export_error")
                )

        except Exception as e:
            QMessageBox.critical(
                self,
                tr("menu_export"),
                f"{tr('export_error')}: {str(e)}"
            )

    def dragEnterEvent(self, event):
        """拖拽进入事件"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if len(urls) == 1 and urls[0].toLocalFile().endswith('.mp'):
                event.acceptProposedAction()

    def dropEvent(self, event):
        """拖拽释放事件"""
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            if filepath.endswith('.mp'):
                self.load_project(filepath)
