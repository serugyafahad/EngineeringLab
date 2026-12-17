from pathlib import Path
from datetime import datetime
import csv

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)

from Simulator.dc_results import engineering


class SchematicMetersWindow(QDialog):

    def __init__(self, canvas, parent=None):

        super().__init__(
            parent,
            Qt.WindowType.Tool
        )

        self.canvas = canvas

        self.setWindowTitle(
            "Schematic Instruments"
        )

        self.setModal(False)

        self.resize(420, 280)

        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            False
        )

        layout = QVBoxLayout(self)

        self.heading = QLabel(
            "DC instrument readings"
        )

        self.heading.setStyleSheet(
            "font-size: 17px;"
            "font-weight: bold;"
            "color: #38bdf8;"
        )

        layout.addWidget(self.heading)

        self.table = QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels([
            "Instrument",
            "Reading",
            "Exact SI value"
        ])

        self.table.verticalHeader().hide()

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        layout.addWidget(self.table, 1)

        self.status = QLabel()

        self.status.setWordWrap(True)

        layout.addWidget(self.status)

        controls = QHBoxLayout()

        refresh = QPushButton("Refresh")

        refresh.clicked.connect(self.refresh)

        close = QPushButton("Close")

        close.clicked.connect(self.close)

        controls.addWidget(refresh)
        controls.addStretch()
        controls.addWidget(close)

        layout.addLayout(controls)

    def refresh(self):

        self.table.setRowCount(0)

        self.status.setText(
            "Calculating..."
        )

        try:

            result = (
                self.canvas.solve_current_circuit()
            )

            rows = []

            for component in self.canvas.components():

                name = component.name.upper()

                if component.kind == "RVM":

                    value = result.branch_voltages[name]
                    unit = "V"

                elif component.kind == "VAM":

                    value = result.currents[name]
                    unit = "A"

                else:

                    continue

                rows.append((
                    component.name,
                    engineering(value, unit),
                    str(value) + " " + unit
                ))

            rows.sort(key=lambda row: row[0])

            self.table.setRowCount(len(rows))

            for r, row in enumerate(rows):

                for c, value in enumerate(row):

                    item = QTableWidgetItem(value)

                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    self.table.setItem(r, c, item)

            self.status.setText(
                f"{len(rows)} instrument(s) measured. "
                "Refresh after circuit changes."
            )

            self.save_readings(rows)

        except Exception as error:

            self.status.setText(
                "Measurement unavailable: "
                + str(error)
            )

    def save_readings(self, rows):

        folder = (
            Path(__file__).resolve().parents[2]
            / "Outputs"
            / "Circuits"
            / "Simulator"
            / "Instruments"
        )

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        path = folder / "Schematic_Meters.csv"

        with path.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "Timestamp",
                "Instrument",
                "Reading",
                "Exact SI value"
            ])

            for row in rows:

                writer.writerow([
                    datetime.now().isoformat(
                        timespec="seconds"
                    ),
                    *row
                ])

