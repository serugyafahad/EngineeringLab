from pathlib import Path
import csv

import sympy as sp

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton
)

from Simulator.Engine.energy import stored_energy
from Simulator.dc_results import engineering


class EnergyWindow(QDialog):

    def __init__(self, canvas, parent=None):

        super().__init__(
            parent,
            Qt.WindowType.Tool
        )

        self.canvas = canvas

        self.setWindowTitle(
            "EngineeringLab - Stored Energy"
        )

        self.setModal(False)
        self.resize(620, 360)

        layout = QVBoxLayout(self)

        heading = QLabel(
            "Reactive Component Energy"
        )

        heading.setStyleSheet(
            "font-size:18px;"
            "font-weight:bold;"
            "color:#38bdf8;"
        )

        layout.addWidget(heading)

        self.summary = QLabel()
        self.summary.setWordWrap(True)

        layout.addWidget(self.summary)

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels([
            "Component",
            "Voltage",
            "Current",
            "Stored energy",
            "Exact energy (J)"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        self.table.verticalHeader().hide()

        layout.addWidget(self.table)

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

        self.summary.setText(
            "Calculating steady-state energy..."
        )

        try:

            result = self.canvas.solve_current_circuit()

            electrical = sp.S.Zero
            magnetic = sp.S.Zero

            rows = []

            for item in sorted(
                self.canvas.components(),
                key=lambda component: component.name
            ):

                if item.kind not in ("C", "L"):

                    continue

                values = result.component_measurement(
                    item.name
                )

                voltage = values["voltage"]
                current = values["current"]

                energy = stored_energy(
                    item.kind,
                    item.value,
                    voltage,
                    current
                )

                if item.kind == "C":

                    electrical += energy

                else:

                    magnetic += energy

                rows.append([
                    item.name,
                    engineering(voltage, "V"),
                    engineering(current, "A"),
                    engineering(energy, "J"),
                    str(energy)
                ])

            self.table.setRowCount(len(rows))

            for row, values in enumerate(rows):

                for column, value in enumerate(values):

                    cell = QTableWidgetItem(str(value))

                    cell.setFlags(
                        cell.flags()
                        & ~Qt.ItemFlag.ItemIsEditable
                    )

                    self.table.setItem(
                        row, column, cell
                    )

            total = electrical + magnetic

            self.summary.setText(
                "Electric-field energy: "
                + engineering(electrical, "J")
                + "\nMagnetic-field energy: "
                + engineering(magnetic, "J")
                + "\nTotal stored energy: "
                + engineering(total, "J")
            )

            folder = (
                Path(__file__).resolve().parents[2]
                / "Outputs"
                / "Circuits"
                / "Simulator"
                / "Energy"
            )

            folder.mkdir(
                parents=True,
                exist_ok=True
            )

            with (
                folder / "Stored_Energy.csv"
            ).open(
                "w", encoding="utf-8", newline=""
            ) as file:

                writer = csv.writer(file)

                writer.writerow([
                    "Component",
                    "Voltage",
                    "Current",
                    "Stored energy",
                    "Exact energy (J)"
                ])

                writer.writerows(rows)

        except Exception as error:

            self.table.setRowCount(0)

            self.summary.setText(
                "Energy analysis unavailable: "
                + str(error)
            )

