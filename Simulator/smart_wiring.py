from PySide6.QtCore import Qt

from PySide6.QtGui import QColor, QPen

from Simulator.wiring import (
    RoutedWireItem,
    routed_points,
    wire_path
)

from Simulator.router import smart_route


class SmartWireItem(RoutedWireItem):

    def __init__(
        self,
        start,
        end,
        component_provider,
        waypoints=(),
        vertical=False
    ):

        self.component_provider = (
            component_provider
        )

        self.route_valid = False

        self.routing_signature = None

        super().__init__(
            start,
            end,
            waypoints,
            vertical
        )

    def refresh(self):

        components = self.component_provider()

        signature = (
            tuple(sorted(
                (
                    id(c),
                    c.pos().x(),
                    c.pos().y(),
                    c.rotation()
                )
                for c in components
            )),
            tuple(
                (p.x(), p.y())
                for p in self.waypoints
            ),
            self.vertical
        )

        if signature == self.routing_signature:

            return

        self.routing_signature = signature

        route = smart_route(
            self.start,
            self.end.position(),
            components,
            self.waypoints,
            self.vertical,
            end=self.end
        )

        self.route_valid = route is not None

        if route is None:

            route = routed_points(
                self.start.position(),
                self.end.position(),
                self.waypoints,
                self.vertical
            )

        self.points = route

        self.setPath(
            wire_path(self.points)
        )

    def paint(self, painter, option, widget=None):

        if self.isSelected():

            color = "#f59e0b"

        elif self.route_valid:

            color = "#22c55e"

        else:

            color = "#ef4444"

        pen = QPen(QColor(color), 2)

        pen.setCosmetic(True)

        if not self.route_valid:

            pen.setStyle(
                Qt.PenStyle.DashLine
            )

        painter.setPen(pen)

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.drawPath(self.path())

