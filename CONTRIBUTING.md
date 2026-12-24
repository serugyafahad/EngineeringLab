# Contributing to EngineeringLab

EngineeringLab is an experimental electrical-engineering desktop workbench. Contributions should improve numerical correctness, engineering transparency and the reliability of the desktop workflow.

## Development setup

The current desktop entry point is `DesktopApps/engineering_lab.py`. It imports PySide6 Qt Widgets, Qt WebEngine and Qt SVG components. The repository's `requirements.txt` pins the Python analysis dependencies but does not currently declare all Qt bindings required by the desktop application.

Use a project virtual environment and install the pinned requirements:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Install and verify the required PySide6 modules in that environment, then launch:

```powershell
.\.venv\Scripts\python.exe .\DesktopApps\engineering_lab.py
```

Some specialist workflows require external SPICE or OCR tools. Configure those only when testing the corresponding modules.

## Engineering expectations

- Include units, sign conventions, assumptions and operating limits in calculations.
- Add known-answer tests for solver and numerical changes before treating them as verified.
- Keep circuit models, solver logic, visualization and UI responsibilities separated.
- Validate schematic connectivity and solver output against independently calculated reference circuits.
- Treat SPICE and OCR integrations as optional dependencies; report missing tools clearly.
- Preserve the local KaTeX asset path and verify equation rendering after renderer changes.
- Keep generated files in the intended output area and avoid committing local result data.

## Current verification boundary

No complete automated test command or reproducible release pipeline is documented in the repository at this time. Contributors should record the exact manual checks performed and must not describe an untested module as verified.

## Pull request checklist

- [ ] The change has a clear engineering purpose.
- [ ] Numerical changes include reference cases and units.
- [ ] Relevant desktop modules launch and respond correctly.
- [ ] Missing optional tools produce clear diagnostics.
- [ ] Exported results are checked for correctness and readability.
- [ ] Setup instructions and known limitations are updated.
- [ ] No secrets, private data or unlicensed third-party assets are included.

Keep changes small and reviewable. Engineering correctness takes priority over adding more modules.
