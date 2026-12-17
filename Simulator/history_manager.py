from PySide6.QtCore import (
    QObject,
    QTimer,
    QEvent,
    Qt
)

from PySide6.QtWidgets import (
    QApplication,
    QMessageBox
)

from Simulator.Engine.history import HistoryEngine

from Simulator.project_adapter import (
    serialize_canvas,
    restore_canvas
)


def describe_change(before, after):

    old = {
        c["name"]: c
        for c in before["components"]
    }

    new = {
        c["name"]: c
        for c in after["components"]
    }

    added = set(new) - set(old)

    removed = set(old) - set(new)

    if added and not removed:

        if len(added) == 1:

            return "Place " + next(iter(added))

        return f"Place {len(added)} components"

    if removed and not added:

        if len(removed) == 1:

            return "Delete " + next(iter(removed))

        return f"Delete {len(removed)} components"

    common = set(old) & set(new)

    moved = []

    rotated = []

    values = []

    for name in common:

        if old[name]["position"] != new[name]["position"]:

            moved.append(name)

        if old[name]["rotation"] != new[name]["rotation"]:

            rotated.append(name)

        if old[name]["value"] != new[name]["value"]:

            values.append(name)

    if values:

        if len(values) == 1:

            return "Change " + values[0] + " value"

        return "Change component values"

    if rotated:

        if len(rotated) == 1:

            return "Rotate " + rotated[0]

        return "Rotate selected components"

    if moved:

        if len(moved) == 1:

            return "Move " + moved[0]

        return "Move selected components"

    old_junctions = len(before["junctions"])

    new_junctions = len(after["junctions"])

    old_wires = len(before["wires"])

    new_wires = len(after["wires"])

    if new_junctions > old_junctions:

        return "Create electrical junction"

    if new_wires > old_wires:

        return "Connect wire"

    if new_wires < old_wires:

        return "Delete wire"

    if new_junctions < old_junctions:

        return "Delete electrical junction"

    return "Edit schematic"


class HistoryManager(QObject):

    def __init__(self, workspace):

        super().__init__(workspace)

        self.workspace = workspace

        self.canvas = workspace.canvas

        self.history = HistoryEngine()

        self.busy = False

        self.last_error = None

        self.undo_action = None

        self.redo_action = None

        self.history.reset(
            serialize_canvas(self.canvas)
        )

        # Periodic fallback for changes made
        # through menus and property editors.

        self.timer = QTimer(self)

        self.timer.setInterval(180)

        self.timer.timeout.connect(
            self.capture
        )

        self.timer.start()

        # Capture completed mouse and keyboard
        # operations without storing drag frames.

        self.event_timer = QTimer(self)

        self.event_timer.setSingleShot(True)

        self.event_timer.timeout.connect(
            self.capture
        )

        QApplication.instance().installEventFilter(
            self
        )

    def eventFilter(self, watched, event):

        if self.busy:

            return False

        widget = watched

        belongs = (
            widget is self.workspace
            or widget is self.canvas
        )

        if not belongs:

            try:

                belongs = (
                    self.workspace.isAncestorOf(
                        widget
                    )
                )

            except TypeError:

                belongs = False

        if belongs and event.type() in (
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.KeyRelease
        ):

            self.event_timer.start(0)

        return False

    def bind_actions(self, undo_action, redo_action):

        self.undo_action = undo_action

        self.redo_action = redo_action

        self.update_actions()

    def update_actions(self):

        if self.undo_action is not None:

            self.undo_action.setEnabled(
                self.history.can_undo
            )

            description = (
                self.history.undo_description
            )

            self.undo_action.setText(
                "Undo " + description
                if description
                else "Undo"
            )

        if self.redo_action is not None:

            self.redo_action.setEnabled(
                self.history.can_redo
            )

            description = (
                self.history.redo_description
            )

            self.redo_action.setText(
                "Redo " + description
                if description
                else "Redo"
            )

    def capture(self, force=False):

        if self.busy:

            return False

        if not force:

            if (
                QApplication.mouseButtons()
                != Qt.MouseButton.NoButton
            ):

                return False

            if getattr(
                self.canvas,
                "drag_positions",
                None
            ):

                return False

        try:

            snapshot = serialize_canvas(
                self.canvas
            )

            previous = self.history.entries[
                self.history.index
            ].decode()

            description = describe_change(
                previous,
                snapshot
            )

            changed = self.history.push(
                snapshot,
                description
            )

            self.last_error = None

            self.update_actions()

            return changed

        except Exception as error:

            message = str(error)

            if message != self.last_error:

                print(
                    "[HISTORY]",
                    message,
                    flush=True
                )

            self.last_error = message

            return False

    def reset(self):

        self.event_timer.stop()

        self.history.reset(
            serialize_canvas(self.canvas)
        )

        self.update_actions()

    def restore(self, direction):

        if self.busy:

            return False

        if (
            QApplication.mouseButtons()
            != Qt.MouseButton.NoButton
        ):

            return False

        # Capture any recent edit before moving
        # through the history.

        self.capture(force=True)

        if self.last_error is not None:

            self.canvas.message.emit(
                "History unavailable: "
                + self.last_error
            )

            return False

        target = self.history.target(direction)

        if target is None:

            return False

        current = serialize_canvas(
            self.canvas
        )

        # Undo must not change zoom, panning,
        # grid visibility or node visibility.

        target["view"] = current["view"]

        description = (
            self.history.undo_description
            if direction == -1
            else self.history.redo_description
        )

        self.busy = True

        self.event_timer.stop()

        try:

            # Close instruments that might retain
            # references to previous scene objects.

            self.workspace.projects.close_instrument_windows()

            extra = getattr(
                self.workspace,
                "power_meter",
                None
            )

            if extra is not None:

                extra.hide()

            restore_canvas(
                self.canvas,
                target
            )

            self.workspace.inspect(None)

            # Commit the history position only
            # after successful restoration.

            self.history.commit(direction)

            self.canvas.message.emit(
                ("Undo: " if direction == -1 else "Redo: ")
                + description
            )

            return True

        except Exception as error:

            try:

                restore_canvas(
                    self.canvas,
                    current
                )

            except Exception as recovery_error:

                QMessageBox.critical(
                    self.workspace,
                    "History recovery failed",
                    str(recovery_error)
                )

            QMessageBox.warning(
                self.workspace,
                "History operation failed",
                str(error)
            )

            return False

        finally:

            self.busy = False

            self.update_actions()

    def undo(self):

        return self.restore(-1)

    def redo(self):

        return self.restore(1)

    def statistics(self):

        return {
            "states": len(self.history.entries),
            "position": self.history.index + 1,
            "memory_bytes": self.history.memory_used,
            "can_undo": self.history.can_undo,
            "can_redo": self.history.can_redo
        }



# STAGE04_2_1_LIFECYCLE_FIX

from shiboken6 import isValid
from PySide6.QtWidgets import QWidget


_PreviousHistoryManager = HistoryManager


class HistoryManager(_PreviousHistoryManager):

    def __init__(self, workspace):

        self.shutting_down = False

        super().__init__(workspace)

        app = QApplication.instance()

        if app is not None:

            app.aboutToQuit.connect(
                self.shutdown
            )

        workspace.destroyed.connect(
            self.shutdown
        )

    def shutdown(self, *args):

        if self.shutting_down:
            return

        self.shutting_down = True

        self.busy = True

        for name in (
            "timer",
            "event_timer"
        ):

            timer = getattr(
                self, name, None
            )

            if timer is not None and isValid(timer):

                timer.stop()

        app = QApplication.instance()

        if (
            app is not None
            and isValid(app)
            and isValid(self)
        ):

            app.removeEventFilter(self)

    def eventFilter(self, watched, event):

        if self.shutting_down:
            return False

        if not isValid(self):
            return False

        workspace = getattr(
            self, "workspace", None
        )

        if (
            workspace is None
            or not isValid(workspace)
        ):

            self.shutdown()

            return False

        if not isValid(watched):
            return False

        if not isinstance(watched, QWidget):
            return False

        return super().eventFilter(
            watched, event
        )

    def capture(self, force=False):

        if self.shutting_down:
            return False

        if not isValid(self):
            return False

        if not isValid(self.workspace):
            return False

        if not isValid(self.canvas):
            return False

        return super().capture(force)

