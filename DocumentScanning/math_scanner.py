
from pathlib import Path
from tkinter import Tk, filedialog

from paddleocr import PaddleOCRVL

# EngineeringLab directories
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "DocumentScanning"

OUTPUT.mkdir(parents=True, exist_ok=True)

# Select a document
root = Tk()
root.withdraw()

filename = filedialog.askopenfilename(
    title="Select mathematical document",
    filetypes=[
        ("Documents", "*.png *.jpg *.jpeg *.pdf"),
        ("All files", "*.*")
    ]
)

root.destroy()

if not filename:
    raise SystemExit("No document selected.")

source = Path(filename)

DESTINATION = OUTPUT / source.stem
DESTINATION.mkdir(parents=True, exist_ok=True)

print("Loading mathematical recognition model...")

# Initialize local AI model
pipeline = PaddleOCRVL(device="cpu")

print("Recognizing text and mathematical equations...")

# Analyze document
results = pipeline.predict(str(source))

for result in results:

    # Structured recognition data
    result.save_to_json(
        save_path=str(DESTINATION)
    )

    # Text and LaTeX equations
    result.save_to_markdown(
        save_path=str(DESTINATION)
    )

    # Editable Microsoft Word document
    result.save_to_word(
        save_path=str(DESTINATION)
    )

print("\nRECONSTRUCTION COMPLETE")
print("Results saved to:", DESTINATION)
