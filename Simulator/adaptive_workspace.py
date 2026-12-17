from shiboken6 import isValid

from PySide6.QtCore import (
    QObject,
    QEvent,
    Qt,
    QTimer
)

from PySide6.QtGui import (
    QKeySequence,
    QShortcut
)

from PySide6.QtWidgets import (
    QWidget,
    QSplitter,
    QDialog,
    QVBoxLayout,
    QFormLayout,
    QDialogButtonBox,
    QLineEdit,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QAbstractItemView
)

from Simulator.components import (
    ComponentItem,
    LIBRARY
)

from Simulator.Engine.component_values import (
    normalize_component_value
)


class ComponentPropertiesDialog(QDialog):

    def __init__(self, component, workspace):

        super().__init__(workspace)

        self.component = component
        self.workspace = workspace

        self.setWindowTitle(
            f"Component Properties - {component.name}"
        )

        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)

        heading = QLabel(component.name)

        heading.setStyleSheet(
            "font-size:18px;"
            "font-weight:bold;"
            "color:#38bdf8;"
        )

        layout.addWidget(heading)

        form = QFormLayout()

        name, default, unit = LIBRARY[
            component.kind
        ]

        form.addRow(
            "Reference",
            QLabel(component.name)
        )

        form.addRow(
            "Component type",
            QLabel(name)
        )

        self.value = QLineEdit(
            str(component.value)
        )

        form.addRow(
            "Value",
            self.value
        )

        form.addRow(
            "Unit",
            QLabel(unit or "-")
        )

        form.addRow(
            "Rotation",
            QLabel(
                f"{component.rotation():g} degrees"
            )
        )

        form.addRow(
            "Terminals",
            QLabel(str(len(component.pins())))
        )

        layout.addLayout(form)

        self.error = QLabel()

        self.error.setWordWrap(True)

        self.error.setStyleSheet(
            "color:#ef4444;"
        )

        self.error.hide()

        layout.addWidget(self.error)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        self.buttons.accepted.connect(
            self.accept
        )

        self.buttons.rejected.connect(
            self.reject
        )

        layout.addWidget(self.buttons)

        self.value.setEnabled(
            component.kind not in (
                "GND", "RVM", "VAM"
            )
        )

        if self.value.isEnabled():

            self.value.setFocus()
            self.value.selectAll()

    def accept(self):

        component = self.component

        if not isValid(component):

            self.reject()
            return

        if component not in self.workspace.canvas.components():

            self.reject()
            return

        if not self.value.isEnabled():

            super().accept()
            return

        try:

            value, parsed = normalize_component_value(
                component.kind,
                self.value.text()
            )

            history = (
                self.workspace.history_manager
            )

            history.capture(force=True)

            component.value = value

            component.update()

            self.workspace.inspect(component)

            history.capture(force=True)

            self.workspace.canvas.message.emit(
                f"{component.name} properties updated."
            )

        except Exception as error:

            self.error.setText(str(error))

            self.error.show()

            return

        super().accept()


class AdaptiveWorkspace(QObject):

    def __init__(self, workspace):

        super().__init__(workspace)

        self.workspace = workspace

        self.canvas = workspace.canvas

        self.dialog_open = False

        self.library_width = 200

        self.splitter = self.find_splitter()

        self.canvas_index = (
            self.splitter.indexOf(self.canvas)
        )

        if self.canvas_index != 1:

            raise RuntimeError(
                "Unexpected simulator panel structure."
            )

        if self.splitter.count() < 3:

            raise RuntimeError(
                "Simulator panels not found."
            )

        self.library = self.splitter.widget(0)

        self.inspector = self.splitter.widget(2)

        self.configure_library()

        self.inspector.hide()

        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)

        self.canvas.viewport().installEventFilter(
            self
        )

        self.install_controls()

        self.set_library_visible(False)

    def find_splitter(self):

        parent = self.canvas.parentWidget()

        while parent is not None:

            if isinstance(parent, QSplitter):

                if parent.indexOf(self.canvas) >= 0:

                    return parent

            parent = parent.parentWidget()

        raise RuntimeError(
            "Simulator splitter not found."
        )

    def configure_library(self):

        self.library.setMinimumWidth(145)

        self.library.setMaximumWidth(300)

        self.workspace.library_list.setWordWrap(True)

        self.workspace.library_list.setUniformItemSizes(
            False
        )

        self.workspace.library_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        for label in self.library.findChildren(QLabel):

            label.setWordWrap(True)

        self.workspace.library_list.setTextElideMode(
            Qt.TextElideMode.ElideNone
        )

    def install_controls(self):

        toolbar = self.workspace.simulator_toolbar

        menu = getattr(toolbar, "view_menu", None)

        if menu is None:

            raise RuntimeError(
                "View menu not found."
            )

        menu.addSeparator()

        self.library_action = menu.addAction(
            "Component library"
        )

        self.library_action.setCheckable(True)

        self.library_action.setShortcut(
            QKeySequence("Ctrl+L")
        )

        self.library_action.setShortcutContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )

        self.workspace.addAction(
            self.library_action
        )

        self.library_action.toggled.connect(
            self.set_library_visible
        )

        self.properties_action = menu.addAction(
            "Component properties..."
        )

        self.properties_action.setShortcut(
            QKeySequence("F4")
        )

        self.properties_action.setShortcutContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )

        self.workspace.addAction(
            self.properties_action
        )

        self.properties_action.triggered.connect(
            self.open_selected_properties
        )

        self.library_button = QPushButton(
            "Library"
        )

        self.library_button.setCheckable(True)

        self.library_button.setMaximumWidth(95)

        self.library_button.setToolTip(
            "Toggle component library (Ctrl+L)"
        )

        self.library_button.toggled.connect(
            self.set_library_visible
        )

        layout = self.workspace.layout()

        inserted = False

        for button in self.workspace.findChildren(QPushButton):

            if button.text().strip() != "Select":

                continue

            parent = button.parentWidget()

            if parent is None:

                continue

            ribbon = parent.layout()

            if ribbon is None:

                continue

            index = ribbon.indexOf(button)

            if index < 0:

                continue

            if not hasattr(ribbon, "insertWidget"):

                continue

            ribbon.insertWidget(
                index, self.library_button
            )

            inserted = True

            break

        if not inserted:

            layout.insertWidget(
                0, self.library_button,
                0, Qt.AlignmentFlag.AlignLeft
            )

    def set_library_visible(self, visible):

        visible = bool(visible)

        if not visible and self.library.isVisible():

            self.library_width = max(
                145,
                self.library.width()
            )

        self.library.setVisible(visible)

        self.inspector.hide()

        for control in (
            self.library_button,
            self.library_action
        ):

            previous = control.blockSignals(True)

            control.setChecked(visible)

            control.blockSignals(previous)

        if visible:

            width = max(
                400, self.splitter.width()
            )

            library_width = min(
                self.library_width,
                300
            )

            self.splitter.setSizes([
                library_width,
                width - library_width,
                0
            ])

        else:

            self.splitter.setSizes([
                0,
                max(400, self.splitter.width()),
                0
            ])

    def component_at(self, position):

        for item in self.canvas.items(position):

            current = item

            while current is not None:

                if isinstance(current, ComponentItem):

                    if not current.ghost:

                        return current

                    break

                current = current.parentItem()

        return None

    def open_selected_properties(self):

        components = [
            item
            for item in self.canvas.scene().selectedItems()
            if isinstance(item, ComponentItem)
        ]

        if len(components) != 1:

            self.canvas.message.emit(
                "Select one component to edit its properties."
            )

            return

        self.open_properties(components[0])

    def open_properties(self, component):

        if self.dialog_open:

            return

        if not isValid(component):

            return

        if component not in self.canvas.components():

            return

        self.dialog_open = True

        try:

            self.canvas.cancel()

            self.canvas.scene().clearSelection()

            component.setSelected(True)

            self.workspace.inspect(component)

            dialog = ComponentPropertiesDialog(
                component,
                self.workspace
            )

            dialog.exec()

        finally:

            self.dialog_open = False

            if isValid(self.canvas):

                self.canvas.setFocus()

    def eventFilter(self, watched, event):

        if not isValid(self):

            return False

        if not isValid(self.workspace):

            return False

        if not isValid(self.canvas):

            return False

        if not isValid(watched):

            return False

        if watched is not self.canvas.viewport():

            return False

        if event.type() != QEvent.Type.MouseButtonDblClick:

            return False

        if event.button() not in (
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.RightButton
        ):

            return False

        if self.dialog_open:

            return True

        component = self.component_at(
            event.position().toPoint()
        )

        if component is None:

            return False

        # Wait until the current mouse event is finished.

        QTimer.singleShot(
            0,
            lambda c=component:
                self.open_properties(c)
        )

        event.accept()

        return True



# STAGE05_2A_SWITCH_PROPERTIES

from PySide6.QtWidgets import QComboBox

from Simulator.Engine.switching import (
    is_switch,
    is_variable
)


_PreviousComponentPropertiesDialog = ComponentPropertiesDialog


class ComponentPropertiesDialog(
    _PreviousComponentPropertiesDialog
):

    def __init__(self, component, workspace):

        super().__init__(component, workspace)

        self.switch_selector = None

        if is_switch(component.kind):

            selector = QComboBox(self)

            selector.addItem("Open (OFF)", "0")
            selector.addItem("Closed (ON)", "1")

            index = selector.findData(
                str(component.value)
            )

            selector.setCurrentIndex(index)

            parent_layout = self.layout()

            parent_layout.insertWidget(
                1, QLabel("Contact state")
            )

            parent_layout.insertWidget(
                2, selector
            )

            self.value.setReadOnly(True)

            selector.currentIndexChanged.connect(
                lambda index:
                    self.value.setText(
                        selector.itemData(index)
                    )
            )

            self.switch_selector = selector

        elif is_variable(component.kind):

            self.value.setPlaceholderText(
                "Example: 500, 2.2k, 10k"
            )

