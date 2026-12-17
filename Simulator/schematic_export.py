from pathlib import Path
from datetime import datetime
from math import ceil

from PySide6.QtCore import (
    Qt,
    QRectF,
    QSize
)

from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPdfWriter,
    QPageSize,
    QPageLayout,
    QBrush,
    QFont
)

from PySide6.QtWidgets import (
    QApplication,
    QGraphicsSimpleTextItem
)

from PySide6.QtSvg import QSvgGenerator

from Simulator.canvas import SchematicScene

from Simulator.project_adapter import (
    serialize_canvas,
    prepare_project
)


OUTPUT_FOLDER = (
    Path(__file__).resolve().parents[1]
    / "Outputs"
    / "Circuits"
    / "Simulator"
    / "Schematics"
)


class ExportError(Exception):
    pass


class SchematicExporter:

    def __init__(self, canvas):

        self.canvas = canvas

    def build_scene(
        self,
        theme="Current",
        include_grid=False,
        include_nodes=False
    ):

        data = serialize_canvas(
            self.canvas
        )

        if not data["components"] and not data["wires"]:

            raise ExportError(
                "The schematic is empty."
            )

        components, junctions, wires = (
            prepare_project(
                self.canvas,
                data
            )
        )

        scene = SchematicScene()

        scene.export_mode = True

        if theme == "Current":

            original = self.canvas.scene()

            for attribute in (
                "foreground",
                "background",
                "grid_color"
            ):

                setattr(
                    scene,
                    attribute,
                    QColor(
                        getattr(original, attribute)
                    )
                )

        else:

            scene.set_theme(
                theme == "Dark"
            )

        scene.grid_visible = include_grid

        for component in components:

            scene.addItem(component)

        for junction in junctions:

            scene.addItem(junction)

        for wire in wires:

            scene.addItem(wire)

        if include_nodes:

            from Simulator.schematic_adapter import (
                circuit_from_canvas
            )

            from Simulator.Engine.connectivity import (
                identify_nodes
            )

            result = identify_nodes(
                circuit_from_canvas(self.canvas)
            )

            from Simulator.wiring import Terminal

            positions = {}

            for junction in junctions:

                identity = f"J:{junction.name}"

                node = result.node_of(identity)

                positions.setdefault(
                    node,
                    junction.position()
                )

            for component in components:

                for index in range(
                    len(component.pins())
                ):

                    identity = (
                        f"C:{component.name}:{index}"
                    )

                    node = result.node_of(identity)

                    point = Terminal(
                        component, index
                    ).position()

                    positions.setdefault(
                        node, point
                    )

            for node, point in positions.items():

                label = QGraphicsSimpleTextItem(
                    node
                )

                node_font = QFont("Arial")
                node_font.setPixelSize(12)

                label.setFont(node_font)

                label.setBrush(
                    QBrush(QColor("#0ea5e9"))
                )

                label.setPos(
                    point.x() + 8,
                    point.y() - 18
                )

                label.setZValue(100)

                scene.addItem(label)

        bounds = calculate_export_bounds(scene)

        bounds = bounds.adjusted(
            -20, -20, 20, 20
        )

        if (
            bounds.width() <= 0
            or bounds.height() <= 0
        ):

            raise ExportError(
                "Invalid schematic bounds."
            )

        scene.setSceneRect(bounds)

        return scene, bounds

    @staticmethod
    def render(scene, device, target, bounds):

        painter = QPainter()

        if not painter.begin(device):

            raise ExportError(
                "Unable to initialize export painter."
            )

        try:

            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            painter.setRenderHint(
                QPainter.RenderHint.TextAntialiasing
            )

            scene.render(
                painter,
                target,
                bounds,
                Qt.AspectRatioMode.KeepAspectRatio
            )

        finally:

            painter.end()

    def image(
        self,
        scale=3,
        theme="Current",
        include_grid=False,
        include_nodes=False
    ):

        scene, bounds = self.build_scene(
            theme,
            include_grid,
            include_nodes
        )

        scale = max(1, min(4, int(scale)))

        # Limit raster allocation on lower-memory PCs.

        scale = min(
            scale,
            6000 / bounds.width(),
            6000 / bounds.height(),
            (24000000 /
             (bounds.width() * bounds.height())) ** 0.5
        )

        width = max(
            1, ceil(bounds.width() * scale)
        )

        height = max(
            1, ceil(bounds.height() * scale)
        )

        image = QImage(
            width,
            height,
            QImage.Format.Format_ARGB32
        )

        if image.isNull():

            raise ExportError(
                "Unable to allocate schematic image."
            )

        image.fill(scene.background)

        image.setDotsPerMeterX(11811)

        image.setDotsPerMeterY(11811)

        self.render(
            scene,
            image,
            QRectF(0, 0, width, height),
            bounds
        )

        return image

    def export(
        self,
        path,
        scale=3,
        theme="Current",
        include_grid=False,
        include_nodes=False
    ):

        path = Path(path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        extension = path.suffix.lower()

        if extension == ".png":

            image = self.image(
                scale,
                theme,
                include_grid,
                include_nodes
            )

            if not image.save(str(path)):

                raise ExportError(
                    "PNG export failed."
                )

        elif extension in (".svg", ".pdf"):

            scene, bounds = self.build_scene(
                theme,
                include_grid,
                include_nodes
            )

            width = max(
                1, ceil(bounds.width())
            )

            height = max(
                1, ceil(bounds.height())
            )

            if extension == ".svg":

                generator = QSvgGenerator()

                generator.setFileName(
                    str(path)
                )

                generator.setSize(
                    QSize(width, height)
                )

                generator.setViewBox(
                    QRectF(
                        0, 0, width, height
                    )
                )

                generator.setTitle(
                    "EngineeringLab Circuit"
                )

                generator.setDescription(
                    "Vector schematic exported "
                    "from EngineeringLab."
                )

                self.render(
                    scene,
                    generator,
                    QRectF(
                        0, 0, width, height
                    ),
                    bounds
                )

            else:

                writer = QPdfWriter(
                    str(path)
                )

                writer.setResolution(300)

                writer.setTitle(
                    "EngineeringLab Circuit"
                )

                writer.setCreator(
                    "EngineeringLab"
                )

                writer.setPageSize(
                    QPageSize(
                        QPageSize.PageSizeId.A4
                    )
                )

                writer.setPageOrientation(
                    QPageLayout.Orientation.Landscape
                    if width > height
                    else QPageLayout.Orientation.Portrait
                )

                target = QRectF(
                    0, 0,
                    writer.width(),
                    writer.height()
                )

                self.render(
                    scene,
                    writer,
                    target,
                    bounds
                )

                del writer

        else:

            raise ExportError(
                "Unsupported export format."
            )

        if (
            not path.exists()
            or path.stat().st_size == 0
        ):

            raise ExportError(
                "Export file was not created."
            )

        return path

    def copy_to_clipboard(self, **options):

        image = self.image(**options)

        QApplication.clipboard().setImage(
            image
        )

        return image

    @staticmethod
    def automatic_path(name, extension):

        safe_name = "".join(
            c if c.isalnum() or c in "-_"
            else "_"
            for c in name
        ).strip("_")

        safe_name = safe_name[:80] or "Schematic"

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        return OUTPUT_FOLDER / (
            f"{safe_name}_{timestamp}.{extension}"
        )



# STAGE04_4_3_EXPORT_GEOMETRY

from PySide6.QtGui import QFontMetricsF

from Simulator.components import (
    ComponentItem,
    LIBRARY,
    schematic_font
)


def calculate_export_bounds(scene):

    bounds = QRectF()

    for item in scene.items():

        if not item.isVisible():
            continue

        if isinstance(item, ComponentItem):

            # Use electrical symbol geometry instead
            # of the oversized interactive boundary.

            local = item.shape().boundingRect()

            local = local.adjusted(
                -5, -5, 5, 5
            )

            rect = item.mapToScene(
                local
            ).boundingRect()

            if item.kind != "GND":

                unit = LIBRARY[item.kind][2]

                if item.kind.startswith("S"):

                    from Simulator.Engine.switching import state_text

                    label = (
                        f"{item.name}: "
                        f"{state_text(item.value)}"
                    )

                elif item.kind in ("RVM", "VAM"):

                    label = item.name

                else:

                    label = (
                        f"{item.name}: "
                        f"{item.value} {unit}"
                    )

                font = schematic_font(
                    9, exporting=True
                )

                metrics = QFontMetricsF(font)

                width = (
                    metrics.horizontalAdvance(label)
                    + 6
                )

                height = metrics.height() + 4

                # Labels remain horizontal,
                # regardless of component rotation.

                if int(item.rotation()) % 180:

                    center_x = 82.5
                    center_y = 0

                else:

                    center_x = 0
                    center_y = -29

                origin = item.scenePos()

                label_rect = QRectF(
                    origin.x() + center_x - width / 2,
                    origin.y() + center_y - height / 2,
                    width,
                    height
                )

                rect = rect.united(label_rect)

        else:

            rect = item.sceneBoundingRect()

        if bounds.isNull():

            bounds = QRectF(rect)

        else:

            bounds = bounds.united(rect)

    return bounds


# STAGE05_2A_SWITCH_EXPORT
