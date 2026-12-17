from PySide6.QtCore import QPointF, Qt

from PySide6.QtGui import QColor, QPen

from Simulator.smart_canvas import (
    SchematicView as SmartView
)

from Simulator.components import snap

from Simulator.wiring import (
    WirePreview,
    routed_points,
    wire_path
)

from Simulator.junctions import (
    JunctionItem,
    WireTap,
    nearest_wire_tap,
    split_points,
    distance_squared
)

from Simulator.branch_wiring import (
    BranchWireItem,
    branch_route
)


class FreeEndpoint:

    def __init__(self, point):

        self.point = QPointF(point)

    def position(self):

        return QPointF(self.point)


class SchematicView(SmartView):

    def __init__(self):

        self.junctions = []

        self.branch_signature = None

        super().__init__()

    def cancel(self):

        self.branch_signature = None

        super().cancel()

    def connection_target(
        self, position, include_wires=True
    ):

        terminal = self.find_terminal(position)

        if terminal is not None:

            return terminal, False

        tolerance = 10 / max(
            abs(self.transform().m11()),
            0.01
        )

        nearby = [
            junction
            for junction in self.junctions
            if distance_squared(
                junction.position(),
                position
            ) <= tolerance ** 2
        ]

        if nearby:

            junction = min(
                nearby,
                key=lambda j: distance_squared(
                    j.position(), position
                )
            )

            return junction, False

        if include_wires:

            return nearest_wire_tap(
                self.wires,
                position,
                tolerance
            )

        return None, False

    def start_connection(self, endpoint):

        self.begin_wire()

        self.wire_start = endpoint

        self.wire_preview = WirePreview()

        self.scene().addItem(
            self.wire_preview
        )

        self.branch_signature = None

        self.highlight_terminal(endpoint)

        self.message.emit(
            "Select a pin, wire or junction. "
            "Double-click empty space to finish "
            "at a floating junction."
        )

    def update_wire_preview(self, position):

        if (
            self.wire_start is None
            or self.wire_preview is None
        ):

            return

        target, ambiguous = (
            self.connection_target(position)
        )

        self.highlight_terminal(target)

        end = (
            target
            if target is not None
            else FreeEndpoint(snap(position))
        )

        signature = (
            self.wire_start.position().x(),
            self.wire_start.position().y(),
            end.position().x(),
            end.position().y(),
            tuple(
                (p.x(), p.y())
                for p in self.waypoints
            ),
            self.vertical_first,
            ambiguous,
            tuple(sorted(
                (
                    id(c),
                    c.pos().x(),
                    c.pos().y(),
                    c.rotation()
                )
                for c in self.components()
            ))
        )

        if signature == self.branch_signature:

            return

        self.branch_signature = signature

        route = branch_route(
            self.wire_start,
            end,
            self.components(),
            self.waypoints,
            self.vertical_first
        )

        valid = (
            route is not None
            and not ambiguous
        )

        if route is None:

            route = routed_points(
                self.wire_start.position(),
                end.position(),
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

    def register_junction(self, junction):

        self.scene().addItem(junction)

        self.junctions.append(junction)

    def register_wire(self, wire):

        self.scene().addItem(wire)

        self.wires.append(wire)

    def remove_wire(self, wire):

        if wire in self.wires:

            self.scene().removeItem(wire)

            self.wires.remove(wire)

    def prepare_endpoint(self, endpoint):

        if isinstance(endpoint, WireTap):

            original = endpoint.wire

            if original not in self.wires:

                raise ValueError(
                    "The target wire no longer exists."
                )

            junction = JunctionItem(
                endpoint.position()
            )

            left, right = split_points(
                endpoint
            )

            first = BranchWireItem(
                original.start,
                junction,
                self.components,
                left[1:-1],
                initial_points=left
            )

            second = BranchWireItem(
                junction,
                original.end,
                self.components,
                right[1:-1],
                initial_points=right
            )

            return junction, (
                original,
                junction,
                first,
                second
            )

        if isinstance(endpoint, FreeEndpoint):

            junction = JunctionItem(
                endpoint.position()
            )

            return junction, (
                None,
                junction,
                None,
                None
            )

        return endpoint, None

    def commit_endpoint(self, operation):

        if operation is None:

            return

        original, junction, first, second = (
            operation
        )

        self.register_junction(junction)

        if original is not None:

            self.remove_wire(original)

            self.register_wire(first)

            self.register_wire(second)

    def finish_connection(self, target):

        source = self.wire_start

        if source is None:

            return False

        if (
            isinstance(source, WireTap)
            and isinstance(target, WireTap)
            and source.wire is target.wire
        ):

            self.message.emit(
                "Both points are already on the "
                "same wire."
            )

            return False

        if source == target:

            self.message.emit(
                "Select a different endpoint."
            )

            return False

        if source.position() == target.position():

            self.message.emit(
                "Endpoints occupy the same position."
            )

            return False

        for wire in self.wires:

            if (
                wire.start == source
                and wire.end == target
            ) or (
                wire.start == target
                and wire.end == source
            ):

                self.message.emit(
                    "Connection already exists."
                )

                return False

        route = branch_route(
            source,
            target,
            self.components(),
            self.waypoints,
            self.vertical_first
        )

        if route is None:

            self.message.emit(
                "No clear branch route found."
            )

            return False

        # Prepare all objects before modifying
        # the schematic or splitting any wire.

        try:

            start, operation_a = (
                self.prepare_endpoint(source)
            )

            end, operation_b = (
                self.prepare_endpoint(target)
            )

            wire = BranchWireItem(
                start,
                end,
                self.components,
                self.waypoints,
                self.vertical_first,
                initial_points=route
            )

        except ValueError as error:

            self.message.emit(str(error))

            return False

        self.commit_endpoint(operation_a)

        self.commit_endpoint(operation_b)

        self.register_wire(wire)

        self.cancel()

        self.message.emit(
            f"Connection completed | "
            f"{len(self.wires)} wires | "
            f"{len(self.junctions)} junctions"
        )

        return True

    def mousePressEvent(self, event):

        self.wire_press = False

        if (
            event.button() != Qt.MouseButton.LeftButton
            or self.placing is not None
            or self.pan_start is not None
        ):

            super().mousePressEvent(event)

            return

        position = self.mapToScene(
            event.position().toPoint()
        )

        self.last_cursor_position = QPointF(
            position
        )

        modifiers = event.modifiers()

        shift = bool(
            modifiers
            & Qt.KeyboardModifier.ShiftModifier
        )

        ctrl = bool(
            modifiers
            & Qt.KeyboardModifier.ControlModifier
        )

        include_wires = (
            self.wire_start is not None
            or self.wiring_mode
            or shift
        )

        target, ambiguous = (
            self.connection_target(
                position,
                include_wires
            )
        )

        if ambiguous:

            self.wire_press = True

            self.message.emit(
                "Ambiguous wire crossover. "
                "Choose a point away from "
                "the intersection."
            )

            event.accept()

            return

        if self.wire_start is not None:

            if target is not None:

                self.wire_press = True

                self.finish_connection(target)

                event.accept()

                return

        elif target is not None and not ctrl:

            self.start_connection(target)

            self.wire_press = True

            event.accept()

            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):

        super().mouseMoveEvent(event)

        if (
            self.wire_start is not None
            or self.placing is not None
            or self.pan_start is not None
            or event.buttons()
            != Qt.MouseButton.NoButton
        ):

            return

        position = self.mapToScene(
            event.position().toPoint()
        )

        target, ambiguous = (
            self.connection_target(position)
        )

        self.highlight_terminal(target)

        if ambiguous:

            self.hide_pin_marker()

    def mouseDoubleClickEvent(self, event):

        if (
            self.wire_start is not None
            and event.button()
            == Qt.MouseButton.LeftButton
        ):

            position = self.mapToScene(
                event.position().toPoint()
            )

            target, ambiguous = (
                self.connection_target(position)
            )

            if not ambiguous:

                if target is None:

                    target = FreeEndpoint(
                        snap(position)
                    )

                self.finish_connection(target)

            self.wire_press = True

            event.accept()

            return

        super().mouseDoubleClickEvent(event)

    def cleanup_junctions(self):

        for junction in self.junctions[:]:

            attached = [
                wire
                for wire in self.wires
                if wire.start is junction
                or wire.end is junction
            ]

            if not attached:

                self.scene().removeItem(
                    junction
                )

                self.junctions.remove(
                    junction
                )

    def delete_selected(self):

        super().delete_selected()

        self.cleanup_junctions()

    def clear_wiring(self):

        super().clear_wiring()

        for junction in self.junctions[:]:

            self.scene().removeItem(
                junction
            )

        self.junctions.clear()

