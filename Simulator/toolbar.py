from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QToolButton,
    QMenu,
    QSizePolicy,
    QFrame
)


class SimulatorToolbar(QWidget):

    def __init__(self, workspace, actions):

        super().__init__(workspace)

        self.workspace = workspace
        self.canvas = workspace.canvas
        self.actions = dict(actions)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.menu_row = QHBoxLayout()
        self.menu_row.setSpacing(3)

        layout.addLayout(self.menu_row)

        self.quick_row = QHBoxLayout()
        self.quick_row.setSpacing(4)

        layout.addLayout(self.quick_row)

        self.build_menus()
        self.build_quick_access()

        self.setStyleSheet("""
            QToolButton {
                font-family: Arial;
                font-size: 12px;
                padding: 5px 9px;
                border: 1px solid transparent;
                border-radius: 4px;
            }

            QToolButton:hover {
                border-color: #38bdf8;
                background: rgba(56, 189, 248, 25);
            }

            QToolButton#RunDC {
                color: #38bdf8;
                font-weight: bold;
                border: 1px solid #38bdf8;
            }

            QMenu {
                padding: 4px;
                font-family: Arial;
                font-size: 13px;
            }

            QMenu::item {
                padding: 7px 25px 7px 12px;
            }

            QMenu::item:selected {
                background: #17679a;
                color: white;
            }
        """)

    def callback(self, name):

        return self.actions.get(name)

    def add_menu(self, title, entries):

        button = QToolButton(self)

        button.setText(title)

        button.setPopupMode(
            QToolButton.ToolButtonPopupMode
            .InstantPopup
        )

        menu = QMenu(button)

        for entry in entries:

            if entry is None:

                menu.addSeparator()
                continue

            label, callback = entry

            action = menu.addAction(label)

            if callback is None:

                action.setEnabled(False)

            else:

                action.triggered.connect(
                    lambda checked=False,
                    fn=callback: fn()
                )

        button.setMenu(menu)

        self.menu_row.addWidget(button)

        return menu

    def build_menus(self):

        c = self.canvas
        fn = self.callback

        self.file_menu = self.add_menu(
            "File",
            [
                ("New schematic", fn("New")),
                None,
                ("Open schematic (planned)", None),
                ("Save schematic (planned)", None),
                ("Export schematic (planned)", None)
            ]
        )

        self.edit_menu = self.add_menu(
            "Edit",
            [
                ("Select", fn("Select")),
                ("Rotate clockwise", fn("Rotate")),
                (
                    "Rotate anticlockwise",
                    lambda: c.rotate_component(-1)
                ),
                ("Delete selected", fn("Delete")),
                None,
                ("Undo (planned)", None),
                ("Redo (planned)", None)
            ]
        )

        self.place_menu = self.add_menu(
            "Place",
            [
                (
                    "Resistor",
                    lambda: c.begin_placement("R")
                ),

                (
                    "Capacitor",
                    lambda: c.begin_placement("C")
                ),
                (
                    "Inductor",
                    lambda: c.begin_placement("L")
                ),
                (
                    "DC voltage source",
                    lambda: c.begin_placement("V")
                ),
                (
                    "DC current source",
                    lambda: c.begin_placement("I")
                ),
                (
                    "Ground",
                    lambda: c.begin_placement("GND")
                )
            ]
        )

        self.wire_menu = self.add_menu(
            "Wire",
            [
                ("Start wiring", fn("Wire")),
                ("Cancel operation", fn("Select"))
            ]
        )

        self.simulation_menu = self.add_menu(
            "Simulate",
            [
                ("Run DC analysis (F5)", fn("Run DC")),
                None,
                ("Netlist and rule checks", fn("Netlist")),
                ("Electrical nodes", fn("Nodes")),
                None,
                ("AC analysis (planned)", None),
                ("Transient analysis (planned)", None)
            ]
        )

        self.instrument_menu = self.add_menu(
            "Instruments",
            [
                ("DC probe (M)", fn("Probe")),
                ("Digital multimeter (D)", fn("DMM")),
                None,
                ("Voltmeter (planned)", None),
                ("Ammeter (planned)", None),
                ("Power meter (planned)", None),
                None,
                ("Oscilloscope (planned)", None),
                ("Function generator (planned)", None)
            ]
        )

        self.view_menu = self.add_menu(
            "View",
            [
                ("Fit schematic", fn("Fit")),
                ("Zoom in", fn("+")),
                (
                    "Zoom out",
                    fn("-") or fn(chr(8722))
                ),
                None,
                ("Toggle grid", fn("Grid")),
                ("Toggle node labels", fn("Nodes"))
            ]
        )

        self.menu_row.addStretch()

    def separator(self):

        line = QFrame(self)

        line.setFrameShape(
            QFrame.Shape.VLine
        )

        line.setFrameShadow(
            QFrame.Shadow.Plain
        )

        self.quick_row.addWidget(line)

    def quick_button(self, name, tooltip=None):

        callback = self.callback(name)

        if callback is None:
            return

        button = QToolButton(self)

        button.setText(name)

        button.setToolTip(
            tooltip or name
        )

        if name == "Run DC":

            button.setObjectName("RunDC")

        button.clicked.connect(
            lambda checked=False,
            fn=callback: fn()
        )

        self.quick_row.addWidget(button)

    def build_quick_access(self):

        self.quick_button(
            "Select", "Select and edit components"
        )

        self.quick_button(
            "Wire", "Start wiring (W)"
        )

        self.quick_button(
            "Rotate", "Rotate selected components (R)"
        )

        self.quick_button(
            "Delete", "Delete selected objects"
        )

        self.separator()

        self.quick_button(
            "Run DC", "DC operating point (F5)"
        )

        self.quick_button(
            "Probe", "DC measurement probe (M)"
        )

        self.separator()

        self.quick_button(
            "Fit", "Fit schematic to workspace"
        )

        self.quick_row.addStretch()

    def register_placement(self, label, kind):

        callback = (
            lambda: self.canvas.begin_placement(kind)
        )

        action = self.place_menu.addAction(label)

        action.triggered.connect(
            lambda checked=False: callback()
        )

        for old in self.instrument_menu.actions():

            if old.text() == label + " (planned)":

                old.setText(label)
                old.setEnabled(True)

                old.triggered.connect(
                    lambda checked=False: callback()
                )

                return

        action = self.instrument_menu.addAction(label)

        action.triggered.connect(
            lambda checked=False: callback()
        )


# STAGE05_1_PASSIVE_MENU
