from pathlib import Path
from datetime import datetime

import sympy as sp

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QPushButton,
    QComboBox,
    QTextBrowser,
    QHeaderView
)

from PySide6.QtCore import Qt


OUTPUTS = (
    Path(__file__).resolve().parents[1]
    / "Outputs"
    / "Circuits"
    / "Simulator"
)


def engineering(value, unit):

    value = float(value)

    if value == 0:

        return f"0 {unit}"

    prefixes = [
        (1e9, "G"),
        (1e6, "M"),
        (1e3, "k"),
        (1, ""),
        (1e-3, "m"),
        (1e-6, "u"),
        (1e-9, "n"),
        (1e-12, "p")
    ]

    for scale, prefix in prefixes:

        if abs(value) >= scale:

            return (
                f"{value / scale:.6g} "
                f"{prefix}{unit}"
            )

    return f"{value:.6g} {unit}"


def exact(value, unit):

    return f"{sp.simplify(value)} {unit}"


def save_dc_result(result):

    OUTPUTS.mkdir(
        parents=True,
        exist_ok=True
    )

    solution = result.solution

    lines = [
        "# DC Operating Point Analysis",
        "",
        f"Generated: {datetime.now()}",
        "",
        "## Node voltages",
        "",
        "| Node | Exact voltage (V) |",
        "|---|---:|"
    ]

    for node, value in result.voltages.items():

        lines.append(
            f"| {node} | {value} |"
        )

    lines.extend([
        "",
        "## Component measurements",
        "",
        "| Device | Voltage (V) | "
        "Current (A) | Power (W) |",
        "|---|---:|---:|---:|"
    ])

    for name in result.currents:

        lines.append(
            f"| {name} | "
            f"{result.branch_voltages[name]} | "
            f"{result.currents[name]} | "
            f"{result.powers[name]} |"
        )

    lines.extend([
        "",
        "## Verification",
        "",
        f"KCL verified: {result.kcl_verified}",
        "",
        f"Power balance: {result.power_balance} W",
        "",
        "## Diagnostics",
        ""
    ])

    for item in result.diagnostics:

        lines.append(
            f"- [{item.severity}] {item.message}"
        )

    report = OUTPUTS / "DC_Operating_Point.md"

    report.write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    (
        OUTPUTS / "_data_netlist.cir"
    ).write_text(
        result.netlist,
        encoding="utf-8"
    )

    return report


class DCResultsDialog(QDialog):

    def __init__(self, result, parent=None):

        super().__init__(parent)

        self.result = result

        self.setWindowTitle(
            "EngineeringLab - DC Operating Point"
        )

        self.resize(850, 600)

        layout = QVBoxLayout(self)

        heading = QLabel(
            "DC operating-point analysis"
        )

        heading.setStyleSheet(
            "font-size: 21px;"
            "font-weight: bold;"
        )

        layout.addWidget(heading)

        layout.addWidget(QLabel(
            f"Nodes: {len(result.voltages)} | "
            f"Devices: {len(result.currents)}"
        ))

        controls = QHBoxLayout()

        controls.addWidget(
            QLabel("Display format:")
        )

        self.format = QComboBox()

        self.format.addItems([
            "Exact",
            "Engineering units"
        ])

        controls.addWidget(self.format)

        controls.addStretch()

        layout.addLayout(controls)

        self.tabs = QTabWidget()

        layout.addWidget(self.tabs, 1)

        self.nodes = QTableWidget()

        self.branches = QTableWidget()

        self.verification = QTextBrowser()

        self.tabs.addTab(
            self.nodes, "Node voltages"
        )

        self.tabs.addTab(
            self.branches, "Branch measurements"
        )

        self.tabs.addTab(
            self.verification, "Verification"
        )

        self.calc_button = QPushButton(
            "Show calculations"
        )

        self.calc_button.setCheckable(True)

        layout.addWidget(self.calc_button)

        self.calculations = QTextBrowser()

        self.calculations.setMinimumHeight(200)

        self.calculations.hide()

        layout.addWidget(self.calculations, 1)

        footer = QHBoxLayout()

        self.status = QLabel()

        footer.addWidget(self.status, 1)

        close = QPushButton("Close")

        close.clicked.connect(self.accept)

        footer.addWidget(close)

        layout.addLayout(footer)

        self.format.currentTextChanged.connect(
            self.refresh
        )

        self.calc_button.toggled.connect(
            self.toggle_calculations
        )

        self.refresh()

        try:

            report = save_dc_result(result)

            self.status.setText(
                f"Saved: {report.name}"
            )

        except OSError as error:

            self.status.setText(
                f"Output save failed: {error}"
            )

    def display_value(self, value, unit):

        if self.format.currentText() == "Exact":

            return exact(value, unit)

        return engineering(value, unit)

    def fill_table(self, table, headers, rows):

        table.setColumnCount(
            len(headers)
        )

        table.setHorizontalHeaderLabels(
            headers
        )

        table.setRowCount(len(rows))

        table.verticalHeader().hide()

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        for row, values in enumerate(rows):

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))

                item.setFlags(
                    item.flags()
                    & ~Qt.ItemFlag.ItemIsEditable
                )

                table.setItem(
                    row, column, item
                )

    def refresh(self, *args):

        result = self.result

        self.fill_table(
            self.nodes,
            ["Node", "Voltage"],
            [
                (
                    node,
                    self.display_value(value, "V")
                )
                for node, value
                in result.voltages.items()
            ]
        )

        self.fill_table(
            self.branches,
            [
                "Component",
                "Voltage",
                "Current",
                "Power"
            ],
            [
                (
                    name,
                    self.display_value(
                        result.branch_voltages[name],
                        "V"
                    ),
                    self.display_value(
                        result.currents[name],
                        "A"
                    ),
                    self.display_value(
                        result.powers[name],
                        "W"
                    )
                )
                for name in result.currents
            ]
        )

        solution = result.solution

        matrix_verified = (
            solution["A"] * solution["x"]
            == solution["z"]
        )

        lines = [
            "SIMULATION VERIFICATION",
            "",
            "Kirchhoff's current law: "
            + (
                "PASSED"
                if result.kcl_verified
                else "FAILED"
            ),
            "",
            "Power conservation: "
            + (
                "PASSED"
                if result.power_verified
                else "FAILED"
            ),
            "",
            "MNA matrix residual: "
            + (
                "ZERO"
                if matrix_verified
                else "NONZERO"
            ),
            "",
            "Total power: "
            + exact(result.power_balance, "W"),
            "",
            "KCL residuals:"
        ]

        for node, value in solution["kcl"].items():

            lines.append(
                f"{node}: {value} A"
            )

        lines.extend([
            "",
            "Passive sign convention:",
            "Positive power = absorbed.",
            "Negative power = supplied.",
            "",
            "Electrical diagnostics:"
        ])

        for item in result.diagnostics:

            lines.append(
                f"[{item.severity}] {item.message}"
            )

        self.verification.setPlainText(
            "\n".join(lines)
        )

    def toggle_calculations(self, visible):

        self.calculations.setVisible(visible)

        self.calc_button.setText(
            "Hide calculations"
            if visible
            else "Show calculations"
        )

        if not visible:
            return

        from html import escape

        solution = self.result.solution

        def cell(value):

            numerator, denominator = sp.fraction(
                sp.simplify(value)
            )

            if denominator == 1:

                return escape(str(numerator))

            return (
                '<table cellspacing="0" '
                'cellpadding="2">'
                '<tr><td align="center">'
                '<u>'
                + escape(str(numerator))
                + '</u></td></tr>'
                '<tr><td align="center">'
                + escape(str(denominator))
                + '</td></tr></table>'
            )

        def matrix_html(matrix):

            rows = []

            for row in matrix.tolist():

                cells = "".join(
                    '<td align="center">'
                    + cell(value)
                    + '</td>'
                    for value in row
                )

                rows.append(
                    "<tr>" + cells + "</tr>"
                )

            return (
                '<table border="1" '
                'cellpadding="6">'
                + "".join(rows)
                + '</table>'
            )

        unknowns = [
            "V(" + node + ")"
            for node in solution["nodes"]
        ]

        unknowns.extend(
            "I(" + component.name + ")"
            for component
            in solution["voltage_branches"]
        )

        html = (
            "<h3>Governing equations</h3>"
            "<p>Kirchhoff's current law: "
            "&Sigma; I = 0</p>"
            "<p>Ohm's law: V = IR</p>"
            "<p>Component power: P = VI</p>"
            "<p>Modified nodal equation: "
            "<b>Ax = z</b></p>"
            "<h3>Unknowns</h3>"
            "<p>"
            + escape(", ".join(unknowns))
            + "</p>"
            "<h3>Coefficient matrix A</h3>"
            + matrix_html(solution["A"])
            + "<h3>Excitation vector z</h3>"
            + matrix_html(solution["z"])
            + "<h3>Exact solution x</h3>"
            + matrix_html(solution["x"])
            + "<h3>Power conservation</h3>"
            + cell(self.result.power_balance)
            + " W"
        )

        self.calculations.setHtml(html)

