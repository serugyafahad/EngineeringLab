from PySide6.QtCore import Qt, QPointF

from PySide6.QtGui import (
    QColor,
    QPen,
    QPainterPath,
    QPainterPathStroker
)

from PySide6.QtWidgets import (
    QGraphicsPathItem,
    QGraphicsItem
)

from Simulator.components import GRID


WIRE_COLOR = "#22c55e"
PREVIEW_COLOR = "#38bdf8"
SELECTED_COLOR = "#f59e0b"


class Terminal:

    def __init__(self, component, index):

        self.component = component
        self.index = index

    def position(self):

        return QPointF(
            self.component.pins()[self.index]
        )

    def __eq__(self, other):

        return (
            isinstance(other, Terminal)
            and self.component is other.component
            and self.index == other.index
        )

    def __hash__(self):

        return hash(
            (id(self.component), self.index)
        )


def orthogonal_route(start, end):

    start = QPointF(start)
    end = QPointF(end)

    if start.x() == end.x():
        return [start, end]

    if start.y() == end.y():
        return [start, end]

    middle_x = round(
        (start.x() + end.x()) / (2 * GRID)
    ) * GRID

    candidates = [
        start,
        QPointF(middle_x, start.y()),
        QPointF(middle_x, end.y()),
        end
    ]

    points = []

    for point in candidates:

        if not points or point != points[-1]:
            points.append(point)

    return points


def wire_path(points):

    path = QPainterPath()

    if not points:
        return path

    path.moveTo(points[0])

    for point in points[1:]:
        path.lineTo(point)

    return path


class WireItem(QGraphicsPathItem):

    def __init__(self, start, end):

        super().__init__()

        self.start = start
        self.end = end

        self.points = []

        self.setZValue(-1)

        self.setFlag(
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable,
            True
        )

        pen = QPen(QColor(WIRE_COLOR), 2)

        pen.setCosmetic(True)

        self.setPen(pen)

        self.refresh()

    def refresh(self):

        self.points = orthogonal_route(
            self.start.position(),
            self.end.position()
        )

        self.setPath(
            wire_path(self.points)
        )

    def shape(self):

        stroker = QPainterPathStroker()

        stroker.setWidth(10)

        return stroker.createStroke(
            self.path()
        )

    def boundingRect(self):

        return self.path().boundingRect().adjusted(
            -6, -6, 6, 6
        )

    def paint(self, painter, option, widget=None):

        color = (
            SELECTED_COLOR
            if self.isSelected()
            else WIRE_COLOR
        )

        pen = QPen(QColor(color), 2)

        pen.setCosmetic(True)

        painter.setPen(pen)

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.drawPath(self.path())


class WirePreview(QGraphicsPathItem):

    def __init__(self):

        super().__init__()

        self.setZValue(100)

        self.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        pen = QPen(QColor(PREVIEW_COLOR), 1.5)

        pen.setCosmetic(True)

        pen.setStyle(
            Qt.PenStyle.DashLine
        )

        self.setPen(pen)

    def update_route(self, start, end):

        self.setPath(
            wire_path(
                orthogonal_route(start, end)
            )
        )


def nearest_terminal(components, position, tolerance):

    nearest = None

    best_distance = tolerance

    for component in components:

        for index, pin in enumerate(component.pins()):

            distance = (
                QPointF(pin) - position
            ).manhattanLength()

            if distance <= best_distance:

                best_distance = distance

                nearest = Terminal(
                    component,
                    index
                )

    return nearest



# STAGE02_2_ROUTING

def routed_points(start, end, waypoints=(), vertical=False):

    anchors = [
        QPointF(start),
        *[QPointF(p) for p in waypoints],
        QPointF(end)
    ]

    points = [anchors[0]]

    for a, b in zip(anchors, anchors[1:]):

        if a.x() == b.x() or a.y() == b.y():

            candidates = [b]

        elif vertical:

            candidates = [
                QPointF(a.x(), b.y()),
                b
            ]

        else:

            candidates = [
                QPointF(b.x(), a.y()),
                b
            ]

        for point in candidates:

            if point != points[-1]:
                points.append(point)

    # Remove unnecessary collinear intermediate points.

    simplified = []

    for point in points:

        if len(simplified) >= 2:

            a, b = simplified[-2:]

            same_x = a.x() == b.x() == point.x()
            same_y = a.y() == b.y() == point.y()

            forward = (
                (b.x()-a.x())*(point.x()-b.x()) +
                (b.y()-a.y())*(point.y()-b.y())
            ) >= 0

            if (same_x or same_y) and forward:
                simplified.pop()

        simplified.append(point)

    return simplified


class RoutedWireItem(WireItem):

    def __init__(
        self, start, end,
        waypoints=(), vertical=False
    ):

        self.waypoints = [
            QPointF(p) for p in waypoints
        ]

        self.vertical = vertical

        super().__init__(start, end)

    def refresh(self):

        self.points = routed_points(
            self.start.position(),
            self.end.position(),
            self.waypoints,
            self.vertical
        )

        self.setPath(wire_path(self.points))

