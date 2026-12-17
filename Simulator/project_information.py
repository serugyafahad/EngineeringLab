from datetime import datetime, timezone

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QLabel,
    QDialogButtonBox
)

from Simulator.schematic_adapter import (
    circuit_from_canvas
)

from Simulator.Engine.connectivity import (
    identify_nodes
)


class ProjectInformationDialog(QDialog):

    def __init__(self, workspace):

        super().__init__(workspace)

        self.workspace = workspace

        self.canvas = workspace.canvas

        self.setWindowTitle(
            "EngineeringLab - Project Information"
        )

        self.resize(490, 420)

        metadata = getattr(
            self.canvas,
            "project_metadata",
            {}
        )

        layout = QVBoxLayout(self)

        form = QFormLayout()

        self.title_field = QLineEdit(
            metadata.get(
                "title",
                workspace.projects.project_name()
            )
        )

        self.author_field = QLineEdit(
            metadata.get("author", "")
        )

        self.description_field = QPlainTextEdit(
            metadata.get("description", "")
        )

        self.description_field.setMaximumHeight(130)

        form.addRow(
            "Project title", self.title_field
        )

        form.addRow(
            "Author", self.author_field
        )

        form.addRow(
            "Description", self.description_field
        )

        layout.addLayout(form)

        path = workspace.projects.path

        location = QLabel(
            str(path) if path else "Not yet saved"
        )

        location.setWordWrap(True)

        layout.addWidget(QLabel("Project file:"))

        layout.addWidget(location)

        created = metadata.get(
            "created", "Not recorded"
        )

        layout.addWidget(
            QLabel("Created: " + created)
        )

        modified = "Not yet saved"

        if path is not None and path.exists():

            modified = datetime.fromtimestamp(
                path.stat().st_mtime
            ).isoformat(timespec="seconds")

        layout.addWidget(
            QLabel("Last saved: " + modified)
        )

        components = self.canvas.components()

        instruments = sum(
            c.kind in ("RVM", "VAM")
            for c in components
        )

        try:

            circuit = circuit_from_canvas(
                self.canvas
            )

            nodes = len(
                identify_nodes(circuit).nodes
            )

        except Exception:

            nodes = "Unavailable"

        statistics = QLabel(
            f"Components: {len(components)}\\n"
            f"Wires: {len(self.canvas.wires)}\\n"
            f"Junctions: {len(self.canvas.junctions)}\\n"
            f"Electrical nodes: {nodes}\\n"
            f"Instruments: {instruments}\\n"
            "Project format: Version 1"
        )

        layout.addWidget(statistics)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.accept)

        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def accept(self):

        previous = getattr(
            self.canvas,
            "project_metadata",
            {}
        )

        self.canvas.project_metadata = {
            **previous,

            "title": self.title_field.text().strip(),

            "author": self.author_field.text().strip(),

            "description":
                self.description_field.toPlainText(),

            "created": previous.get(
                "created",
                datetime.now(timezone.utc).isoformat()
            )
        }

        self.workspace.history_manager.capture(
            force=True
        )

        self.canvas.message.emit(
            "Project information updated. "
            "Save the schematic to retain it."
        )

        super().accept()

