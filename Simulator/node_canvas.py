from PySide6.QtCore import Qt

from PySide6.QtGui import QColor, QFont

from PySide6.QtWidgets import (
    QGraphicsSimpleTextItem,
    QGraphicsItem
)

from Simulator.junction_canvas import (
    SchematicView as JunctionView
)

from Simulator.schematic_adapter import (
    circuit_from_canvas
)

from Simulator.Engine.connectivity import (
    identify_nodes
)


class SchematicView(JunctionView):

    def __init__(self):

        self.show_nodes = False

        self.node_labels = []

        super().__init__()

    def clear_node_labels(self):

        for label in self.node_labels:

            if label.scene() is not None:

                self.scene().removeItem(label)

        self.node_labels.clear()

    def refresh_node_labels(self):

        self.clear_node_labels()

        if not self.show_nodes:
            return

        try:

            circuit = circuit_from_canvas(
                self
            )

            result = identify_nodes(
                circuit
            )

        except Exception:

            return

        positions = {}

        # Prefer existing junction positions.

        for junction in self.junctions:

            identity = (
                f"J:{junction.name}"
            )

            node = result.node_of(
                identity
            )

            positions.setdefault(
                node,
                junction.position()
            )

        # Use component terminals for nodes
        # that have no explicit junction.

        for component in sorted(
            self.components(),
            key=lambda c: c.name
        ):

            for index, pin in enumerate(
                component.pins()
            ):

                identity = (
                    f"C:{component.name}:{index}"
                )

                node = result.node_of(
                    identity
                )

                positions.setdefault(
                    node,
                    pin
                )

        for node, position in positions.items():

            label = QGraphicsSimpleTextItem(
                node
            )

            label.setFont(
                QFont("Arial", 9)
            )

            label.setBrush(
                QColor("#0ea5e9")
            )

            label.setFlag(
                QGraphicsItem.GraphicsItemFlag
                .ItemIgnoresTransformations,
                True
            )

            label.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )

            label.setZValue(100)

            self.scene().addItem(label)

            offset = self.mapToScene(
                8, -18
            ) - self.mapToScene(0, 0)

            label.setPos(position + offset)

            self.node_labels.append(label)

    def toggle_nodes(self):

        self.show_nodes = (
            not self.show_nodes
        )

        self.refresh_node_labels()

        self.message.emit(
            "Electrical node labels "
            + (
                "enabled."
                if self.show_nodes
                else "disabled."
            )
        )

    def finish_connection(self, target):

        success = super().finish_connection(
            target
        )

        if success:

            self.refresh_node_labels()

        return success

    def mouseReleaseEvent(self, event):

        super().mouseReleaseEvent(event)

        self.refresh_node_labels()

    def rotate_component(self, direction=1):

        super().rotate_component(direction)

        self.refresh_node_labels()

    def move_selected(self, dx, dy):

        super().move_selected(dx, dy)

        self.refresh_node_labels()

    def delete_selected(self):

        super().delete_selected()

        self.refresh_node_labels()

    def clear_wiring(self):

        self.clear_node_labels()

        self.show_nodes = False

        super().clear_wiring()

    def keyPressEvent(self, event):

        if (
            event.key() == Qt.Key.Key_N
            and event.modifiers()
            == Qt.KeyboardModifier.NoModifier
            and not self.wiring_mode
        ):

            self.toggle_nodes()

            event.accept()

            return

        super().keyPressEvent(event)

