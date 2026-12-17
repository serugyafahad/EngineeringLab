import math

from PySide6.QtCore import (
    Qt, QRectF, QPointF, Signal
)
from PySide6.QtGui import (
    QColor, QPen, QPainter
)
from PySide6.QtWidgets import (
    QGraphicsScene, QGraphicsView
)

from Simulator.components import (
    ComponentItem, LIBRARY, GRID, snap
)


class SchematicScene(QGraphicsScene):

    def __init__(self):
        super().__init__()

        self.setSceneRect(
            -10000, -10000, 20000, 20000
        )

        self.foreground = QColor("#dbe5ef")
        self.background = QColor("#101820")
        self.grid_color = QColor("#354252")

        self.grid_visible = True

    def set_theme(self, dark):

        self.foreground = QColor(
            "#dbe5ef" if dark else "#172033"
        )

        self.background = QColor(
            "#101820" if dark else "#ffffff"
        )

        self.grid_color = QColor(
            "#354252" if dark else "#d5dce5"
        )

        self.invalidate()
        self.update()

    def drawBackground(self, painter, rect):

        painter.fillRect(rect, self.background)

        if not self.grid_visible:
            return

        scale = abs(painter.worldTransform().m11())

        spacing = GRID

        while spacing * scale < 8:
            spacing *= 2

        left = math.floor(
            rect.left() / spacing
        ) * spacing

        top = math.floor(
            rect.top() / spacing
        ) * spacing

        pen = QPen(self.grid_color)
        pen.setCosmetic(True)

        painter.setPen(pen)

        for x in range(
            int(left), int(rect.right()) + 1, spacing
        ):
            for y in range(
                int(top), int(rect.bottom()) + 1, spacing
            ):
                painter.drawPoint(x, y)


class SchematicView(QGraphicsView):

    message = Signal(str)
    componentSelected = Signal(object)

    def __init__(self):

        self.workspace_scene = SchematicScene()
        super().__init__(self.workspace_scene)

        # VIEWPORT_REPAINT_FIX

        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.FullViewportUpdate
        )

        self.setCacheMode(
            QGraphicsView.CacheModeFlag.CacheNone
        )


        self.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )

        self.setResizeAnchor(
            QGraphicsView.ViewportAnchor.AnchorViewCenter
        )

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.ghost = None
        self.placing = None
        self.orientation = 0
        self.pan_start = None

        self.drag_positions = {}

        self.scene().selectionChanged.connect(
            self.selection_changed
        )

        self.centerOn(0, 0)

    def components(self):

        return [
            item for item in self.scene().items()
            if isinstance(item, ComponentItem)
            and not item.ghost
        ]

    def selected_components(self):

        return [
            item for item in self.scene().selectedItems()
            if isinstance(item, ComponentItem)
            and not item.ghost
        ]

    def next_name(self, kind):

        used = {
            item.name for item in self.components()
        }

        index = 1

        while f"{kind}{index}" in used:
            index += 1

        return f"{kind}{index}"

    def selection_changed(self):

        selected = self.selected_components()

        self.componentSelected.emit(
            selected[0] if len(selected) == 1 else None
        )

    def begin_placement(self, kind):

        self.cancel()

        self.placing = kind

        self.scene().clearSelection()

        self.ghost = ComponentItem(
            kind,
            self.next_name(kind),
            ghost=True
        )

        self.scene().addItem(self.ghost)

        self.ghost.setRotation(self.orientation)

        self.ghost.setPos(
            snap(self.mapToScene(
                self.viewport().rect().center()
            ))
        )

        self.setDragMode(
            QGraphicsView.DragMode.NoDrag
        )

        self.setCursor(
            Qt.CursorShape.CrossCursor
        )

        self.validate_ghost()
        self.setFocus()

        self.message.emit(
            f"Placing {LIBRARY[kind][0]}. "
            "Click to place, R to rotate, Esc to cancel."
        )

    def cancel(self):

        if self.ghost is not None:
            self.scene().removeItem(self.ghost)

        self.ghost = None
        self.placing = None

        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

        self.unsetCursor()

    def collides(self, item):

        return any(
            other is not item and
            item.collidesWithItem(other)
            for other in self.components()
        )

    def validate_ghost(self):

        if self.ghost is not None:

            self.ghost.valid = not self.collides(
                self.ghost
            )

            self.ghost.update()

    def place(self, position):

        if self.ghost is None:
            return

        self.ghost.setPos(snap(position))
        self.validate_ghost()

        if not self.ghost.valid:

            self.message.emit(
                "Placement blocked: component overlap."
            )
            return

        item = ComponentItem(
            self.placing,
            self.next_name(self.placing),
            self.ghost.value
        )

        self.scene().addItem(item)

        item.setPos(self.ghost.pos())
        item.setRotation(self.orientation)

        self.ghost.name = self.next_name(
            self.placing
        )

        self.validate_ghost()

        self.message.emit(
            f"{item.name} placed. "
            "Continue placing or press Esc."
        )

    def mouseMoveEvent(self, event):

        if self.pan_start is not None:

            delta = event.position() - self.pan_start

            h = self.horizontalScrollBar()
            v = self.verticalScrollBar()

            h.setValue(
                h.value() - int(delta.x())
            )

            v.setValue(
                v.value() - int(delta.y())
            )

            self.pan_start = event.position()
            event.accept()
            return

        if self.ghost is not None:

            self.ghost.setPos(
                snap(self.mapToScene(
                    event.position().toPoint()
                ))
            )

            self.validate_ghost()
            event.accept()
            return

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):

        self.setFocus()

        if event.button() == Qt.MouseButton.MiddleButton:

            self.pan_start = event.position()

            self.setCursor(
                Qt.CursorShape.ClosedHandCursor
            )

            event.accept()
            return

        if event.button() == Qt.MouseButton.RightButton:

            self.cancel()
            event.accept()
            return

        if (
            self.ghost is not None and
            event.button() == Qt.MouseButton.LeftButton
        ):

            self.place(
                self.mapToScene(
                    event.position().toPoint()
                )
            )

            event.accept()
            return

        self.drag_positions = {
            item: QPointF(item.pos())
            for item in self.components()
        }

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        if event.button() == Qt.MouseButton.MiddleButton:

            self.pan_start = None

            if self.placing:
                self.setCursor(
                    Qt.CursorShape.CrossCursor
                )
            else:
                self.unsetCursor()

            event.accept()
            return

        super().mouseReleaseEvent(event)

        moved = [
            item for item, old in self.drag_positions.items()
            if item.pos() != old
        ]

        if any(self.collides(item) for item in moved):

            for item in moved:
                item.setPos(
                    self.drag_positions[item]
                )

            self.message.emit(
                "Movement cancelled: component overlap."
            )

        self.drag_positions.clear()

    def mouseDoubleClickEvent(self, event):

        if self.ghost is not None:
            return

        item = self.itemAt(
            event.position().toPoint()
        )

        if isinstance(item, ComponentItem):

            item.edit_value(self)
            self.selection_changed()

            event.accept()
            return

        super().mouseDoubleClickEvent(event)

    def zoom(self, factor):

        target = self.transform().m11() * factor

        if 0.15 <= target <= 5:
            self.scale(factor, factor)

            self.message.emit(
                f"Zoom: {target * 100:.0f}%"
            )

    def wheelEvent(self, event):

        self.zoom(
            1.15 if event.angleDelta().y() > 0
            else 1 / 1.15
        )

        event.accept()

    def fit_circuit(self):

        items = self.components()

        if not items:

            self.resetTransform()
            self.centerOn(0, 0)
            return

        rect = QRectF(
            items[0].sceneBoundingRect()
        )

        for item in items[1:]:
            rect = rect.united(
                item.sceneBoundingRect()
            )

        rect.adjust(-60, -60, 60, 60)

        self.fitInView(
            rect,
            Qt.AspectRatioMode.KeepAspectRatio
        )

    def rotate_component(self, direction=1):

        if self.ghost is not None:

            self.orientation = (
                self.orientation + 90 * direction
            ) % 360

            self.ghost.setRotation(
                self.orientation
            )

            self.validate_ghost()
            return

        selected = self.selected_components()

        old = {
            item: item.rotation()
            for item in selected
        }

        for item in selected:

            item.setRotation(
                (item.rotation() + 90 * direction) % 360
            )

        if any(self.collides(item) for item in selected):

            for item in selected:
                item.setRotation(old[item])

            self.message.emit(
                "Rotation blocked by nearby component."
            )

        self.selection_changed()

    def delete_selected(self):

        for item in self.selected_components():
            self.scene().removeItem(item)

        self.selection_changed()

    def edit_selected(self):

        items = self.selected_components()

        if len(items) == 1:
            items[0].edit_value(self)
            self.selection_changed()

    def move_selected(self, dx, dy):

        selected = self.selected_components()

        old = {
            item: QPointF(item.pos())
            for item in selected
        }

        for item in selected:
            item.moveBy(dx * GRID, dy * GRID)

        if any(self.collides(item) for item in selected):

            for item in selected:
                item.setPos(old[item])

    def keyPressEvent(self, event):

        key = event.key()
        K = Qt.Key

        ctrl = bool(
            event.modifiers() &
            Qt.KeyboardModifier.ControlModifier
        )

        shift = bool(
            event.modifiers() &
            Qt.KeyboardModifier.ShiftModifier
        )

        if ctrl:

            if key == K.Key_A:

                self.cancel()

                for item in self.components():
                    item.setSelected(True)

            elif key in (K.Key_Plus, K.Key_Equal):
                self.zoom(1.2)

            elif key == K.Key_Minus:
                self.zoom(1 / 1.2)

            else:
                super().keyPressEvent(event)
                return

        else:

            actions = {
                K.Key_Escape: self.cancel,

                K.Key_R: lambda: self.rotate_component(
                    -1 if shift else 1
                ),

                K.Key_P: lambda: self.begin_placement("R"),
                K.Key_V: lambda: self.begin_placement("V"),
                K.Key_I: lambda: self.begin_placement("I"),
                K.Key_G: lambda: self.begin_placement("GND"),

                K.Key_Delete: self.delete_selected,
                K.Key_Backspace: self.delete_selected,

                K.Key_E: self.edit_selected,
                K.Key_Return: self.edit_selected,
                K.Key_Enter: self.edit_selected,

                K.Key_F: self.fit_circuit,

                K.Key_Left: lambda: self.move_selected(-1, 0),
                K.Key_Right: lambda: self.move_selected(1, 0),
                K.Key_Up: lambda: self.move_selected(0, -1),
                K.Key_Down: lambda: self.move_selected(0, 1)
            }

            action = actions.get(key)

            if action is None:
                super().keyPressEvent(event)
                return

            action()

        event.accept()

