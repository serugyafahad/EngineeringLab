from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette


def arrange_lab(widget):
    old = widget.layout()

    if old is None:
        return

    items = []

    while old.count():
        items.append(old.takeAt(0))

    splitter = QSplitter(
        Qt.Orientation.Horizontal
    )

    left = QWidget()
    controls = QVBoxLayout(left)
    controls.setContentsMargins(8, 8, 8, 8)
    controls.setSpacing(8)

    right = QWidget()
    graphics = QVBoxLayout(right)
    graphics.setContentsMargins(8, 8, 8, 8)

    canvas = widget.canvas

    for item in items:
        child = item.widget()
        layout = item.layout()

        if child is not None:
            if (
                child is canvas
                or "NavigationToolbar" in
                type(child).__name__
            ):
                graphics.addWidget(child)
            else:
                controls.addWidget(child)

        elif layout is not None:
            layout.setParent(None)
            controls.addLayout(layout)

    controls.addStretch()

    canvas.setMinimumHeight(380)

    canvas.setSizePolicy(
        QSizePolicy.Policy.Expanding,
        QSizePolicy.Policy.Expanding
    )

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(left)
    scroll.setMinimumWidth(280)

    splitter.addWidget(scroll)
    splitter.addWidget(right)

    splitter.setStretchFactor(0, 0)
    splitter.setStretchFactor(1, 1)

    splitter.setSizes([320, 900])

    old.addWidget(splitter, 1)

    widget.lab_splitter = splitter


def plot_theme(widget):
    color = widget.palette().color(
        QPalette.ColorRole.Window
    )

    dark = color.lightness() < 128

    return {
        "dark": dark,
        "background": "#111820" if dark else "#ffffff",
        "foreground": "#dce5ee" if dark else "#172033",
        "grid": "#394553" if dark else "#dce3ed",
        "blue": "#38bdf8" if dark else "#2563eb",
        "red": "#fb7185" if dark else "#dc2626"
    }


def style_figure(widget):
    colors = plot_theme(widget)
    figure = widget.figure

    figure.set_facecolor(
        colors["background"]
    )

    for ax in figure.axes:
        ax.set_facecolor(
            colors["background"]
        )

        ax.tick_params(
            colors=colors["foreground"],
            labelsize=10
        )

        ax.xaxis.label.set_color(
            colors["foreground"]
        )

        ax.yaxis.label.set_color(
            colors["foreground"]
        )

        ax.title.set_color(
            colors["foreground"]
        )

        for spine in ax.spines.values():
            spine.set_color(colors["grid"])
            spine.set_linewidth(0.6)

        if ax.axison:
            ax.grid(
                True,
                color=colors["grid"],
                linewidth=0.5,
                alpha=0.65
            )

    widget.canvas.draw_idle()


def draw_equations(browser, equations):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from io import BytesIO
    import base64

    fig = Figure(
        figsize=(6, max(1, 0.6 * len(equations))),
        dpi=140
    )

    FigureCanvasAgg(fig)

    for n, equation in enumerate(equations):
        fig.text(
            0.04,
            1 - (n + 0.5) / len(equations),
            equation,
            fontsize=14,
            va="center"
        )

    buffer = BytesIO()

    fig.savefig(
        buffer,
        format="png",
        bbox_inches="tight",
        facecolor="white"
    )

    encoded = base64.b64encode(
        buffer.getvalue()
    ).decode("ascii")

    browser.setHtml(
        '<img src="data:image/png;base64,'
        + encoded + '">'
    )

