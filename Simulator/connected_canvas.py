from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGraphicsView

from Simulator.canvas import SchematicView as BaseView

from Simulator.components import snap

from Simulator.wiring import (
    WireItem,
    WirePreview,
    nearest_terminal
)


class SchematicView(BaseView):

    def __init__(self):

        self.wires = []

        self.wiring_mode = False

        self.wire_start = None

        self.wire_preview = None

        super().__init__()

    def begin_wire(self):

        self.cancel()

        self.wiring_mode = True

        self.scene().clearSelection()

        self.setDragMode(
            QGraphicsView.DragMode.NoDrag
        )

        self.setCursor(
            Qt.CursorShape.CrossCursor
        )

        self.setFocus()

        self.message.emit(
            "Wiring mode: select the first terminal."
        )

    def cancel(self):

        if self.wire_preview is not None:

            self.scene().removeItem(
                self.wire_preview
            )

            self.wire_preview = None

        self.wire_start = None

        self.wiring_mode = False

        super().cancel()

    def find_terminal(self, position):

        scale = max(
            abs(self.transform().m11()),
            0.01
        )

        tolerance = 12 / scale

        return nearest_terminal(
            self.components(),
            position,
            tolerance
        )

    def add_wire(self, start, end):

        if start == end:

            self.message.emit(
                "Cannot connect a terminal to itself."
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
                    "These terminals are already connected."
                )

                return False

        wire = WireItem(start, end)

        self.scene().addItem(wire)

        self.wires.append(wire)

        self.message.emit(
            f"Connected "
            f"{start.component.name}:{start.index + 1}"
            f" to "
            f"{end.component.name}:{end.index + 1}"
        )

        return True

    def mousePressEvent(self, event):

        if (
            self.wiring_mode
            and event.button() == Qt.MouseButton.LeftButton
        ):

            self.setFocus()

            position = self.mapToScene(
                event.position().toPoint()
            )

            terminal = self.find_terminal(position)

            if terminal is None:

                self.message.emit(
                    "Move closer to a component terminal."
                )

                event.accept()

                return

            if self.wire_start is None:

                self.wire_start = terminal

                self.wire_preview = WirePreview()

                self.scene().addItem(
                    self.wire_preview
                )

                self.wire_preview.update_route(
                    terminal.position(),
                    terminal.position()
                )

                self.message.emit(
                    "Select the destination terminal."
                )

            else:

                connected = self.add_wire(
                    self.wire_start,
                    terminal
                )

                if connected:

                    if self.wire_preview is not None:

                        self.scene().removeItem(
                            self.wire_preview
                        )

                    self.wire_preview = None

                    self.wire_start = None

            event.accept()

            return

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):

        if (
            self.wiring_mode
            and self.wire_start is not None
            and self.pan_start is None
        ):

            position = self.mapToScene(
                event.position().toPoint()
            )

            terminal = self.find_terminal(position)

            destination = (
                terminal.position()
                if terminal is not None
                else snap(position)
            )

            self.wire_preview.update_route(
                self.wire_start.position(),
                destination
            )

            event.accept()

            return

        super().mouseMoveEvent(event)

        if self.drag_positions:
            self.refresh_wires()

    def mouseReleaseEvent(self, event):

        super().mouseReleaseEvent(event)

        self.refresh_wires()

        if self.wiring_mode:

            self.setCursor(
                Qt.CursorShape.CrossCursor
            )

    def mouseDoubleClickEvent(self, event):

        if self.wiring_mode:

            event.accept()

            return

        super().mouseDoubleClickEvent(event)

    def refresh_wires(self):

        for wire in self.wires:

            wire.refresh()

    def rotate_component(self, direction=1):

        super().rotate_component(direction)

        self.refresh_wires()

    def move_selected(self, dx, dy):

        super().move_selected(dx, dy)

        self.refresh_wires()

    def delete_selected(self):

        self.cancel()

        selected = set(
            self.scene().selectedItems()
        )

        for wire in self.wires[:]:

            if (
                wire in selected
                or wire.start.component in selected
                or wire.end.component in selected
            ):

                self.scene().removeItem(wire)

                self.wires.remove(wire)

        super().delete_selected()

    def clear_wiring(self):

        self.cancel()

        for wire in self.wires[:]:

            self.scene().removeItem(wire)

        self.wires.clear()

    def keyPressEvent(self, event):

        if (
            event.key() == Qt.Key.Key_W
            and event.modifiers()
            == Qt.KeyboardModifier.NoModifier
        ):

            self.begin_wire()

            event.accept()

            return

        super().keyPressEvent(event)

