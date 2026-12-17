import sys
import csv
from pathlib import Path

import sympy as sp

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QPlainTextEdit, QComboBox,
    QLabel, QPushButton, QTabWidget,
    QSplitter, QScrollArea, QTextBrowser,
    QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView
)

from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg as FigureCanvas
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Core.mna_solver import solve_dc

OUTPUT = ROOT / "Outputs" / "Circuits" / "DC_Solver"
OUTPUT.mkdir(parents=True, exist_ok=True)

try:
    from Core.math_renderer import MathRenderer, ASSETS

    MATH_READY = (
        (ASSETS / "katex.min.js").exists()
        and (ASSETS / "katex.min.css").exists()
        and (ASSETS / "fonts").is_dir()
    )
except ImportError:
    MATH_READY = False


EXAMPLES = {
    "Two-source network": """V1 a 0 12
V2 b 0 6
R1 a n1 2
R2 n1 b 4
R3 n1 0 6""",

    "Voltage divider": """V1 a 0 12
R1 a b 2k
R2 b 0 4k""",

    "Current source": """I1 0 a 2m
R1 a 0 2k""",

    "Dependent voltage source": """V1 a 0 2
E1 b 0 a 0 5
R1 b 0 1k""",

    "Supernode": """V1 a b 5
R1 a 0 2k
R2 b 0 3k
I1 0 a 4m"""
}


def tex(value):
    return sp.latex(
        value, fold_short_frac=False
    )


def node_tex(name):
    safe = "".join(
        ch if ch.isalnum() else "-"
        for ch in name
    )
    return r"V_{\mathrm{" + safe + "}}"


class DCSolver(QWidget):

    def __init__(self):
        super().__init__()

        self.result = None

        main = QVBoxLayout(self)

        main.addWidget(QLabel(
            "DC Circuit Laboratory - Modified Nodal Analysis"
        ))

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        main.addWidget(splitter, 1)

        # Input panel

        left = QWidget()
        controls = QVBoxLayout(left)

        controls.addWidget(QLabel("Circuit examples"))

        self.examples = QComboBox()
        self.examples.addItems(EXAMPLES)

        controls.addWidget(self.examples)

        controls.addWidget(QLabel(
            "Circuit netlist"
        ))

        self.editor = QPlainTextEdit(
            EXAMPLES["Two-source network"]
        )

        controls.addWidget(self.editor, 1)

        hint = QLabel(
            "R: resistance\n"
            "V: voltage source\n"
            "I: current source\n"
            "E/G/F/H: dependent sources\n"
            "Node 0: ground\n\n"
            "Example: R1 a b 2k"
        )
        hint.setWordWrap(True)
        controls.addWidget(hint)

        solve_button = QPushButton("Analyze circuit")
        export_button = QPushButton("Export results")

        controls.addWidget(solve_button)
        controls.addWidget(export_button)

        left.setMinimumWidth(250)
        splitter.addWidget(left)

        # Results workspace

        self.tabs = QTabWidget()
        splitter.addWidget(self.tabs)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([310, 850])

        if MATH_READY:
            self.summary = MathRenderer()
            self.calculations = MathRenderer()
        else:
            self.summary = QTextBrowser()
            self.calculations = QTextBrowser()

        self.tabs.addTab(self.summary, "Results")

        self.table = QTableWidget()
        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "Component",
            "Voltage (V)",
            "Current (A)",
            "Power (W)",
            "Behaviour"
        ])

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.tabs.addTab(
            self.table, "Branch measurements"
        )

        # Schematic workspace

        self.figure = Figure(
            figsize=(8, 6),
            facecolor="white"
        )

        self.canvas = FigureCanvas(self.figure)

        self.canvas.setMinimumHeight(450)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.canvas)

        self.tabs.addTab(
            scroll, "Circuit connections"
        )

        self.tabs.addTab(
            self.calculations, "Calculations"
        )

        self.status = QLabel("Ready")
        self.status.setWordWrap(True)

        main.addWidget(self.status)

        self.examples.currentTextChanged.connect(
            self.load_example
        )

        self.editor.textChanged.connect(
            self.invalidate_result
        )

        solve_button.clicked.connect(self.analyze)
        export_button.clicked.connect(self.export)

        self.analyze()


        # GRAPHICAL_DESIGNER
        designer_page = QWidget()
        designer_layout = QVBoxLayout(designer_page)

        designer_button = QPushButton(
            "Launch graphical circuit designer"
        )

        designer_layout.addWidget(designer_button)

        def load_designer():
            from Circuits.circuit_designer import CircuitDesigner

            designer = CircuitDesigner()

            designer_layout.removeWidget(designer_button)
            designer_button.deleteLater()
            designer_layout.addWidget(designer)

        designer_button.clicked.connect(load_designer)

        self.tabs.addTab(
            designer_page, "Circuit Designer"
        )


        # SIMULATOR_WORKSPACE_V2

        def adjust_workspace(index):

            graphical = (
                self.tabs.tabText(index)
                == "Circuit Designer"
            )

            parent = self.tabs.parentWidget()

            while parent is not None:
                if isinstance(parent, QSplitter):
                    break
                parent = parent.parentWidget()

            if parent is not None:
                manual_panel = parent.widget(0)
                manual_panel.setVisible(not graphical)

                if not graphical:
                    parent.setSizes([310, 850])

            if graphical:
                self.status.hide()

                if designer_button.isVisible():
                    designer_button.click()
            else:
                self.status.show()

        self.tabs.currentChanged.connect(
            adjust_workspace
        )



    def load_example(self, name):

        self.editor.setPlainText(EXAMPLES[name])
        self.analyze()

    def invalidate_result(self):

        self.result = None

        self.status.setText(
            "Circuit changed. Analyze again."
        )

        self.summary.clear()
        self.calculations.clear()
        self.table.setRowCount(0)

        self.figure.clear()
        self.canvas.draw_idle()

    def render(self, widget, blocks):

        if MATH_READY:
            widget.render(blocks)
        else:
            widget.setPlainText(
                "KaTeX assets unavailable.\n"
                "See Branch measurements for exact results."
            )

    def analyze(self):

        try:
            self.result = solve_dc(
                self.editor.toPlainText()
            )

            self.display_results()
            self.draw_circuit()
            self.export()

        except Exception as error:

            self.invalidate_result()

            self.status.setText(
                f"Analysis failed: {error}"
            )

    def display_results(self):

        r = self.result

        summary = [
            ("heading", "Node voltages")
        ]

        for node, value in r["voltages"].items():

            summary.append((
                "result",
                r"\boxed{"
                + node_tex(node)
                + "=" + tex(value)
                + r"\;\mathrm{V}}"
            ))

        summary.extend([
            ("heading", "Power conservation"),
            ("equation",
             r"\sum_k P_k="
             + tex(r["power_balance"])
             + r"\;\mathrm{W}"),

            ("heading", "Kirchhoff's Current Law"),
            ("text", "KCL is checked at every node.")
        ])

        for node, value in r["kcl"].items():

            summary.append((
                "equation",
                r"\sum I_{\mathrm{"
                + node_tex(node)[len(r"V_{\mathrm{"):-2]
                + "}}="
                + tex(value)
                + r"\;\mathrm{A}"
            ))

        self.render(self.summary, summary)

        if not MATH_READY:
            self.summary.setPlainText(
                "Exact node voltages\n\n"
                + "\n".join(
                    f"{k}: {sp.pretty(v)} V"
                    for k, v in r["voltages"].items()
                )
                + "\n\nKaTeX assets unavailable."
            )

        # Branch measurements

        self.table.setRowCount(
            len(r["components"])
        )

        for row, c in enumerate(r["components"]):

            p = r["powers"][c.name]

            behaviour = (
                "Absorbing" if p > 0 else
                "Supplying" if p < 0 else
                "Zero power"
            )

            values = [
                c.name,
                sp.pretty(
                    r["branch_voltages"][c.name]
                ),
                sp.pretty(
                    r["currents"][c.name]
                ),
                sp.pretty(p),
                behaviour
            ]

            for col, value in enumerate(values):

                item = QTableWidgetItem(value)

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.table.setItem(row, col, item)

        self.table.resizeRowsToContents()

        # Detailed mathematical solution

        unknowns = [
            sp.Symbol("V_" + str(i + 1))
            for i in range(len(r["nodes"]))
        ]

        unknowns += [
            sp.Symbol("I_" + c.name)
            for c in r["voltage_branches"]
        ]

        X = sp.Matrix(unknowns)

        blocks = [
            ("heading", "1. Governing equations"),
            ("equation", r"\sum_k I_k=0"),
            ("equation", r"I_R=\frac{V_a-V_b}{R}"),
            ("equation", r"\mathbf{A}\mathbf{x}=\mathbf{z}"),

            ("heading", "2. Unknown definitions")
        ]

        for i, name in enumerate(r["nodes"]):

            blocks.append((
                "equation",
                tex(unknowns[i])
                + "=" + node_tex(name)
            ))

        blocks.extend([
            ("heading", "3. Modified nodal equations")
        ])

        for row in range(r["A"].rows):

            lhs = (
                r["A"] * X
            )[row]

            blocks.append((
                "equation",
                tex(lhs) + "=" + tex(r["z"][row])
            ))

        blocks.extend([
            ("heading", "4. Matrix formulation"),

            ("equation",
             tex(r["A"]) + tex(X)
             + "=" + tex(r["z"])),

            ("heading", "5. Matrix solution"),

            ("equation",
             r"\mathbf{x}=\mathbf{A}^{-1}\mathbf{z}"),

            ("equation",
             tex(X) + "=" + tex(r["x"])),

            ("heading", "6. Final node voltages")
        ])

        for name, value in r["voltages"].items():

            blocks.append((
                "result",
                r"\boxed{" + node_tex(name)
                + "=" + tex(value)
                + r"\;\mathrm{V}}"
            ))

        blocks.extend([
            ("heading", "7. Power verification"),

            ("equation", r"P_k=V_k I_k"),

            ("result",
             r"\boxed{\sum_k P_k="
             + tex(r["power_balance"])
             + r"\;\mathrm{W}}")
        ])

        self.render(self.calculations, blocks)

        if not MATH_READY:
            self.calculations.setPlainText(
                sp.pretty(r["A"])
                + "\n\n" + sp.pretty(X)
                + "\n\n= " + sp.pretty(r["z"])
                + "\n\nSolution:\n"
                + sp.pretty(r["x"])
            )

    def draw_circuit(self):

        components = self.result["components"]

        self.figure.clear()

        ax = self.figure.add_subplot(111)

        # Net-labelled schematic representation.
        # Identical terminal labels are electrically
        # connected. Different labels are separate nodes.

        columns = 2
        rows = (len(components) + columns - 1) // columns

        self.canvas.setMinimumHeight(
            max(450, rows * 140)
        )

        for index, c in enumerate(components):

            col = index % columns
            row = index // columns

            x = col * 6
            y = -row * 3.1

            # Leads

            ax.plot(
                [x+0.5, x+1.8], [y, y],
                color="black", lw=1.2
            )

            ax.plot(
                [x+3.2, x+4.5], [y, y],
                color="black", lw=1.2
            )

            ax.scatter(
                [x+0.5, x+4.5], [y, y],
                color="#2583eb", s=16
            )

            # Resistor

            if c.kind == "R":

                xx = [
                    x+1.8+i*1.4/8
                    for i in range(9)
                ]

                yy = [
                    y, y+0.2, y-0.2,
                    y+0.2, y-0.2,
                    y+0.2, y-0.2,
                    y+0.2, y
                ]

                ax.plot(
                    xx, yy, color="black", lw=1.2
                )

            else:

                if c.kind in ("V", "I"):

                    ax.add_patch(Circle(
                        (x+2.5, y), 0.7,
                        fill=False, lw=1.2
                    ))

                else:

                    ax.add_patch(Polygon([
                        (x+1.8, y),
                        (x+2.5, y+0.7),
                        (x+3.2, y),
                        (x+2.5, y-0.7)
                    ], closed=True,
                        fill=False, lw=1.2
                    ))

                if c.kind in ("V", "E", "H"):

                    ax.text(
                        x+2.2, y, "+",
                        ha="center", va="center"
                    )

                    ax.text(
                        x+2.8, y, "−",
                        ha="center", va="center"
                    )

                else:

                    ax.annotate(
                        "",
                        xy=(x+2.9, y),
                        xytext=(x+2.1, y),
                        arrowprops={
                            "arrowstyle": "->",
                            "lw": 1.2
                        }
                    )

            # Terminal and component labels

            ax.text(
                x+0.5, y+0.3, c.positive,
                ha="center", color="#2583eb"
            )

            ax.text(
                x+4.5, y+0.3, c.negative,
                ha="center", color="#2583eb"
            )

            unit = {
                "R": "Ω", "V": "V", "I": "A",
                "E": "", "G": "S",
                "F": "", "H": "Ω"
            }[c.kind]

            value = str(c.value)

            ax.text(
                x+2.5, y+1.05,
                f"{c.name} = {value} {unit}",
                ha="center", fontsize=10
            )

            if c.control:

                ax.text(
                    x+2.5, y-1.05,
                    "Control: " + ", ".join(c.control),
                    ha="center", fontsize=9
                )

        ax.set_aspect("equal")
        ax.set_xlim(-0.3, 11.3)
        ax.set_ylim(-rows*3.1+1.2, 1.6)
        ax.axis("off")

        self.figure.subplots_adjust(
            left=0.03, right=0.97,
            top=0.93, bottom=0.07
        )

        self.figure.suptitle(
            "Circuit connections - matching node labels connect",
            fontsize=11
        )

        self.canvas.draw_idle()

    def export(self):

        if self.result is None:
            return

        r = self.result

        try:

            for ext in ["png", "svg", "pdf"]:

                self.figure.savefig(
                    OUTPUT / f"DC_Connections.{ext}",
                    dpi=250,
                    facecolor="white"
                )

            with (OUTPUT / "Branch_Data.csv").open(
                "w", newline="", encoding="utf-8"
            ) as file:

                writer = csv.writer(file)

                writer.writerow([
                    "Component", "Voltage (V)",
                    "Current (A)", "Power (W)"
                ])

                for c in r["components"]:

                    writer.writerow([
                        c.name,
                        str(r["branch_voltages"][c.name]),
                        str(r["currents"][c.name]),
                        str(r["powers"][c.name])
                    ])

            (OUTPUT / "Circuit.cir").write_text(
                "EngineeringLab DC circuit\n"
                + self.editor.toPlainText()
                + "\n",
                encoding="utf-8"
            )

            (OUTPUT / "DC_Results.txt").write_text(
                "\n".join(
                    f"V({node}) = {value} V"
                    for node, value
                    in r["voltages"].items()
                )
                + "\n\nPower balance = "
                + str(r["power_balance"]) + " W",
                encoding="utf-8"
            )

            verified = (
                r["power_balance"] == 0
                and all(
                    v == 0 for v in r["kcl"].values()
                )
            )

            self.status.setText(
                "KCL and power balance verified. Results saved."
                if verified else
                "Warning: Verification failed."
            )

        except OSError as error:

            self.status.setText(
                f"Export failed: {error}"
            )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = DCSolver()
    window.resize(1200, 800)

    window.setWindowTitle(
        "EngineeringLab | DC Circuit Laboratory"
    )

    window.show()

    sys.exit(app.exec())

