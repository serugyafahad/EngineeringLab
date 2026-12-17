
from pathlib import Path
import cv2
import numpy as np
import matplotlib.pyplot as plt

from tkinter import Tk, filedialog

# Automatic output directory
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "ImageProcessing"
OUTPUT.mkdir(parents=True, exist_ok=True)

# Open image selection dialog
root = Tk()
root.withdraw()

filename = filedialog.askopenfilename(
    title="Select an image to scan",
    filetypes=[
        ("Image files", "*.png *.jpg *.jpeg *.bmp *.tif")
    ]
)

root.destroy()

if not filename:
    raise SystemExit("No image selected.")

# Load image
image = cv2.imread(filename)

if image is None:
    raise SystemExit("Unable to open image.")

# Convert to grayscale
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# Reduce image noise
blur = cv2.GaussianBlur(gray, (5, 5), 0)

# Adaptive thresholding
binary = cv2.adaptiveThreshold(
    blur, 255,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
    cv2.THRESH_BINARY,
    11, 2
)

# Edge detection
edges = cv2.Canny(blur, 50, 150)

# Contour detection
contours, _ = cv2.findContours(
    edges.copy(),
    cv2.RETR_EXTERNAL,
    cv2.CHAIN_APPROX_SIMPLE
)

detected = image.copy()

cv2.drawContours(
    detected, contours, -1,
    (0, 255, 0), 2
)

# Display results
images = [
    ("Original", cv2.cvtColor(image, cv2.COLOR_BGR2RGB)),
    ("Grayscale", gray),
    ("Noise Reduction", blur),
    ("Binary Scan", binary),
    ("Edge Detection", edges),
    ("Detected Contours",
     cv2.cvtColor(detected, cv2.COLOR_BGR2RGB))
]

fig, axes = plt.subplots(
    2, 3,
    figsize=(14, 9)
)

for ax, (title, img) in zip(axes.flat, images):
    ax.imshow(img, cmap="gray")
    ax.set_title(title)
    ax.axis("off")

fig.suptitle("EngineeringLab Image Scanner")
fig.tight_layout()

# Automatically save processed images
name = Path(filename).stem

processed = {
    "Grayscale": gray,
    "Noise_Reduction": blur,
    "Binary": binary,
    "Edges": edges,
    "Contours": detected
}

for label, img in processed.items():
    cv2.imwrite(
        str(OUTPUT / f"{name}_{label}.png"),
        img
    )

# Save comparison plots
for ext in ["png", "svg", "pdf"]:
    fig.savefig(
        OUTPUT / f"{name}_Scan_Results.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

print("Scanning complete")
print("Contours detected:", len(contours))
print("Results saved to:", OUTPUT)

plt.show()
