from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPen, QFont, QPainterPath
from PySide6.QtWidgets import QGraphicsItem, QInputDialog

from Core.mna_solver import number

GRID = 20

LIBRARY = {
    "R": ("Resistor", "1k", "Ω"),
    "V": ("DC voltage source", "12", "V"),
    "I": ("DC current source", "1m", "A"),
    "GND": ("Ground", "", "")
}




# SCHEMATIC_METER_MODELS

LIBRARY.update({
    "RVM": ("DC Voltmeter", "10meg", chr(937)),
    "VAM": ("DC Ammeter", "0", "V")
})


# STAGE05_1_REACTIVE_SYMBOLS

LIBRARY.update({
    "C": ("Capacitor", "1u", "F"),
    "L": ("Inductor", "1m", "H")
})



# STAGE05_2A_SWITCH_SYMBOLS

from Simulator.Engine.switching import (
    SWITCH_LIBRARY,
    VARIABLE_LIBRARY,
    is_switch,
    is_variable,
    state_text
)

LIBRARY.update(SWITCH_LIBRARY)
LIBRARY.update(VARIABLE_LIBRARY)


def snap(point):
    return QPointF(
        round(point.x() / GRID) * GRID,
        round(point.y() / GRID) * GRID
    )


class ComponentItem(QGraphicsItem):

    def __init__(self, kind, name, value=None, ghost=False):
        super().__init__()

        self.kind = kind
        self.name = name
        self.value = LIBRARY[kind][1] if value is None else value

        self.ghost = ghost
        self.valid = True

        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

        if ghost:
            self.setFlags(
                QGraphicsItem.GraphicsItemFlag(0)
            )
            self.setAcceptedMouseButtons(
                Qt.MouseButton.NoButton
            )
            self.setOpacity(0.6)
            self.setZValue(100)

    # LABEL_RENDERING_FIX

    def boundingRect(self):

        # Include component symbols, terminals,
        # selection outlines and labels at every rotation.

        return QRectF(-150, -150, 300, 300)

    def shape(self):
        path = QPainterPath()

        if self.kind == "GND":
            path.addRect(QRectF(-15, -5, 30, 32))
        else:
            path.addRect(QRectF(-40, -18, 80, 36))

        return path

    def pins(self):
        if self.kind == "GND":
            return [self.mapToScene(QPointF(0, 0))]

        return [
            self.mapToScene(QPointF(-40, 0)),
            self.mapToScene(QPointF(40, 0))
        ]

    def paint(self, painter, option, widget=None):

        exporting = bool(
            getattr(
                self.scene(),
                "export_mode",
                False
            )
        )


        color = QColor("#172033")

        if self.scene() is not None:
            color = getattr(
                self.scene(), "foreground", color
            )

        if self.ghost:
            color = QColor(
                "#22c55e" if self.valid else "#ef4444"
            )

        pen = QPen(color, 1.5)
        pen.setCosmetic(not exporting)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if self.isSelected():
            selection = QPen(QColor("#38bdf8"), 1)
            selection.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(selection)
            painter.drawRoundedRect(
                QRectF(-44, -23, 88, 46), 4, 4
            )
            painter.setPen(pen)

        if is_switch(self.kind):

            closed = self.value == "1"

            painter.drawLine(-40, 0, -17, 0)
            painter.drawLine(17, 0, 40, 0)

            painter.drawEllipse(
                QRectF(-19, -2, 4, 4)
            )

            painter.drawEllipse(
                QRectF(15, -2, 4, 4)
            )

            if closed:

                painter.drawLine(-15, 0, 15, 0)

            else:

                painter.drawLine(-15, -1, 13, -13)

            if self.kind in ("SNO", "SNC", "SF", "SE"):

                painter.drawLine(-11, -17, 11, -17)
                painter.drawLine(0, -17, 0, -8)

            elif self.kind in ("SRNO", "SRNC"):

                painter.drawRoundedRect(
                    QRectF(-25, -16, 50, 28),
                    8, 8
                )

            elif self.kind in ("SLNO", "SLNC"):

                painter.drawLine(0, -7, 0, -16)
                painter.drawLine(0, -16, 11, -16)

            elif self.kind in ("SSNO", "SSNC"):

                painter.drawRect(
                    QRectF(-10, -17, 20, 6)
                )

            elif self.kind == "SK":

                painter.drawEllipse(
                    QRectF(-5, -17, 10, 10)
                )

                painter.drawLine(0, -12, 0, -7)

            elif self.kind == "ST":

                painter.drawLine(0, -8, 0, -17)

        elif is_variable(self.kind):

            if self.kind == "RD":

                painter.drawLine(-40, 0, -25, 0)
                painter.drawLine(25, 0, 40, 0)

                painter.drawRect(
                    QRectF(-25, -12, 50, 24)
                )

                for x in (-13, 0, 13):

                    painter.drawEllipse(
                        QRectF(x-4, -4, 8, 8)
                    )

            else:

                points = [
                    (-40, 0), (-24, 0),
                    (-18, -7), (-12, 7),
                    (-6, -7), (0, 7),
                    (6, -7), (12, 7),
                    (18, -7), (24, 0),
                    (40, 0)
                ]

                for a, b in zip(points, points[1:]):

                    painter.drawLine(
                        a[0], a[1], b[0], b[1]
                    )

                painter.drawLine(-18, 16, 18, -16)

                if self.kind == "RT":

                    painter.drawLine(12, -16, 24, -16)

                else:

                    painter.drawLine(18, -16, 7, -14)
                    painter.drawLine(18, -16, 16, -5)

        elif self.kind == "R":

            coords = [
                (-40, 0), (-24, 0),
                (-18, -7), (-12, 7),
                (-6, -7), (0, 7),
                (6, -7), (12, 7),
                (18, -7), (24, 0),
                (40, 0)
            ]

            for a, b in zip(coords, coords[1:]):
                painter.drawLine(
                    QPointF(*a), QPointF(*b)
                )


        elif self.kind == "C":

            painter.drawLine(-40, 0, -5, 0)
            painter.drawLine(5, 0, 40, 0)

            painter.drawLine(-5, -16, -5, 16)
            painter.drawLine(5, -16, 5, 16)

        elif self.kind == "L":

            painter.drawLine(-40, 0, -28, 0)

            for index in range(4):

                x = -28 + index * 14

                painter.drawArc(
                    QRectF(x, -10, 14, 20),
                    0,
                    180 * 16
                )

            painter.drawLine(28, 0, 40, 0)

        elif self.kind in ("V", "I"):

            painter.drawLine(-40, 0, -18, 0)
            painter.drawLine(18, 0, 40, 0)

            painter.drawEllipse(
                QRectF(-18, -18, 36, 36)
            )

            if self.kind == "V":
                painter.drawLine(-13, 0, -5, 0)
                painter.drawLine(-9, -4, -9, 4)
                painter.drawLine(5, 0, 13, 0)

            else:
                painter.drawLine(-11, 0, 11, 0)
                painter.drawLine(11, 0, 4, -5)
                painter.drawLine(11, 0, 4, 5)



        elif self.kind in ("RVM", "VAM"):

            painter.drawLine(-40, 0, -18, 0)
            painter.drawLine(18, 0, 40, 0)

            painter.drawEllipse(
                QRectF(-18, -18, 36, 36)
            )

            painter.save()

            painter.rotate(-self.rotation())

            painter.setFont(
                schematic_font(13, exporting)
            )

            painter.drawText(
                QRectF(-16, -16, 32, 32),
                Qt.AlignmentFlag.AlignCenter,
                "V" if self.kind == "RVM" else "A"
            )

            painter.restore()

            painter.setFont(
                schematic_font(8, exporting)
            )

            painter.drawText(
                QRectF(-39, -15, 12, 12),
                Qt.AlignmentFlag.AlignCenter,
                "+"
            )

            painter.drawText(
                QRectF(27, -15, 12, 12),
                Qt.AlignmentFlag.AlignCenter,
                "-"
            )

        elif self.kind == "GND":

            painter.drawLine(0, 0, 0, 12)
            painter.drawLine(-12, 12, 12, 12)
            painter.drawLine(-8, 17, 8, 17)
            painter.drawLine(-4, 22, 4, 22)

        # Electrical terminals
        painter.setPen(QPen(QColor("#38bdf8"), 1))

        points = (
            [(0, 0)] if self.kind == "GND"
            else [(-40, 0), (40, 0)]
        )

        for x, y in points:
            painter.drawEllipse(
                QPointF(x, y), 2.5, 2.5
            )

        # Component labels remain horizontal.
        if self.kind != "GND":

            painter.save()
            painter.rotate(-self.rotation())

            painter.setFont(schematic_font(9, exporting))
            painter.setPen(color)

            unit = LIBRARY[self.kind][2]

            if is_switch(self.kind):

                label = f"{self.name}: {state_text(self.value)}"

            elif self.kind in ("RVM", "VAM"):
                label = self.name
            else:
                from Simulator.Engine.component_values import display_component_value
                shown = display_component_value(self.kind, self.value)
                label = f"{self.name}: {shown} {unit}"

            rect = (
                QRectF(25, -15, 115, 30)
                if int(self.rotation()) % 180
                else QRectF(-140, -39, 280, 20)
            )

            painter.drawText(
                rect,
                Qt.AlignmentFlag.AlignCenter
                | Qt.TextFlag.TextDontClip
                if exporting
                else Qt.AlignmentFlag.AlignCenter,
                label
            )

            painter.restore()

    def itemChange(self, change, value):

        if change == (
            QGraphicsItem.GraphicsItemChange.ItemPositionChange
        ):
            return snap(value)

        return super().itemChange(change, value)

    def edit_value(self, parent=None):

        if self.kind in ("GND", "RVM", "VAM"):
            return

        value, ok = QInputDialog.getText(
            parent,
            "Component properties",
            f"{self.name} — {LIBRARY[self.kind][0]}",
            text=self.value
        )

        if not ok:
            return

        try:
            value = value.strip()
            from Simulator.Engine.component_values import normalize_component_value

            value, parsed = normalize_component_value(self.kind, value)

            if self.kind in ("R", "C", "L") and parsed <= 0:
                raise ValueError(
                    "Resistance, capacitance and inductance must be positive."
                )

            self.value = value
            self.update()

        except Exception as error:

            from PySide6.QtWidgets import QMessageBox

            QMessageBox.warning(
                parent, "Invalid value", str(error)
            )



# STAGE04_4_3_RENDERING

def schematic_font(points, exporting=False):

    font = QFont("Arial", points)

    if exporting:

        # Convert standard 96-DPI screen typography
        # into fixed schematic-coordinate units.

        font.setPixelSize(
            max(1, round(points * 96 / 72))
        )

    return font


# STAGE05_1_VALUE_INPUT
