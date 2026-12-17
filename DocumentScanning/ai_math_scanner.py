
import base64
import json
import urllib.request
import urllib.error
import time

from pathlib import Path
from tkinter import Tk, filedialog

# =====================================
# ENGINEERINGLAB CONFIGURATION
# =====================================

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "Outputs" / "DocumentScanning"
OUTPUT.mkdir(parents=True, exist_ok=True)

MODEL = "qwen3-vl:2b"
API = "http://127.0.0.1:11434/api/chat"

# =====================================
# SELECT IMAGE
# =====================================

root = Tk()
root.withdraw()

filename = filedialog.askopenfilename(
    title="Select handwritten engineering notes",
    filetypes=[
        ("Images", "*.png *.jpg *.jpeg"),
        ("All files", "*.*")
    ]
)

root.destroy()

if not filename:
    raise SystemExit("No image selected.")

source = Path(filename)

# =====================================
# PREPARE IMAGE
# =====================================

image_data = base64.b64encode(
    source.read_bytes()
).decode("utf-8")

# =====================================
# AI INSTRUCTIONS
# =====================================

prompt = r"""
You are a mathematical document transcription assistant.

Accurately reconstruct the supplied handwritten
engineering document.

Requirements:

1. Preserve the original heading and numbering.
2. Transcribe all readable sentences.
3. Preserve every mathematical expression.
4. Use Markdown for document structure.
5. Use LaTeX for mathematical equations.
6. Use \frac{}{} for stacked fractions.
7. Preserve subscripts and superscripts.
8. Preserve summations and integrals.
9. Use $$ delimiters for displayed equations.
10. Do not solve any questions.
11. Do not invent missing information.
12. Mark unreadable content as [UNCLEAR].

Return only the reconstructed document.
"""

# =====================================
# CONNECT TO OLLAMA
# =====================================

payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "user",
            "content": prompt,
            "images": [image_data]
        }
    ],
    "stream": True,
    "keep_alive": 0,
    "options": {
        "temperature": 0.1,
        "num_ctx": 4096,
        "num_predict": 2048,
        "num_thread": 4
    }
}

request = urllib.request.Request(
    API,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"}
)

print("=" * 60)
print("ENGINEERINGLAB AI DOCUMENT SCANNER")
print("=" * 60)

print("Model:", MODEL)
print("Image:", source.name)
print("\nReconstructing document...\n")

start = time.time()
result = ""

try:
    with urllib.request.urlopen(
        request, timeout=900
    ) as response:

        for line in response:
            chunk = json.loads(line)

            if "error" in chunk:
                raise RuntimeError(chunk["error"])

            text = chunk.get(
                "message", {}
            ).get("content", "")

            print(text, end="", flush=True)
            result += text

except (urllib.error.URLError, RuntimeError) as error:
    raise SystemExit(
        f"\nRecognition failed: {error}"
    )

if not result.strip():
    raise SystemExit("No transcription returned.")

# =====================================
# AUTOMATIC FILE EXPORT
# =====================================

destination = OUTPUT / source.stem
destination.mkdir(parents=True, exist_ok=True)

markdown_file = destination / "Reconstructed.md"

markdown_file.write_text(
    result, encoding="utf-8"
)

(destination / "Reconstructed.txt").write_text(
    result, encoding="utf-8"
)

elapsed = time.time() - start

print("\n\n" + "=" * 60)
print("RECONSTRUCTION COMPLETE")
print("Processing time:", round(elapsed, 2), "seconds")
print("Output:", destination)
print("=" * 60)
