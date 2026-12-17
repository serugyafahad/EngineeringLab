from PySide6.QtCore import Qt

from PySide6.QtWidgets import QMessageBox

from Simulator.node_canvas import (
    SchematicView as NodeView
)

from Simulator.Engine.dc import (
    DCEngine,
    SimulationError
)

from Simulator.schematic_adapter import (
    circuit_from_canvas
)

from Simulator.dc_results import (
    DCResultsDialog,
    engineering,
    save_dc_result
)

from Simulator.components import ComponentItem

from Simulator.wiring import Terminal

from Simulator.junctions import (
    JunctionItem,
    WireTap
)


class SchematicView(NodeView):

    def __init__(self):

        self.probe_mode = False

        self.probe_press = False

        self.engine = DCEngine()

        super().__init__()

    def cancel(self):

        self.probe_mode = False

        super().cancel()

    def solve_current_circuit(self):

        invalid = [
            wire
            for wire in self.wires
            if not getattr(
                wire, "route_valid", True
            )
        ]

        if invalid:

            raise SimulationError(
                f"{len(invalid)} wire(s) "
                "have invalid routes."
            )

        circuit = circuit_from_canvas(
            self
        )

        return self.engine.run(circuit)

    def run_dc(self):

        self.cancel()

        try:

            result = self.solve_current_circuit()

        except Exception as error:

            self.message.emit(
                "DC simulation failed."
            )

            QMessageBox.warning(
                self,
                "Simulation error",
                str(error)
            )

            return

        self.message.emit(
            "DC simulation completed successfully."
        )

        dialog = DCResultsDialog(
            result,
            self.window()
        )

        dialog.exec()

    def begin_probe(self):

        self.cancel()

        try:

            result = self.solve_current_circuit()

        except Exception as error:

            QMessageBox.warning(
                self,
                "Measurement unavailable",
                str(error)
            )

            return

        try:

            save_dc_result(result)

        except OSError as error:

            self.message.emit(
                f"Output save failed: {error}"
            )

        self.probe_mode = True

        self.setFocus()

        self.setCursor(
            Qt.CursorShape.CrossCursor
        )

        self.message.emit(
            "Probe mode: click a terminal, "
            "wire, junction or component."
        )

    def endpoint_identity(self, endpoint):

        if isinstance(endpoint, Terminal):

            return (
                f"C:{endpoint.component.name}:"
                f"{endpoint.index}"
            )

        if isinstance(endpoint, JunctionItem):

            return f"J:{endpoint.name}"

        if isinstance(endpoint, WireTap):

            return self.endpoint_identity(
                endpoint.wire.start
            )

        raise ValueError(
            "Unsupported measurement endpoint."
        )

    def measure_at(self, position):

        target, ambiguous = (
            self.connection_target(
                position,
                include_wires=True
            )
        )

        if ambiguous:

            self.message.emit(
                "Ambiguous crossover. "
                "Probe away from the intersection."
            )

            return

        component = None

        if target is None:

            for item in self.scene().items(
                position
            ):

                if isinstance(item, ComponentItem):

                    if not item.ghost:

                        component = item

                        break

        if target is None and component is None:

            self.message.emit(
                "Select an electrical point "
                "or component."
            )

            return

        try:

            result = self.solve_current_circuit()

            if target is not None:

                identity = self.endpoint_identity(
                    target
                )

                node = result.connectivity.node_of(
                    identity
                )

                value = result.voltages[node]

                text = (
                    f"Node {node}: "
                    + engineering(value, "V")
                    + " relative to ground"
                )

            elif component.kind == "GND":

                text = "Ground: 0 V"

            else:

                values = (
                    result.component_measurement(
                        component.name
                    )
                )

                text = (
                    f"{component.name} | "
                    "V = "
                    + engineering(
                        values["voltage"], "V"
                    )
                    + " | I = "
                    + engineering(
                        values["current"], "A"
                    )
                    + " | P = "
                    + engineering(
                        values["power"], "W"
                    )
                )

            self.message.emit(text)

        except Exception as error:

            self.message.emit(
                f"Measurement error: {error}"
            )

    def mousePressEvent(self, event):

        self.probe_press = False

        if self.probe_mode:

            if (
                event.button()
                == Qt.MouseButton.LeftButton
            ):

                position = self.mapToScene(
                    event.position().toPoint()
                )

                self.measure_at(position)

                self.probe_press = True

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
            self.probe_press
            and event.button()
            == Qt.MouseButton.LeftButton
        ):

            self.probe_press = False

            event.accept()

            return

        super().mouseReleaseEvent(event)

    def mouseMoveEvent(self, event):

        if self.probe_mode:

            if (
                event.buttons()
                == Qt.MouseButton.NoButton
            ):

                position = self.mapToScene(
                    event.position().toPoint()
                )

                target, ambiguous = (
                    self.connection_target(position)
                )

                self.highlight_terminal(
                    None if ambiguous else target
                )

                self.setCursor(
                    Qt.CursorShape.CrossCursor
                )

                event.accept()

                return

        super().mouseMoveEvent(event)

    def mouseDoubleClickEvent(self, event):

        if self.probe_mode:

            event.accept()

            return

        super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_F5:

            self.run_dc()

            event.accept()

            return

        if (
            event.key() == Qt.Key.Key_M
            and event.modifiers()
            == Qt.KeyboardModifier.NoModifier
        ):

            self.begin_probe()

            event.accept()

            return

        if self.probe_mode:

            if event.key() == Qt.Key.Key_Escape:

                self.cancel()

                self.message.emit(
                    "Probe mode cancelled."
                )

                event.accept()

                return

            if event.key() != Qt.Key.Key_F:

                event.accept()

                return

        super().keyPressEvent(event)



# STAGE02_6_1_PROBE_FIX

import traceback

from PySide6.QtWidgets import (
    QLabel,
    QGraphicsView
)

from PySide6.QtCore import QPointF

from html import escape


_PreviousSimulationView = SchematicView


class SchematicView(_PreviousSimulationView):

    def __init__(self):

        self.probe_panel = None

        super().__init__()

        self.create_probe_panel()

    # -----------------------------------------
    # VISIBLE MEASUREMENT PANEL
    # -----------------------------------------

    def create_probe_panel(self):

        self.probe_panel = QLabel(
            self.viewport()
        )

        self.probe_panel.setTextFormat(
            Qt.TextFormat.RichText
        )

        self.probe_panel.setAttribute(
            Qt.WidgetAttribute
            .WA_TransparentForMouseEvents,
            True
        )

        self.probe_panel.setWordWrap(True)

        self.probe_panel.setStyleSheet(
            "QLabel {"
            "background: #142b3b;"
            "color: #e6edf3;"
            "border: 1px solid #38bdf8;"
            "border-radius: 7px;"
            "padding: 12px;"
            "font-family: Arial;"
            "font-size: 13px;"
            "}"
        )

        self.probe_panel.hide()

    def show_probe_panel(self, title, rows):

        if self.probe_panel is None:
            return

        content = (
            '<b style="color:#38bdf8;'
            'font-size:15px;">'
            + escape(str(title))
            + '</b><br><br>'
        )

        content += "<br>".join(
            escape(str(row))
            for row in rows
        )

        content += (
            '<br><br>'
            '<span style="color:#94a3b8;">'
            'Esc: Exit probe'
            '</span>'
        )

        self.probe_panel.setText(
            content
        )

        width = max(
            80,
            min(
                360,
                self.viewport().width() - 24
            )
        )

        self.probe_panel.setFixedWidth(
            width
        )

        self.probe_panel.adjustSize()

        self.probe_panel.move(
            12, 12
        )

        self.probe_panel.raise_()

        self.probe_panel.show()

    def hide_probe_panel(self):

        if self.probe_panel is not None:

            self.probe_panel.hide()

    # -----------------------------------------
    # PROBE ACTIVATION
    # -----------------------------------------

    def begin_probe(self):

        self.cancel()

        self.scene().clearSelection()

        try:

            result = self.solve_current_circuit()

        except Exception as error:

            traceback.print_exc()

            self.message.emit(
                "Probe activation failed: "
                + str(error)
            )

            QMessageBox.warning(
                self,
                "Probe activation failed",
                str(error)
            )

            return

        self.probe_mode = True

        self.probe_press = False

        self.setDragMode(
            QGraphicsView.DragMode.NoDrag
        )

        self.setFocus()

        self.viewport().setCursor(
            Qt.CursorShape.CrossCursor
        )

        self.show_probe_panel(
            "DC Probe Active",
            [
                "Circuit solved successfully.",
                "",
                "Click a terminal or wire:",
                "Measure node voltage.",
                "",
                "Click a component body:",
                "Measure voltage, current and power."
            ]
        )

        self.message.emit(
            "Probe active. Select a measurement point."
        )

        print(
            "[PROBE] Measurement mode activated.",
            flush=True
        )

    # -----------------------------------------
    # MEASUREMENT TARGET DETECTION
    # -----------------------------------------

    def component_at(self, position):

        for component in self.components():

            local = component.mapFromScene(
                position
            )

            if component.kind == "GND":

                if component.shape().contains(local):

                    return component

            elif (
                abs(local.x()) <= 24
                and abs(local.y()) <= 18
            ):

                return component

        return None

    # -----------------------------------------
    # MEASUREMENT
    # -----------------------------------------

    def measure_at(self, position):

        try:

            component = self.component_at(
                position
            )

            target = None

            ambiguous = False

            if component is None:

                target, ambiguous = (
                    self.connection_target(
                        position,
                        include_wires=True
                    )
                )

            if ambiguous:

                self.show_probe_panel(
                    "Ambiguous crossover",
                    [
                        "Two wires intersect here.",
                        "Probe away from the intersection."
                    ]
                )

                return

            if (
                target is None
                and component is None
            ):

                self.show_probe_panel(
                    "No measurement target",
                    [
                        "Click a component body,",
                        "terminal, junction or wire."
                    ]
                )

                return

            result = self.solve_current_circuit()

            if component is not None:

                if component.kind == "GND":

                    self.show_probe_panel(
                        "Ground reference",
                        ["Voltage: 0 V"]
                    )

                    return

                name = component.name

                values = (
                    result.component_measurement(
                        name
                    )
                )

                voltage = engineering(
                    values["voltage"], "V"
                )

                current = engineering(
                    values["current"], "A"
                )

                power = engineering(
                    values["power"], "W"
                )

                self.show_probe_panel(
                    name + " - DC Measurement",
                    [
                        "Voltage: " + voltage,
                        "Current: " + current,
                        "Power: " + power,
                        "",
                        "Exact current: "
                        + str(values["current"])
                        + " A",
                        "Exact power: "
                        + str(values["power"])
                        + " W"
                    ]
                )

                message = (
                    f"{name} | "
                    f"V = {voltage} | "
                    f"I = {current} | "
                    f"P = {power}"
                )

            else:

                identity = self.endpoint_identity(
                    target
                )

                node = result.connectivity.node_of(
                    identity
                )

                value = result.voltages[node]

                voltage = engineering(
                    value, "V"
                )

                self.show_probe_panel(
                    "Node " + node,
                    [
                        "Voltage: " + voltage,
                        "Exact value: " + str(value) + " V",
                        "Reference: Ground (0)"
                    ]
                )

                message = (
                    f"Node {node}: {voltage}"
                )

            self.message.emit(message)

            print(
                "[PROBE]",
                message,
                flush=True
            )

        except Exception as error:

            traceback.print_exc()

            self.show_probe_panel(
                "Measurement error",
                [
                    type(error).__name__,
                    str(error)
                ]
            )

            self.message.emit(
                "Measurement failed: "
                + str(error)
            )

    # -----------------------------------------
    # CANCELLATION
    # -----------------------------------------

    def cancel(self):

        super().cancel()

        self.hide_probe_panel()

        self.viewport().unsetCursor()

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if (
            self.probe_panel is not None
            and self.probe_panel.isVisible()
        ):

            self.probe_panel.setFixedWidth(
                max(
                    80,
                    min(
                        360,
                        self.viewport().width() - 24
                    )
                )
            )

            self.probe_panel.adjustSize()



# STAGE02_6_2_MOVABLE_PROBE

from Simulator.probe_window import ProbeWindow

from PySide6.QtCore import QPoint

from PySide6.QtWidgets import QApplication


_FixedProbeView = SchematicView


class SchematicView(_FixedProbeView):

    def __init__(self):

        self.probe_window = None

        super().__init__()

    def create_probe_panel(self):

        # Disable the previous fixed overlay.

        self.probe_panel = None

        self.probe_window = ProbeWindow(
            self.window()
        )

        self.probe_window.closed.connect(
            self.exit_probe_window
        )

    def exit_probe_window(self):

        if self.probe_mode:

            self.cancel()

            self.message.emit(
                "Probe mode closed."
            )

    def position_probe_window(self):

        window = self.probe_window

        if window is None:
            return

        if window.position_initialized:
            return

        screen = self.screen()

        if screen is None:

            screen = QApplication.primaryScreen()

        if screen is None:
            return

        available = screen.availableGeometry()

        canvas_corner = (
            self.viewport().mapToGlobal(
                QPoint(
                    self.viewport().width(),
                    self.viewport().height()
                )
            )
        )

        x = min(
            canvas_corner.x() + 12,
            available.right()
            - window.width() - 24
        )

        y = min(
            canvas_corner.y()
            - window.height() - 24,
            available.bottom()
            - window.height() - 40
        )

        window.move(
            max(available.left(), x),
            max(available.top(), y)
        )

        window.position_initialized = True

    def show_probe_panel(self, title, rows):

        if self.probe_window is None:
            return

        self.position_probe_window()

        self.probe_window.display(
            title,
            rows
        )

        self.setFocus()

    def hide_probe_panel(self):

        if self.probe_window is not None:

            self.probe_window.hide_silently()

    def begin_probe(self):

        super().begin_probe()

        if self.probe_mode:

            self.setFocus()

            self.viewport().setCursor(
                Qt.CursorShape.CrossCursor
            )

    def cancel(self):

        super().cancel()

        self.hide_probe_panel()

