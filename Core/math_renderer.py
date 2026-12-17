import sys
import json
from html import escape
from pathlib import Path

import sympy as sp

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings


ASSETS = Path(__file__).resolve().parent / "Assets" / "KaTeX"


def latex(expression):
    return sp.latex(
        expression,
        mul_symbol="dot",
        fold_short_frac=False
    )


def boxed(expression):
    return r"\boxed{" + expression + "}"


class MathRenderer(QWebEngineView):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumHeight(150)

        self.blocks = []
        self.dark = True

        settings = self.settings()

        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
            True
        )

        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            False
        )

        self.render([])

    def set_theme(self, dark):

        dark = bool(dark)

        if dark != self.dark:
            self.dark = dark
            self.render(self.blocks)

    def clear(self):
        self.render([])

    def render(self, blocks):

        self.blocks = list(blocks)

        if not (ASSETS / "katex.min.js").exists():
            self.setHtml("<h3>KaTeX assets not found.</h3>")
            return

        background = "#111820" if self.dark else "#ffffff"
        foreground = "#e6edf3" if self.dark else "#172033"
        muted = "#94a3b8" if self.dark else "#526075"
        border = "#30363d" if self.dark else "#dce3ed"
        accent = "#38bdf8" if self.dark else "#0369a1"

        content = []

        for kind, value in blocks:

            value = escape(str(value))

            if kind == "heading":
                content.append(f"<h3>{value}</h3>")

            elif kind == "text":
                content.append(f"<p>{value}</p>")

            elif kind == "equation":
                content.append(
                    f'<div class="equation">{value}</div>'
                )

            elif kind == "result":
                content.append(
                    f'<div class="equation result">{value}</div>'
                )

        body = "\n".join(content)

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="UTF-8">

        <link rel="stylesheet" href="katex.min.css">
        <script src="katex.min.js"></script>

        <style>
        * {{ box-sizing: border-box; }}

        body {{
            background: {background};
            color: {foreground};
            font-family: Arial, sans-serif;
            font-size: 14px;
            margin: 0;
            padding: 16px;
        }}

        h3 {{
            color: {accent};
            font-size: 15px;
            margin: 18px 0 10px;
        }}

        p {{
            line-height: 1.6;
            color: {muted};
        }}

        .equation {{
            overflow-x: auto;
            padding: 5px 2px;
            font-size: 16px;
        }}

        .result {{
            color: {accent};
            border-top: 1px solid {border};
            margin-top: 12px;
        }}

        .katex-display {{
            margin: 0.65em 0;
        }}

        ::-webkit-scrollbar {{
            width: 6px;
            height: 6px;
        }}

        ::-webkit-scrollbar-thumb {{
            background: {border};
            border-radius: 5px;
        }}
        </style>
        </head>

        <body>
        {body}

        <script>
        document.querySelectorAll(".equation").forEach(el => {{
            try {{
                katex.render(el.textContent, el, {{
                    displayMode: true,
                    throwOnError: true,
                    trust: false
                }});
            }} catch (error) {{
                el.textContent =
                    "Equation rendering error: " + error.message;
            }}
        }});
        </script>

        </body>
        </html>
        """

        self.setHtml(
            html,
            QUrl.fromLocalFile(str(ASSETS) + "/")
        )

    def export_pdf(self, filename):
        self.page().printToPdf(str(filename))


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = MathRenderer()
    window.resize(850, 750)
    window.setWindowTitle("EngineeringLab Mathematical Renderer")

    window.render([
        ("heading", "Stacked fractions"),
        ("equation", r"H(s)=\frac{1}{s^2+3s+2}"),

        ("heading", "Differentiation"),
        ("equation", r"i(t)=\frac{dq(t)}{dt}"),

        ("heading", "Aligned derivation"),
        ("equation",
         r"\begin{aligned}"
         r"i(t)&=\frac{d}{dt}(3t^2+2t+1)\\"
         r"&=3(2t)+2(1)\\"
         r"&=6t+2"
         r"\end{aligned}"),

        ("heading", "Integration"),
        ("equation",
         r"q(t)=q(0)+\int_0^t i(\lambda)\,d\lambda"),

        ("heading", "Matrices"),
        ("equation",
         r"\begin{bmatrix}4&-2\\-2&6\end{bmatrix}"
         r"\begin{bmatrix}V_1\\V_2\end{bmatrix}"
         r"=\begin{bmatrix}12\\0\end{bmatrix}"),

        ("heading", "Final answer"),
        ("result", r"\boxed{i(2)=14\;\mathrm{A}}")
    ])

    window.show()

    sys.exit(app.exec())

