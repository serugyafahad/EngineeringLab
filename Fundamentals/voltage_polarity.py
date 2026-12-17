
# VISUALIZATION_UPDATE
import sys
from pathlib import Path
sys.path.insert(
    0, str(Path(__file__).resolve().parents[1])
)

from Core.visualization import (
    arrange_lab, style_figure,
    plot_theme, draw_equations
)

import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QFormLayout, QLabel,
    QDoubleSpinBox, QPushButton, QCheckBox,
    QTextBrowser
)

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg as FigureCanvas
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Fundamentals"
OUTPUT.mkdir(parents=True, exist_ok=True)


def solve_voltage(va, vb, charge, reverse=False):
    voltage = vb - va if reverse else va - vb
    energy = voltage * charge
    return voltage, energy


class VoltagePolarity(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "EngineeringLab | Voltage and Polarity"
        )

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            "Voltage and Reference Polarity"
        ))

        layout.addWidget(QLabel(
            "Voltage is energy transferred per unit charge."
        ))

        form = QFormLayout()

        self.va = QDoubleSpinBox()
        self.vb = QDoubleSpinBox()
        self.charge = QDoubleSpinBox()

        for box in [self.va, self.vb]:
            box.setRange(-100000, 100000)
            box.setDecimals(4)
            box.setSuffix(" V")

        self.va.setValue(12)
        self.vb.setValue(4)

        self.charge.setRange(0, 100000)
        self.charge.setDecimals(4)
        self.charge.setValue(2)
        self.charge.setSuffix(" C")

        form.addRow("Potential at A", self.va)
        form.addRow("Potential at B", self.vb)
        form.addRow("Positive charge", self.charge)

        layout.addLayout(form)

        self.reverse = QCheckBox(
            "Reverse reference polarity"
        )
        layout.addWidget(self.reverse)

        self.result = QLabel()
        self.result.setWordWrap(True)
        layout.addWidget(self.result)

        actions = QHBoxLayout()

        reset = QPushButton("Reset")
        calculations = QPushButton("Calculations")
        export = QPushButton("Export")

        for button in [reset, calculations, export]:
            actions.addWidget(button)

        layout.addLayout(actions)

        self.working = QTextBrowser()
        self.working.setMaximumHeight(240)
        self.working.hide()

        layout.addWidget(self.working)

        self.figure = Figure(figsize=(8, 4))
        self.canvas = FigureCanvas(self.figure)

        layout.addWidget(self.canvas, 1)

        self.status = QLabel()
        layout.addWidget(self.status)

        for box in [self.va, self.vb, self.charge]:
            box.valueChanged.connect(self.calculate)

        self.reverse.toggled.connect(self.calculate)

        reset.clicked.connect(self.reset)
        export.clicked.connect(self.save)

        calculations.clicked.connect(
            lambda: self.working.setVisible(
                not self.working.isVisible()
            )
        )

        self.calculate()

        arrange_lab(self)
        style_figure(self)

    def calculate(self, *args):

        va = self.va.value()
        vb = self.vb.value()
        q = self.charge.value()

        reverse = self.reverse.isChecked()

        voltage, energy = solve_voltage(
            va, vb, q, reverse
        )

        name = "BA" if reverse else "AB"

        self.report = (
            f"V{name} = {voltage:g} V\n"
            f"Signed energy transfer = {energy:g} J"
        )

        self.result.setText(self.report)

        first = vb if reverse else va
        second = va if reverse else vb

        self.working.setHtml(
            "<h3>Governing equations</h3>"
            "V<sub>AB</sub> = V<sub>A</sub>"
            " − V<sub>B</sub><br>"
            "W = VQ"
            "<h3>Substitution</h3>"
            f"V<sub>{name}</sub> = "
            f"{first:g} − ({second:g})"
            f"<br>V = {voltage:g} V"
            f"<br>W = {voltage:g} × {q:g}"
            f"<br>W = {energy:g} J"
        )

        self.figure.clear()
        ax = self.figure.add_subplot(111)

        # Two-terminal element with reference polarity.
        # No resistor value or current is assumed.

        ax.plot(
            [0.3, 1.3], [1, 1],
            color=plot_theme(self)["foreground"], linewidth=1.4
        )

        ax.plot(
            [2.7, 3.7], [1, 1],
            color=plot_theme(self)["foreground"], linewidth=1.4
        )

        from matplotlib.patches import Rectangle

        ax.add_patch(Rectangle(
            (1.3, 0.65), 1.4, 0.7,
            fill=False,
            edgecolor=plot_theme(self)["foreground"],
            linewidth=1.4
        ))

        ax.scatter(
            [0.3, 3.7], [1, 1],
            s=32, color="#2583eb"
        )

        ax.text(
            0.3, 1.5, f"A: {va:g} V",
            ha="center", fontsize=12
        )

        ax.text(
            3.7, 1.5, f"B: {vb:g} V",
            ha="center", fontsize=12
        )

        ax.text(
            1.05, 1.22,
            "-" if reverse else "+",
            fontsize=17
        )

        ax.text(
            2.85, 1.22,
            "+" if reverse else "-",
            fontsize=17
        )

        ax.text(
            2, 0.35, f"V{name} = {voltage:g} V",
            ha="center",
            color="#2583eb",
            fontsize=14
        )

        ax.text(
            2, 1, "Element",
            ha="center", va="center"
        )

        ax.set_xlim(-0.4, 4.4)
        ax.set_ylim(0, 2.1)
        ax.set_aspect("equal")
        for text in ax.texts:
            if text.get_color() == "black":
                text.set_color(
                    plot_theme(self)["foreground"]
                )
        ax.axis("off")

        style_figure(self)

        self.status.setText("Calculation ready")

        self.save_text()

    def save_text(self):

        try:
            (OUTPUT / "Voltage_Polarity.txt").write_text(
                self.report, encoding="utf-8"
            )
        except OSError as error:
            self.status.setText(str(error))

    def save(self):

        try:
            for ext in ["png", "svg", "pdf"]:
                self.figure.savefig(
                    OUTPUT / f"Voltage_Polarity.{ext}",
                    dpi=300,
                    bbox_inches="tight"
                )

            self.save_text()

            self.status.setText(
                "Result exported successfully"
            )

        except OSError as error:
            self.status.setText(str(error))

    def reset(self):

        self.va.setValue(12)
        self.vb.setValue(4)
        self.charge.setValue(2)
        self.reverse.setChecked(False)


if __name__ == "__main__":

    if "--test" in sys.argv:

        assert solve_voltage(12, 4, 2) == (8, 16)
        assert solve_voltage(12, 4, 2, True) == (-8, -16)
        assert solve_voltage(4, 12, 2) == (-8, -16)
        assert solve_voltage(5, 5, 2) == (0, 0)
        assert solve_voltage(12, 4, 0) == (8, 0)

        print("ALL FIVE VOLTAGE TESTS PASSED")

    else:
        app = QApplication(sys.argv)
        window = VoltagePolarity()
        window.resize(950, 650)
        window.show()
        sys.exit(app.exec())

