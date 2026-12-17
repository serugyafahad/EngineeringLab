from pathlib import Path
from uuid import uuid4
import traceback

from shiboken6 import isValid

from PySide6.QtCore import (
    QObject,
    QTimer,
    QEvent,
    QLockFile,
    Qt
)

from PySide6.QtWidgets import (
    QApplication,
    QMessageBox
)

from Simulator.Engine.recovery import RecoveryEngine

from Simulator.project_adapter import (
    serialize_canvas,
    restore_canvas
)


class RecoveryManager(QObject):

    def __init__(self, workspace):

        super().__init__(workspace)

        self.workspace = workspace
        self.canvas = workspace.canvas
        self.projects = workspace.projects

        self.enabled = True
        self.busy = False
        self.shutting_down = False
        self.close_approved = False
        self.startup_checked = False

        self.last_signature = None
        self.last_snapshot = None

        self.root = (
            Path(__file__).resolve().parents[1]
            / ".recovery"
            / "Simulator"
        )

        self.root.mkdir(
            parents=True,
            exist_ok=True
        )

        self.session = (
            self.root / uuid4().hex
        )

        self.engine = RecoveryEngine(
            self.session,
            max_versions=5
        )

        self.lock = QLockFile(
            str(self.session / "session.lock")
        )

        self.lock.setStaleLockTime(0)

        if not self.lock.tryLock(0):

            raise RuntimeError(
                "Unable to lock recovery session."
            )

        self.timer = QTimer(self)

        self.timer.setInterval(30000)

        self.timer.timeout.connect(
            self.autosave
        )

        self.timer.start()

        self.startup_timer = QTimer(self)

        self.startup_timer.setInterval(750)

        self.startup_timer.timeout.connect(
            self.check_startup
        )

        self.startup_timer.start()

        app = QApplication.instance()

        app.installEventFilter(self)

        app.aboutToQuit.connect(
            self.shutdown
        )

    def objects_valid(self):

        return (
            not self.shutting_down
            and isValid(self)
            and isValid(self.workspace)
            and isValid(self.canvas)
        )

    def notify(self, message):

        if self.objects_valid():

            self.canvas.message.emit(message)

    def autosave(self, force=False):

        if (
            not self.objects_valid()
            or self.busy
        ):

            return False

        if not force and not self.enabled:

            return False

        if (
            QApplication.mouseButtons()
            != Qt.MouseButton.NoButton
        ):

            return False

        try:

            if not self.projects.is_modified():

                return False

            signature = self.projects.signature()

            if (
                signature == self.last_signature
                and self.last_snapshot is not None
                and self.last_snapshot.exists()
            ):

                return True

            data = serialize_canvas(
                self.canvas
            )

            data["name"] = (
                self.projects.project_name()
            )

            path = self.engine.write(
                data,
                self.projects.path
            )

            self.last_signature = signature

            self.last_snapshot = path

            self.close_approved = False

            print(
                "[AUTOSAVE]",
                path.name,
                flush=True
            )

            return True

        except Exception as error:

            traceback.print_exc()

            self.notify(
                "Autosave failed: " + str(error)
            )

            return False

    def clear_current(self):

        try:

            self.engine.clear()

        except OSError as error:

            print(
                "[RECOVERY CLEANUP]",
                error,
                flush=True
            )

        self.last_signature = None

        self.last_snapshot = None

    def saved_manually(self):

        self.clear_current()

    def project_replaced(self):

        self.clear_current()

    def set_enabled(self, enabled):

        self.enabled = bool(enabled)

        self.notify(
            "Autosave enabled."
            if self.enabled
            else "Autosave paused."
        )

    def recovery_candidates(self):

        candidates = []

        for directory in self.root.iterdir():

            if (
                not directory.is_dir()
                or directory == self.session
            ):

                continue

            lock = QLockFile(
                str(directory / "session.lock")
            )

            lock.setStaleLockTime(0)

            if not lock.tryLock(0):

                # Skip another running session.
                continue

            try:

                engine = RecoveryEngine(directory)

                for path, data in engine.available():

                    candidates.append((
                        path, data
                    ))

            finally:

                lock.unlock()

        return sorted(
            candidates,
            key=lambda item: item[0].name,
            reverse=True
        )

    def check_startup(self):

        if not self.objects_valid():

            return

        if self.startup_checked:

            self.startup_timer.stop()

            return

        if not self.workspace.isVisible():

            return

        self.startup_checked = True

        self.startup_timer.stop()

        self.offer_recovery()

    def offer_recovery(self):

        if self.busy or not self.objects_valid():

            return False

        candidates = self.recovery_candidates()

        if not candidates:

            self.notify(
                "No previous recovery files available."
            )

            return False

        path, data = candidates[0]

        metadata = data.get("recovery", {})

        name = data.get(
            "name", "Untitled"
        )

        timestamp = metadata.get(
            "timestamp", "Unknown time"
        )

        message = QMessageBox(
            self.workspace
        )

        message.setWindowTitle(
            "EngineeringLab - Project Recovery"
        )

        message.setTextFormat(
            Qt.TextFormat.PlainText
        )

        message.setIcon(
            QMessageBox.Icon.Information
        )

        message.setText(
            "An unsaved schematic is available."
        )

        message.setInformativeText(
            f"Project: {name}\n"
            f"Snapshot: {timestamp}\n"
            f"Available snapshots: {len(candidates)}\n\n"
            "Recover the latest schematic?"
        )

        recover = message.addButton(
            "Recover",
            QMessageBox.ButtonRole.AcceptRole
        )

        later = message.addButton(
            "Keep for later",
            QMessageBox.ButtonRole.RejectRole
        )

        discard = message.addButton(
            "Discard recovery",
            QMessageBox.ButtonRole.DestructiveRole
        )

        message.setDefaultButton(recover)

        message.setEscapeButton(later)

        self.busy = True

        try:

            message.exec()

            chosen = message.clickedButton()

            if chosen is recover:

                return self.restore_recovery(
                    path, data
                )

            if chosen is discard:

                answer = QMessageBox.question(
                    self.workspace,
                    "Discard recovery",
                    "Delete all recovery versions "
                    "from this previous session?",
                    QMessageBox.StandardButton.Yes
                    | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )

                if answer == QMessageBox.StandardButton.Yes:

                    self.remove_previous_session(path)

            return False

        finally:

            self.busy = False

    def remove_previous_session(self, path):

        directory = Path(path).parent

        lock = QLockFile(
            str(directory / "session.lock")
        )

        lock.setStaleLockTime(0)

        if not lock.tryLock(0):

            raise RuntimeError(
                "Recovery session is currently locked."
            )

        try:

            RecoveryEngine(directory).clear()

        finally:

            lock.unlock()

    def restore_recovery(self, path, data):

        if not self.projects.confirm_discard():

            return False

        previous = serialize_canvas(
            self.canvas
        )

        history = self.workspace.history_manager

        history.busy = True

        try:

            self.projects.close_instrument_windows()

            restore_canvas(
                self.canvas, data
            )

            self.workspace.inspect(None)

            # Recover as an unsaved copy.
            # Never overwrite the source project.

            self.projects.path = None

            self.projects.saved_signature = (
                "__RECOVERED_UNSAVED__"
            )

            history.reset()

            self.last_signature = None

            self.last_snapshot = None

            snapshot = serialize_canvas(
                self.canvas
            )

            snapshot["name"] = (
                data.get("name", "Recovered")
            )

            self.last_snapshot = self.engine.write(
                snapshot,
                data.get("recovery", {}).get(
                    "original_path"
                )
            )

            self.last_signature = (
                self.projects.signature()
            )

            self.notify(
                "Recovered schematic. "
                "Use Save As to preserve it."
            )

        except Exception as error:

            try:

                restore_canvas(
                    self.canvas, previous
                )

                history.reset()

            except Exception:

                traceback.print_exc()

            QMessageBox.critical(
                self.workspace,
                "Recovery failed",
                str(error)
            )

            return False

        finally:

            history.busy = False

        try:

            self.remove_previous_session(path)

        except Exception as error:

            print(
                "[RECOVERY CLEANUP]",
                error,
                flush=True
            )

        return True

    def eventFilter(self, watched, event):

        if not self.objects_valid():

            return False

        if not isValid(watched):

            return False

        if event.type() != QEvent.Type.Close:

            return False

        if watched is not self.workspace.window():

            return False

        if self.busy:

            event.ignore()

            return True

        self.busy = True

        try:

            approved = (
                self.projects.confirm_discard()
            )

            self.close_approved = approved

            if not approved:

                event.ignore()

                return True

            return False

        except Exception as error:

            self.close_approved = False

            event.ignore()

            print(
                "[CLOSE PROTECTION]",
                error,
                flush=True
            )

            return True

        finally:

            self.busy = False

    def shutdown(self):

        if self.shutting_down:

            return

        if self.close_approved:

            self.clear_current()

        elif self.objects_valid():

            self.autosave(force=True)

        self.shutting_down = True

        for timer in (
            self.timer,
            self.startup_timer
        ):

            if isValid(timer):

                timer.stop()

        app = QApplication.instance()

        if (
            app is not None
            and isValid(app)
            and isValid(self)
        ):

            app.removeEventFilter(self)

        self.lock.unlock()

