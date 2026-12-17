from pathlib import Path
from tkinter import Tk, filedialog
from PIL import Image, ImageDraw, ImageFont
import pytesseract
import textwrap

# -----------------------------
# Paths
# -----------------------------
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "DocumentScanning"
OUTPUT.mkdir(parents=True, exist_ok=True)

tesseract_exe = Path(__file__).resolve().parent / "tools" / "Tesseract-OCR" / "tesseract.exe"
if tesseract_exe.is_file():
    pytesseract.pytesseract.tesseract_cmd = str(tesseract_exe)

# -----------------------------
# Select image
# -----------------------------
root = Tk()
root.withdraw()

filename = filedialog.askopenfilename(
    title="Select scanned note image",
    filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.tif")]
)

root.destroy()

if not filename:
    raise SystemExit("No image selected.")

image_path = Path(filename)

# -----------------------------
# OCR
# -----------------------------
image = Image.open(image_path)
ocr_text = pytesseract.image_to_string(image)

if not ocr_text.strip():
    raise SystemExit("No text detected.")

# Save raw OCR text
(OUTPUT / f"{image_path.stem}_ocr.txt").write_text(ocr_text, encoding="utf-8")

# -----------------------------
# Reconstruct clean page
# -----------------------------
page_width = 1654   # A4-ish at decent resolution
page_height = 2339
margin = 100
line_spacing = 18

clean_page = Image.new("RGB", (page_width, page_height), "white")
draw = ImageDraw.Draw(clean_page)

# Choose font
# Change font if you want another style
try:
    title_font = ImageFont.truetype("arialbd.ttf", 40)
    body_font = ImageFont.truetype("arial.ttf", 28)
except:
    title_font = ImageFont.load_default()
    body_font = ImageFont.load_default()

# Title
title = "Reconstructed Notes"
draw.text((margin, 60), title, fill="black", font=title_font)

# Clean text lines
y = 140
max_width_chars = 85

lines = []
for paragraph in ocr_text.splitlines():
    paragraph = paragraph.strip()
    if not paragraph:
        lines.append("")
        continue
    wrapped = textwrap.wrap(paragraph, width=max_width_chars)
    lines.extend(wrapped)

for line in lines:
    draw.text((margin, y), line, fill="black", font=body_font)
    y += 40 if line else 25

    if y > page_height - 100:
        break

# Save outputs
png_out = OUTPUT / f"{image_path.stem}_reconstructed.png"
pdf_out = OUTPUT / f"{image_path.stem}_reconstructed.pdf"

clean_page.save(png_out)
clean_page.save(pdf_out, "PDF", resolution=300.0)

print("Reconstruction complete")
print("Saved OCR text to:", OUTPUT / f"{image_path.stem}_ocr.txt")
print("Saved clean page PNG to:", png_out)
print("Saved clean page PDF to:", pdf_out)