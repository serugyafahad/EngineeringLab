from importlib import import_module

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout,
    QLabel, QTabWidget
)


MODULES = [
    ("SI units", "si_units", "Fundamentals"),
    ("Charge and current", "charge_current", "ChargeCurrent"),
    ("Voltage and polarity", "voltage_polarity", "VoltagePolarity")
]


class FundamentalsWorkspace(QWidget):

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)

        heading = QLabel("Basic Circuit Knowledge")
        heading.setStyleSheet(
            "font-size: 23px; font-weight: bold;"
        )

        layout.addWidget(heading)

        layout.addWidget(QLabel(
            "Chapter 1 - Basic Concepts"
        ))

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        self.loaded = set()

        for name, module, class_name in MODULES:
            placeholder = QWidget()
            self.tabs.addTab(placeholder, name)

        self.tabs.currentChanged.connect(
            self.load_module
        )

        self.load_module(0)

    def load_module(self, index):

        if index < 0 or index in self.loaded:
            return

        self.loaded.add(index)

        name, module, class_name = MODULES[index]

        page = self.tabs.widget(index)
        layout = QVBoxLayout(page)

        try:
            imported = import_module(
                f"Fundamentals.{module}"
            )

            widget = getattr(imported, class_name)()

            layout.addWidget(widget)

        except Exception as error:

            layout.addWidget(QLabel(
                f"Unable to load {name}:\n{error}"
            ))

