# EngineeringLab

**From theory to innovation.**

EngineeringLab is a Python desktop workbench for exploring electrical-engineering fundamentals, circuit analysis, simulation, control-system response, signal behaviour and engineering results. The current repository contains a native PySide6 application, analytical tools and a growing set of specialist modules.

> **Project status:** Active development / experimental workbench. The repository contains working application and solver components, but this README does not claim that every module, external simulator integration or packaged build has passed end-to-end acceptance testing.

## The application

The current desktop entry point is `DesktopApps/engineering_lab.py`. It launches **EngineeringLab Studio**, a multi-module interface with:

- **Circuit laboratory** — circuit schematics, voltage/current exploration and circuit-focused tools.
- **Control systems** — Bode magnitude and phase response tools.
- **Signal laboratory** — waveform generation and signal superposition.
- **Symbolic mathematics** — analytical calculations and impedance-related tools.
- **Computer vision** — image enhancement and scanning utilities.
- **Document studio** — OCR and document-reconstruction tools, including experimental integrations.
- **Fundamentals workspace** — introductory circuit knowledge and learning content.
- **DC circuit solver** — a native solver interface backed by the circuit-analysis modules.
- **Circuit simulator** — a dedicated simulator workspace loaded from the application.

The application also organises specialist scripts for RC/RLC circuits, operational-amplifier examples, SPICE-related analyses, image processing, document scanning and diagnostics. Some of these depend on external executables, models or optional Python packages.

## Engineering foundations

The repository includes several distinct implementation areas:

| Area | Current source location | Responsibility |
|---|---|---|
| Desktop application | `DesktopApps/engineering_lab.py` | PySide6 application shell, module navigation and results workspace |
| Circuit solving | `Core/mna_solver.py`, `Circuits/dc_solver.py` | Netlist parsing and modified-nodal-analysis / DC-solver work |
| Mathematical rendering | `Core/math_renderer.py` | Local KaTeX-backed equation rendering |
| Circuit simulator | `Simulator/` | Native simulator components, canvas and workspace |
| Circuit design | `Circuits/` | Circuit-focused design and analysis modules |
| Fundamentals | `Fundamentals/` | Introductory electrical-engineering workspace |
| Specialist tools | `ControlSystems/`, `ImageProcessing/`, `DocumentScanning/` | Focused engineering and document utilities |
| Generated results | `Outputs/` | Local output and result files |

The MNA parser uses symbolic numeric values and validates component syntax, duplicate names, positive passive-component values, node grounding and component-count limits. The presence of a solver module does not imply that every SPICE device model or analysis type is supported.

## Technology

- Python
- PySide6 / Qt for the desktop interface
- NumPy, SciPy and Matplotlib for numerical work and plots
- SymPy for symbolic mathematics
- Schemdraw and Lcapy for circuit-related workflows
- PySpice and external SPICE tooling for selected experiments
- Local KaTeX assets for mathematical presentation
- OCR and image-processing integrations for document workflows

The pinned dependencies are listed in [requirements.txt](requirements.txt). The desktop entry point imports PySide6 modules, including Qt WebEngine and Qt SVG components; confirm those bindings are installed in the active environment before launching. Some specialist modules require additional system tools such as a SPICE executable or OCR engine.

## Run from source

The application is currently developed as a local Python desktop project. From the repository root, activate the project environment and launch:

```powershell
.\.venv\Scripts\Activate.ps1
python .\DesktopApps\engineering_lab.py
```

If the environment has not been prepared, install the pinned Python requirements first:

```powershell
python -m pip install -r requirements.txt
```

Then install and verify the Qt bindings required by the desktop entry point if they are not already present. External SPICE and OCR integrations should be configured only when you intend to use the corresponding modules.

**Environment note:** the committed requirements file is the dependency baseline, but the desktop entry point also imports PySide6 components that are not listed there. A fully reproducible one-command setup is therefore still a project task.

## Verification and limitations

Before treating a build as a release, verify the following on the target Windows environment:

- The application starts from a clean environment and all navigation destinations load.
- Circuit inputs, solver results and component validation behave correctly.
- Schematic rendering and simulator interactions are checked against known reference circuits.
- Bode and signal plots are checked against analytical reference cases.
- Symbolic expressions and KaTeX output render correctly.
- External SPICE and OCR tools report missing dependencies clearly and do not silently imply successful analysis.
- Exported files open correctly and are saved to the expected output location.
- Long-running operations can be stopped safely and do not leave stale processes.

Experimental OCR integrations may be slow or inaccurate. SPICE-related examples require their relevant external runtime. The GitHub Actions workflow in `.github/workflows/checks.yml` now compiles the current Python modules and runs the known-answer MNA cases maintained in `Core/mna_solver.py`. This is a narrow solver/syntax check, not a full desktop acceptance suite. Run the same checks locally with:

```powershell
python -m compileall -q Core Circuits Simulator Fundamentals DesktopApps
python Core/mna_solver.py
```



## Development direction

EngineeringLab is intended to grow into a coherent engineering environment rather than a loose collection of scripts. Development should preserve clear boundaries between:

1. engineering calculations and solver logic;
2. simulation models and component definitions;
3. desktop presentation and interaction;
4. plots, schematics and mathematical rendering;
5. optional external tools and integrations.

New functionality should include known-answer tests, documented assumptions, units, error handling and a reproducible manual acceptance procedure. Numerical correctness takes priority over visual polish.

## Repository status

- **Implemented:** application shell, several interactive engineering workspaces, solver and rendering modules are present in source.
- **Experimental / integration-dependent:** selected SPICE, OCR and document-processing workflows.
- **Not established by this README:** full test coverage, clean-machine installation, signed Windows packaging, complete offline validation or production readiness.

## Licensing

There is currently no `LICENSE` file at the repository root. Until the project owner adds an explicit license, do not assume that the source is licensed for redistribution, modification or commercial reuse.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and verification expectations, and [SECURITY.md](SECURITY.md) for security reporting guidance.
