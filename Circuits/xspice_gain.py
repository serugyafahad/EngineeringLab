from math import isclose
from pathlib import Path

import schemdraw
import schemdraw.elements as elm
from PySpice.Spice.Netlist import Circuit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Circuits"
OUTPUT.mkdir(parents=True, exist_ok=True)

circuit = Circuit("XSPICE Analog Gain")
circuit.V("input", "vin", circuit.gnd, 1)
circuit.R("load", "vout", circuit.gnd, 10_000)
circuit.model("gain_model", "gain", gain=2)
circuit.A("gain", "vin", "vout", "gain_model")

simulator = circuit.simulator(
    temperature=25,
    nominal_temperature=25
)
analysis = simulator.operating_point()

input_voltage = float(analysis.nodes["vin"][0])
output_voltage = float(analysis.nodes["vout"][0])
expected_output = 2 * input_voltage
if not isclose(output_voltage, expected_output, rel_tol=1e-6):
    raise RuntimeError(
        f"XSPICE gain output was {output_voltage:.6g} V; "
        f"expected {expected_output:.6g} V"
    )

results = (
    "XSPICE analog gain code-model example\n"
    f"Input voltage: {input_voltage:.3f} V\n"
    f"Gain: 2\n"
    f"Output voltage: {output_voltage:.3f} V\n"
)

(OUTPUT / "XSPICE_Gain.cir").write_text(
    str(circuit) + "\n.end\n",
    encoding="utf-8"
)
(OUTPUT / "XSPICE_Gain.txt").write_text(results, encoding="utf-8")

with schemdraw.Drawing(show=False) as drawing:
    drawing.config(unit=3, fontsize=12, lw=1.6, font="Arial")

    drawing.add(
        elm.Label(
            "XSPICE ANALOG GAIN",
            fontsize=16,
            color="#24476B"
        ).at((4, 5.2))
    )
    source = drawing.add(elm.SourceV().at((0, 0)).up())
    drawing.add(elm.Label("Vin = 1 V").at((-1.6, 1.5)))
    gain = drawing.add(
        elm.Rect(
            corner1=(-1.5, -1),
            corner2=(1.5, 1),
            fill="#EAF2F8",
            color="#24476B",
            lw=1.8
        ).at((4, 3))
    )
    drawing.add(elm.Label("A1", fontsize=14).at((4, 3.55)))
    drawing.add(elm.Label("XSPICE gain").at((4, 3)))
    drawing.add(elm.Label("Gain = 2").at((4, 2.45)))
    drawing.add(elm.Line().at(source.end).to((2.5, 3)))
    drawing.add(elm.Ground().at(source.start))

    output_wire = drawing.add(elm.Line().at((5.5, 3)).right().length(2))
    output_node = drawing.add(elm.Dot().at(output_wire.end))
    output_label = drawing.add(
        elm.Line().at(output_node.center).right().length(1.2)
    )
    drawing.add(
        elm.Dot(open=True)
        .at(output_label.end)
        .label("Vout = 2 V", loc="right")
    )

    load = drawing.add(
        elm.Resistor()
        .at(output_node.center)
        .down()
    )
    drawing.add(elm.Label("10 kΩ").at((8.4, 1.5)))
    drawing.add(elm.Ground().at(load.end))
    drawing.save(str(OUTPUT / "XSPICE_Gain.png"))
    drawing.save(str(OUTPUT / "XSPICE_Gain.svg"))

print(results, end="")
print("Files saved to:", OUTPUT)
