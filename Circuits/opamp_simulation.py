
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Circuits"
OUTPUT.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")
plt.rcParams["font.family"] = "Arial"

# Circuit parameters
Rin = 10e3
Rf = 100e3
Av = -Rf / Rin

# Input signal
f = 50
t = np.linspace(0, 0.06, 2000)

Vin = 0.5 * np.sin(2*np.pi*f*t)
Vout = Av * Vin

fig, ax = plt.subplots(
    figsize=(11, 5),
    layout="constrained"
)

ax.plot(t, Vin, color="red",
        linestyle="--", linewidth=1.2,
        label="Input voltage")

ax.plot(t, Vout, color="blue",
        linewidth=1.3,
        label="Output voltage")

ax.axhline(0, color="black", linewidth=0.6)

ax.set_title("Inverting Operational Amplifier")
ax.set_xlabel("Time (s)")
ax.set_ylabel("Voltage (V)")
ax.legend()

# Automatic export
for extension in ["png", "svg", "pdf"]:
    fig.savefig(
        OUTPUT / f"Opamp_Response.{extension}",
        dpi=300,
        bbox_inches="tight"
    )

print("Voltage gain:", Av)
print("Plots saved to:", OUTPUT)

plt.show()
