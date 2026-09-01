"""
3D线圈可视化模块
使用PyVista生成螺旋线和螺线管的3D模型
"""
import numpy as np
import pyvista as pv
from typing import Tuple

from core.language import tr

class CoilVisualizer:
    """线圈3D可视化器"""

    @staticmethod
    def planar_conductor_width_mm(params: dict) -> float:
        """返回平面线圈在径向上的实际导体宽度/外径（mm）。"""
        material = params.get("material")
        field = {
            "PCB": "width",
            "铜线": "wire_diameter",
            "铜管": "tube_outer_diameter",
            "利兹线": "bundle_diameter",
        }.get(material)
        width = params.get(field) if field else None
        if width is None:
            width = (
                params.get("width")
                or params.get("wire_diameter")
                or params.get("tube_outer_diameter")
                or params.get("bundle_diameter")
            )
        width = float(width or 0)
        if not np.isfinite(width) or width <= 0:
            raise ValueError("平面线圈导体宽度/外径必须是有限正数")
        return width

    @staticmethod
    def planar_turn_geometry(params: dict) -> tuple[np.ndarray, np.ndarray]:
        """返回每个实际旋转段的中点半径和有效圆周权重（mm）。

        半径按从内到外排序。正式邻近损耗及旧项目/螺线管互感仍将这些
        半径作为逐匝圆环近似采样；四参数平面互感和 3D 预览使用连续
        阿基米德中心线。
        """
        turns = float(params.get("n", 0))
        width_mm = CoilVisualizer.planar_conductor_width_mm(params)
        if not np.isfinite(turns) or turns <= 0:
            raise ValueError("平面线圈匝数必须是有限正数")
        radial_layers = int(np.ceil(turns - 1e-9))
        derived = params.get("derived_geometry") or {}
        radii = np.asarray(derived.get("turn_radii_mm", ()), dtype=float)
        weights = np.asarray(derived.get("turn_weights", ()), dtype=float)

        if len(weights) == 0:
            full_turns = int(np.floor(turns + 1e-9))
            weights = np.ones(full_turns, dtype=float)
            if not np.isclose(turns, round(turns), atol=1e-9):
                weights = np.append(weights, turns - full_turns)

        if len(radii) == 0:
            d_out = float(params.get("d_out", 0))
            d_in = float(params.get("d_in", 0))
            if params.get("outer_radius") not in (None, ""):
                outer_center_radius = float(params["outer_radius"])
            else:
                # 旧显式外径始终是实体外包络直径。
                outer_center_radius = d_out / 2 - width_mm / 2
            spacing = params.get("spacing")
            if spacing is not None:
                pitch = width_mm + float(spacing)
                inner_center_radius = outer_center_radius - turns * pitch
            else:
                inner_center_radius = d_in / 2 + width_mm / 2
                pitch = (outer_center_radius - inner_center_radius) / turns
            radii = np.asarray(
                [
                    inner_center_radius + (index + weight / 2) * pitch
                    for index, weight in enumerate(weights)
                ],
                dtype=float,
            )

        if (
            len(radii) != radial_layers
            or len(weights) != radial_layers
            or not np.all(np.isfinite(radii))
            or not np.all(np.isfinite(weights))
            or np.any(radii <= 0)
            or np.any(weights <= 0)
            or np.any(weights > 1)
            or not np.all(np.diff(radii) > 0)
            or not np.isclose(np.sum(weights), turns, atol=1e-9)
        ):
            raise ValueError("平面线圈逐匝显示几何与匝数不一致")
        return radii, weights

    @staticmethod
    def _visible_terminal_gap_rad(
        turn_radii_mm: np.ndarray,
        conductor_width_mm: float,
    ) -> float:
        """返回旧版本端部断口参数，保留供外部兼容调用。

        当前连续阿基米德预览不再人为截断最后一圈，因此该值不参与路径
        生成。新代码不应依赖它来判断线圈是否开放。
        """
        radii = np.asarray(turn_radii_mm, dtype=float)
        width = float(conductor_width_mm)
        if len(radii) == 0 or not np.isfinite(radii[-1]) or radii[-1] <= 0:
            raise ValueError("平面螺旋端部断口需要有限正的外匝中心线半径")
        if not np.isfinite(width) or width <= 0:
            raise ValueError("平面螺旋端部断口需要有限正的导体宽度")
        # 返回历史版本使用的保守值，不代表当前连续螺旋的几何参数。
        return min(0.8, max(0.65, 2.0 * width / float(radii[-1])))

    @staticmethod
    def create_planar_centerline_points(
        turn_radii_mm: np.ndarray,
        turn_weights: np.ndarray,
        z_offset: float = 0.0,
        terminal_gap_rad: float = 0.65,
        *,
        inner_center_radius_mm: float | None = None,
        outer_center_radius_mm: float | None = None,
    ) -> np.ndarray:
        """生成连续阿基米德平面螺旋中心线。

        ``turn_radii_mm`` 是邻近效应及旧互感兼容模型所用的旋转段中点半径；
        预览本身使用首尾中心线半径生成单一的 ``r(theta)=r0+b*theta``
        路径。``n`` 就是实际旋转圈数，总角度严格等于 ``2*pi*n``；整数匝
        起止方向对齐，小数部分直接决定终点相位，路径不会闭合。

        ``terminal_gap_rad`` 仅为兼容旧调用保留，连续螺旋不使用该参数。
        ``turn_radii_mm`` 仍供邻近损耗与旧互感兼容模型使用；四参数平面
        线圈的正式 L/M 计算直接恢复同一条连续中心线。
        """
        radii = np.asarray(turn_radii_mm, dtype=float)
        weights = np.asarray(turn_weights, dtype=float)
        if len(radii) == 0 or len(radii) != len(weights):
            raise ValueError("平面螺旋中心线的半径和匝数权重长度不一致")
        if not np.all(np.isfinite(radii)) or not np.all(np.isfinite(weights)):
            raise ValueError("平面螺旋中心线参数必须是有限数值")
        if np.any(radii <= 0) or np.any(weights <= 0) or np.any(weights > 1):
            raise ValueError("平面螺旋中心线半径和有效匝数权重无效")
        turns = float(np.sum(weights, dtype=np.float64))
        if not np.isfinite(turns) or turns <= 0:
            raise ValueError("平面螺旋有效匝数必须是有限正数")
        if len(radii) > 1 and np.any(np.diff(radii) <= 0):
            raise ValueError("平面螺旋中心线半径必须严格递增")

        if inner_center_radius_mm is None or outer_center_radius_mm is None:
            if len(radii) < 2:
                raise ValueError("至少需要两个旋转段才能反推连续螺旋节距")
            pitch_mm = float(radii[1] - radii[0])
            inner_center_radius_mm = float(radii[0] - pitch_mm / 2)
            outer_center_radius_mm = float(
                inner_center_radius_mm + turns * pitch_mm
            )
        inner_center_radius_mm = float(inner_center_radius_mm)
        outer_center_radius_mm = float(outer_center_radius_mm)
        if (
            not np.isfinite(inner_center_radius_mm)
            or not np.isfinite(outer_center_radius_mm)
            or inner_center_radius_mm <= 0
            or outer_center_radius_mm <= inner_center_radius_mm
        ):
            raise ValueError("平面螺旋首尾中心线半径无效")

        theta_span = 2.0 * np.pi * turns
        sample_count = max(512, int(np.ceil(320.0 * turns))) + 1
        theta = np.linspace(0.0, theta_span, sample_count, dtype=float)
        radius = np.linspace(
            inner_center_radius_mm,
            outer_center_radius_mm,
            sample_count,
            dtype=float,
        )
        points = np.column_stack(
            (
                radius * np.cos(theta),
                radius * np.sin(theta),
                np.full_like(theta, z_offset),
            )
        )
        return points

    @staticmethod
    def _planar_centerline_polydata(
        turn_radii_mm: np.ndarray,
        turn_weights: np.ndarray,
        z_offset: float = 0.0,
        terminal_gap_rad: float = 0.65,
        *,
        inner_center_radius_mm: float | None = None,
        outer_center_radius_mm: float | None = None,
    ) -> pv.PolyData:
        """将连续平面螺旋中心线建成始终开放的 PolyData。

        ``terminal_gap_rad`` 为旧调用保留但不再参与路径生成；连续螺旋的
        首尾半径不同，因此即使整数匝角度对齐，也不会生成首尾重合点。
        """
        points = CoilVisualizer.create_planar_centerline_points(
            turn_radii_mm,
            turn_weights,
            z_offset,
            terminal_gap_rad,
            inner_center_radius_mm=inner_center_radius_mm,
            outer_center_radius_mm=outer_center_radius_mm,
        )
        poly = pv.PolyData(points)
        poly.lines = np.concatenate(
            ([len(points)], np.arange(len(points), dtype=np.int64))
        )
        return poly

    @staticmethod
    def planar_annotation_geometry(params: dict) -> dict:
        """返回四项主动参数在 3D 图中的精确测量几何。"""
        radii, weights = CoilVisualizer.planar_turn_geometry(params)
        width_mm = CoilVisualizer.planar_conductor_width_mm(params)
        turns = float(params.get("n", 0))
        derived = params.get("derived_geometry") or {}
        if params.get("outer_radius") not in (None, ""):
            outer_center_input_mm = float(params["outer_radius"])
        else:
            # 旧项目的 d_out 是实体外包络直径，换算到中心线后再标注。
            outer_center_input_mm = (
                float(params.get("d_out", 0)) / 2 - width_mm / 2
            )
        spacing_mm = float(params.get("spacing", 0))
        center_pitch_mm = float(
            derived.get("center_pitch_mm", width_mm + spacing_mm)
        )
        outer_center_radius_mm = float(
            derived.get(
                "outer_center_radius_mm", outer_center_input_mm
            )
        )
        inner_center_radius_mm = float(
            derived.get(
                "inner_center_radius_mm",
                outer_center_radius_mm - turns * center_pitch_mm,
            )
        )
        if len(radii) < 2 or turns < 2:
            raise ValueError("至少需要两匝才能标注边缘净间距")

        # 标注必须落在连续螺旋实际经过的位置。上方选择一处中心线标线宽；
        # 下方选择相差整整一圈的两处中心线标净间距。
        width_phase_turns = 0.25
        width_index_max = max(
            0, int(np.floor(turns - width_phase_turns + 1e-9))
        )
        width_index = width_index_max // 2
        width_reference_center_radius = float(
            inner_center_radius_mm
            + (width_index + width_phase_turns) * center_pitch_mm
        )

        gap_phase_turns = 0.75
        gap_index_max = max(
            0, int(np.floor(turns - gap_phase_turns - 1.0 + 1e-9))
        )
        gap_index = gap_index_max // 2
        gap_inner_center_radius = float(
            inner_center_radius_mm
            + (gap_index + gap_phase_turns) * center_pitch_mm
        )
        gap_outer_center_radius = gap_inner_center_radius + center_pitch_mm
        actual_spacing = float(
            gap_outer_center_radius - gap_inner_center_radius - width_mm
        )
        tolerance = 1e-6
        if not np.isclose(
            outer_center_radius_mm, outer_center_input_mm, atol=tolerance
        ):
            raise ValueError("3D 最外匝中心线半径与输入值不一致")
        if not np.isclose(actual_spacing, spacing_mm, atol=tolerance):
            raise ValueError("3D 相邻导体边缘净间距与输入值不一致")

        return {
            "outer_radius_mm": outer_center_input_mm,
            "outer_edge_radius_mm": outer_center_radius_mm + width_mm / 2,
            "inner_center_radius_mm": inner_center_radius_mm,
            "outer_center_radius_mm": outer_center_radius_mm,
            "adjacent_center_radius_mm": outer_center_radius_mm - center_pitch_mm,
            "width_reference_center_radius_mm": width_reference_center_radius,
            "gap_inner_center_radius_mm": gap_inner_center_radius,
            "gap_outer_center_radius_mm": gap_outer_center_radius,
            # 兼容旧标注调用者；新代码使用上面三个明确命名的半径。
            "reference_center_radius_mm": width_reference_center_radius,
            "reference_adjacent_center_radius_mm": gap_inner_center_radius,
            "conductor_width_mm": width_mm,
            "spacing_mm": spacing_mm,
            "turns": turns,
            "outer_turn_weight": float(weights[-1]),
            "annotation_angle_rad": float(
                np.mod(2.0 * np.pi * turns, 2.0 * np.pi)
            ),
        }

    @staticmethod
    def create_spiral_coil(d_out: float, d_in: float, n: float,
                          wire_diameter: float = 1.0,
                          color: str = 'orange',
                          z_offset: float = 0.0,
                          *,
                          turn_radii_mm=None,
                          turn_weights=None,
                          inner_center_radius_mm=None,
                          outer_center_radius_mm=None) -> pv.PolyData:
        """
        创建平面螺旋线圈3D模型

        参数：
        d_out: 外径 (mm)
        d_in: 内径 (mm)
        n: 匝数
        wire_diameter: 导线/走线显示直径 (mm)
        color: 颜色
        z_offset: Z轴偏移量 (mm)

        返回：
        pv.PolyData: 3D模型
        """
        if turn_radii_mm is None or turn_weights is None:
            fallback = {
                "coil_type": "spiral",
                "material": "铜线",
                "d_out": d_out,
                "d_in": d_in,
                "n": n,
                "wire_diameter": wire_diameter,
            }
            turn_radii_mm, turn_weights = CoilVisualizer.planar_turn_geometry(
                fallback
            )
        centerline = CoilVisualizer._planar_centerline_polydata(
            turn_radii_mm,
            turn_weights,
            z_offset,
            inner_center_radius_mm=inner_center_radius_mm,
            outer_center_radius_mm=outer_center_radius_mm,
        )
        tube = centerline.tube(
            radius=wire_diameter / 2, n_sides=24, capping=True
        )
        tube[color] = color

        return tube

    @staticmethod
    def create_pcb_spiral_coil(d_out: float, d_in: float, n: float,
                               width: float, thickness: float = 0.035,
                               color: str = 'gold',
                               z_offset: float = 0.0,
                               *,
                               turn_radii_mm=None,
                               turn_weights=None,
                               inner_center_radius_mm=None,
                               outer_center_radius_mm=None) -> pv.PolyData:
        """
        创建PCB螺旋线圈3D模型（扁平走线）

        参数：
        d_out: 外径 (mm)
        d_in: 内径 (mm)
        n: 匝数
        width: 走线宽度 (mm)
        thickness: 铜厚 (mm)
        color: 颜色
        z_offset: Z轴偏移量 (mm)

        返回：
        pv.PolyData: 3D模型
        """
        if turn_radii_mm is None or turn_weights is None:
            fallback = {
                "coil_type": "spiral",
                "material": "PCB",
                "d_out": d_out,
                "d_in": d_in,
                "n": n,
                "width": width,
            }
            turn_radii_mm, turn_weights = CoilVisualizer.planar_turn_geometry(
                fallback
            )
        # 先在局部 z=0 生成并压缩截面，再整体平移；否则 z_offset 也会被压缩。
        centerline = CoilVisualizer._planar_centerline_polydata(
            turn_radii_mm,
            turn_weights,
            0.0,
            inner_center_radius_mm=inner_center_radius_mm,
            outer_center_radius_mm=outer_center_radius_mm,
        )
        # 用椭圆截面显示 PCB 走线；径向宽度和 z 向铜厚分别保持输入值。
        tube = centerline.tube(
            radius=width / 2, n_sides=24, capping=True
        )

        # 在z方向压缩以模拟PCB厚度
        tube.points[:, 2] *= thickness / width
        tube.points[:, 2] += z_offset

        return tube

    @staticmethod
    def create_solenoid_coil(diameter: float, length: float, n: float,
                           wire_diameter: float = 1.0,
                           color: str = 'cyan',
                           z_offset: float = 0.0) -> pv.PolyData:
        """
        创建螺线管线圈3D模型

        参数：
        diameter: 线圈直径 (mm)
        length: 最外两匝中心线之间的轴向长度 (mm)
        n: 匝数
        wire_diameter: 导线直径 (mm)
        color: 颜色
        z_offset: Z轴偏移量 (mm)

        返回：
        pv.PolyData: 3D模型
        """
        # 生成螺旋线路径
        theta = np.linspace(0, 2 * np.pi * n, 2000)
        r = diameter / 2

        # 沿z轴螺旋
        x = r * np.cos(theta)
        y = r * np.sin(theta)
        z = np.linspace(-length/2 + z_offset, length/2 + z_offset, 2000)

        points = np.column_stack((x, y, z))

        # 创建管道
        spline = pv.Spline(points, 2000)
        tube = spline.tube(radius=wire_diameter/2)

        return tube

    @staticmethod
    def create_coordinate_axes(scale: float = 50) -> pv.PolyData:
        """
        创建坐标轴

        参数：
        scale: 轴长度

        返回：
        pv.PolyData: 坐标轴模型
        """
        axes = pv.Axes(x_length=scale, y_length=scale, z_length=scale)
        return axes

    @staticmethod
    def create_coil_pair_scene(tx_params: dict, rx_params: dict,
                              distance: float) -> Tuple[pv.PolyData, pv.PolyData]:
        """
        创建TX和RX线圈对的场景

        参数：
        tx_params: TX线圈参数字典
        rx_params: RX线圈参数字典
        distance: 两线圈之间的距离 (mm)

        返回：
        (tx_coil, rx_coil): 两个线圈的3D模型
        """
        distance = float(distance)
        if not np.isfinite(distance) or distance < 0:
            raise ValueError("双线圈预览的轴向间距必须是有限非负数")
        tx_offset = -distance / 2
        rx_offset = distance / 2
        tx_coil = CoilVisualizer.create_mesh_from_params(
            tx_params,
            CoilVisualizer.material_color(tx_params.get('material')),
            tx_offset,
        )
        rx_coil = CoilVisualizer.create_mesh_from_params(
            rx_params,
            CoilVisualizer.material_color(rx_params.get('material')),
            rx_offset,
        )
        return tx_coil, rx_coil

    @staticmethod
    def material_color(material: str) -> str:
        """材料颜色只表示导体类型，不再用颜色区分 TX/RX。"""
        return {
            "PCB": "#00AA00",
            "铜线": "#B87333",
            "铜管": "#B87333",
            "利兹线": "#FFD700",
        }.get(material, "#B87333")

    @staticmethod
    def add_pair_annotations(
        plotter: pv.Plotter,
        tx_mesh: pv.PolyData | None,
        rx_mesh: pv.PolyData | None,
        distance_mm: float,
        tx_text: str,
        rx_text: str,
        distance_text: str,
    ) -> None:
        """用细引线标记 TX/RX，并标出与计算内核一致的轴向参考距离。"""
        meshes = [mesh for mesh in (tx_mesh, rx_mesh) if mesh is not None]
        if not meshes:
            return
        spans = [
            max(mesh.bounds[1] - mesh.bounds[0], mesh.bounds[3] - mesh.bounds[2])
            for mesh in meshes
        ]
        span = max(spans)
        offset = max(span * 0.18, 8.0)
        label_color = "white"

        def add_callout(mesh: pv.PolyData, text: str, to_left: bool) -> None:
            bounds = mesh.bounds
            center_y = (bounds[2] + bounds[3]) / 2
            center_z = (bounds[4] + bounds[5]) / 2
            if to_left:
                anchor = (bounds[0], center_y, center_z)
                label_point = (bounds[0] - offset, center_y, center_z)
            else:
                anchor = (bounds[1], center_y, center_z)
                label_point = (bounds[1] + offset, center_y, center_z)
            plotter.add_mesh(pv.Line(anchor, label_point), color=label_color, line_width=1)
            plotter.add_point_labels(
                [label_point], [text], point_size=1, font_size=14,
                text_color=label_color, shape=None, always_visible=True,
            )

        if tx_mesh is not None:
            add_callout(tx_mesh, tx_text, True)
        if rx_mesh is not None:
            add_callout(rx_mesh, rx_text, False)

        if tx_mesh is None or rx_mesh is None:
            return
        tx_reference_z = -float(distance_mm) / 2
        rx_reference_z = float(distance_mm) / 2
        right_edge = max(tx_mesh.bounds[1], rx_mesh.bounds[1])
        x_dimension = right_edge + offset * 0.65
        tick = max(span * 0.025, 1.5)
        plotter.add_mesh(
            pv.Line((x_dimension, 0, tx_reference_z), (x_dimension, 0, rx_reference_z)),
            color=label_color,
            line_width=1,
        )
        for z_value in (tx_reference_z, rx_reference_z):
            plotter.add_mesh(
                pv.Line(
                    (x_dimension - tick, 0, z_value),
                    (x_dimension + tick, 0, z_value),
                ),
                color=label_color,
                line_width=1,
            )
        plotter.add_point_labels(
            [(x_dimension + offset * 0.25, 0, 0)],
            [distance_text],
            point_size=1,
            font_size=14,
            text_color=label_color,
            shape=None,
            always_visible=True,
        )

    @staticmethod
    def create_mesh_from_params(params: dict, color: str = 'orange',
                                z_offset: float = 0.0) -> pv.PolyData:
        """
        根据线圈参数字典生成对应的3D网格（与3D预览显示逻辑保持一致）

        参数：
        params: get_parameters()返回的参数字典
        color: 网格颜色
        z_offset: Z轴偏移量 (mm)

        返回：
        pv.PolyData，参数不合法时返回None
        """
        coil_type = params.get('coil_type')

        if coil_type == 'spiral':
            d_out = params.get('d_out', 0)
            d_in = params.get('d_in', 0)
            n = params.get('n', 0)

            if d_out <= 0 or d_in <= 0 or n <= 0 or d_in >= d_out:
                return None

            turn_radii_mm, turn_weights = CoilVisualizer.planar_turn_geometry(
                params
            )
            derived = params.get("derived_geometry") or {}
            inner_center_radius_mm = derived.get("inner_center_radius_mm")
            outer_center_radius_mm = derived.get("outer_center_radius_mm")

            if params.get('material') == "PCB":
                width = params.get('width', 2)
                thickness = params.get('thickness', 0.035)
                if width <= 0 or thickness <= 0:
                    return None
                return CoilVisualizer.create_pcb_spiral_coil(
                    d_out,
                    d_in,
                    n,
                    width,
                    thickness,
                    color,
                    z_offset,
                    turn_radii_mm=turn_radii_mm,
                    turn_weights=turn_weights,
                    inner_center_radius_mm=inner_center_radius_mm,
                    outer_center_radius_mm=outer_center_radius_mm,
                )
            else:
                wire_diameter = (
                    params.get('wire_diameter')
                    or params.get('tube_outer_diameter')
                    or params.get('bundle_diameter')
                    or 1.0
                )
                if wire_diameter <= 0:
                    return None
                return CoilVisualizer.create_spiral_coil(
                    d_out,
                    d_in,
                    n,
                    wire_diameter,
                    color,
                    z_offset,
                    turn_radii_mm=turn_radii_mm,
                    turn_weights=turn_weights,
                    inner_center_radius_mm=inner_center_radius_mm,
                    outer_center_radius_mm=outer_center_radius_mm,
                )
        else:  # solenoid
            diameter = params.get('diameter', 0)
            length = params.get('length', 0)
            n = params.get('n', 0)
            pitch = params.get('pitch', 0)
            wire_diameter = (
                params.get('wire_diameter')
                or params.get('tube_outer_diameter')
                or params.get('bundle_diameter')
                or 1.0
            )

            if diameter <= 0 or length <= 0 or n <= 0 or pitch <= 0 or wire_diameter <= 0:
                return None

            return CoilVisualizer.create_solenoid_coil(
                diameter, (n - 1) * pitch, n, wire_diameter, color, z_offset
            )

    @staticmethod
    def export_meshes_to_file(meshes: list, filepath: str) -> bool:
        """
        将一个或多个3D网格合并后导出到文件（STL/OBJ/PLY/VTK等，由文件后缀决定）

        参数：
        meshes: pv.PolyData列表（None会被忽略）
        filepath: 保存路径

        返回：
        bool: 是否成功导出（没有有效网格时返回False）
        """
        valid_meshes = [m for m in meshes if m is not None]
        if not valid_meshes:
            return False

        combined = valid_meshes[0]
        for mesh in valid_meshes[1:]:
            combined = combined.merge(mesh)

        combined.save(filepath)
        return True

    @staticmethod
    def add_dimension_annotations(plotter: pv.Plotter, coil_type: str, params: dict):
        """
        在3D视图中添加尺寸标注（标注线+文字），标出当前线圈的关键几何参数

        参数：
        plotter: PyVista绘图器
        coil_type: 'spiral' 或 'solenoid'
        params: 线圈参数字典（get_parameters()返回的内容）
        """
        label_color = 'white'

        def add_dimension(plotter, p1, p2, ext1_from, ext2_from, label_pos, text, color):
            """
            画一条标准工程标注：从实际边缘引出延伸线到偏移后的标注线，
            标注线两端为p1/p2，文字放在标注线之外，避免和线圈本体重叠
            """
            plotter.add_mesh(pv.Line(ext1_from, p1), color=color, line_width=1)
            plotter.add_mesh(pv.Line(ext2_from, p2), color=color, line_width=1)
            plotter.add_mesh(pv.Line(p1, p2), color=color, line_width=2)
            plotter.add_point_labels(
                [label_pos], [text],
                point_size=1, font_size=14, text_color=color,
                shape=None, always_visible=True
            )

        if coil_type == 'spiral':
            geometry = CoilVisualizer.planar_annotation_geometry(params)
            r_out = geometry["outer_radius_mm"]
            r_width_center = geometry["width_reference_center_radius_mm"]
            r_gap_inner_center = geometry["gap_inner_center_radius_mm"]
            r_gap_outer_center = geometry["gap_outer_center_radius_mm"]
            width = geometry["conductor_width_mm"]
            spacing = geometry["spacing_mm"]
            n = geometry["turns"]
            outer_angle = geometry["annotation_angle_rad"]
            # 标签位于线圈包络之外；较大的径向余量可避免不同视角下
            # 中心线半径与线宽文字在投影中重叠。
            margin = max(r_out * 0.30, 13.0)
            dimension_z = max(width * 0.7, 0.6)
            tick_size = max(width * 0.8, 0.8)

            def polar(radius, angle):
                return np.array(
                    [radius * np.cos(angle), radius * np.sin(angle), dimension_z]
                )

            def add_radial_measurement(
                radius_start, radius_end, angle, label_radius, text, color
            ):
                start = polar(radius_start, angle)
                end = polar(radius_end, angle)
                midpoint = (start + end) / 2
                tangent = np.array([-np.sin(angle), np.cos(angle), 0.0])
                for endpoint in (start, end):
                    plotter.add_mesh(
                        pv.Line(
                            endpoint - tangent * tick_size / 2,
                            endpoint + tangent * tick_size / 2,
                        ),
                        color=color,
                        line_width=2,
                    )
                plotter.add_mesh(
                    pv.Line(start, end), color=color, line_width=3
                )
                label_point = polar(label_radius, angle)
                plotter.add_mesh(
                    pv.Line(midpoint, label_point), color=color, line_width=1
                )
                plotter.add_point_labels(
                    [label_point],
                    [text],
                    point_size=1,
                    font_size=12,
                    text_color=color,
                    shape=None,
                    always_visible=True,
                )

            # 主动半径明确量到最外匝中心线；实体外缘由线宽另行推算。
            add_radial_measurement(
                0.0,
                r_out,
                outer_angle,
                r_out + margin * 1.30,
                tr("annotation_outer_radius").format(value=r_out),
                "yellow",
            )

            # 线宽和净间距使用固定、互相分离的方位：线宽在上方，净间距
            # 在下方。它们不再跟随最外匝终点，因此不会和 R_center 重合；
            # 代表匝选在线圈内部，但标注值仍严格对应输入的宽度和净间距。
            add_radial_measurement(
                r_width_center - width / 2,
                r_width_center + width / 2,
                np.pi / 2,
                r_out + margin * 1.20,
                tr("annotation_conductor_width").format(value=width),
                "orange",
            )
            add_radial_measurement(
                r_gap_inner_center + width / 2,
                r_gap_outer_center - width / 2,
                3 * np.pi / 2,
                r_out + margin * 1.15,
                tr("annotation_edge_spacing").format(value=spacing),
                "cyan",
            )

            # 匝数文字放在左上侧，避开下方的净间距标注。
            turns_label_point = polar(r_out + margin * 0.72, 3 * np.pi / 4)
            plotter.add_point_labels(
                [turns_label_point],
                [tr("annotation_turns").format(value=f"{n:g}")],
                point_size=1,
                font_size=12,
                text_color=label_color,
                shape=None,
                always_visible=True,
            )

        else:  # solenoid
            diameter = params.get('diameter', 0)
            length = params.get('length', 0)
            n = params.get('n', 0)
            r = diameter / 2

            margin = max(r * 0.25, 6)
            z_bottom = -length / 2
            z_top = length / 2

            if r > 0:
                z_dim = z_bottom - margin
                add_dimension(
                    plotter,
                    [-r, 0, z_dim], [r, 0, z_dim],
                    [-r, 0, z_bottom], [r, 0, z_bottom],
                    [r + 3, 0, z_dim], f"d = {diameter:.1f} mm",
                    'yellow'
                )

            if length > 0:
                x_dim = r + margin * 1.8
                add_dimension(
                    plotter,
                    [x_dim, 0, z_bottom], [x_dim, 0, z_top],
                    [r, 0, z_bottom], [r, 0, z_top],
                    [x_dim + 3, 0, 0], f"l = {length:.1f} mm",
                    'cyan'
                )

            # 匝数标注放在线圈顶部之外，避开直径/长度标注线
            plotter.add_point_labels(
                [[0, 0, z_top + margin]], [f"n = {float(n):g} 匝"],
                point_size=1, font_size=14, text_color=label_color,
                shape=None, always_visible=True
            )
