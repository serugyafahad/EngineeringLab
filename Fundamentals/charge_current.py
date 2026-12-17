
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
import ast
import csv
from pathlib import Path

import sympy as sp
import numpy as np

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QFormLayout, QLabel,
    QPushButton, QComboBox, QLineEdit,
    QDoubleSpinBox, QTextBrowser
)
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg as FigureCanvas,
    NavigationToolbar2QT as NavigationToolbar
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Fundamentals"
OUTPUT.mkdir(parents=True, exist_ok=True)

t = sp.Symbol("t", real=True)

FUNCTIONS = {
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "exp": sp.exp,
    "sqrt": sp.sqrt,
    "log": sp.log,
    "abs": sp.Abs
}

CONSTANTS = {
    "t": t,
    "pi": sp.pi,
    "e": sp.E
}

# Parse mathematical input without executing
# arbitrary Python code.

def parse_expression(text):
    tree = ast.parse(
        text.replace("^", "**"),
        mode="eval"
    )

    if len(list(ast.walk(tree))) > 100:
        raise ValueError("Expression too complex")

    def read(node):

        if isinstance(node, ast.Constant):
            if type(node.value) in (int, float):
                return sp.Rational(str(node.value))

        if isinstance(node, ast.Name):
            if node.id in CONSTANTS:
                return CONSTANTS[node.id]

        if isinstance(node, ast.UnaryOp):
            value = read(node.operand)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value

        if isinstance(node, ast.BinOp):
            a = read(node.left)
            b = read(node.right)

            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b
            if isinstance(node.op, ast.Pow):
                if b.is_number and abs(b) > 100:
                    raise ValueError("Exponent too large")
                return a ** b

        if isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Name)
                and node.func.id in FUNCTIONS
                and len(node.args) == 1
                and not node.keywords
            ):
                return FUNCTIONS[node.func.id](
                    read(node.args[0])
                )

        raise ValueError("Unsupported expression")

    return read(tree.body)


def solve(expression, mode, q0=0):

    f = parse_expression(expression)

    if mode == "Charge to current":
        q = f
        i = sp.diff(q, t)

    else:
        i = f
        u = sp.Dummy("u", real=True)

        q = q0 + sp.integrate(
            i.subs(t, u),
            (u, 0, t)
        )

    return sp.simplify(q), sp.simplify(i)


def samples(expression, time):
    fn = sp.lambdify(t, expression, "numpy")

    values = np.asarray(
        fn(time), dtype=complex
    )

    values = np.broadcast_to(
        values, time.shape
    ).copy()

    values[
        np.abs(values.imag) > 1e-10
    ] = np.nan

    values = values.real
    values[~np.isfinite(values)] = np.nan

    return values


class ChargeCurrent(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "EngineeringLab | Charge and Current"
        )
        self.resize(1100, 800)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            "Charge and Current Analyzer"
        ))

        form = QFormLayout()

        self.mode = QComboBox()
        self.mode.addItems([
            "Charge to current",
            "Current to charge"
        ])

        self.expression = QLineEdit(
            "3*t^2 + 2*t + 1"
        )

        self.q0 = QDoubleSpinBox()
        self.q0.setRange(-100000, 100000)
        self.q0.setDecimals(6)
        self.q0.setSuffix(" C")
        self.q0.setEnabled(False)

        self.duration = QDoubleSpinBox()
        self.duration.setRange(0.001, 10000)
        self.duration.setValue(4)
        self.duration.setDecimals(3)
        self.duration.setSuffix(" s")

        self.measure = QDoubleSpinBox()
        self.measure.setRange(0, 4)
        self.measure.setValue(2)
        self.measure.setDecimals(3)
        self.measure.setSuffix(" s")

        form.addRow("Analysis mode", self.mode)
        form.addRow("Function of t", self.expression)
        form.addRow("Initial charge", self.q0)
        form.addRow("Plot duration", self.duration)
        form.addRow("Measurement time", self.measure)

        layout.addLayout(form)

        layout.addWidget(QLabel(
            "Use SI units and explicit multiplication."
        ))

        buttons = QHBoxLayout()

        analyze = QPushButton("Analyze")
        calculations = QPushButton("Calculations")
        export = QPushButton("Export")

        for button in [analyze, calculations, export]:
            buttons.addWidget(button)

        layout.addLayout(buttons)

        self.results = QLabel()
        self.results.setWordWrap(True)
        layout.addWidget(self.results)

        self.working = QTextBrowser()
        self.working.setMaximumHeight(240)
        self.working.hide()

        layout.addWidget(self.working)

        self.figure = Figure(
            figsize=(9, 5),
            layout=None
        )

        self.canvas = FigureCanvas(self.figure)
        layout.addWidget(
            NavigationToolbar(self.canvas, self)
        )

        layout.addWidget(self.canvas, 1)

        self.status = QLabel("")
        layout.addWidget(self.status)

        self.q = None
        self.i = None

        self.mode.currentTextChanged.connect(
            self.change_mode
        )

        analyze.clicked.connect(self.analyze)
        export.clicked.connect(self.save)

        calculations.clicked.connect(
            lambda: self.working.setVisible(
                not self.working.isVisible()
            )
        )

        self.measure.valueChanged.connect(
            self.redraw
        )

        self.duration.valueChanged.connect(
            self.change_duration
        )

        self.analyze()

        arrange_lab(self)
        style_figure(self)

    def change_mode(self, mode):

        integrating = mode == "Current to charge"
        self.q0.setEnabled(integrating)

        if integrating:
            self.expression.setText("6*t + 2")
        else:
            self.expression.setText("3*t^2 + 2*t + 1")

        self.analyze()

    def change_duration(self, value):
        self.measure.setMaximum(value)
        self.redraw()

    def analyze(self):

        try:
            q, i = solve(
                self.expression.text(),
                self.mode.currentText(),
                sp.Rational(str(self.q0.value()))
            )

            if q.has(sp.Integral):
                raise ValueError(
                    "No supported closed-form integral found"
                )

            self.q, self.i = q, i

            if self.mode.currentText() == "Charge to current":
                method = "i(t) = dq(t)/dt"
            else:
                method = (
                    "q(t) = q(0) + integral of i(t)"
                    " from 0 to t"
                )

            self.working.setPlainText(
                method + "\n\n"
                + "Charge:\n"
                + sp.pretty(q) + "\n\n"
                + "Current:\n"
                + sp.pretty(i)
            )

            self.redraw()

            if self.q is not None:
                self.save()

        except Exception as error:
            self.q = self.i = None
            self.results.setText("Analysis failed")
            self.status.setText(str(error))
            self.working.clear()
            self.figure.clear()
            style_figure(self)

    def redraw(self, *args):

        if self.q is None:
            return

        try:
            self.time = np.linspace(
                0, self.duration.value(), 1200
            )

            self.charge = samples(
                self.q, self.time
            )

            self.current = samples(
                self.i, self.time
            )

            measurement = self.measure.value()

            qv = samples(
                self.q, np.array([measurement])
            )[0]

            iv = samples(
                self.i, np.array([measurement])
            )[0]

            self.results.setText(
                f"q(t) = {self.q} C\n"
                f"i(t) = {self.i} A\n"
                f"At t = {measurement:g} s: "
                f"q = {qv:.6g} C, i = {iv:.6g} A"
            )

            self.figure.clear()

            ax = self.figure.subplots(
                2, 1, sharex=True
            )

            for axis, values, name, color in [
                (ax[0], self.charge,
                 "Charge (C)", "#2583eb"),
                (ax[1], self.current,
                 "Current (A)", "#dc4545")
            ]:

                axis.plot(
                    self.time, values,
                    color=color, linewidth=1.2
                )

                axis.axvline(
                    measurement,
                    color="#d97706",
                    linestyle="--",
                    linewidth=0.8
                )

                axis.axhline(
                    0, color="gray", linewidth=0.5
                )

                axis.set_ylabel(name)
                axis.grid(
                    True, alpha=0.25, linewidth=0.5
                )

            ax[1].set_xlabel("Time (s)")
            ax[1].set_xlim(0, self.duration.value())
            self.figure.subplots_adjust(
                left=0.13, right=0.96,
                top=0.94, bottom=0.12,
                hspace=0.30
            )

            style_figure(self)
            self.status.setText("Analysis ready")

        except Exception as error:
            self.q = self.i = None
            self.figure.clear()
            style_figure(self)
            self.status.setText(str(error))

    def save(self):

        if self.q is None:
            return

        try:
            for ext in ["png", "svg", "pdf"]:
                self.figure.savefig(
                    OUTPUT / f"Charge_Current.{ext}",
                    dpi=300
                )

            with (OUTPUT / "Charge_Current_Data.csv").open(
                "w", newline="", encoding="utf-8"
            ) as file:

                writer = csv.writer(file)
                writer.writerow([
                    "Time (s)",
                    "Charge (C)",
                    "Current (A)"
                ])

                writer.writerows(zip(
                    self.time,
                    self.charge,
                    self.current
                ))

            (OUTPUT / "Charge_Current_Result.txt").write_text(
                self.results.text(),
                encoding="utf-8"
            )

            (OUTPUT / "Charge_Current_Latex.tex").write_text(
                "q(t) = " + sp.latex(self.q)
                + "\ni(t) = " + sp.latex(self.i),
                encoding="utf-8"
            )

            self.status.setText(
                "Results saved successfully"
            )

        except OSError as error:
            self.status.setText(str(error))


if __name__ == "__main__":

    if "--test" in sys.argv:

        q, i = solve(
            "3*t^2+2*t+1", "Charge to current"
        )
        assert i == 6*t + 2

        q, i = solve(
            "6*t+2", "Current to charge", 1
        )
        assert q == 3*t**2 + 2*t + 1

        q, i = solve(
            "5*sin(4*pi*t)", "Charge to current"
        )
        assert i == 20*sp.pi*sp.cos(4*sp.pi*t)

        q, i = solve(
            "2", "Current to charge", 3
        )
        assert q == 2*t + 3

        print("ALL FOUR SYMBOLIC TESTS PASSED")

    else:
        app = QApplication(sys.argv)
        window = ChargeCurrent()
        window.show()
        sys.exit(app.exec())

