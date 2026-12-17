from pathlib import Path
from datetime import datetime
import csv

from PySide6.QtCore import Qt, Signal

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QButtonGroup,
    QPlainTextEdit
)

from Simulator.dc_results import engineering


class MultimeterWindow(QDialog):

    closed = Signal()
    mode_changed = Signal(str)
    reset_requested = Signal()
    reverse_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(
            parent,
            Qt.WindowType.Tool
        )

        self.setWindowTitle(
            "EngineeringLab - Digital Multimeter"
        )

        self.setModal(False)

        self.resize(340, 350)

        self.setMinimumWidth(280)

        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            False
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating,
            True
        )

        self.mode = "V"

        self.hold = False

        self.history = []

        self.position_initialized = False

        self.setStyleSheet("""
            QDialog {
                background: #1c2632;
                color: #e6edf3;
                font-family: Arial;
            }

            QLabel {
                color: #e6edf3;
                background: transparent;
            }

            QLabel#InstrumentTitle {
                color: #94a3b8;
                font-size: 12px;
                font-weight: bold;
            }

            QLabel#LCD {
                background: #c5d8b7;
                color: #20351f;
                border: 5px solid #111827;
                border-radius: 7px;
                padding: 12px;
                font-family: Consolas;
                font-size: 30px;
                font-weight: bold;
            }

            QPushButton {
                background: #273646;
                color: #e6edf3;
                border: 1px solid #475569;
                border-radius: 5px;
                padding: 6px 10px;
            }

            QPushButton:checked {
                background: #164e63;
                border: 1px solid #38bdf8;
                color: #7dd3fc;
            }

            QPushButton:hover {
                border-color: #38bdf8;
            }

            QPlainTextEdit {
                background: #10161d;
                color: #e6edf3;
                border: 1px solid #475569;
                font-family: Consolas;
                font-size: 12px;
            }
        """)

        layout = QVBoxLayout(self)

        layout.setSpacing(10)

        title = QLabel(
            "ENGINEERINGLAB | DMM-01"
        )

        title.setObjectName(
            "InstrumentTitle"
        )

        layout.addWidget(title)

        self.mode_label = QLabel(
            "DC VOLTAGE"
        )

        layout.addWidget(self.mode_label)

        self.display = QLabel("--- V")

        self.display.setObjectName("LCD")

        self.display.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.display.setMinimumHeight(70)

        layout.addWidget(self.display)

        self.exact_label = QLabel(
            "Exact value: ---"
        )

        self.exact_label.setWordWrap(True)

        layout.addWidget(self.exact_label)

        mode_layout = QGridLayout()

        self.mode_group = QButtonGroup(self)

        self.mode_group.setExclusive(True)

        modes = [
            ("V DC", "V"),
            ("A DC", "A"),
            ("Ohm", "R"),
            ("Power", "P")
        ]

        for index, (label, mode) in enumerate(modes):

            button = QPushButton(label)

            button.setCheckable(True)

            self.mode_group.addButton(button)

            button.setChecked(mode == "V")

            button.clicked.connect(
                lambda checked=False, m=mode:
                    self.select_mode(m)
            )

            mode_layout.addWidget(
                button,
                index // 2,
                index % 2
            )

        layout.addLayout(mode_layout)

        self.positive_label = QLabel(
            "Positive lead: not connected"
        )

        self.negative_label = QLabel(
            "Negative lead: not connected"
        )

        self.positive_label.setStyleSheet(
            "color: #f87171;"
        )

        self.negative_label.setStyleSheet(
            "color: #94a3b8;"
        )

        layout.addWidget(self.positive_label)
        layout.addWidget(self.negative_label)

        self.instructions = QLabel(
            "Select two electrical points."
        )

        self.instructions.setWordWrap(True)

        layout.addWidget(self.instructions)

        controls = QHBoxLayout()

        self.hold_button = QPushButton("Hold")

        self.hold_button.setCheckable(True)

        self.hold_button.toggled.connect(
            self.set_hold
        )

        controls.addWidget(self.hold_button)

        self.reverse_button = QPushButton(
            "Reverse"
        )

        self.reverse_button.clicked.connect(
            self.reverse_requested.emit
        )

        controls.addWidget(
            self.reverse_button
        )

        reset = QPushButton("Reset")

        reset.clicked.connect(
            self.reset_requested.emit
        )

        controls.addWidget(reset)

        layout.addLayout(controls)

        self.history_button = QPushButton(
            "Show history"
        )

        self.history_button.setCheckable(True)

        self.history_button.toggled.connect(
            self.toggle_history
        )

        layout.addWidget(
            self.history_button
        )

        self.history_view = QPlainTextEdit()

        self.history_view.setReadOnly(True)

        self.history_view.setMaximumHeight(160)

        self.history_view.hide()

        layout.addWidget(
            self.history_view
        )

        close = QPushButton(
            "Close multimeter"
        )

        close.clicked.connect(self.close)

        layout.addWidget(close)

    def select_mode(self, mode):

        self.mode = mode

        self.hold_button.setChecked(False)

        titles = {
            "V": "DC VOLTAGE",
            "A": "DC CURRENT",
            "R": "RESISTANCE",
            "P": "DC POWER"
        }

        self.mode_label.setText(
            titles[mode]
        )

        self.positive_label.setVisible(
            mode == "V"
        )

        self.negative_label.setVisible(
            mode == "V"
        )

        self.reverse_button.setEnabled(
            mode == "V"
        )

        self.mode_changed.emit(mode)

    def set_hold(self, enabled):

        self.hold = enabled

        self.hold_button.setText(
            "Held" if enabled else "Hold"
        )

    def toggle_history(self, visible):

        self.history_view.setVisible(
            visible
        )

        self.history_button.setText(
            "Hide history"
            if visible
            else "Show history"
        )

        self.adjustSize()

    def set_leads(
        self, positive=None, negative=None
    ):

        self.positive_label.setText(
            "Positive lead: "
            + (
                positive
                if positive is not None
                else "not connected"
            )
        )

        self.negative_label.setText(
            "Negative lead: "
            + (
                negative
                if negative is not None
                else "not connected"
            )
        )

    def clear_reading(self):

        unit = {
            "V": "V",
            "A": "A",
            "R": "Ohm",
            "P": "W"
        }[self.mode]

        self.display.setText(
            f"--- {unit}"
        )

        self.exact_label.setText(
            "Exact value: ---"
        )

    def show_error(self, message):

        self.display.setText("ERROR")

        self.exact_label.setText(
            "Measurement unavailable"
        )

        self.instructions.setText(
            str(message)
        )

    def show_measurement(self, measurement):

        if self.hold:

            return

        unit = measurement.unit

        reading = engineering(
            measurement.value,
            unit
        ).replace(
            "Ohm", chr(937)
        )

        self.display.setText(reading)

        self.exact_label.setText(
            f"Exact: {measurement.value} "
            f"{unit}"
        )

        self.instructions.setText(
            measurement.description
        )

        record = (
            datetime.now().isoformat(
                timespec="seconds"
            ),
            measurement.quantity,
            measurement.description,
            str(measurement.value),
            unit,
            reading
        )

        self.history.append(record)

        self.history = self.history[-200:]

        self.history_view.appendPlainText(
            f"{record[0][11:]} | "
            f"{record[2]} | "
            f"{reading}"
        )

        if self.history_view.blockCount() > 200:

            cursor = self.history_view.textCursor()

            cursor.movePosition(
                cursor.MoveOperation.Start
            )

            cursor.select(
                cursor.SelectionType.BlockUnderCursor
            )

            cursor.removeSelectedText()

            cursor.deleteChar()

        try:

            self.save_record(record)

        except OSError as error:

            self.instructions.setText(
                measurement.description
                + f" | Export failed: {error}"
            )

    def save_record(self, record):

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

        path = folder / "Multimeter_Readings.csv"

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
                    "Quantity",
                    "Target",
                    "Exact value",
                    "SI unit",
                    "Displayed reading"
                ])

            writer.writerow(record)

    def closeEvent(self, event):

        super().closeEvent(event)

        self.closed.emit()

    def reject(self):

        self.close()

