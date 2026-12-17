EngineeringLab Desktop UI — first integration build

Extract this ZIP into the EXISTING EngineeringLab folder, merging folders.
It adds files only; it does not replace the original scripts or libraries.
Run Launch_EngineeringLab.bat or use:
  .\.venv\Scripts\python.exe DesktopApps\engineering_lab.py

If necessary install PySide6 into the existing .venv. No AI model download needed.
Native interactive RC, Bode and signal analyzers use analytical equations, not SPICE.
Original scripts are available under Project tools; their windows remain separate.
The launcher sets their working directory to Outputs/<subject> for relative exports.
Legacy scripts that do not save plots still do not automatically export them.
The existing OCR and XSPICE limitations are not repaired by this UI.
Automatic native analyzer exports overwrite the latest PNG, SVG, PDF and CSV.
A brief delay after changing inputs reduces redraw and export overhead.
Experimental OCR is opt-in. Stop terminates the Python worker, not necessarily an external Ollama server.
No Windows executable is included; this is a Python desktop source build.
