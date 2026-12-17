from pathlib import Path
import json

from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox
)

from Simulator.Engine.project import (
    save_project,
    load_project
)

from Simulator.project_adapter import (
    serialize_canvas,
    restore_canvas
)


class ProjectManager:

    def __init__(self, workspace):

        self.workspace = workspace

        self.canvas = workspace.canvas

        self.path = None

        self.directory = (
            Path(__file__).resolve().parents[1]
            / "Projects"
            / "Circuits"
        )

        self.directory.mkdir(
            parents=True,
            exist_ok=True
        )

        self.saved_signature = (
            self.signature()
        )

    def signature(self):

        data = serialize_canvas(
            self.canvas
        )

        # Navigation and viewing changes do not
        # count as electrical schematic edits.

        data.pop("view", None)

        return json.dumps(
            data,
            sort_keys=True,
            ensure_ascii=False
        )

    def is_modified(self):

        return (
            self.signature()
            != self.saved_signature
        )

    def project_name(self):

        if self.path is None:

            return "Untitled"

        return self.path.stem

    def notify(self, message):

        self.canvas.message.emit(message)

    def update_saved_state(self):

        self.saved_signature = (
            self.signature()
        )

        self.notify(
            f"Project: {self.project_name()}"
        )

    def save(self):

        if self.path is None:

            return self.save_as()

        return self.save_to(self.path)

    def save_as(self):

        initial = (
            self.path
            if self.path is not None
            else self.directory / "Untitled.elab"
        )

        filename, _ = QFileDialog.getSaveFileName(
            self.workspace,
            "Save schematic project",
            str(initial),
            "EngineeringLab Projects (*.elab)"
        )

        if not filename:

            return False

        path = Path(filename)

        if path.suffix.lower() != ".elab":

            path = path.with_suffix(".elab")

        if (
            path.exists()
            and path != Path(filename)
            and path != self.path
        ):

            answer = QMessageBox.question(
                self.workspace,
                "Replace project",
                f"Replace {path.name}?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:

                return False

        return self.save_to(path)

    def save_to(self, path):

        try:

            data = serialize_canvas(
                self.canvas
            )

            data["name"] = Path(path).stem

            saved = save_project(
                path, data
            )

            self.path = saved

            self.update_saved_state()

            self.notify(
                f"Saved: {saved.name}"
            )

            return True

        except Exception as error:

            QMessageBox.critical(
                self.workspace,
                "Project save failed",
                str(error)
            )

            return False

    def confirm_discard(self):

        if not self.is_modified():

            return True

        answer = QMessageBox.question(
            self.workspace,
            "Unsaved schematic",
            "Save changes before continuing?",
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save
        )

        if answer == QMessageBox.StandardButton.Save:

            return self.save()

        return (
            answer
            == QMessageBox.StandardButton.Discard
        )

    def close_instrument_windows(self):

        self.canvas.cancel()

        for name in (
            "power_meter",
            "schematic_meters"
        ):

            window = getattr(
                self.workspace, name, None
            )

            if window is not None:

                window.hide()

    def open(self):

        filename, _ = QFileDialog.getOpenFileName(
            self.workspace,
            "Open schematic project",
            str(self.directory),
            "EngineeringLab Projects (*.elab)"
        )

        if not filename:

            return False

        return self.open_path(
            Path(filename)
        )

    def open_path(self, path):

        try:

            data = load_project(path)

        except Exception as error:

            QMessageBox.critical(
                self.workspace,
                "Project open failed",
                str(error)
            )

            return False

        if not self.confirm_discard():

            return False

        previous = serialize_canvas(
            self.canvas
        )

        try:

            self.close_instrument_windows()

            restore_canvas(
                self.canvas, data
            )

        except Exception as error:

            try:

                restore_canvas(
                    self.canvas, previous
                )

            except Exception as restore_error:

                QMessageBox.critical(
                    self.workspace,
                    "Recovery failed",
                    str(restore_error)
                )

            QMessageBox.critical(
                self.workspace,
                "Project open failed",
                str(error)
            )

            return False

        self.path = Path(path)

        self.update_saved_state()

        self.notify(
            f"Opened: {self.path.name}"
        )

        return True

    def new(self):

        if not self.confirm_discard():

            return False

        self.close_instrument_windows()

        self.canvas.clear_wiring()

        for item in self.canvas.components():

            self.canvas.scene().removeItem(item)

        self.workspace.inspect(None)

        self.canvas.resetTransform()

        self.canvas.centerOn(0, 0)

        self.canvas.scene().invalidate()

        self.path = None

        self.update_saved_state()

        self.notify(
            "New schematic project."
        )

        return True



# STAGE04_2_PROJECT_HISTORY

_PreviousProjectManager = ProjectManager


class ProjectManager(_PreviousProjectManager):

    def history_controller(self):

        return getattr(
            self.workspace,
            "history_manager",
            None
        )

    def save_to(self, path):

        controller = self.history_controller()

        if controller is not None:

            controller.capture(force=True)

        return super().save_to(path)

    def new(self):

        controller = self.history_controller()

        if controller is not None:

            controller.capture(force=True)

            controller.busy = True

        try:

            success = super().new()

            if success and controller is not None:

                controller.reset()

            return success

        finally:

            if controller is not None:

                controller.busy = False

    def open_path(self, path):

        controller = self.history_controller()

        if controller is not None:

            controller.capture(force=True)

            controller.busy = True

        try:

            success = super().open_path(path)

            if success and controller is not None:

                controller.reset()

            return success

        finally:

            if controller is not None:

                controller.busy = False



# STAGE04_3_RECOVERY_INTEGRATION

_PreviousRecoveryProjectManager = ProjectManager


class ProjectManager(_PreviousRecoveryProjectManager):

    def recovery_controller(self):

        return getattr(
            self.workspace,
            "recovery_manager",
            None
        )

    def save_to(self, path):

        success = super().save_to(path)

        controller = self.recovery_controller()

        if success and controller is not None:

            controller.saved_manually()

        return success

    def new(self):

        success = super().new()

        controller = self.recovery_controller()

        if success and controller is not None:

            controller.project_replaced()

        return success

    def open_path(self, path):

        success = super().open_path(path)

        controller = self.recovery_controller()

        if success and controller is not None:

            controller.project_replaced()

        return success



# STAGE04_4_PROJECT_PREFERENCES

from datetime import datetime, timezone


_PreviousPreferencesProjectManager = ProjectManager


class ProjectManager(_PreviousPreferencesProjectManager):

    def record_recent(self):

        preferences = getattr(
            self.workspace,
            "project_preferences",
            None
        )

        if preferences is not None and self.path:

            try:

                preferences.add_recent(self.path)

            except Exception as error:

                print(
                    "[RECENT PROJECTS]",
                    error,
                    flush=True
                )

    def save_to(self, path):

        previous = dict(
            getattr(
                self.canvas,
                "project_metadata",
                {}
            )
        )

        self.canvas.project_metadata = dict(
            previous
        )

        self.canvas.project_metadata.setdefault(
            "created",
            datetime.now(timezone.utc).isoformat()
        )

        success = super().save_to(path)

        if success:

            self.record_recent()

        else:

            self.canvas.project_metadata = previous

        return success

    def open_path(self, path):

        success = super().open_path(path)

        if success:

            self.record_recent()

        return success

    def new(self):

        success = super().new()

        if success:

            self.canvas.project_metadata = {}

            self.update_saved_state()

            controller = getattr(
                self.workspace,
                "history_manager",
                None
            )

            if controller is not None:

                controller.reset()

        return success

