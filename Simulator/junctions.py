from itertools import count

from PySide6.QtCore import QPointF, Qt

from PySide6.QtGui import (
    QColor,
    QPen,
    QBrush
)

from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem
)

from Simulator.router import STEP


junction_ids = count(1)


class JunctionItem(QGraphicsEllipseItem):

    def __init__(self, position):

        super().__init__(-4, -4, 8, 8)

        self.name = f"J{next(junction_ids)}"

        self.component = self

        self.index = 0

        self.kind = "JUNCTION"

        self.setPos(QPointF(position))

        self.setZValue(20)

        self.setFlag(
            QGraphicsItem.GraphicsItemFlag
            .ItemIsSelectable,
            True
        )

        self.setFlag(
            QGraphicsItem.GraphicsItemFlag
            .ItemIgnoresTransformations,
            True
        )

        self.setPen(
            QPen(Qt.PenStyle.NoPen)
        )

        self.setBrush(
            QBrush(QColor("#22c55e"))
        )

        self.setToolTip(self.name)

    def position(self):

        return QPointF(self.pos())

    def paint(self, painter, option, widget=None):

        color = (
            "#f59e0b"
            if self.isSelected()
            else "#22c55e"
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QBrush(QColor(color))
        )

        painter.drawEllipse(self.rect())


class WireTap:

    def __init__(self, wire, point, segment):

        self.wire = wire

        self.point = QPointF(point)

        self.segment = segment

    def position(self):

        return QPointF(self.point)


def distance_squared(a, b):

    return (
        (a.x() - b.x()) ** 2 +
        (a.y() - b.y()) ** 2
    )


def project_to_segment(point, a, b):

    if a.x() == b.x():

        y = max(
            min(a.y(), b.y()),
            min(
                max(a.y(), b.y()),
                point.y()
            )
        )

        return QPointF(a.x(), y)

    if a.y() == b.y():

        x = max(
            min(a.x(), b.x()),
            min(
                max(a.x(), b.x()),
                point.x()
            )
        )

        return QPointF(x, a.y())

    return None


def nearest_wire_tap(wires, position, tolerance):

    candidates = []

    for wire in wires:

        if not getattr(
            wire, "route_valid", True
        ):

            continue

        best = None

        for index, (a, b) in enumerate(
            zip(wire.points, wire.points[1:])
        ):

            projected = project_to_segment(
                position, a, b
            )

            if projected is None:

                continue

            distance = distance_squared(
                position, projected
            )

            if distance > tolerance ** 2:

                continue

            if a.x() == b.x():

                projected.setY(
                    max(
                        min(a.y(), b.y()),
                        min(
                            max(a.y(), b.y()),
                            round(projected.y() / STEP)
                            * STEP
                        )
                    )
                )

            else:

                projected.setX(
                    max(
                        min(a.x(), b.x()),
                        min(
                            max(a.x(), b.x()),
                            round(projected.x() / STEP)
                            * STEP
                        )
                    )
                )

            if projected in (
                wire.start.position(),
                wire.end.position()
            ):

                continue

            if best is None or distance < best[0]:

                best = (
                    distance,
                    WireTap(wire, projected, index)
                )

        if best is not None:

            candidates.append(best)

    if not candidates:

        return None, False

    candidates.sort(key=lambda item: item[0])

    # Do not silently connect at an ambiguous crossover.

    if len(candidates) > 1:

        if abs(
            candidates[0][0] -
            candidates[1][0]
        ) < 1.0:

            return None, True

    return candidates[0][1], False


def split_points(tap):

    points = tap.wire.points

    left = [
        *points[:tap.segment + 1],
        tap.position()
    ]

    right = [
        tap.position(),
        *points[tap.segment + 1:]
    ]

    def remove_duplicates(items):

        result = []

        for point in items:

            if not result or point != result[-1]:

                result.append(QPointF(point))

        return result

    return (
        remove_duplicates(left),
        remove_duplicates(right)
    )

