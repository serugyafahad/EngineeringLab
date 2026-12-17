from PySide6.QtCore import Qt, QPointF

from PySide6.QtGui import (
    QColor,
    QPen,
    QBrush
)

from PySide6.QtWidgets import QGraphicsEllipseItem

from Simulator.connected_canvas import (
    SchematicView as ConnectedView
)

from Simulator.components import snap

from Simulator.wiring import (
    RoutedWireItem,
    routed_points,
    wire_path
)


class SchematicView(ConnectedView):

    def __init__(self):

        self.waypoints = []
        self.vertical_first = False
        self.pin_marker = None
        self.last_cursor_position = None
        self.wire_press = False

        super().__init__()

    # -----------------------------------------
    # TERMINAL HIGHLIGHTING
    # -----------------------------------------

    def hide_pin_marker(self):

        if self.pin_marker is not None:
            self.pin_marker.hide()

    def highlight_terminal(self, terminal):

        if terminal is None:
            self.hide_pin_marker()
            return

        if self.pin_marker is None:

            self.pin_marker = QGraphicsEllipseItem(
                -6, -6, 12, 12
            )

            pen = QPen(QColor("#22c55e"), 2)
            pen.setCosmetic(True)

            self.pin_marker.setPen(pen)

            self.pin_marker.setBrush(
                QBrush(QColor(34, 197, 94, 55))
            )

            self.pin_marker.setFlag(
                self.pin_marker.GraphicsItemFlag
                .ItemIgnoresTransformations,
                True
            )

            self.pin_marker.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )

            self.pin_marker.setZValue(150)

            self.scene().addItem(
                self.pin_marker
            )

        self.pin_marker.setPos(
            terminal.position()
        )

        self.pin_marker.show()

    # -----------------------------------------
    # WIRING OPERATIONS
    # -----------------------------------------

    def cancel(self):

        self.waypoints.clear()

        self.hide_pin_marker()

        super().cancel()

    def begin_wire(self):

        super().begin_wire()

        self.vertical_first = False

        self.message.emit(
            "Select a terminal to begin wiring."
        )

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

        points = routed_points(
            self.wire_start.position(),
            destination,
            self.waypoints,
            self.vertical_first
        )

        self.wire_preview.setPath(
            wire_path(points)
        )

        self.highlight_terminal(terminal)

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

        wire = RoutedWireItem(
            start,
            end,
            self.waypoints,
            self.vertical_first
        )

        self.scene().addItem(wire)

        self.wires.append(wire)

        return True

    # -----------------------------------------
    # MOUSE INTERACTION
    # -----------------------------------------

    def mouseMoveEvent(self, event):

        position = self.mapToScene(
            event.position().toPoint()
        )

        self.last_cursor_position = QPointF(
            position
        )

        if (
            self.placing is not None
            or self.pan_start is not None
            or event.buttons()
            != Qt.MouseButton.NoButton
        ):

            self.hide_pin_marker()

            super().mouseMoveEvent(event)

            return

        if self.wire_start is not None:

            self.update_wire_preview(position)

            event.accept()
            return

        super().mouseMoveEvent(event)

        terminal = self.find_terminal(position)

        self.highlight_terminal(terminal)

        if terminal is not None:

            self.setCursor(
                Qt.CursorShape.CrossCursor
            )

        elif not self.wiring_mode:

            self.unsetCursor()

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

        terminal = self.find_terminal(position)

        # Automatically start wiring from a pin.

        if (
            self.wire_start is None
            and terminal is not None
        ):

            ctrl = bool(
                event.modifiers()
                & Qt.KeyboardModifier.ControlModifier
            )

            if not self.wiring_mode and ctrl:

                super().mousePressEvent(event)
                return

            if not self.wiring_mode:
                self.begin_wire()

            self.wire_press = True

            super().mousePressEvent(event)

            self.highlight_terminal(terminal)

            return

        # Complete the wire at another terminal.

        if (
            self.wire_start is not None
            and terminal is not None
        ):

            self.wire_press = True

            connected = self.add_wire(
                self.wire_start,
                terminal
            )

            if connected:

                self.cancel()

                self.message.emit(
                    "Wire connected. Click another pin "
                    "to begin a new connection."
                )

            event.accept()
            return

        # Clicking empty space anchors a waypoint.

        if self.wire_start is not None:

            point = snap(position)

            current = (
                self.waypoints[-1]
                if self.waypoints
                else self.wire_start.position()
            )

            if point != current:

                self.waypoints.append(
                    QPointF(point)
                )

            self.update_wire_preview(position)

            self.message.emit(
                f"Waypoints: {len(self.waypoints)} | "
                "Tab: change direction | "
                "Backspace: undo | Esc: cancel"
            )

            self.wire_press = True

            event.accept()
            return

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        if (
            self.wire_press
            and event.button()
            == Qt.MouseButton.LeftButton
        ):

            self.wire_press = False

            event.accept()
            return

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):

        position = self.mapToScene(
            event.position().toPoint()
        )

        if (
            self.wiring_mode
            or self.find_terminal(position) is not None
        ):

            event.accept()
            return

        super().mouseDoubleClickEvent(event)

    def leaveEvent(self, event):

        self.hide_pin_marker()

        super().leaveEvent(event)

    # -----------------------------------------
    # KEYBOARD INTERACTION
    # -----------------------------------------

    def keyPressEvent(self, event):

        if self.wire_start is not None:

            key = event.key()

            if key == Qt.Key.Key_Tab:

                self.vertical_first = (
                    not self.vertical_first
                )

                if self.last_cursor_position is not None:

                    self.update_wire_preview(
                        self.last_cursor_position
                    )

                direction = (
                    "Vertical first"
                    if self.vertical_first
                    else "Horizontal first"
                )

                self.message.emit(direction)

                event.accept()
                return

            if key == Qt.Key.Key_Backspace:

                if self.waypoints:

                    self.waypoints.pop()

                    if self.last_cursor_position is not None:

                        self.update_wire_preview(
                            self.last_cursor_position
                        )

                    self.message.emit(
                        "Last waypoint removed."
                    )

                else:

                    self.cancel()

                event.accept()
                return

            if key == Qt.Key.Key_Delete:

                self.cancel()

                event.accept()
                return

        super().keyPressEvent(event)

    def focusNextPrevChild(self, next):

        if self.wire_start is not None:

            self.vertical_first = (
                not self.vertical_first
            )

            if self.last_cursor_position is not None:

                self.update_wire_preview(
                    self.last_cursor_position
                )

            return True

        return super().focusNextPrevChild(next)

