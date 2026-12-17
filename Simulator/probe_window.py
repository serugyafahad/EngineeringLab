from PySide6.QtCore import Qt, Signal

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy
)

from html import escape


class ProbeWindow(QDialog):

    closed = Signal()

    def __init__(self, parent=None):

        super().__init__(
            parent,
            Qt.WindowType.Tool
        )

        self.setWindowTitle("DC Probe")

        self.setModal(False)

        self.setMinimumSize(220, 130)

        self.resize(270, 190)

        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            False
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating,
            True
        )

        self.closing_silently = False

        self.position_initialized = False

        self.setStyleSheet("""
            QDialog {
                background: #141c26;
                color: #e6edf3;
                font-family: Arial;
            }

            QLabel {
                background: transparent;
                color: #e6edf3;
                font-size: 13px;
            }

            QLabel#ProbeTitle {
                color: #38bdf8;
                font-size: 16px;
                font-weight: bold;
            }

            QPushButton {
                background: #1e293b;
                color: #e6edf3;
                border: 1px solid #334155;
                border-radius: 5px;
                padding: 5px 12px;
            }

            QPushButton:hover {
                border-color: #38bdf8;
            }
        """)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(12, 10, 12, 10)

        layout.setSpacing(8)

        self.heading = QLabel("DC Probe")

        self.heading.setObjectName(
            "ProbeTitle"
        )

        self.heading.setWordWrap(True)

        layout.addWidget(self.heading)

        self.reading = QLabel()

        self.reading.setWordWrap(True)

        self.reading.setTextFormat(
            Qt.TextFormat.RichText
        )

        self.reading.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Preferred
        )

        layout.addWidget(self.reading, 1)

        self.close_button = QPushButton(
            "Exit probe"
        )

        self.close_button.clicked.connect(
            self.close
        )

        layout.addWidget(self.close_button)

    def display(self, title, rows):

        self.heading.setText(str(title))

        self.reading.setText(
            "<br>".join(
                escape(str(row))
                for row in rows
            )
        )

        if not self.isVisible():

            self.show()

    def closeEvent(self, event):

        super().closeEvent(event)

        if not self.closing_silently:

            self.closed.emit()

    def reject(self):

        self.close()

    def hide_silently(self):

        self.closing_silently = True

        try:

            self.hide()

        finally:

            self.closing_silently = False

