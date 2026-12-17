from PySide6.QtCore import Qt

from PySide6.QtGui import QColor, QPen

from Simulator.modeless_canvas import (
    SchematicView as ModelessView
)

from Simulator.components import snap

from Simulator.router import smart_route

from Simulator.smart_wiring import SmartWireItem

from Simulator.wiring import (
    wire_path,
    routed_points
)


class SchematicView(ModelessView):

    def __init__(self):

        self.preview_signature = None

        super().__init__()

    def cancel(self):

        self.preview_signature = None

        super().cancel()

    def update_wire_preview(self, position):

        if (
            self.wire_start is None
            or self.wire_preview is None
        ):

            return

        terminal = self.find_terminal(position)

        destination = (
            terminal.position()
            if terminal is not None
            else snap(position)
        )

        components = self.components()

        signature = (
            self.wire_start,
            terminal,
            destination.x(),
            destination.y(),
            tuple(
                (p.x(), p.y())
                for p in self.waypoints
            ),
            self.vertical_first,
            tuple(sorted(
                (
                    id(c),
                    c.pos().x(),
                    c.pos().y(),
                    c.rotation()
                )
                for c in components
            ))
        )

        self.highlight_terminal(terminal)

        if signature == self.preview_signature:

            return

        self.preview_signature = signature

        route = smart_route(
            self.wire_start,
            destination,
            components,
            self.waypoints,
            self.vertical_first,
            end=terminal
        )

        valid = route is not None

        if route is None:

            route = routed_points(
                self.wire_start.position(),
                destination,
                self.waypoints,
                self.vertical_first
            )

        pen = QPen(
            QColor(
                "#38bdf8" if valid
                else "#ef4444"
            ),
            1.5
        )

        pen.setCosmetic(True)

        pen.setStyle(
            Qt.PenStyle.DashLine
        )

        self.wire_preview.setPen(pen)

        self.wire_preview.setPath(
            wire_path(route)
        )

    def add_wire(self, start, end):

        if start == end:

            self.message.emit(
                "Select a different terminal."
            )

            return False

        for wire in self.wires:

            if (
                wire.start == start
                and wire.end == end
            ) or (
                wire.start == end
                and wire.end == start
            ):

                self.message.emit(
                    "Connection already exists."
                )

                return False

        wire = SmartWireItem(
            start,
            end,
            self.components,
            self.waypoints,
            self.vertical_first
        )

        if not wire.route_valid:

            self.message.emit(
                "No clear route found. "
                "Remove a waypoint or reposition "
                "the components."
            )

            return False

        self.scene().addItem(wire)

        self.wires.append(wire)

        self.preview_signature = None

        return True

    def refresh_wires(self):

        super().refresh_wires()

        blocked = sum(
            not getattr(wire, "route_valid", True)
            for wire in self.wires
        )

        if blocked:

            self.message.emit(
                f"{blocked} wire(s) require rerouting. "
                "Move components to restore clearance."
            )

