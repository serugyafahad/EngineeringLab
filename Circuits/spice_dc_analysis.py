
from pathlib import Path
from PySpice.Spice.Netlist import Circuit

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Circuits"
OUTPUT.mkdir(parents=True, exist_ok=True)

# Create circuit
circuit = Circuit("DC Voltage Divider")

# Define components and connections
circuit.V("1", "vin", circuit.gnd, 12)
circuit.R("1", "vin", "vout", 2000)
circuit.R("2", "vout", circuit.gnd, 4000)

# Create simulation engine
simulator = circuit.simulator(
    temperature=25,
    nominal_temperature=25
)

# DC operating point analysis
analysis = simulator.operating_point()

Vin = float(analysis.nodes["vin"][0])
Vout = float(analysis.nodes["vout"][0])
I = -float(analysis.branches["v1"][0])

results = (
    f"Input voltage: {Vin:.3f} V\n"
    f"Output voltage: {Vout:.3f} V\n"
    f"Circuit current: {I*1000:.3f} mA\n"
)

print(circuit)
print(results)

# Automatically save results
(OUTPUT / "DC_Analysis.txt").write_text(
    results, encoding="utf-8"
)

(OUTPUT / "Voltage_Divider.cir").write_text(
    str(circuit) + "\n.end\n",
    encoding="utf-8"
)

print("Results saved to:", OUTPUT)
