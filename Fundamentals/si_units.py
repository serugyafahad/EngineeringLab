from pathlib import Path
from decimal import Decimal, InvalidOperation
import sys

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QGridLayout, QFrame,
    QLabel, QComboBox, QLineEdit,
    QPushButton, QTextBrowser, QTabWidget,
    QFileDialog, QMessageBox
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Fundamentals"
OUTPUT.mkdir(parents=True, exist_ok=True)

PREFIXES = [
    ("Tera", "T", 12),
    ("Giga", "G", 9),
    ("Mega", "M", 6),
    ("Kilo", "k", 3),
    ("Hecto", "h", 2),
    ("Deca", "da", 1),
    ("Base", "", 0),
    ("Deci", "d", -1),
    ("Centi", "c", -2),
    ("Milli", "m", -3),
    ("Micro", "μ", -6),
    ("Nano", "n", -9),
    ("Pico", "p", -12),
    ("Femto", "f", -15),
    ("Atto", "a", -18)
]

QUANTITIES = {
    "Voltage": "V",
    "Current": "A",
    "Resistance": "Ω",
    "Conductance": "S",
    "Capacitance": "F",
    "Inductance": "H",
    "Frequency": "Hz",
    "Power": "W",
    "Energy": "J",
    "Charge": "C",
    "Time": "s"
}


def convert(value, source, target):
    return value * Decimal(10) ** (source - target)


def display(value):
    if not value:
        return "0"
    if value.adjusted() > 12 or value.adjusted() < -6:
        return f"{value.normalize():E}"
    return format(value.normalize(), "f")


class Fundamentals(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "EngineeringLab | Circuit Fundamentals"
        )

        self.resize(1050, 720)
        self.setMinimumSize(650, 500)

        palette = QApplication.palette()
        self.system_dark = (
            palette.color(QPalette.ColorRole.Window)
            .lightness() < 128
        )

        main = QVBoxLayout(self)
        main.setContentsMargins(26, 20, 26, 20)
        main.setSpacing(16)

        header = QHBoxLayout()

        heading = QLabel("EngineeringLab")
        heading.setObjectName("Brand")
        header.addWidget(heading)
        header.addStretch()

        self.theme = QComboBox()
        self.theme.addItems(["Dark", "Light", "System"])
        header.addWidget(self.theme)

        main.addLayout(header)

        subtitle = QLabel(
            "FUNDAMENTALS  /  01.1  /  SYSTEMS OF UNITS"
        )
        subtitle.setObjectName("Muted")
        main.addWidget(subtitle)

        tabs = QTabWidget()
        main.addWidget(tabs, 1)

        # THEORY PAGE

        theory = QTextBrowser()

        theory.setHtml("""
        <h1>Introduction to Electric Circuits</h1>
        <p>An electric circuit consists of interconnected
        electrical elements that transfer, store or
        convert electrical energy.</p>

        <h2>Why circuit analysis matters</h2>
        <p>Circuit analysis determines how interconnected
        components respond to electrical inputs.
        It underpins electronics, power systems,
        instrumentation and control engineering.</p>

        <h2>International System of Units</h2>
        <p>Electrical measurements require a consistent
        system of quantities, symbols and units.</p>

        <table cellspacing="8">
        <tr><th>Quantity</th><th>Unit</th><th>Symbol</th></tr>
        <tr><td>Length</td><td>metre</td><td>m</td></tr>
        <tr><td>Mass</td><td>kilogram</td><td>kg</td></tr>
        <tr><td>Time</td><td>second</td><td>s</td></tr>
        <tr><td>Current</td><td>ampere</td><td>A</td></tr>
        <tr><td>Temperature</td><td>kelvin</td><td>K</td></tr>
        <tr><td>Luminous intensity</td><td>candela</td><td>cd</td></tr>
        <tr><td>Amount of substance</td><td>mole</td><td>mol</td></tr>
        </table>

        <h2>Reference</h2>
        <p>Alexander and Sadiku, Fundamentals of
        Electric Circuits, 4th edition,
        Sections 1.1 and 1.2, printed pages 4–6.</p>
        """)

        tabs.addTab(theory, "Learn")

        # UNIT CONVERTER

        lab = QWidget()
        layout = QVBoxLayout(lab)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title = QLabel("SI Unit Laboratory")
        title.setObjectName("Heading")
        layout.addWidget(title)

        panel = QFrame()
        panel.setObjectName("Panel")
        form = QGridLayout(panel)
        form.setContentsMargins(18, 18, 18, 18)
        form.setSpacing(12)

        self.quantity = QComboBox()
        self.quantity.addItems(QUANTITIES)
        self.quantity.setCurrentText("Capacitance")

        self.value = QLineEdit("100")

        self.source = QComboBox()
        self.target = QComboBox()

        form.addWidget(QLabel("Electrical quantity"), 0, 0)
        form.addWidget(self.quantity, 0, 1, 1, 2)

        form.addWidget(QLabel("Input value"), 1, 0)
        form.addWidget(self.value, 1, 1, 1, 2)

        form.addWidget(QLabel("Convert from"), 2, 0)
        form.addWidget(self.source, 2, 1)
        form.addWidget(self.target, 2, 2)

        self.result = QLabel()
        self.result.setObjectName("Result")
        self.result.setWordWrap(True)

        form.addWidget(self.result, 3, 0, 1, 3)

        layout.addWidget(panel)

        actions = QHBoxLayout()

        swap = QPushButton("Swap units")
        reset = QPushButton("Reset")
        calc = QPushButton("Calculations")
        export = QPushButton("Save result")

        for button in [swap, reset, calc, export]:
            actions.addWidget(button)

        actions.addStretch()
        layout.addLayout(actions)

        self.working = QTextBrowser()
        self.working.setMaximumHeight(170)
        self.working.hide()
        layout.addWidget(self.working)

        self.status = QLabel("")
        self.status.setObjectName("Muted")
        layout.addWidget(self.status)

        layout.addStretch()

        tabs.addTab(lab, "Unit converter")

        # PREFIX REFERENCE

        reference = QTextBrowser()

        rows = "".join(
            f"<tr><td>{name}</td><td>{symbol or '—'}</td>"
            f"<td>10<sup>{power}</sup></td></tr>"
            for name, symbol, power in PREFIXES
        )

        reference.setHtml(
            "<h1>SI Prefix Reference</h1>"
            "<table cellspacing='12'>"
            "<tr><th>Prefix</th><th>Symbol</th>"
            "<th>Multiplier</th></tr>"
            + rows + "</table>"
        )

        tabs.addTab(reference, "SI reference")

        # PRACTICE PAGE

        practice = QWidget()
        practice_layout = QVBoxLayout(practice)

        questions = [
            ("Convert 2.2 kΩ to Ω.", "2200 Ω"),
            ("Convert 470 nF to μF.", "0.47 μF"),
            ("Convert 0.025 A to mA.", "25 mA"),
            ("Convert 50 MHz to Hz.", "50000000 Hz"),
            ("Convert 2200 pF to nF.", "2.2 nF")
        ]

        for question, answer in questions:
            practice_layout.addWidget(QLabel(question))

            answer_label = QLabel(answer)
            answer_label.hide()

            reveal = QPushButton("Show / hide answer")
            reveal.setMaximumWidth(180)

            reveal.clicked.connect(
                lambda checked=False, a=answer_label:
                a.setVisible(not a.isVisible())
            )

            practice_layout.addWidget(reveal)
            practice_layout.addWidget(answer_label)

        practice_layout.addStretch()
        tabs.addTab(practice, "Practice")

        # CONNECTIONS

        self.quantity.currentTextChanged.connect(
            self.update_units
        )

        self.value.textChanged.connect(self.calculate)
        self.source.currentIndexChanged.connect(self.calculate)
        self.target.currentIndexChanged.connect(self.calculate)

        self.theme.currentTextChanged.connect(self.apply_theme)

        swap.clicked.connect(self.swap_units)
        reset.clicked.connect(self.reset)

        calc.clicked.connect(
            lambda: self.working.setVisible(
                not self.working.isVisible()
            )
        )

        export.clicked.connect(self.save_result)

        self.update_units()
        self.reset()
        self.apply_theme("Dark")

    def update_units(self, *args):
        unit = QUANTITIES[self.quantity.currentText()]

        old = [
            self.source.currentIndex(),
            self.target.currentIndex()
        ]

        for i, box in enumerate([self.source, self.target]):
            box.blockSignals(True)
            box.clear()

            for name, symbol, power in PREFIXES:
                box.addItem(
                    f"{name} ({symbol}{unit})",
                    power
                )

            box.setCurrentIndex(
                old[i] if old[i] >= 0 else 6
            )
            box.blockSignals(False)

        self.calculate()

    def calculate(self, *args):

        self.valid = False

        try:
            value = Decimal(self.value.text())

            if not value.is_finite():
                raise InvalidOperation

            if value and abs(value.adjusted()) > 100:
                raise InvalidOperation

            a = self.source.currentData()
            b = self.target.currentData()

            if a is None or b is None:
                return

            result = convert(value, a, b)

            unit = QUANTITIES[self.quantity.currentText()]

            source_unit = (
                PREFIXES[self.source.currentIndex()][1]
                + unit
            )

            target_unit = (
                PREFIXES[self.target.currentIndex()][1]
                + unit
            )

            self.result.setText(
                f"{display(result)} {target_unit}"
            )

            self.report = (
                f"{display(value)} {source_unit} = "
                f"{display(result)} {target_unit}"
            )

            self.working.setHtml(
                "<h3>Governing equation</h3>"
                "x<sub>2</sub> = x<sub>1</sub>"
                " × 10<sup>a − b</sup>"
                "<h3>Substitution</h3>"
                f"{display(value)} × "
                f"10<sup>{a} − ({b})</sup>"
                f"<h3>Result: {self.report}</h3>"
            )

            self.valid = True
            self.status.setText("Conversion ready")

            (OUTPUT / "SI_Conversion.txt").write_text(
                self.report, encoding="utf-8"
            )

        except (InvalidOperation, ValueError, OverflowError):
            self.result.setText("Enter a valid number")
            self.working.clear()
            self.status.setText("Invalid input")

        except OSError as error:
            self.status.setText(f"Auto-save failed: {error}")

    def swap_units(self):
        a = self.source.currentIndex()
        b = self.target.currentIndex()

        self.source.setCurrentIndex(b)
        self.target.setCurrentIndex(a)

    def reset(self):
        self.quantity.setCurrentText("Capacitance")
        self.value.setText("100")
        self.source.setCurrentIndex(10)
        self.target.setCurrentIndex(11)
        self.calculate()

    def save_result(self):

        if not self.valid:
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export conversion",
            str(OUTPUT / "SI_Conversion.txt"),
            "Text files (*.txt)"
        )

        if path:
            try:
                Path(path).write_text(
                    self.report, encoding="utf-8"
                )
                self.status.setText("Result saved")
            except OSError as error:
                QMessageBox.warning(
                    self, "Export failed", str(error)
                )

    def apply_theme(self, mode):

        dark = (
            mode == "Dark" or
            (mode == "System" and self.system_dark)
        )

        bg = "#0d1117" if dark else "#f4f7fb"
        panel = "#161b22" if dark else "#ffffff"
        fg = "#e6edf3" if dark else "#172033"
        muted = "#8b949e" if dark else "#526075"
        border = "#30363d" if dark else "#dce3ed"
        accent = "#38bdf8" if dark else "#0369a1"

        self.setStyleSheet(f"""
            QWidget {{
                background: {bg};
                color: {fg};
                font-family: Arial;
                font-size: 14px;
            }}

            QLabel#Brand {{
                font-size: 25px;
                font-weight: bold;
                color: {accent};
            }}

            QLabel#Muted {{
                color: {muted};
                font-size: 12px;
            }}

            QLabel#Heading {{
                font-size: 23px;
                font-weight: bold;
            }}

            QLabel#Result {{
                color: {accent};
                font-size: 32px;
                font-weight: bold;
                padding: 15px;
            }}

            QFrame#Panel, QTextBrowser {{
                background: {panel};
                border: 1px solid {border};
                border-radius: 10px;
            }}

            QComboBox, QLineEdit, QPushButton {{
                background: {panel};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 7px 12px;
            }}

            QPushButton:hover {{
                border-color: {accent};
                color: {accent};
            }}

            QTabWidget::pane {{
                border: 1px solid {border};
                border-radius: 8px;
            }}

            QTabBar::tab {{
                padding: 10px 20px;
                color: {muted};
            }}

            QTabBar::tab:selected {{
                color: {accent};
                border-bottom: 2px solid {accent};
            }}
        """)


if __name__ == "__main__":

    if "--test" in sys.argv:

        assert convert(Decimal("100"), -6, -9) == 100000
        assert convert(Decimal("2.2"), 3, 0) == 2200
        assert convert(Decimal("470"), -9, -6) == Decimal("0.47")
        assert convert(Decimal("0.025"), 0, -3) == 25
        assert convert(Decimal("2200"), -12, -9) == Decimal("2.2")

        print("ALL FIVE CONVERSION TESTS PASSED")

    else:
        app = QApplication(sys.argv)
        window = Fundamentals()
        window.show()
        sys.exit(app.exec())

