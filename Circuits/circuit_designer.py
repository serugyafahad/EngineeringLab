import sys
from pathlib import Path

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import (
    QPainter, QPen, QColor, QFont
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel,
    QComboBox, QInputDialog, QSplitter,
    QScrollArea, QMessageBox, QPlainTextEdit
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Core.mna_solver import solve_dc, number
from Core.math_renderer import MathRenderer, latex

GRID = 25


class CircuitCanvas(QWidget):

    def __init__(self, owner):
        super().__init__()

        self.owner = owner
        self.parts = []
        self.wires = []
        self.grounds = set()

        self.tool = "Select"
        self.rotation = 0
        self.pending = None
        self.selected = None

        self.setMinimumSize(850, 550)
        self.setMouseTracking(True)
        self.scale_factor = 1.0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.pan_start = None

    def snap(self, pos):
        return (
            round(pos.x() / (GRID * self.scale_factor)),
            round(pos.y() / (GRID * self.scale_factor))
        )

    def point(self, p):
        return QPointF(p[0] * GRID, p[1] * GRID)

    def terminals(self, part):
        x, y = part["pos"]

        rotation = part["rotation"] % 4

        return [
            ((x-2, y), (x+2, y)),
            ((x, y-2), (x, y+2)),
            ((x+2, y), (x-2, y)),
            ((x, y+2), (x, y-2))
        ][rotation]

    def line(self, painter, a, b):
        painter.drawLine(self.point(a), self.point(b))

    def wire_points(self, a, b):

        if a[0] == b[0]:
            return [
                (a[0], y)
                for y in range(
                    min(a[1], b[1]),
                    max(a[1], b[1])+1
                )
            ]

        if a[1] == b[1]:
            return [
                (x, a[1])
                for x in range(
                    min(a[0], b[0]),
                    max(a[0], b[0])+1
                )
            ]

        raise ValueError("Use horizontal or vertical wires")

    def electrical_points(self):
        points = set(self.grounds)

        for part in self.parts:
            points.update(self.terminals(part))

        for a, b in self.wires:
            points.update(self.wire_points(a, b))

        return points

    def changed(self):

        if hasattr(self.owner, "interaction"):
            self.owner.interaction.remember()

        self.owner.result = None
        self.owner.node_map = {}
        self.owner.inspector.render([
            ("text", "Circuit changed. Run analysis.")
        ])
        self.update()

    def paintEvent(self, event):

        p = QPainter(self)

        p.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        dark = self.palette().window().color().lightness() < 128

        bg = QColor("#101820" if dark else "#ffffff")
        fg = QColor("#e2e8f0" if dark else "#172033")
        wire_color = QColor("#38bdf8" if dark else "#1671aa")

        p.fillRect(self.rect(), bg)
        p.scale(self.scale_factor, self.scale_factor)

        # Drawing grid
        p.setPen(QColor("#354251" if dark else "#dce3ed"))

        for x in range(0, int(self.width()/self.scale_factor), GRID):
            for y in range(0, int(self.height()/self.scale_factor), GRID):
                p.drawPoint(x, y)

        # Wires
        p.setPen(QPen(wire_color, 1.5))

        for a, b in self.wires:
            self.line(p, a, b)

        # Components
        for part in self.parts:

            x, y = part["pos"]

            p.save()
            p.translate(x*GRID, y*GRID)

            p.rotate(90 * part["rotation"])

            if self.selected is part:
                p.setPen(QPen(QColor("#38bdf8"), 1))
                p.drawRoundedRect(-43, -19, 86, 38, 5, 5)

            p.setPen(QPen(fg, 1.5))

            p.drawLine(-50, 0, -23, 0)
            p.drawLine(23, 0, 50, 0)

            if part["kind"] == "R":

                coords = [(-23, 0)]

                for j in range(7):
                    coords.append((
                        -18 + j*6,
                        -7 if j % 2 == 0 else 7
                    ))

                coords.append((23, 0))

                for a, b in zip(coords, coords[1:]):
                    p.drawLine(
                        QPointF(*a), QPointF(*b)
                    )

            else:

                p.drawEllipse(-23, -23, 46, 46)

                if part["kind"] == "V":
                    p.drawLine(-15, 0, -5, 0)
                    p.drawLine(-10, -5, -10, 5)
                    p.drawLine(5, 0, 15, 0)

                elif part["kind"] == "I":
                    p.drawLine(-12, 0, 12, 0)
                    p.drawLine(12, 0, 5, -6)
                    p.drawLine(12, 0, 5, 6)

            p.restore()

            # Keep labels horizontal after rotation
            p.setPen(fg)
            p.setFont(QFont("Arial", 10))

            offset_x = 29 if part["rotation"] % 2 else -30
            offset_y = -5 if part["rotation"] % 2 else -30

            unit = {
                "R": "Ω", "V": "V", "I": "A"
            }[part["kind"]]

            p.drawText(
                x*GRID + offset_x,
                y*GRID + offset_y,
                f'{part["name"]}: {part["value"]} {unit}'
            )

            p.setPen(QPen(wire_color, 1))

            for terminal in self.terminals(part):
                p.drawEllipse(
                    self.point(terminal), 3, 3
                )

        # Ground symbols
        p.setPen(QPen(fg, 1.5))

        for x, y in self.grounds:

            xx, yy = x*GRID, y*GRID

            p.drawLine(xx, yy, xx, yy+9)
            p.drawLine(xx-12, yy+9, xx+12, yy+9)
            p.drawLine(xx-8, yy+14, xx+8, yy+14)
            p.drawLine(xx-4, yy+19, xx+4, yy+19)

        # Wire junctions
        degree = {}

        for a, b in self.wires:

            pts = self.wire_points(a, b)

            for first, second in zip(pts, pts[1:]):
                degree.setdefault(first, set()).add(second)
                degree.setdefault(second, set()).add(first)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(wire_color)

        terminals = {
            t for part in self.parts
            for t in self.terminals(part)
        }

        for pt, neighbours in degree.items():
            if len(neighbours) >= 3 or pt in terminals:
                p.drawEllipse(self.point(pt), 3.5, 3.5)

        # Selected node
        if isinstance(self.selected, tuple):
            p.setPen(QPen(QColor("#f59e0b"), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(
                self.point(self.selected), 7, 7
            )

        # Pending wire start
        if self.pending is not None:
            p.setPen(QPen(QColor("#22c55e"), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(
                self.point(self.pending), 6, 6
            )

        p.end()

    def component_at(self, pt):

        for part in reversed(self.parts):

            x, y = part["pos"]

            if part["rotation"] % 2 == 0:
                hit = abs(pt[0]-x) <= 1 and pt[1] == y
            else:
                hit = pt[0] == x and abs(pt[1]-y) <= 1

            if hit:
                return part

        return None

    def edit_value(self, part):

        value, ok = QInputDialog.getText(
            self,
            "Component properties",
            f'Value of {part["name"]}:',
            text=part["value"]
        )

        if not ok:
            return

        try:
            val = number(value.strip())

            if part["kind"] == "R" and val <= 0:
                raise ValueError(
                    "Resistance must be positive"
                )

            part["value"] = value.strip()
            self.changed()

        except Exception as error:
            QMessageBox.warning(
                self, "Invalid value", str(error)
            )

    def mouseDoubleClickEvent(self, event):

        part = self.component_at(
            self.snap(event.position())
        )

        if part:
            self.edit_value(part)

    def mousePressEvent(self, event):

        self.setFocus()

        if event.button() == Qt.MouseButton.MiddleButton:
            self.pan_start = event.globalPosition()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        pt = self.snap(event.position())

        if event.button() == Qt.MouseButton.RightButton:
            self.pending = None
            self.update()
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self.tool == "Select":

            part = self.component_at(pt)

            if part:
                self.selected = part
                self.owner.inspect_component(part)

            elif pt in self.electrical_points():
                self.selected = pt
                self.owner.inspect_node(pt)

            else:
                self.selected = None

        elif self.tool == "Wire":

            if self.pending is None:
                self.pending = pt

            elif self.pending == pt:
                self.pending = None

            else:

                a = self.pending
                b = pt

                corner = (b[0], a[1])

                segments = [
                    (start, end)
                    for start, end in [
                        (a, corner), (corner, b)
                    ]
                    if start != end
                ]

                occupied = set()

                for part in self.parts:

                    x, y = part["pos"]

                    if part["rotation"] % 2 == 0:
                        occupied.update([
                            (x-1,y), (x,y), (x+1,y)
                        ])
                    else:
                        occupied.update([
                            (x,y-1), (x,y), (x,y+1)
                        ])

                if any(
                    occupied.intersection(
                        self.wire_points(start, end)
                    )
                    for start, end in segments
                ):
                    self.owner.status.setText(
                        "Cannot route wire through a component."
                    )
                    self.pending = None
                    self.update()
                    return

                self.wires.extend(segments)
                self.pending = None
                self.changed()

        elif self.tool == "Ground":

            if not self.component_at(pt):
                self.grounds.add(pt)
                self.changed()

        elif self.tool in ("R", "V", "I"):

            kind = self.tool

            used = {p["name"] for p in self.parts}

            index = 1

            while f"{kind}{index}" in used:
                index += 1

            value, ok = QInputDialog.getText(
                self,
                "Place component",
                f"Value of {kind}{index}:",
                text={
                    "R": "1k",
                    "V": "12",
                    "I": "2m"
                }[kind]
            )

            if not ok:
                return

            try:
                val = number(value.strip())

                if kind == "R" and val <= 0:
                    raise ValueError(
                        "Resistance must be positive"
                    )

                part = {
                    "name": f"{kind}{index}",
                    "kind": kind,
                    "pos": pt,
                    "value": value.strip(),
                    "rotation": self.rotation
                }

                a, b = self.terminals(part)

                body = set(self.wire_points(a, b))
                body.difference_update([a, b])

                occupied = self.electrical_points()

                for existing in self.parts:
                    ea, eb = self.terminals(existing)
                    occupied.update(
                        self.wire_points(ea, eb)
                    )

                if body.intersection(occupied):

                    if not self.insert_into_wire(part):

                        raise ValueError(
                            "Choose free grid space, or place "
                            "the component along a straight wire "
                            "with no junction inside its body."
                        )

                if self.component_at(a) or self.component_at(b):
                    raise ValueError(
                        "Terminal overlaps component body"
                    )

                self.parts.append(part)
                self.selected = part
                self.changed()

            except Exception as error:
                QMessageBox.warning(
                    self, "Cannot place component", str(error)
                )

        self.update()

    def make_netlist(self):

        parent = {}

        def find(pt):
            parent.setdefault(pt, pt)

            if parent[pt] != pt:
                parent[pt] = find(parent[pt])

            return parent[pt]

        def union(a, b):
            parent[find(a)] = find(b)

        for a, b in self.wires:

            pts = self.wire_points(a, b)

            for first, second in zip(pts, pts[1:]):
                union(first, second)

        for part in self.parts:
            for terminal in self.terminals(part):
                find(terminal)

        if not self.grounds:
            raise ValueError("Place at least one ground")

        ground = ("GROUND",)

        for pt in self.grounds:
            union(pt, ground)

        ground_root = find(ground)

        names = {ground_root: "0"}
        lines = []

        def node(pt):

            root = find(pt)

            if root not in names:
                names[root] = f"n{len(names)}"

            return names[root]

        for part in self.parts:

            a, b = self.terminals(part)

            na, nb = node(a), node(b)

            if na == nb:
                raise ValueError(
                    f'{part["name"]}: terminals shorted'
                )

            lines.append(
                f'{part["name"]} {na} {nb} {part["value"]}'
            )

        mapping = {
            pt: names[find(pt)]
            for pt in parent
            if len(pt) == 2 and find(pt) in names
        }

        return "\n".join(lines), mapping



    # DESIGNER_INTERACTION_V2

    def keyPressEvent(self, event):

        if hasattr(self.owner, "interaction"):

            if self.owner.interaction.handle_key(event):
                return

        super().keyPressEvent(event)

    def wheelEvent(self, event):

        factor = 1.15 if event.angleDelta().y() > 0 else 1/1.15

        self.owner.zoom(factor)
        event.accept()

    def mouseMoveEvent(self, event):

        if self.pan_start is not None:

            scroll = self.owner.circuit_scroll

            current = event.globalPosition()
            delta = current - self.pan_start

            horizontal = scroll.horizontalScrollBar()
            vertical = scroll.verticalScrollBar()

            horizontal.setValue(
                horizontal.value() - int(delta.x())
            )

            vertical.setValue(
                vertical.value() - int(delta.y())
            )

            self.pan_start = current
            event.accept()

    def mouseReleaseEvent(self, event):

        if event.button() == Qt.MouseButton.MiddleButton:

            self.pan_start = None
            self.unsetCursor()

    def insert_into_wire(self, part):

        a, b = self.terminals(part)

        interval = set(self.wire_points(a, b))
        interior = interval - {a, b}

        # Reject intersections with existing components.

        for existing in self.parts:

            ea, eb = self.terminals(existing)

            if interior.intersection(
                self.wire_points(ea, eb)
            ):
                return False

        if interior.intersection(self.grounds):
            return False

        candidates = []

        for index, (start, end) in enumerate(self.wires):

            points = set(
                self.wire_points(start, end)
            )

            if interval.issubset(points):
                candidates.append(index)

        if len(candidates) != 1:
            return False

        index = candidates[0]

        # No branch junction or crossover inside the component.

        for other, (start, end) in enumerate(self.wires):

            if other == index:
                continue

            if interior.intersection(
                self.wire_points(start, end)
            ):
                return False

        if self.component_at(a) or self.component_at(b):
            return False

        start, end = self.wires[index]

        start, end = sorted([start, end])
        left, right = sorted([a, b])

        segments = []

        if start != left:
            segments.append((start, left))

        if right != end:
            segments.append((right, end))

        # Replace the original wire with two separate leads.
        # The component now occupies the removed wire segment.

        self.wires[index:index+1] = segments

        return True


class CircuitDesigner(QWidget):

    def __init__(self):
        super().__init__()

        self.result = None
        self.node_map = {}

        layout = QVBoxLayout(self)

        toolbar = QHBoxLayout()

        self.tools = QComboBox()

        for name, value in [
            ("Select / Measure", "Select"),
            ("Wire", "Wire"),
            ("Resistor", "R"),
            ("DC voltage source", "V"),
            ("DC current source", "I"),
            ("Ground", "Ground")
        ]:
            self.tools.addItem(name, value)

        toolbar.addWidget(self.tools)

        self.canvas = CircuitCanvas(self)

        actions = [
            ("Rotate placement", self.rotate),
            ("Edit value", self.edit),
            ("Delete selected", self.delete),
            ("Clear", self.clear),
            ("Load example", self.example),
            ("Run simulation", self.run)
        ]

        secondary_toolbar = QHBoxLayout()

        for action_index, (title, callback) in enumerate(actions):
            button = QPushButton(title)
            button.clicked.connect(callback)
            button.setMaximumHeight(34)

            if action_index < 3:
                toolbar.addWidget(button)
            else:
                secondary_toolbar.addWidget(button)

        layout.addLayout(toolbar)
        layout.addLayout(secondary_toolbar)

        split = QSplitter(Qt.Orientation.Horizontal)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.canvas)
        self.circuit_scroll = scroll

        split.addWidget(scroll)

        side = QWidget()
        side_layout = QVBoxLayout(side)

        side_layout.addWidget(
            QLabel("Measurement inspector")
        )

        self.inspector = MathRenderer()
        side_layout.addWidget(self.inspector, 1)

        self.netlist = QPlainTextEdit()
        self.netlist.setReadOnly(True)
        self.netlist.setMaximumHeight(140)
        self.netlist.hide()

        show_netlist = QPushButton("Generated netlist")

        show_netlist.clicked.connect(
            lambda: self.netlist.setVisible(
                not self.netlist.isVisible()
            )
        )

        side_layout.addWidget(show_netlist)
        side_layout.addWidget(self.netlist)

        split.addWidget(side)
        split.setSizes([850, 320])
        split.setStretchFactor(0, 1)

        layout.addWidget(split, 1)

        self.status = QLabel(
            "Select a tool to begin."
        )

        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.tools.currentIndexChanged.connect(
            self.change_tool
        )

        self.example()

        from Core.circuit_interaction import CircuitInteraction

        self.interaction = CircuitInteraction(self)

        self.canvas.setFocus()

    def change_tool(self):
        self.canvas.tool = self.tools.currentData()
        self.canvas.pending = None
        self.canvas.update()

    def rotate(self):
        if hasattr(self, "interaction"):
            self.interaction.rotate()
            self.canvas.setFocus()
            return

        self.canvas.rotation = (
            self.canvas.rotation + 1
        ) % 4
        self.status.setText(
            "Next component: " +
            ("vertical" if self.canvas.rotation
             else "horizontal")
        )

    def edit(self):
        if isinstance(self.canvas.selected, dict):
            self.canvas.edit_value(
                self.canvas.selected
            )

    def delete(self):

        selected = self.canvas.selected

        if isinstance(selected, dict):
            self.canvas.parts.remove(selected)

        elif isinstance(selected, tuple):

            self.canvas.grounds.discard(selected)

            self.canvas.wires = [
                (a,b)
                for a,b in self.canvas.wires
                if selected not in
                self.canvas.wire_points(a,b)
            ]

        else:
            return

        self.canvas.selected = None
        self.canvas.changed()

    def clear(self):

        answer = QMessageBox.question(
            self,
            "Clear circuit",
            "Remove all components and wires?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.canvas.parts.clear()
        self.canvas.wires.clear()
        self.canvas.grounds.clear()
        self.canvas.pending = None
        self.canvas.selected = None
        self.canvas.changed()
        self.netlist.clear()

    def example(self):

        c = self.canvas

        c.parts = [
            {
                "name": "V1", "kind": "V",
                "pos": (5,8), "value": "12",
                "rotation": 1
            },
            {
                "name": "R1", "kind": "R",
                "pos": (10,4), "value": "2",
                "rotation": 0
            },
            {
                "name": "R2", "kind": "R",
                "pos": (20,4), "value": "4",
                "rotation": 0
            },
            {
                "name": "R3", "kind": "R",
                "pos": (15,8), "value": "6",
                "rotation": 1
            },
            {
                "name": "V2", "kind": "V",
                "pos": (25,8), "value": "6",
                "rotation": 1
            }
        ]

        c.wires = [
            ((5,6),(5,4)),
            ((5,4),(8,4)),
            ((12,4),(18,4)),
            ((15,4),(15,6)),
            ((22,4),(25,4)),
            ((25,4),(25,6)),
            ((5,10),(5,13)),
            ((5,13),(25,13)),
            ((15,10),(15,13)),
            ((25,10),(25,13))
        ]

        c.grounds = {(15,13)}
        c.selected = None
        c.pending = None

        self.run()

    def run(self):

        try:
            netlist, mapping = self.canvas.make_netlist()

            self.result = solve_dc(netlist)
            self.node_map = mapping

            self.netlist.setPlainText(netlist)

            self.status.setText(
                "Simulation complete. Select a node or component."
            )

            self.inspector.render([
                ("heading", "DC simulation complete"),
                ("equation",
                 r"\sum P_k="
                 + latex(self.result["power_balance"])
                 + r"\;\mathrm{W}"),
                ("text",
                 "Select a component or terminal to inspect it.")
            ])

            self.tools.setCurrentIndex(0)

            selected = self.canvas.selected

            if isinstance(selected, dict):
                self.inspect_component(selected)

            elif isinstance(selected, tuple):
                self.inspect_node(selected)

            self.canvas.update()

            self.save()

        except Exception as error:
            self.result = None
            self.node_map = {}

            self.status.setText(
                f"Simulation failed: {error}"
            )

            self.inspector.render([
                ("text", str(error))
            ])

    def inspect_component(self, part):

        if self.result is None:
            self.status.setText(
                "Run simulation to inspect measurements."
            )
            return

        name = part["name"]
        r = self.result

        voltage = r["branch_voltages"][name]
        current = r["currents"][name]
        power = r["powers"][name]

        behaviour = (
            "Absorbing power" if power > 0 else
            "Supplying power" if power < 0 else
            "Zero power"
        )

        self.inspector.render([
            ("heading", name),
            ("text", behaviour),

            ("heading", "Terminal voltage"),
            ("result",
             r"\boxed{V=" + latex(voltage)
             + r"\;\mathrm{V}}"),

            ("heading", "Branch current"),
            ("result",
             r"\boxed{I=" + latex(current)
             + r"\;\mathrm{A}}"),

            ("heading", "Power"),
            ("result",
             r"\boxed{P=" + latex(power)
             + r"\;\mathrm{W}}"),

            ("text",
             "Positive current enters the first terminal.")
        ])

    def inspect_node(self, point):

        if self.result is None:
            return

        node = self.node_map.get(point)

        if node is None:
            self.inspector.render([
                ("text", "Unconnected wire or node.")
            ])
            return

        r = self.result

        blocks = [
            ("heading", f"Node {node}"),

            ("result",
             r"\boxed{V="
             + latex(r["voltages"][node])
             + r"\;\mathrm{V}}"),

            ("heading", "Currents leaving this node")
        ]

        for component in r["components"]:

            name = component.name
            current = r["currents"][name]

            if component.positive == node:
                signed = current

            elif component.negative == node:
                signed = -current

            else:
                continue

            blocks.append((
                "equation",
                r"I_{\mathrm{" + name + "}}="
                + latex(signed)
                + r"\;\mathrm{A}"
            ))

        blocks.append((
            "result",
            r"\boxed{\sum I="
            + latex(r["kcl"][node])
            + r"\;\mathrm{A}}"
        ))

        self.inspector.render(blocks)

    def save(self):

        out = ROOT / "Outputs" / "Circuits" / "Designer"
        out.mkdir(parents=True, exist_ok=True)

        self.canvas.grab().save(
            str(out / "Circuit_Design.png")
        )

        (out / "Circuit.cir").write_text(
            self.netlist.toPlainText(),
            encoding="utf-8"
        )



    def zoom(self, factor):

        c = self.canvas

        c.scale_factor = max(
            0.4,
            min(3.0, c.scale_factor * factor)
        )

        c.setMinimumSize(
            int(850*c.scale_factor),
            int(550*c.scale_factor)
        )

        c.update()

        self.status.setText(
            f"Zoom: {c.scale_factor*100:.0f}%"
        )

    def fit(self):

        size = self.circuit_scroll.viewport().size()

        scale = min(
            size.width()/850,
            size.height()/550
        )

        self.zoom(
            scale/self.canvas.scale_factor
        )

        self.circuit_scroll.horizontalScrollBar().setValue(0)
        self.circuit_scroll.verticalScrollBar().setValue(0)

    def fullscreen(self):

        window = self.window()

        if window.isFullScreen():
            window.showMaximized()
        else:
            window.showFullScreen()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = CircuitDesigner()
    window.setWindowTitle(
        "EngineeringLab | Circuit Designer"
    )
    window.resize(1350, 850)
    window.show()

    sys.exit(app.exec())

