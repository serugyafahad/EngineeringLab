import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout,
    QHBoxLayout, QSplitter, QPushButton,
    QLabel, QListWidget, QListWidgetItem,
    QLineEdit, QFormLayout, QComboBox,
    QMessageBox
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Simulator.instrument_canvas import SchematicView
from Simulator.connectivity_inspector import open_connectivity_inspector
from Simulator.components import LIBRARY
from Core.mna_solver import number


class SimulatorWorkspace(QWidget):

    def __init__(self):
        super().__init__()

        self.selected = None

        layout = QVBoxLayout(self)

        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        toolbar = QHBoxLayout()

        self.canvas = SchematicView()

        actions = [
            ("Select", self.canvas.cancel),
            ("Wire", self.canvas.begin_wire),
            ("Nodes", self.canvas.toggle_nodes),
            ("Run DC", self.canvas.run_dc),
            ("Probe", self.canvas.begin_probe),
            ("DMM", self.canvas.begin_multimeter),
            ("Netlist", lambda: open_connectivity_inspector(self.canvas)),
            ("Rotate", self.canvas.rotate_component),
            ("Delete", self.canvas.delete_selected),
            ("Fit", self.canvas.fit_circuit),
            ("+", lambda: self.canvas.zoom(1.2)),
            ("−", lambda: self.canvas.zoom(1/1.2)),
            ("Grid", self.toggle_grid),
            ("New", self.clear_circuit)
        ]

        # CLASSIFIED_SIMULATOR_TOOLBAR

        from Simulator.toolbar import SimulatorToolbar

        self.simulator_toolbar = SimulatorToolbar(
            self, actions
        )

        toolbar.addWidget(
            self.simulator_toolbar, 1
        )

        self.theme = QComboBox()
        self.theme.addItems(["Dark", "Light"])

        toolbar.addWidget(self.theme)

        layout.addLayout(toolbar)

        split = QSplitter(
            Qt.Orientation.Horizontal
        )

        layout.addWidget(split, 1)

        # Component library

        library = QWidget()
        left = QVBoxLayout(library)

        left.addWidget(QLabel("Component library"))

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search components")

        left.addWidget(self.search)

        self.library_list = QListWidget()

        left.addWidget(self.library_list, 1)

        self.library_list.itemClicked.connect(
            self.choose_component
        )

        self.search.textChanged.connect(
            self.populate_library
        )

        left.addWidget(QLabel(
            "Click a component, then click the canvas."
        ))

        library.setMinimumWidth(155)
        split.addWidget(library)

        # Drawing canvas

        split.addWidget(self.canvas)

        # Property inspector

        inspector = QWidget()
        right = QVBoxLayout(inspector)

        right.addWidget(QLabel("Component properties"))

        self.heading = QLabel("No component selected")

        right.addWidget(self.heading)

        self.form = QWidget()

        fields = QFormLayout(self.form)

        self.name = QLabel("—")
        self.kind = QLabel("—")
        self.value = QLineEdit()
        self.unit = QLabel("—")
        self.angle = QLabel("—")

        fields.addRow("Name", self.name)
        fields.addRow("Type", self.kind)
        fields.addRow("Value", self.value)
        fields.addRow("Unit", self.unit)
        fields.addRow("Rotation", self.angle)

        self.apply_button = QPushButton("Apply value")

        fields.addRow(self.apply_button)

        right.addWidget(self.form)
        self.form.setEnabled(False)

        right.addStretch()

        inspector.setMinimumWidth(190)

        split.addWidget(inspector)

        split.setSizes([180, 950, 230])

        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setStretchFactor(2, 0)

        self.status = QLabel(
            "Schematic editor ready."
        )

        layout.addWidget(self.status)

        self.canvas.message.connect(
            self.status.setText
        )

        self.canvas.componentSelected.connect(
            self.inspect
        )

        self.apply_button.clicked.connect(
            self.apply_properties
        )

        self.value.returnPressed.connect(
            self.apply_properties
        )

        self.theme.currentTextChanged.connect(
            self.apply_theme
        )

        # SCHEMATIC_METERS_INTEGRATION

        from Simulator.Instruments.schematic_meters import (
            SchematicMetersWindow
        )

        self.schematic_meters = SchematicMetersWindow(
            self.canvas,
            self
        )

        self.simulator_toolbar.register_placement(
            "Voltmeter", "RVM"
        )

        self.simulator_toolbar.register_placement(
            "Ammeter", "VAM"
        )

        menu = self.simulator_toolbar.instrument_menu

        menu.addSeparator()

        readings = menu.addAction(
            "Schematic instrument readings"
        )

        def open_meter_readings():

            self.canvas.cancel()

            self.schematic_meters.refresh()

            self.schematic_meters.show()

            self.schematic_meters.raise_()

        readings.triggered.connect(
            lambda checked=False:
                open_meter_readings()
        )

        self.populate_library()
        self.apply_theme("Dark")


    def populate_library(self, *args):

        from PySide6.QtGui import QColor, QFont

        query = self.search.text().strip().lower()

        self.library_list.clear()

        categories = [
            ("PASSIVE COMPONENTS", ["R", "C", "L"]),
            ("POWER SOURCES", ["V", "I"]),
            ("SWITCHES", [
                kind for kind in LIBRARY
                if kind.startswith("S")
            ]),

            ("ADJUSTABLE RESISTANCE", [
                "RV", "RT", "RD"
            ]),

            ("REFERENCES", ["GND"]),
            ("MEASURING INSTRUMENTS", ["RVM", "VAM"])
        ]

        assigned = {
            kind
            for title, kinds in categories
            for kind in kinds
        }

        categories.append((
            "OTHER COMPONENTS",
            [
                kind for kind in LIBRARY
                if kind not in assigned
            ]
        ))

        for title, kinds in categories:

            matches = []

            for kind in kinds:

                if kind not in LIBRARY:
                    continue

                name, value, unit = LIBRARY[kind]

                if query and query not in (
                    name + " " + kind
                ).lower():

                    continue

                matches.append((kind, name))

            if not matches:
                continue

            heading = QListWidgetItem(title)

            heading.setFlags(
                Qt.ItemFlag.NoItemFlags
            )

            heading.setForeground(
                QColor("#38bdf8")
            )

            font = QFont("Arial", 9)
            font.setBold(True)

            heading.setFont(font)

            self.library_list.addItem(heading)

            for kind, name in matches:

                item = QListWidgetItem(name)

                item.setData(
                    Qt.ItemDataRole.UserRole,
                    kind
                )

                self.library_list.addItem(item)

    def choose_component(self, item):

        kind = item.data(
            Qt.ItemDataRole.UserRole
        )

        if kind in LIBRARY:
            self.canvas.begin_placement(kind)

    def inspect(self, component):

        self.selected = component

        self.form.setEnabled(
            component is not None
        )

        if component is None:

            self.heading.setText("No component selected")

            self.name.setText("—")
            self.kind.setText("—")
            self.value.clear()
            self.unit.setText("—")
            self.angle.setText("—")
            return

        name, default, unit = LIBRARY[component.kind]

        self.heading.setText(component.name)
        self.name.setText(component.name)
        self.kind.setText(name)
        self.value.setText(component.value)
        self.unit.setText(unit)
        self.angle.setText(
            f"{component.rotation():g}°"
        )

        editable = component.kind not in ("GND", "RVM", "VAM")

        self.value.setEnabled(editable)
        self.apply_button.setEnabled(editable)

    def apply_properties(self):

        component = self.selected

        if component is None:
            return

        try:

            value = self.value.text().strip()
            from Simulator.Engine.component_values import normalize_component_value

            value, parsed = normalize_component_value(component.kind, value)

            if component.kind == "R" and parsed <= 0:
                raise ValueError(
                    "Resistance must be positive."
                )

            component.value = value
            component.update()

            self.status.setText(
                f"{component.name} updated."
            )

            self.canvas.setFocus()

        except Exception as error:

            self.status.setText(str(error))

    def toggle_grid(self):

        scene = self.canvas.scene()

        scene.grid_visible = not scene.grid_visible

        scene.invalidate()

    def clear_circuit(self):

        answer = QMessageBox.question(
            self,
            "New schematic",
            "Clear the current schematic?"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.canvas.clear_wiring()

        for item in self.canvas.components():
            self.canvas.scene().removeItem(item)

        self.inspect(None)
        self.canvas.fit_circuit()

    def apply_theme(self, mode):

        self.canvas.scene().set_theme(
            mode == "Dark"
        )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = SimulatorWorkspace()

    window.setWindowTitle(
        "EngineeringLab | Schematic Workspace"
    )

    window.resize(1300, 800)
    window.show()

    sys.exit(app.exec())



# STAGE03_3_POWER_METER

from Simulator.Instruments.power_meter import (
    PowerMeterWindow
)


_PreviousSimulatorWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousSimulatorWorkspace):

    def __init__(self):

        super().__init__()

        self.power_meter = None

        menu = (
            self.simulator_toolbar.instrument_menu
        )

        action = None

        for item in menu.actions():

            if item.text() == "Power meter (planned)":

                action = item

                break

        if action is None:

            action = menu.addAction(
                "Power meter"
            )

        action.setText(
            "Power meter and analysis"
        )

        action.setEnabled(True)

        action.triggered.connect(
            lambda checked=False:
                self.open_power_meter()
        )

    def open_power_meter(self):

        self.canvas.cancel()

        if self.power_meter is None:

            self.power_meter = PowerMeterWindow(
                self.canvas,
                self
            )

        self.power_meter.refresh()

        self.power_meter.show()

        self.power_meter.raise_()



# STAGE04_1_PROJECT_MANAGEMENT

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from Simulator.project_manager import (
    ProjectManager
)


_PreviousProjectWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousProjectWorkspace):

    def __init__(self):

        super().__init__()

        self.projects = ProjectManager(self)

        self.install_project_menu()

    def install_project_menu(self):

        toolbar = self.simulator_toolbar

        menu = toolbar.file_menu

        menu.clear()

        commands = [
            (
                "New schematic",
                "Ctrl+N",
                self.projects.new
            ),
            (
                "Open schematic...",
                "Ctrl+O",
                self.projects.open
            ),
            (
                "Save schematic",
                "Ctrl+S",
                self.projects.save
            ),
            (
                "Save schematic as...",
                "Ctrl+Shift+S",
                self.projects.save_as
            )
        ]

        self.project_actions = []

        for label, shortcut, callback in commands:

            action = menu.addAction(label)

            action.setShortcut(
                QKeySequence(shortcut)
            )

            action.setShortcutContext(
                Qt.ShortcutContext
                .WidgetWithChildrenShortcut
            )

            action.triggered.connect(
                lambda checked=False,
                fn=callback: fn()
            )

            self.addAction(action)

            self.project_actions.append(action)

        menu.addSeparator()

        menu.addAction(
            "Recent projects (planned)"
        ).setEnabled(False)

        menu.addAction(
            "Export schematic (planned)"
        ).setEnabled(False)

        toolbar.actions["New"] = (
            self.projects.new
        )

    def clear_circuit(self):

        if hasattr(self, "projects"):

            return self.projects.new()

        return super().clear_circuit()



# STAGE04_2_UNDO_REDO

from PySide6.QtGui import QKeySequence

from PySide6.QtWidgets import (
    QMessageBox,
    QLineEdit,
    QTextEdit,
    QPlainTextEdit,
    QAbstractSpinBox
)

from Simulator.history_manager import (
    HistoryManager
)


_PreviousHistoryWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousHistoryWorkspace):

    def __init__(self):

        super().__init__()

        self.history_manager = HistoryManager(
            self
        )

        self.install_history_menu()

    def install_history_menu(self):

        menu = self.simulator_toolbar.edit_menu

        for action in list(menu.actions()):

            if action.text() in (
                "Undo (planned)",
                "Redo (planned)"
            ):

                menu.removeAction(action)

        previous_actions = menu.actions()

        first = (
            previous_actions[0]
            if previous_actions
            else None
        )

        undo = menu.addAction("Undo")

        redo = menu.addAction("Redo")

        if first is not None:

            menu.insertAction(first, undo)

            menu.insertAction(first, redo)

            menu.insertSeparator(first)

        undo.setShortcut(
            QKeySequence("Ctrl+Z")
        )

        redo.setShortcuts([
            QKeySequence("Ctrl+Y"),
            QKeySequence("Ctrl+Shift+Z")
        ])

        for action in (undo, redo):

            action.setShortcutContext(
                Qt.ShortcutContext
                .WidgetWithChildrenShortcut
            )

            self.addAction(action)

        undo.triggered.connect(
            lambda checked=False:
                self.undo_schematic()
        )

        redo.triggered.connect(
            lambda checked=False:
                self.redo_schematic()
        )

        menu.addSeparator()

        statistics = menu.addAction(
            "History statistics"
        )

        statistics.triggered.connect(
            lambda checked=False:
                self.show_history_statistics()
        )

        self.history_manager.bind_actions(
            undo, redo
        )

        self.undo_action = undo

        self.redo_action = redo

    def text_editor_focused(self):

        from PySide6.QtWidgets import QApplication

        widget = QApplication.focusWidget()

        return isinstance(
            widget,
            (
                QLineEdit,
                QTextEdit,
                QPlainTextEdit,
                QAbstractSpinBox
            )
        )

    def undo_schematic(self):

        if self.text_editor_focused():

            return

        self.history_manager.undo()

    def redo_schematic(self):

        if self.text_editor_focused():

            return

        self.history_manager.redo()

    def show_history_statistics(self):

        self.history_manager.capture(
            force=True
        )

        info = self.history_manager.statistics()

        memory = (
            info["memory_bytes"]
            / (1024 * 1024)
        )

        message = (
            f"Stored states: {info['states']}\n"
            f"Current position: {info['position']}\n"
            f"Snapshot memory: {memory:.3f} MiB\n"
            "Maximum states: 50\n"
            "Snapshot memory target: 32 MiB"
        )

        QMessageBox.information(
            self,
            "Schematic History",
            message
        )



# STAGE04_3_AUTOSAVE

from Simulator.recovery_manager import RecoveryManager


_PreviousRecoveryWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousRecoveryWorkspace):

    def __init__(self):

        super().__init__()

        self.recovery_manager = RecoveryManager(
            self
        )

        self.install_recovery_menu()

    def install_recovery_menu(self):

        menu = self.simulator_toolbar.file_menu

        menu.addSeparator()

        autosave = menu.addAction(
            "Automatic saving"
        )

        autosave.setCheckable(True)

        autosave.setChecked(True)

        autosave.toggled.connect(
            self.recovery_manager.set_enabled
        )

        self.autosave_action = autosave

        snapshot = menu.addAction(
            "Create recovery snapshot now"
        )

        snapshot.triggered.connect(
            lambda checked=False:
                self.create_recovery_snapshot()
        )

        recover = menu.addAction(
            "Recover unsaved schematic..."
        )

        recover.triggered.connect(
            lambda checked=False:
                self.recovery_manager.offer_recovery()
        )

        information = menu.addAction(
            "Recovery information"
        )

        information.triggered.connect(
            lambda checked=False:
                self.show_recovery_information()
        )

    def create_recovery_snapshot(self):

        if self.recovery_manager.autosave(
            force=True
        ):

            self.canvas.message.emit(
                "Recovery snapshot available."
            )

        else:

            self.canvas.message.emit(
                "No snapshot created. "
                "Check schematic changes or terminal output."
            )

    def show_recovery_information(self):

        manager = self.recovery_manager

        count = len(
            manager.engine.snapshots()
        )

        latest = (
            manager.last_snapshot.name
            if manager.last_snapshot is not None
            else "None"
        )

        state = (
            "Enabled"
            if manager.enabled
            else "Paused"
        )

        message = (
            f"Autosave: {state}\n"
            "Interval: 30 seconds\n"
            "Maximum versions: 5 per session\n"
            f"Current snapshots: {count}\n"
            f"Latest snapshot: {latest}\n\n"
            "Manual project files are never "
            "overwritten by autosave."
        )

        QMessageBox.information(
            self,
            "EngineeringLab Recovery",
            message
        )



# STAGE04_4_PROJECT_TOOLS

from pathlib import Path

from PySide6.QtCore import QUrl

from PySide6.QtGui import QDesktopServices

from Simulator.project_preferences import (
    ProjectPreferences
)

from Simulator.project_information import (
    ProjectInformationDialog
)

from Simulator.schematic_export import (
    SchematicExporter,
    OUTPUT_FOLDER
)

from Simulator.export_dialog import (
    ExportSettingsDialog
)


_PreviousProjectToolsWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousProjectToolsWorkspace):

    def __init__(self):

        super().__init__()

        self.project_preferences = ProjectPreferences()

        self.schematic_exporter = SchematicExporter(
            self.canvas
        )

        enabled = (
            self.project_preferences.autosave_enabled()
        )

        self.autosave_action.setChecked(enabled)

        self.recovery_manager.set_enabled(enabled)

        self.autosave_action.toggled.connect(
            self.project_preferences.set_autosave
        )

        self.install_project_tools()

    def install_project_tools(self):

        menu = self.simulator_toolbar.file_menu

        for action in list(menu.actions()):

            if action.text() in (
                "Recent projects (planned)",
                "Export schematic (planned)"
            ):

                menu.removeAction(action)

        anchor = next(
            (
                action for action in menu.actions()
                if action.text() == "Automatic saving"
            ),
            None
        )

        self.recent_menu = menu.addMenu(
            "Recent projects"
        )

        self.recent_menu.aboutToShow.connect(
            self.refresh_recent_menu
        )

        if anchor is not None:

            menu.insertMenu(
                anchor, self.recent_menu
            )

        information = menu.addAction(
            "Project information..."
        )

        information.triggered.connect(
            self.show_project_information
        )

        if anchor is not None:

            menu.insertAction(
                anchor, information
            )

        self.export_menu = menu.addMenu(
            "Export schematic"
        )

        if anchor is not None:

            menu.insertMenu(
                anchor, self.export_menu
            )

        for extension in ("png", "svg", "pdf"):

            action = self.export_menu.addAction(
                "Export as " + extension.upper()
            )

            action.triggered.connect(
                lambda checked=False, ext=extension:
                    self.export_schematic(ext)
            )

        self.export_menu.addSeparator()

        copy_action = self.export_menu.addAction(
            "Copy image to clipboard"
        )

        copy_action.triggered.connect(
            self.copy_schematic
        )

        settings = self.export_menu.addAction(
            "Export settings..."
        )

        settings.triggered.connect(
            self.show_export_settings
        )

        folder = self.export_menu.addAction(
            "Open export folder"
        )

        folder.triggered.connect(
            self.open_export_folder
        )

        if anchor is not None:

            menu.insertSeparator(anchor)

        self.refresh_recent_menu()

    def refresh_recent_menu(self):

        menu = self.recent_menu

        menu.clear()

        paths = (
            self.project_preferences.recent_projects()
        )

        if not paths:

            menu.addAction(
                "No recent projects"
            ).setEnabled(False)

        for index, filename in enumerate(
            paths, start=1
        ):

            path = Path(filename)

            label = (
                f"{index}. "
                + path.name.replace("&", "&&")
            )

            if not path.exists():

                label += " (missing)"

            action = menu.addAction(label)

            action.setToolTip(str(path))

            action.triggered.connect(
                lambda checked=False, p=path:
                    self.open_recent_project(p)
            )

        menu.addSeparator()

        clear = menu.addAction(
            "Clear recent projects"
        )

        clear.setEnabled(bool(paths))

        clear.triggered.connect(
            self.clear_recent_projects
        )

    def open_recent_project(self, path):

        if not path.exists():

            answer = QMessageBox.question(
                self,
                "Project not found",
                "This project has been moved or deleted. "
                "Remove it from the recent list?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
            )

            if answer == QMessageBox.StandardButton.Yes:

                self.project_preferences.remove_recent(
                    path
                )

                self.refresh_recent_menu()

            return

        self.projects.open_path(path)

    def clear_recent_projects(self):

        self.project_preferences.clear_recent()

        self.refresh_recent_menu()

        self.canvas.message.emit(
            "Recent project list cleared. "
            "Project files were not deleted."
        )

    def show_project_information(self):

        dialog = ProjectInformationDialog(self)

        dialog.exec()

    def show_export_settings(self):

        dialog = ExportSettingsDialog(
            self.project_preferences,
            self
        )

        dialog.exec()

    def export_options(self):

        settings = (
            self.project_preferences.settings
        )

        return {
            "scale":
                self.project_preferences.export_scale(),

            "theme":
                settings.value(
                    "export/theme",
                    "Light",
                    type=str
                ),

            "include_grid":
                settings.value(
                    "export/grid",
                    False,
                    type=bool
                ),

            "include_nodes":
                settings.value(
                    "export/nodes",
                    False,
                    type=bool
                )
        }

    def export_schematic(self, extension):

        try:

            metadata = getattr(
                self.canvas,
                "project_metadata",
                {}
            )

            name = (
                metadata.get("title")
                or self.projects.project_name()
            )

            path = self.schematic_exporter.automatic_path(
                name, extension
            )

            saved = self.schematic_exporter.export(
                path,
                **self.export_options()
            )

            self.canvas.message.emit(
                "Exported: " + saved.name
            )

            QMessageBox.information(
                self,
                "Schematic exported",
                str(saved)
            )

        except Exception as error:

            import traceback

            traceback.print_exc()

            QMessageBox.warning(
                self,
                "Schematic export failed",
                str(error)
            )

    def copy_schematic(self):

        try:

            self.schematic_exporter.copy_to_clipboard(
                **self.export_options()
            )

            self.canvas.message.emit(
                "Schematic image copied to clipboard."
            )

        except Exception as error:

            QMessageBox.warning(
                self,
                "Clipboard export failed",
                str(error)
            )

    def open_export_folder(self):

        OUTPUT_FOLDER.mkdir(
            parents=True,
            exist_ok=True
        )

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                str(OUTPUT_FOLDER)
            )
        )



# STAGE04_4_2_EXPORT_DESTINATION

from PySide6.QtWidgets import QFileDialog


_PreviousExportWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousExportWorkspace):

    def export_schematic(self, extension):

        extension = extension.lower().lstrip(".")

        filters = {
            "png": "PNG Image (*.png)",
            "svg": "SVG Vector Graphic (*.svg)",
            "pdf": "PDF Document (*.pdf)"
        }

        if extension not in filters:

            QMessageBox.warning(
                self,
                "Export failed",
                "Unsupported export format."
            )

            return False

        settings = self.project_preferences.settings

        metadata = getattr(
            self.canvas,
            "project_metadata",
            {}
        )

        name = (
            metadata.get("title")
            or self.projects.project_name()
        )

        safe_name = "".join(
            character
            if character.isalnum()
            or character in "-_ "
            else "_"
            for character in name
        ).strip(" ._")

        safe_name = safe_name[:80] or "Schematic"

        directory = Path(
            settings.value(
                "export/last_directory",
                str(OUTPUT_FOLDER),
                type=str
            )
        )

        if not directory.is_dir():

            directory = OUTPUT_FOLDER

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        suggested = directory / (
            f"{safe_name}.{extension}"
        )

        filename, selected_filter = (
            QFileDialog.getSaveFileName(
                self,
                "Export schematic as "
                + extension.upper(),
                str(suggested),
                filters[extension],
                filters[extension]
            )
        )

        if not filename:

            self.canvas.message.emit(
                "Schematic export cancelled."
            )

            return False

        selected_path = Path(filename)

        destination = selected_path

        if destination.suffix.lower() != (
            "." + extension
        ):

            destination = destination.with_suffix(
                "." + extension
            )

        # Qt confirms overwriting the selected filename.
        # If extension correction changes that filename,
        # confirm the actual destination separately.

        if (
            destination != selected_path
            and destination.exists()
        ):

            answer = QMessageBox.question(
                self,
                "Replace existing file?",
                f"Replace {destination.name}?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:

                return False

        try:

            saved = self.schematic_exporter.export(
                destination,
                **self.export_options()
            )

        except Exception as error:

            import traceback

            traceback.print_exc()

            QMessageBox.warning(
                self,
                "Schematic export failed",
                str(error)
            )

            return False

        settings.setValue(
            "export/last_directory",
            str(saved.parent)
        )

        settings.sync()

        self.canvas.message.emit(
            "Exported: " + saved.name
        )

        message = QMessageBox(self)

        message.setWindowTitle(
            "Schematic exported"
        )

        message.setIcon(
            QMessageBox.Icon.Information
        )

        message.setTextFormat(
            Qt.TextFormat.PlainText
        )

        message.setText(
            "Schematic exported successfully."
        )

        message.setInformativeText(
            str(saved)
        )

        open_file = message.addButton(
            "Open file",
            QMessageBox.ButtonRole.ActionRole
        )

        open_folder = message.addButton(
            "Open folder",
            QMessageBox.ButtonRole.ActionRole
        )

        message.addButton(
            QMessageBox.StandardButton.Close
        )

        message.exec()

        if message.clickedButton() is open_file:

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(saved))
            )

        elif message.clickedButton() is open_folder:

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(
                    str(saved.parent)
                )
            )

        return True


# STAGE05_1_VALUE_INPUT


# STAGE05_1_ENERGY_ANALYSIS

from Simulator.Instruments.energy_window import (
    EnergyWindow
)


_PreviousReactiveWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousReactiveWorkspace):

    def __init__(self):

        super().__init__()

        self.energy_window = None

        action = (
            self.simulator_toolbar
            .simulation_menu
            .addAction("Stored energy analysis")
        )

        action.triggered.connect(
            self.open_energy_analysis
        )

    def open_energy_analysis(self):

        self.canvas.cancel()

        if self.energy_window is None:

            self.energy_window = EnergyWindow(
                self.canvas, self
            )

        self.energy_window.refresh()

        self.energy_window.show()

        self.energy_window.raise_()



# STAGE05_1_1_ADAPTIVE_WORKSPACE

from Simulator.adaptive_workspace import (
    AdaptiveWorkspace
)


_PreviousAdaptiveWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousAdaptiveWorkspace):

    def __init__(self):

        super().__init__()

        self.adaptive_workspace = AdaptiveWorkspace(
            self
        )



# STAGE05_2A_SWITCH_WORKSPACE

from PySide6.QtGui import QKeySequence

from PySide6.QtWidgets import (
    QListWidgetItem,
    QApplication
)

from Simulator.Engine.switching import (
    SWITCH_LIBRARY,
    VARIABLE_LIBRARY,
    is_switch,
    normalize_state,
    state_text
)


_PreviousSwitchWorkspace = SimulatorWorkspace


class SimulatorWorkspace(_PreviousSwitchWorkspace):

    def __init__(self):

        super().__init__()

        self.install_switch_controls()

    def install_switch_controls(self):

        place = self.simulator_toolbar.place_menu

        switches = place.addMenu("Switches")

        for kind, (name, _, unit) in SWITCH_LIBRARY.items():

            action = switches.addAction(name)

            action.triggered.connect(
                lambda checked=False, k=kind:
                    self.canvas.begin_placement(k)
            )

        adjustable = place.addMenu(
            "Adjustable resistance"
        )

        for kind, (name, _, unit) in VARIABLE_LIBRARY.items():

            action = adjustable.addAction(name)

            action.triggered.connect(
                lambda checked=False, k=kind:
                    self.canvas.begin_placement(k)
            )

        edit = self.simulator_toolbar.edit_menu

        edit.addSeparator()

        toggle = edit.addAction(
            "Toggle selected switch"
        )

        toggle.setShortcut(
            QKeySequence("Space")
        )

        toggle.setShortcutContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )

        self.addAction(toggle)

        toggle.triggered.connect(
            self.toggle_selected_switches
        )

        self.switch_toggle_action = toggle

        self.canvas.scene().selectionChanged.connect(
            self.update_switch_action
        )

        self.update_switch_action()

        self.populate_library()

    def update_switch_action(self):

        self.switch_toggle_action.setEnabled(
            any(
                is_switch(item.kind)
                for item in self.canvas.selected_components()
            )
        )

    def toggle_selected_switches(self):

        if QApplication.focusWidget() not in (
            self.canvas,
            self.canvas.viewport()
        ):

            # Permit menu activation when the canvas
            # has no active text editor.
            if self.text_editor_focused():
                return

        switches = [
            item
            for item in self.canvas.selected_components()
            if is_switch(item.kind)
        ]

        if not switches:

            self.canvas.message.emit(
                "Select a switch first."
            )

            return

        self.history_manager.capture(force=True)

        for item in switches:

            item.value = (
                "0"
                if normalize_state(item.value) == "1"
                else "1"
            )

            item.update()

        self.history_manager.capture(force=True)

        self.canvas.selection_changed()

        self.canvas.message.emit(
            " | ".join(
                f"{item.name}: {state_text(item.value)}"
                for item in switches
            )
        )

        self.canvas.viewport().update()


# STAGE05_2A_LIBRARY_GROUPS
