
import sys
import csv
from pathlib import Path

import numpy as np

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QPushButton, QDoubleSpinBox,
    QComboBox, QGroupBox, QSplitter,
    QMessageBox, QTextBrowser
)

from PySide6.QtCore import Qt, QTimer

from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg as FigureCanvas,
    NavigationToolbar2QT as NavigationToolbar
)

import schemdraw
import schemdraw.elements as elm


# ==========================================
# AUTOMATIC OUTPUT DIRECTORY
# ==========================================

if getattr(sys, "frozen", False):
    ROOT = Path.home() / "Desktop" / "EngineeringLab"
else:
    ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "Outputs" / "DesktopApps"
OUTPUT.mkdir(parents=True, exist_ok=True)


# ==========================================
# MAIN APPLICATION
# ==========================================

class RCAnalyzer(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "EngineeringLab - RC Analyzer"
        )

        self.resize(1150, 760)
        self.setMinimumSize(720, 520)

        self.dark = True

        central = QWidget()
        self.setCentralWidget(central)

        main = QVBoxLayout(central)

        # Header
        header = QHBoxLayout()

        title = QLabel("EngineeringLab | RC Analyzer")
        title.setStyleSheet(
            "font-size: 21px; font-weight: bold;"
        )

        header.addWidget(title)
        header.addStretch()

        self.theme = QComboBox()
        self.theme.addItems(["Dark", "Light"])
        header.addWidget(self.theme)

        main.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main.addWidget(splitter, 1)

        # ==================================
        # PARAMETER PANEL
        # ==================================

        left = QWidget()
        controls = QVBoxLayout(left)

        parameters = QGroupBox("Circuit Parameters")
        form = QFormLayout(parameters)

        self.V = QDoubleSpinBox()
        self.V.setRange(0.1, 100)
        self.V.setValue(5)
        self.V.setSuffix(" V")

        self.R = QDoubleSpinBox()
        self.R.setRange(1, 1000000)
        self.R.setValue(1000)
        self.R.setSuffix(" Ω")

        self.C = QDoubleSpinBox()
        self.C.setRange(0.01, 10000)
        self.C.setValue(100)
        self.C.setSuffix(" μF")

        form.addRow("Supply voltage", self.V)
        form.addRow("Resistance", self.R)
        form.addRow("Capacitance", self.C)

        controls.addWidget(parameters)

        self.results = QLabel()
        self.results.setWordWrap(True)

        controls.addWidget(self.results)

        # Buttons
        buttons = QHBoxLayout()

        reset = QPushButton("Reset")
        export = QPushButton("Export")

        buttons.addWidget(reset)
        buttons.addWidget(export)

        controls.addLayout(buttons)

        calc_button = QPushButton("Calculations")
        controls.addWidget(calc_button)

        self.calculations = QTextBrowser()
        self.calculations.setMaximumHeight(170)
        self.calculations.hide()

        controls.addWidget(self.calculations)
        controls.addStretch()

        splitter.addWidget(left)

        # ==================================
        # EMBEDDED FIGURE
        # ==================================

        right = QWidget()
        plot_layout = QVBoxLayout(right)

        self.figure = Figure(
            figsize=(8, 7),
            dpi=100
        )

        self.canvas = FigureCanvas(self.figure)

        self.toolbar = NavigationToolbar(
            self.canvas, self
        )

        plot_layout.addWidget(self.toolbar)
        plot_layout.addWidget(self.canvas, 1)

        splitter.addWidget(right)
        splitter.setSizes([300, 850])

        # Debounce rapid parameter changes
        self.update_timer = QTimer(self)
        self.update_timer.setSingleShot(True)
        self.update_timer.setInterval(150)

        self.update_timer.timeout.connect(
            self.update_analysis
        )

        for control in [self.V, self.R, self.C]:
            control.valueChanged.connect(
                self.schedule_update
            )

        self.theme.currentTextChanged.connect(
            self.change_theme
        )

        reset.clicked.connect(self.reset_values)
        export.clicked.connect(self.export_results)

        calc_button.clicked.connect(
            self.toggle_calculations
        )

        self.apply_theme()
        self.update_analysis()


    def schedule_update(self, *args):
        self.update_timer.start()


    def toggle_calculations(self):
        self.calculations.setVisible(
            not self.calculations.isVisible()
        )


    def change_theme(self, theme):
        self.dark = theme == "Dark"

        self.apply_theme()
        self.update_analysis()


    def apply_theme(self):

        if self.dark:
            bg = "#111827"
            fg = "#e5e7eb"
            panel = "#1f2937"
            border = "#374151"

        else:
            bg = "#ffffff"
            fg = "#1f2937"
            panel = "#f3f4f6"
            border = "#d1d5db"

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg};
                color: {fg};
                font-family: Arial;
                font-size: 12px;
            }}

            QGroupBox {{
                border: 1px solid {border};
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 14px;
            }}

            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
            }}

            QPushButton, QDoubleSpinBox, QComboBox {{
                background-color: {panel};
                border: 1px solid {border};
                border-radius: 5px;
                padding: 6px;
            }}

            QPushButton:hover {{
                border-color: #38bdf8;
            }}

            QTextBrowser {{
                border: 1px solid {border};
                border-radius: 5px;
            }}
        """)


    # ======================================
    # CALCULATIONS AND LIVE CIRCUIT DRAWING
    # ======================================

    def update_analysis(self):

        V = self.V.value()
        R = self.R.value()
        C = self.C.value() * 1e-6

        tau = R * C

        self.t = np.linspace(0, 5*tau, 1000)

        self.vc = V * (
            1 - np.exp(-self.t / tau)
        )

        self.ic = (
            V / R
        ) * np.exp(-self.t / tau) * 1000

        self.results.setText(
            f"Time constant: {tau:.5g} s\n\n"
            f"Initial current: {1000*V/R:.5g} mA\n\n"
            f"Final voltage: {V:.5g} V\n\n"
            f"Charging duration: {5*tau:.5g} s"
        )

        self.calculations.setPlainText(
            f"τ = RC\n"
            f"τ = {R:g} × {C:.5g}\n"
            f"τ = {tau:.5g} s\n\n"
            f"Vc(t) = Vs(1 − exp(−t/τ))\n"
            f"Ic(t) = (Vs/R)exp(−t/τ)"
        )

        bg = "#111827" if self.dark else "#ffffff"
        fg = "#e5e7eb" if self.dark else "#1f2937"

        self.figure.clear()
        self.figure.set_facecolor(bg)

        axes = self.figure.subplots(3, 1)

        # Draw circuit on embedded Matplotlib axes
        with schemdraw.Drawing(
            canvas=axes[0],
            show=False
        ) as drawing:

            drawing.config(
                unit=3,
                color=fg,
                fontsize=12,
                lw=1.4
            )

            source = drawing.add(
                elm.SourceV().up().label(f"{V:g} V")
            )

            drawing.add(
                elm.Resistor().right().label(f"{R:g} Ω")
            )

            drawing.add(
                elm.Dot().label("Vout")
            )

            drawing.add(
                elm.Capacitor().down().label(
                    f"{C*1e6:g} μF"
                )
            )

            drawing.add(
                elm.Line().left().tox(source.start)
            )

            drawing.add(elm.Ground())

        axes[0].set_facecolor(bg)
        axes[0].axis("off")

        # Capacitor voltage
        axes[1].plot(
            self.t, self.vc,
            color="#38bdf8" if self.dark else "#2563eb",
            linewidth=1.2,
            label="Capacitor voltage"
        )

        axes[1].set_ylabel("Voltage (V)")

        # Capacitor current
        axes[2].plot(
            self.t, self.ic,
            color="#ef6666" if self.dark else "#dc2626",
            linewidth=1.2,
            label="Capacitor current"
        )

        axes[2].set_ylabel("Current (mA)")
        axes[2].set_xlabel("Time (s)")

        for ax in axes[1:]:

            ax.set_facecolor(bg)
            ax.tick_params(colors=fg, labelsize=9)

            ax.xaxis.label.set_color(fg)
            ax.yaxis.label.set_color(fg)

            ax.set_xlim(0, 5*tau)
            ax.set_ylim(bottom=0)

            ax.grid(
                True,
                alpha=0.18,
                linewidth=0.5
            )

            for spine in ax.spines.values():
                spine.set_color(fg)

        self.figure.subplots_adjust(
            left=0.13,
            right=0.96,
            bottom=0.10,
            top=0.95,
            hspace=0.42
        )

        self.canvas.draw_idle()

        # Automatic exports after inputs settle
        self.save_files()


    # ======================================
    # EXPORT SYSTEM
    # ======================================

    def save_files(self):

        for extension in ["png", "svg", "pdf"]:
            self.figure.savefig(
                OUTPUT / f"RC_Analyzer.{extension}",
                dpi=200,
                facecolor=self.figure.get_facecolor()
            )

        with open(
            OUTPUT / "RC_Analyzer_Data.csv",
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Time (s)",
                "Voltage (V)",
                "Current (mA)"
            ])

            writer.writerows(
                zip(self.t, self.vc, self.ic)
            )


    def export_results(self):

        self.save_files()

        QMessageBox.information(
            self,
            "Export Successful",
            f"Files saved to:\n{OUTPUT}"
        )


    def reset_values(self):

        self.V.setValue(5)
        self.R.setValue(1000)
        self.C.setValue(100)


# ==========================================
# START NATIVE WINDOWS APPLICATION
# ==========================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = RCAnalyzer()
    window.show()

    sys.exit(app.exec())
