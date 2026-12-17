from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QTextEdit,
    QLabel,
    QPushButton,
    QMessageBox
)

from Simulator.schematic_adapter import (
    circuit_from_canvas
)

from Simulator.Engine.connectivity import (
    identify_nodes
)

from Simulator.Engine.validation import (
    validate_circuit
)

from Simulator.Engine.netlist import (
    generate_netlist
)


class ConnectivityInspector(QDialog):

    def __init__(self, canvas, parent=None):

        super().__init__(parent)

        self.canvas = canvas

        self.setWindowTitle(
            "Electrical Connectivity Inspector"
        )

        self.resize(780, 520)

        layout = QVBoxLayout(self)

        self.summary = QLabel()

        layout.addWidget(self.summary)

        self.tabs = QTabWidget()

        layout.addWidget(self.tabs, 1)

        self.node_view = QTextEdit()

        self.netlist_view = QTextEdit()

        self.diagnostic_view = QTextEdit()

        for editor in (
            self.node_view,
            self.netlist_view,
            self.diagnostic_view
        ):

            editor.setReadOnly(True)

            editor.setStyleSheet(
                "font-family: Consolas;"
                "font-size: 13px;"
            )

        self.tabs.addTab(
            self.node_view,
            "Electrical nodes"
        )

        self.tabs.addTab(
            self.netlist_view,
            "Netlist"
        )

        self.tabs.addTab(
            self.diagnostic_view,
            "Rule checks"
        )

        controls = QHBoxLayout()

        for title, action in (
            ("Refresh", self.refresh),
            ("Copy netlist", self.copy_netlist),
            ("Open outputs", self.open_outputs),
            ("Close", self.accept)
        ):

            button = QPushButton(title)

            button.clicked.connect(action)

            controls.addWidget(button)

        layout.addLayout(controls)

        self.output_directory = (
            Path(__file__).resolve().parents[1]
            / "Outputs"
            / "Circuits"
            / "Simulator"
        )

        self.netlist = ""

        self.refresh()

    def refresh(self):

        self.netlist = ""

        try:

            circuit = circuit_from_canvas(
                self.canvas
            )

            nodes = identify_nodes(circuit)

            diagnostics = validate_circuit(
                circuit
            )

            self.netlist = generate_netlist(
                circuit
            )

            # Verify compatibility and numerical
            # values using the existing MNA parser.

            from Core.mna_solver import parse_netlist

            try:

                parse_netlist(self.netlist)

            except ValueError as error:

                from Simulator.Engine.validation import (
                    Diagnostic
                )

                diagnostics.append(
                    Diagnostic(
                        "ERROR",
                        "MNA_PARSER",
                        str(error)
                    )
                )

            errors = sum(
                item.severity == "ERROR"
                for item in diagnostics
            )

            warnings = sum(
                item.severity == "WARNING"
                for item in diagnostics
            )

            device_count = sum(
                component.kind != "GND"
                for component in circuit.components
            )

            self.summary.setText(
                f"Components: {device_count}    |    "
                f"Nodes: {len(nodes.nodes)}    |    "
                f"Errors: {errors}    |    "
                f"Warnings: {warnings}"
            )

            def node_order(name):

                return (
                    0 if name == "0"
                    else int(name[1:])
                )

            node_lines = []

            for node in sorted(
                nodes.nodes,
                key=node_order
            ):

                node_lines.append(
                    f"NODE {node}"
                )

                node_lines.append("-" * 40)

                for member in nodes.nodes[node]:

                    parts = member.split(":")

                    if parts[0] == "C":

                        node_lines.append(
                            f"  {parts[1]} "
                            f"terminal {int(parts[2]) + 1}"
                        )

                    else:

                        node_lines.append(
                            f"  Junction {parts[1]}"
                        )

                node_lines.append("")

            node_text = "\n".join(node_lines)

            self.node_view.setPlainText(
                node_text
            )

            self.netlist_view.setPlainText(
                self.netlist
            )

            diagnostic_text = "\n".join(
                f"[{item.severity}] "
                f"{item.message}"
                for item in diagnostics
            )

            if not diagnostic_text:

                diagnostic_text = (
                    "No connectivity errors "
                    "or warnings detected."
                )

            self.diagnostic_view.setPlainText(
                diagnostic_text
            )

            self.save_outputs(
                node_text,
                diagnostic_text,
                errors
            )

        except Exception as error:

            self.netlist = ""

            self.summary.setText(
                "Connectivity inspection failed."
            )

            self.node_view.clear()

            self.netlist_view.clear()

            self.diagnostic_view.setPlainText(
                str(error)
            )

            self.tabs.setCurrentIndex(2)

    def save_outputs(
        self,
        node_text,
        diagnostic_text,
        errors
    ):

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        report = (
            "# Electrical Connectivity Report\n\n"
            f"Generated: {datetime.now()}\n\n"
            f"{self.summary.text()}\n\n"
            "## Electrical nodes\n\n"
            "```\n"
            f"{node_text}\n"
            "```\n\n"
            "## Electrical rule checks\n\n"
            "```\n"
            f"{diagnostic_text}\n"
            "```\n"
        )

        (
            self.output_directory
            / "Connectivity_Report.md"
        ).write_text(
            report,
            encoding="utf-8"
        )

        netlist_path = (
            self.output_directory
            / "_data_netlist.cir"
        )

        if errors == 0:

            netlist_path.write_text(
                self.netlist,
                encoding="utf-8"
            )

        else:

            netlist_path.unlink(
                missing_ok=True
            )

    def copy_netlist(self):

        if self.netlist:

            QApplication.clipboard().setText(
                self.netlist
            )

    def open_outputs(self):

        from PySide6.QtCore import QUrl

        from PySide6.QtGui import (
            QDesktopServices
        )

        self.output_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(self.output_directory)
            )
        )


def open_connectivity_inspector(canvas):

    dialog = ConnectivityInspector(
        canvas,
        canvas.window()
    )

    dialog.exec()

