from PySide6.QtCore import Qt, QPoint

from PySide6.QtGui import QColor, QPen, QBrush

from PySide6.QtWidgets import (
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsView
)

from Simulator.simulation_canvas import (
    SchematicView as SimulationView
)

from Simulator.Instruments.multimeter import (
    MultimeterWindow
)

from Simulator.Engine.measurements import (
    MeasurementEngine
)

from Simulator.schematic_adapter import (
    circuit_from_canvas
)


class SchematicView(SimulationView):

    def __init__(self):

        self.multimeter = None

        self.multimeter_active = False

        self.meter_press = False

        self.meter_endpoints = []

        self.meter_markers = []

        self.measurements = MeasurementEngine()

        super().__init__()

    def create_multimeter(self):

        if self.multimeter is not None:

            return

        self.multimeter = MultimeterWindow(
            self.window()
        )

        self.multimeter.closed.connect(
            self.exit_multimeter
        )

        self.multimeter.mode_changed.connect(
            self.change_meter_mode
        )

        self.multimeter.reset_requested.connect(
            self.reset_meter
        )

        self.multimeter.reverse_requested.connect(
            self.reverse_meter_leads
        )

    def begin_multimeter(self):

        self.cancel()

        self.create_multimeter()

        self.multimeter_active = True

        self.scene().clearSelection()

        self.setDragMode(
            QGraphicsView.DragMode.NoDrag
        )

        self.multimeter.hold_button.setChecked(
            False
        )

        self.reset_meter()

        if not self.multimeter.position_initialized:

            screen = (
                self.screen()
                or QApplication.primaryScreen()
            )

            if screen is not None:

                area = screen.availableGeometry()

                self.multimeter.move(
                    max(
                        area.left(),
                        area.right()
                        - self.multimeter.width()
                        - 25
                    ),
                    area.top() + 100
                )

            self.multimeter.position_initialized = True

        self.multimeter.show()

        self.setFocus()

        self.viewport().setCursor(
            Qt.CursorShape.CrossCursor
        )

        self.message.emit(
            "Digital multimeter active."
        )

    def exit_multimeter(self):

        if self.multimeter_active:

            self.cancel()

    def clear_meter_markers(self):

        for marker in self.meter_markers:

            if marker.scene() is not None:

                self.scene().removeItem(marker)

        self.meter_markers.clear()

    def reset_meter(self):

        self.meter_endpoints.clear()

        self.clear_meter_markers()

        if self.multimeter is None:

            return

        self.multimeter.hold_button.setChecked(
            False
        )

        self.multimeter.clear_reading()

        self.multimeter.set_leads()

        instructions = {
            "V": "Click the positive electrical point, "
                 "then the negative reference.",

            "A": "Click a component body to measure "
                 "its signed branch current.",

            "R": "Click a resistor body to read "
                 "its component resistance.",

            "P": "Click a component body to measure "
                 "absorbed or supplied power."
        }

        self.multimeter.instructions.setText(
            instructions[self.multimeter.mode]
        )

    def change_meter_mode(self, mode):

        self.reset_meter()

        self.setFocus()

    def add_meter_marker(self, endpoint, color):

        marker = QGraphicsEllipseItem(
            -7, -7, 14, 14
        )

        pen = QPen(QColor(color), 2)

        pen.setCosmetic(True)

        marker.setPen(pen)

        fill = QColor(color)

        fill.setAlpha(45)

        marker.setBrush(QBrush(fill))

        marker.setFlag(
            QGraphicsItem.GraphicsItemFlag
            .ItemIgnoresTransformations,
            True
        )

        marker.setAcceptedMouseButtons(
            Qt.MouseButton.NoButton
        )

        marker.setZValue(160)

        marker.setPos(
            endpoint.position()
        )

        self.scene().addItem(marker)

        self.meter_markers.append(marker)

    def update_meter_leads(self):

        circuit = circuit_from_canvas(self)

        from Simulator.Engine.connectivity import (
            identify_nodes
        )

        nodes = identify_nodes(circuit)

        labels = []

        self.clear_meter_markers()

        colors = [
            "#ef4444",
            "#94a3b8"
        ]

        for index, endpoint in enumerate(
            self.meter_endpoints
        ):

            identity = self.endpoint_identity(
                endpoint
            )

            node = nodes.node_of(identity)

            labels.append(f"Node {node}")

            self.add_meter_marker(
                endpoint,
                colors[index]
            )

        self.multimeter.set_leads(
            labels[0] if labels else None,
            labels[1] if len(labels) > 1 else None
        )

    def measure_voltage(self):

        if len(self.meter_endpoints) != 2:

            return

        result = self.solve_current_circuit()

        positive = self.endpoint_identity(
            self.meter_endpoints[0]
        )

        negative = self.endpoint_identity(
            self.meter_endpoints[1]
        )

        measurement = self.measurements.voltage(
            result,
            positive,
            negative
        )

        self.multimeter.show_measurement(
            measurement
        )

    def reverse_meter_leads(self):

        if len(self.meter_endpoints) != 2:

            return

        if self.multimeter.hold:

            return

        self.meter_endpoints.reverse()

        try:

            self.update_meter_leads()

            self.measure_voltage()

        except Exception as error:

            self.multimeter.show_error(
                str(error)
            )

        self.setFocus()

    def meter_measure_at(self, position):

        meter = self.multimeter

        if meter is None or meter.hold:

            return

        try:

            if meter.mode == "V":

                target, ambiguous = (
                    self.connection_target(
                        position,
                        include_wires=True
                    )
                )

                if ambiguous:

                    meter.instructions.setText(
                        "Ambiguous crossover. "
                        "Select a different point."
                    )

                    return

                if target is None:

                    meter.instructions.setText(
                        "Select a pin, wire or junction."
                    )

                    return

                if len(self.meter_endpoints) == 2:

                    self.reset_meter()

                self.meter_endpoints.append(
                    target
                )

                self.update_meter_leads()

                if len(self.meter_endpoints) == 1:

                    meter.instructions.setText(
                        "Positive lead connected. "
                        "Select the negative point."
                    )

                    return

                self.measure_voltage()

            else:

                component = self.component_at(
                    position
                )

                if component is None:

                    meter.instructions.setText(
                        "Click a component body."
                    )

                    return

                if component.kind == "GND":

                    meter.instructions.setText(
                        "Ground is not a measurable "
                        "branch component."
                    )

                    return

                name = component.name

                if meter.mode == "R":

                    circuit = circuit_from_canvas(
                        self
                    )

                    measurement = (
                        self.measurements.resistance(
                            circuit, name
                        )
                    )

                else:

                    result = (
                        self.solve_current_circuit()
                    )

                    if meter.mode == "A":

                        measurement = (
                            self.measurements.current(
                                result, name
                            )
                        )

                    else:

                        measurement = (
                            self.measurements.power(
                                result, name
                            )
                        )

                meter.show_measurement(
                    measurement
                )

            print(
                "[MULTIMETER]",
                meter.display.text(),
                flush=True
            )

        except Exception as error:

            import traceback

            traceback.print_exc()

            meter.show_error(str(error))

    def cancel(self):

        self.multimeter_active = False

        self.meter_press = False

        self.meter_endpoints.clear()

        self.clear_meter_markers()

        if self.multimeter is not None:

            self.multimeter.hide()

        super().cancel()

    def mousePressEvent(self, event):

        if self.multimeter_active:

            if (
                event.button()
                == Qt.MouseButton.LeftButton
            ):

                self.meter_press = True

                position = self.mapToScene(
                    event.position().toPoint()
                )

                self.meter_measure_at(
                    position
                )

                event.accept()

                return

            if (
                event.button()
                == Qt.MouseButton.RightButton
            ):

                self.cancel()

                event.accept()

                return

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        if (
            self.meter_press
            and event.button()
            == Qt.MouseButton.LeftButton
        ):

            self.meter_press = False

            event.accept()

            return

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):

        if self.multimeter_active:

            event.accept()

            return

        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event):

        if (
            self.multimeter_active
            and event.buttons()
            == Qt.MouseButton.NoButton
        ):

            position = self.mapToScene(
                event.position().toPoint()
            )

            if self.multimeter.mode == "V":

                target, ambiguous = (
                    self.connection_target(
                        position
                    )
                )

                self.highlight_terminal(
                    None if ambiguous else target
                )

            else:

                self.hide_pin_marker()

            self.viewport().setCursor(
                Qt.CursorShape.CrossCursor
            )

            event.accept()

            return

        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):

        key = event.key()

        if (
            key == Qt.Key.Key_D
            and event.modifiers()
            == Qt.KeyboardModifier.NoModifier
        ):

            self.begin_multimeter()

            event.accept()

            return

        if self.multimeter_active:

            if key == Qt.Key.Key_Escape:

                self.cancel()

            elif key == Qt.Key.Key_H:

                button = (
                    self.multimeter.hold_button
                )

                button.setChecked(
                    not button.isChecked()
                )

            elif key == Qt.Key.Key_R:

                self.reverse_meter_leads()

            elif key == Qt.Key.Key_Backspace:

                self.reset_meter()

            event.accept()

            return

        super().keyPressEvent(event)

