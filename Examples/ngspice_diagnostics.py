
import ctypes
import platform
import sys
from pathlib import Path

print("Python:", sys.version)
print("Architecture:", platform.architecture())

folder = Path("C:/NgspiceModels")

models = [
    "analog.cm",
    "digital.cm",
    "spice2poly.cm",
    "xtradev.cm",
    "xtraevt.cm",
    "table.cm"
]

print("\nNGSPICE MODEL DIAGNOSTICS")
print("=" * 60)

for model in models:
    path = folder / model

    print(f"\nTesting: {model}")

    if not path.exists():
        print("ERROR: File does not exist")
        continue

    print("File exists:", path.stat().st_size, "bytes")

    try:
        library = ctypes.WinDLL(str(path))
        print("SUCCESS: Windows loaded the library")

    except OSError as error:
        print("FAILED:", error)
        print("Windows error code:",
              getattr(error, "winerror", None))

print("\nDiagnostics complete.")
