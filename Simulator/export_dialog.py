from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QComboBox,
    QCheckBox,
    QSpinBox,
    QLabel,
    QDialogButtonBox
)


class ExportSettingsDialog(QDialog):

    def __init__(self, preferences, parent=None):

        super().__init__(parent)

        self.preferences = preferences

        self.setWindowTitle(
            "EngineeringLab - Export Settings"
        )

        self.resize(380, 260)

        settings = preferences.settings

        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.theme = QComboBox()

        self.theme.addItems([
            "Current",
            "Light",
            "Dark"
        ])

        self.theme.setCurrentText(
            settings.value(
                "export/theme",
                "Light",
                type=str
            )
        )

        self.scale = QSpinBox()

        self.scale.setRange(1, 4)

        self.scale.setSuffix("x")

        self.scale.setValue(
            preferences.export_scale()
        )

        self.grid = QCheckBox(
            "Include schematic grid"
        )

        self.grid.setChecked(
            settings.value(
                "export/grid",
                False,
                type=bool
            )
        )

        self.nodes = QCheckBox(
            "Include electrical node labels"
        )

        self.nodes.setChecked(
            settings.value(
                "export/nodes",
                False,
                type=bool
            )
        )

        form.addRow(
            "Appearance", self.theme
        )

        form.addRow(
            "PNG resolution", self.scale
        )

        layout.addLayout(form)

        layout.addWidget(self.grid)

        layout.addWidget(self.nodes)

        note = QLabel(
            "SVG and PDF use vector rendering. "
            "PNG resolution is automatically limited "
            "for very large schematics."
        )

        note.setWordWrap(True)

        layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)

        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def accept(self):

        preferences = self.preferences

        preferences.set_export_theme(
            self.theme.currentText()
        )

        preferences.set_export_scale(
            self.scale.value()
        )

        preferences.settings.setValue(
            "export/grid",
            self.grid.isChecked()
        )

        preferences.settings.setValue(
            "export/nodes",
            self.nodes.isChecked()
        )

        preferences.settings.sync()

        super().accept()

