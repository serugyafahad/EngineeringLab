
from pathlib import Path
import schemdraw
import schemdraw.elements as elm

# Automatic output directory
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Circuits"
OUTPUT.mkdir(parents=True, exist_ok=True)

with schemdraw.Drawing() as d:

    d.config(
        unit=3,
        fontsize=14,
        lw=1.5,
        font="Arial"
    )

    op = d.add(elm.Opamp())

    # Non-inverting terminal
    d.add(elm.Line().at(op.in2).left().length(0.5))
    d.add(elm.Ground())

    # Inverting terminal
    d.add(elm.Line().at(op.in1).left().length(1))
    junction = d.add(elm.Dot())

    # Input resistor
    d.add(
        elm.Resistor()
        .left()
        .label("10 kΩ")
    )

    d.add(elm.Dot(open=True).label("Vin", loc="left"))

    # Output terminal
    d.add(elm.Line().at(op.out).right().length(1))
    out = d.add(elm.Dot())
    d.add(elm.Line().right().length(0.8))
    d.add(elm.Dot(open=True).label("Vout", loc="right"))

    # Feedback resistor
    d.add(elm.Line().at(junction.center).up().length(2))
    d.add(
        elm.Resistor()
        .right()
        .tox(out.center)
        .label("100 kΩ")
    )
    d.add(elm.Line().toy(out.center))

    # Automatically save the circuit
    d.save(str(OUTPUT / "Inverting_Opamp.svg"))
    d.save(str(OUTPUT / "Inverting_Opamp.png"))

print("Circuit saved to:", OUTPUT)
