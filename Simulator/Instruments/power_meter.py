from pathlib import Path
from datetime import datetime
from html import escape

import csv
import sympy as sp

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QTextBrowser,
    QCheckBox
)

from matplotlib.figure import Figure

from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg
)

from Simulator.Engine.power import PowerEngine

from Simulator.dc_results import engineering


class PowerMeterWindow(QDialog):

    def __init__(self, canvas, parent=None):

        super().__init__(
            parent,
            Qt.WindowType.Tool
        )

        self.canvas = canvas

        self.engine = PowerEngine()

        self.result = None

        self.report = None

        self.setWindowTitle(
            "EngineeringLab - Power Analyzer"
        )

        self.setModal(False)

        self.resize(620, 540)

        self.setMinimumSize(420, 380)

        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            False
        )

        self.output_folder = (
            Path(__file__).resolve().parents[2]
            / "Outputs"
            / "Circuits"
            / "Simulator"
            / "Instruments"
        )

        layout = QVBoxLayout(self)

        self.heading = QLabel(
            "DC Power Analyzer"
        )

        self.heading.setStyleSheet(
            "font-size: 19px;"
            "font-weight: bold;"
            "color: #38bdf8;"
        )

        layout.addWidget(self.heading)

        self.tabs = QTabWidget()

        layout.addWidget(self.tabs, 1)

        self.build_wattmeter()

        self.build_analysis()

        self.build_chart()

        self.status = QLabel(
            "Refresh to analyze the circuit."
        )

        self.status.setWordWrap(True)

        layout.addWidget(self.status)

        controls = QHBoxLayout()

        refresh = QPushButton("Refresh circuit")

        refresh.clicked.connect(self.refresh)

        export = QPushButton("Export")

        export.clicked.connect(
            self.export_requested
        )

        close = QPushButton("Close")

        close.clicked.connect(self.close)

        controls.addWidget(refresh)
        controls.addWidget(export)
        controls.addStretch()
        controls.addWidget(close)

        layout.addLayout(controls)

    def build_wattmeter(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        self.display = QLabel("--- W")

        self.display.setMinimumHeight(78)

        self.display.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.display.setStyleSheet(
            "background: #c5d8b7;"
            "color: #20351f;"
            "border: 5px solid #273646;"
            "border-radius: 7px;"
            "font-family: Consolas;"
            "font-size: 30px;"
            "font-weight: bold;"
            "padding: 12px;"
        )

        layout.addWidget(self.display)

        self.voltage_label = QLabel(
            "Voltage: ---"
        )

        self.current_label = QLabel(
            "Current: ---"
        )

        layout.addWidget(self.voltage_label)
        layout.addWidget(self.current_label)

        form = QFormLayout()

        self.positive = QComboBox()

        self.negative = QComboBox()

        self.branch = QComboBox()

        form.addRow("Positive voltage lead", self.positive)

        form.addRow("Negative voltage lead", self.negative)

        form.addRow("Current branch", self.branch)

        layout.addLayout(form)

        controls = QHBoxLayout()

        reverse = QPushButton(
            "Reverse voltage leads"
        )

        reverse.clicked.connect(
            self.reverse_leads
        )

        measure = QPushButton(
            "Measure"
        )

        measure.clicked.connect(
            self.measure
        )

        controls.addWidget(reverse)
        controls.addWidget(measure)

        layout.addLayout(controls)

        self.exact_label = QTextBrowser()

        self.exact_label.setMaximumHeight(110)

        layout.addWidget(self.exact_label)

        self.instructions = QLabel(
            "Select voltage and current channels. "
            "The displayed power is their product."
        )

        self.instructions.setWordWrap(True)

        layout.addWidget(self.instructions)

        layout.addStretch()

        self.tabs.addTab(page, "Wattmeter")

    def build_analysis(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        self.summary = QLabel()

        self.summary.setWordWrap(True)

        layout.addWidget(self.summary)

        self.table = QTableWidget()

        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "Component",
            "Voltage",
            "Current",
            "Power",
            "Direction"
        ])

        self.table.verticalHeader().hide()

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        layout.addWidget(self.table, 1)

        self.calc_button = QPushButton(
            "Show calculations"
        )

        self.calc_button.setCheckable(True)

        self.calc_button.toggled.connect(
            self.toggle_calculations
        )

        layout.addWidget(self.calc_button)

        self.calculations = QTextBrowser()

        self.calculations.hide()

        layout.addWidget(self.calculations)

        self.tabs.addTab(
            page, "Power analysis"
        )

    def build_chart(self):

        page = QWidget()

        layout = QVBoxLayout(page)

        self.figure = Figure(
            figsize=(6, 4),
            dpi=100,
            layout="constrained"
        )

        self.plot_canvas = FigureCanvasQTAgg(
            self.figure
        )

        layout.addWidget(self.plot_canvas)

        self.tabs.addTab(
            page, "Distribution"
        )

    def clear_results(self):

        self.result = None
        self.report = None

        self.display.setText("--- W")

        self.voltage_label.setText(
            "Voltage: ---"
        )

        self.current_label.setText(
            "Current: ---"
        )

        self.exact_label.clear()

        self.table.setRowCount(0)

        self.summary.clear()

        self.calculations.clear()

        for combo in (
            self.positive,
            self.negative,
            self.branch
        ):

            combo.clear()

        self.figure.clear()

        self.plot_canvas.draw_idle()

    def refresh(self):

        previous = (
            self.positive.currentData(),
            self.negative.currentData(),
            self.branch.currentData()
        )

        self.clear_results()

        try:

            result = (
                self.canvas.solve_current_circuit()
            )

            report = self.engine.analyze(
                result
            )

            self.result = result

            self.report = report

            nodes = sorted(
                result.voltages,
                key=lambda n: (
                    n != "0",
                    str(n)
                )
            )

            for node in nodes:

                self.positive.addItem(
                    str(node), node
                )

                self.negative.addItem(
                    str(node), node
                )

            for component in report.components:

                self.branch.addItem(
                    component.name,
                    component.name
                )

            for combo, old in zip(
                (
                    self.positive,
                    self.negative,
                    self.branch
                ),
                previous
            ):

                index = combo.findData(old)

                if index >= 0:

                    combo.setCurrentIndex(index)

            if previous[0] is None and len(nodes) > 1:

                self.positive.setCurrentIndex(1)

            self.populate_analysis()

            self.draw_chart()

            self.status.setText(
                "Circuit solved. Select channels "
                "and press Measure."
            )

            self.measure()

            try:

                self.save_outputs()

            except OSError as error:

                self.status.setText(
                    f"Output save failed: {error}"
                )

        except Exception as error:

            self.clear_results()

            self.status.setText(
                "Power analysis unavailable: "
                + str(error)
            )

    def reverse_leads(self):

        positive = self.positive.currentData()

        negative = self.negative.currentData()

        self.positive.setCurrentIndex(
            self.positive.findData(negative)
        )

        self.negative.setCurrentIndex(
            self.negative.findData(positive)
        )

        self.measure()

    def measure(self):

        if self.result is None:

            return

        try:

            # Re-solve to avoid stale electrical readings.

            current_result = (
                self.canvas.solve_current_circuit()
            )

            # If topology changed, refresh the
            # available measurement channels.

            if (
                current_result.netlist
                != self.result.netlist
                or current_result.connectivity.endpoint_nodes
                != self.result.connectivity.endpoint_nodes
            ):

                self.refresh()

                self.status.setText(
                    "Circuit changed. Verify the selected "
                    "measurement channels."
                )

                return

            reading = self.engine.measure_nodes(
                current_result,
                self.positive.currentData(),
                self.negative.currentData(),
                self.branch.currentData()
            )

            self.display.setText(
                engineering(reading.power, "W")
            )

            self.voltage_label.setText(
                "Voltage: "
                + engineering(reading.voltage, "V")
            )

            self.current_label.setText(
                "Current: "
                + engineering(reading.current, "A")
            )

            self.exact_label.setHtml(
                "<b>Exact power</b><br>"
                + self.fraction_html(reading.power)
                + " W"
            )

            self.instructions.setText(
                f"V({reading.positive_node}) - "
                f"V({reading.negative_node})"
                f" multiplied by I({reading.branch})."
            )

            self.save_reading(reading)

        except Exception as error:

            self.display.setText("ERROR")

            self.voltage_label.setText(
                "Voltage: ---"
            )

            self.current_label.setText(
                "Current: ---"
            )

            self.exact_label.clear()

            self.status.setText(str(error))

    @staticmethod
    def fraction_html(value):

        numerator, denominator = sp.fraction(
            sp.simplify(value)
        )

        if denominator == 1:

            return escape(str(numerator))

        return (
            '<table cellspacing="0" cellpadding="2">'
            '<tr><td align="center"><u>'
            + escape(str(numerator))
            + '</u></td></tr>'
            '<tr><td align="center">'
            + escape(str(denominator))
            + '</td></tr></table>'
        )

    def populate_analysis(self):

        report = self.report

        if report is None:
            return

        self.summary.setText(
            "Supplied: "
            + engineering(report.supplied, "W")
            + "   |   Absorbed: "
            + engineering(report.absorbed, "W")
            + "\\nBalance: "
            + engineering(report.balance, "W")
            + "   |   Conservation: "
            + (
                "PASSED"
                if report.verified
                else "FAILED"
            )
        )

        self.table.setRowCount(
            len(report.components)
        )

        for row, item in enumerate(
            report.components
        ):

            values = (
                item.name,
                engineering(item.voltage, "V"),
                engineering(item.current, "A"),
                engineering(item.power, "W"),
                item.direction
            )

            for column, value in enumerate(values):

                cell = QTableWidgetItem(value)

                cell.setFlags(
                    cell.flags()
                    & ~Qt.ItemFlag.ItemIsEditable
                )

                self.table.setItem(
                    row, column, cell
                )

        self.toggle_calculations(
            self.calc_button.isChecked()
        )

    def toggle_calculations(self, visible):

        self.calculations.setVisible(visible)

        self.calc_button.setText(
            "Hide calculations"
            if visible
            else "Show calculations"
        )

        if not visible or self.report is None:

            return

        html = [
            "<h3>Governing equations</h3>",
            "<p>P = VI</p>",
            "<p>P = I<sup>2</sup>R "
            "(resistors only)</p>",
            "<p>Sum of component powers = 0</p>",
            "<h3>Substitution</h3>"
        ]

        for item in self.report.components:

            html.append(
                "<b>" + escape(item.name) + "</b>"
            )

            html.append(
                "<p>P = "
                + escape(str(item.voltage))
                + " multiplied by "
                + escape(str(item.current))
                + "</p>"
            )

            html.append(
                self.fraction_html(item.power)
                + " W"
            )

        html.extend([
            "<h3>Power conservation</h3>",
            "<p>Total supplied power:</p>",
            self.fraction_html(
                self.report.supplied
            ) + " W",
            "<p>Total absorbed power:</p>",
            self.fraction_html(
                self.report.absorbed
            ) + " W",
            "<p><b>Power balance:</b></p>",
            self.fraction_html(
                self.report.balance
            ) + " W"
        ])

        self.calculations.setHtml(
            "".join(html)
        )

    def draw_chart(self):

        if self.report is None:
            return

        self.figure.clear()

        ax = self.figure.add_subplot(111)

        names = [
            item.name
            for item in self.report.components
        ]

        powers = [
            float(item.power * 1000)
            for item in self.report.components
        ]

        colors = [
            "#38bdf8" if p < 0 else "#22c55e"
            for p in powers
        ]

        bars = ax.bar(
            names,
            powers,
            color=colors,
            width=0.58
        )

        ax.axhline(
            0,
            color="#64748b",
            linewidth=0.8
        )

        ax.grid(
            axis="y",
            linestyle=":",
            linewidth=0.6,
            alpha=0.5
        )

        ax.set_axisbelow(True)

        ax.set_ylabel("Power (mW)")

        ax.set_xlabel("Component")

        ax.spines["top"].set_visible(False)

        ax.spines["right"].set_visible(False)

        ax.margins(y=0.2)

        ax.bar_label(
            bars,
            fmt="%.5g",
            padding=3,
            fontsize=9
        )

        if len(names) > 10:

            ax.tick_params(
                axis="x",
                labelrotation=45
            )

        self.plot_canvas.draw_idle()

    def save_reading(self, reading):

        self.output_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        path = (
            self.output_folder
            / "Wattmeter_Readings.csv"
        )

        exists = (
            path.exists()
            and path.stat().st_size > 0
        )

        with path.open(
            "a",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.writer(file)

            if not exists:

                writer.writerow([
                    "Timestamp",
                    "Positive node",
                    "Negative node",
                    "Branch",
                    "Voltage (V)",
                    "Current (A)",
                    "Power (W)"
                ])

            writer.writerow([
                datetime.now().isoformat(
                    timespec="seconds"
                ),
                reading.positive_node,
                reading.negative_node,
                reading.branch,
                str(reading.voltage),
                str(reading.current),
                str(reading.power)
            ])

    def save_outputs(self):

        if self.report is None:
            return

        self.output_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        path = (
            self.output_folder
            / "Power_Analysis.csv"
        )

        with path.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Component",
                "Voltage (V)",
                "Current (A)",
                "Power (W)",
                "Direction"
            ])

            for item in self.report.components:

                writer.writerow([
                    item.name,
                    str(item.voltage),
                    str(item.current),
                    str(item.power),
                    item.direction
                ])

        report_path = (
            self.output_folder
            / "Power_Analysis.md"
        )

        report_path.write_text(
            "# Circuit Power Analysis\n\n"
            f"Generated: {datetime.now()}\n\n"
            f"Supplied power: "
            f"{self.report.supplied} W\n\n"
            f"Absorbed power: "
            f"{self.report.absorbed} W\n\n"
            f"Power balance: "
            f"{self.report.balance} W\n\n"
            f"KCL verified: "
            f"{self.report.kcl_verified}\n\n"
            f"Power conservation verified: "
            f"{self.report.verified}\n",
            encoding="utf-8"
        )

        for extension in ("svg", "pdf"):

            self.figure.savefig(
                self.output_folder
                / f"Power_Distribution.{extension}"
            )

    def export_requested(self):

        self.refresh()

        if self.report is not None:

            self.status.setText(
                "Power analysis exported."
            )

