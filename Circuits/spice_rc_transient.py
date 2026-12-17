
from pathlib import Path
import os
import subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "Circuits"
OUTPUT.mkdir(parents=True, exist_ok=True)

# Run SPICE directly. This avoids the PySpice 1.5 RAW-file parser,
# which is incompatible with the Ngspice 47 output format.
work_dir = Path(r"C:\Temp")
work_dir.mkdir(parents=True, exist_ok=True)
netlist_path = work_dir / "rc_transient.cir"
csv_path = work_dir / "rc_transient.csv"

netlist = """RC Transient Analysis
V1 vin 0 DC 0 PULSE(0 5 0 1u 1u 1 2)
R1 vin vout 1000
C1 vout 0 100u
.options TEMP=25 TNOM=25
.control
tran 100us 500ms
wrdata C:/Temp/rc_transient.csv v(vin) v(vout) i(V1)
quit
.endc
.end
"""
netlist_path.write_text(netlist, encoding="ascii")

environment = os.environ.copy()
environment["SPICE_LIB_DIR"] = r"C:\Spice64\share\ngspice"

result = subprocess.run(
    [r"C:\Spice64\bin\ngspice_con.exe", "-b", str(netlist_path)],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    env=environment,
    timeout=120
)

if result.returncode != 0 or not csv_path.exists():
    raise RuntimeError(
        "Ngspice failed to produce simulation data.\n"
        f"{result.stdout}\n{result.stderr}"
    )

simulation = np.loadtxt(csv_path)
if simulation.ndim == 1:
    simulation = simulation.reshape(1, -1)
if simulation.shape[1] < 6:
    raise RuntimeError(
        f"Unexpected Ngspice CSV format: expected at least 6 columns, "
        f"received {simulation.shape[1]}"
    )

t = simulation[:, 0]
Vin = simulation[:, 1]
Vc = simulation[:, 3]
Ic = -simulation[:, 5] * 1000

# Plot styling
sns.set_theme(style="whitegrid")
plt.rcParams["font.family"] = "Arial"

fig, ax = plt.subplots(
    2, 1,
    figsize=(10, 7),
    sharex=True,
    layout="constrained"
)

ax[0].plot(t, Vin, "--",
           color="gray", linewidth=1,
           label="Input voltage")

ax[0].plot(t, Vc,
           color="blue", linewidth=1.2,
           label="Capacitor voltage")

ax[0].set_ylabel("Voltage (V)")
ax[0].legend()

ax[1].plot(t, Ic,
           color="red", linewidth=1.2,
           label="Capacitor current")

ax[1].set_ylabel("Current (mA)")
ax[1].set_xlabel("Time (s)")
ax[1].legend()

fig.suptitle("SPICE RC Transient Analysis")

# Export graphs
for ext in ["png", "svg", "pdf"]:
    fig.savefig(
        OUTPUT / f"SPICE_RC_Transient.{ext}",
        dpi=300
    )

# Export simulation data
data = pd.DataFrame({
    "Time (s)": t,
    "Input Voltage (V)": Vin,
    "Capacitor Voltage (V)": Vc,
    "Current (mA)": Ic
})

data.to_csv(
    OUTPUT / "SPICE_RC_Data.csv",
    index=False
)

print("Simulation successful")
print("Files saved to:", OUTPUT)

if os.environ.get("MPLBACKEND", "").lower() != "agg":
    plt.show()
