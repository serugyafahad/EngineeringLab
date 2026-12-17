import json
from copy import deepcopy
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog, QMessageBox
)


class CircuitInteraction:

    def __init__(self, designer):

        self.designer = designer

        self.history = []
        self.future = []

        self.clipboard = None
        self.restoring = False
        self.previous = self.snapshot()

    @property
    def canvas(self):
        return self.designer.canvas

    def snapshot(self):

        return deepcopy({
            "parts": self.canvas.parts,
            "wires": self.canvas.wires,
            "grounds": self.canvas.grounds
        })

    def remember(self):

        if self.restoring:
            return

        current = self.snapshot()

        if current != self.previous:

            self.history.append(self.previous)

            if len(self.history) > 100:
                self.history.pop(0)

            self.future.clear()
            self.previous = current

    def restore(self, state):

        self.restoring = True

        try:

            state = deepcopy(state)

            self.canvas.parts = state["parts"]
            self.canvas.wires = state["wires"]
            self.canvas.grounds = state["grounds"]

            self.canvas.pending = None
            self.canvas.selected = None

            self.previous = self.snapshot()

            self.canvas.changed()

        finally:
            self.restoring = False

    def undo(self):

        if not self.history:
            return

        self.future.append(self.snapshot())
        self.restore(self.history.pop())

        self.message("Undo complete")

    def redo(self):

        if not self.future:
            return

        self.history.append(self.snapshot())
        self.restore(self.future.pop())

        self.message("Redo complete")

    def message(self, text):
        self.designer.status.setText(text)

    def tool(self, name):

        index = self.designer.tools.findData(name)

        if index >= 0:
            self.designer.tools.setCurrentIndex(index)

        self.canvas.setFocus()

    def cancel(self):

        self.canvas.pending = None
        self.canvas.selected = None

        self.tool("Select")
        self.canvas.update()

    def selected_part(self):

        selected = self.canvas.selected

        return (
            selected
            if isinstance(selected, dict)
            else None
        )

    def occupied(self, exclude=None):

        points = set(self.canvas.grounds)

        for a, b in self.canvas.wires:
            points.update(
                self.canvas.wire_points(a, b)
            )

        for part in self.canvas.parts:

            if part is exclude:
                continue

            a, b = self.canvas.terminals(part)

            points.update(
                self.canvas.wire_points(a, b)
            )

        return points

    def valid_geometry(self, part, exclude=None):

        a, b = self.canvas.terminals(part)

        occupied = self.occupied(exclude)

        return not set(
            self.canvas.wire_points(a, b)
        ).intersection(occupied)

    def connected(self, part):

        terminals = set(
            self.canvas.terminals(part)
        )

        return bool(
            terminals.intersection(
                self.occupied(exclude=part)
            )
        )

    def move(self, dx, dy):

        part = self.selected_part()

        if part is None:
            return

        if self.connected(part):

            self.message(
                "Disconnect wires before moving this component."
            )
            return

        candidate = deepcopy(part)

        x, y = part["pos"]
        candidate["pos"] = (x + dx, y + dy)

        if not self.valid_geometry(candidate, part):

            self.message("Movement blocked by existing geometry")
            return

        if min(candidate["pos"]) < 2:
            return

        part.update(candidate)
        self.canvas.changed()

    def rotate(self, direction=1):

        part = self.selected_part()

        if part is None or self.canvas.tool != "Select":

            self.canvas.rotation = (
                self.canvas.rotation + direction
            ) % 4

            self.message("Placement orientation changed")
            return

        if self.connected(part):

            self.message(
                "Disconnect wires before rotating this component."
            )
            return

        candidate = deepcopy(part)

        candidate["rotation"] = (
            candidate["rotation"] + direction
        ) % 4

        if not self.valid_geometry(candidate, part):

            self.message("Rotation blocked by existing geometry")
            return

        part.update(candidate)
        self.canvas.changed()

    def copy(self):

        part = self.selected_part()

        if part is not None:

            self.clipboard = deepcopy(part)
            self.message("Component copied")

    def paste(self):

        if self.clipboard is None:
            return

        part = deepcopy(self.clipboard)

        kind = part["kind"]

        names = {
            p["name"] for p in self.canvas.parts
        }

        index = 1

        while f"{kind}{index}" in names:
            index += 1

        part["name"] = f"{kind}{index}"

        x, y = part["pos"]

        placed = False

        for offset in range(2, 21):

            part["pos"] = (x + offset, y + 3)

            if self.valid_geometry(part):

                self.canvas.parts.append(part)
                self.canvas.selected = part

                self.canvas.changed()

                placed = True
                break

        if not placed:
            self.message("No free space for copied component")

    def duplicate(self):

        self.copy()
        self.paste()

    def save_project(self):

        filename, _ = QFileDialog.getSaveFileName(
            self.designer,
            "Save editable circuit",
            "Circuit.eld",
            "EngineeringLab circuit (*.eld)"
        )

        if not filename:
            return

        path = Path(filename)

        if path.suffix.lower() != ".eld":
            path = path.with_suffix(".eld")

        state = self.snapshot()
        state["grounds"] = sorted(state["grounds"])

        payload = {
            "version": 1,
            "circuit": state
        }

        try:

            path.write_text(
                json.dumps(payload, indent=2),
                encoding="utf-8"
            )

            self.message(f"Circuit saved: {path.name}")

        except OSError as error:

            QMessageBox.warning(
                self.designer,
                "Save failed",
                str(error)
            )

    def open_project(self):

        filename, _ = QFileDialog.getOpenFileName(
            self.designer,
            "Open circuit",
            "",
            "EngineeringLab circuit (*.eld)"
        )

        if not filename:
            return

        try:

            from Core.mna_solver import number

            payload = json.loads(
                Path(filename).read_text(
                    encoding="utf-8"
                )
            )

            if payload["version"] != 1:
                raise ValueError("Unsupported circuit format")

            state = payload["circuit"]

            def point(value):

                if (
                    len(value) != 2
                    or any(
                        type(x) is not int
                        or not 0 <= x <= 1000
                        for x in value
                    )
                ):
                    raise ValueError("Invalid grid coordinate")

                return tuple(value)

            if len(state["parts"]) > 100:
                raise ValueError("Too many components")

            if len(state["wires"]) > 2000:
                raise ValueError("Too many wires")

            names = set()

            for part in state["parts"]:

                part["pos"] = point(part["pos"])

                if part["kind"] not in ("R", "V", "I"):
                    raise ValueError("Unsupported component")

                if part["rotation"] not in range(4):
                    raise ValueError("Invalid rotation")

                if part["name"] in names:
                    raise ValueError("Duplicate component")

                names.add(part["name"])

                value = number(part["value"])

                if part["kind"] == "R" and value <= 0:
                    raise ValueError("Invalid resistance")

            state["wires"] = [
                (point(a), point(b))
                for a, b in state["wires"]
            ]

            for a, b in state["wires"]:
                self.canvas.wire_points(a, b)

            state["grounds"] = {
                point(p) for p in state["grounds"]
            }

            self.history.append(self.snapshot())
            self.future.clear()

            self.restore(state)
            self.designer.run()

        except Exception as error:

            QMessageBox.warning(
                self.designer,
                "Cannot open circuit",
                str(error)
            )

    def handle_key(self, event):

        key = event.key()
        K = Qt.Key

        modifiers = event.modifiers()

        ctrl = bool(
            modifiers
            & Qt.KeyboardModifier.ControlModifier
        )

        shift = bool(
            modifiers
            & Qt.KeyboardModifier.ShiftModifier
        )

        d = self.designer

        if ctrl:

            actions = {
                K.Key_Z: self.redo if shift else self.undo,
                K.Key_Y: self.redo,
                K.Key_C: self.copy,
                K.Key_V: self.paste,
                K.Key_D: self.duplicate,
                K.Key_S: self.save_project,
                K.Key_O: self.open_project,
                K.Key_N: d.clear,
                K.Key_Plus: lambda: d.zoom(1.2),
                K.Key_Equal: lambda: d.zoom(1.2),
                K.Key_Minus: lambda: d.zoom(1/1.2)
            }

        else:

            actions = {
                K.Key_Escape: self.cancel,
                K.Key_Space: d.run,
                K.Key_F5: d.run,
                K.Key_F11: d.fullscreen,
                K.Key_F: d.fit,
                K.Key_R: lambda: self.rotate(
                    -1 if shift else 1
                ),
                K.Key_W: lambda: self.tool("Wire"),
                K.Key_V: lambda: self.tool("V"),
                K.Key_I: lambda: self.tool("I"),
                K.Key_P: lambda: self.tool("R"),
                K.Key_G: lambda: self.tool("Ground"),
                K.Key_S: lambda: self.tool("Select"),
                K.Key_E: d.edit,
                K.Key_Return: d.edit,
                K.Key_Enter: d.edit,
                K.Key_Delete: d.delete,
                K.Key_Backspace: d.delete,
                K.Key_Left: lambda: self.move(-1, 0),
                K.Key_Right: lambda: self.move(1, 0),
                K.Key_Up: lambda: self.move(0, -1),
                K.Key_Down: lambda: self.move(0, 1)
            }

        action = actions.get(key)

        if action is None:
            return False

        action()
        event.accept()

        return True

