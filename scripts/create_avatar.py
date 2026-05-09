from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "siliconflow_ocr" / "assets"
ASSETS.mkdir(exist_ok=True)

size = 256
image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)

draw.rounded_rectangle((12, 12, 244, 244), radius=52, fill="#141a22")
draw.rounded_rectangle((28, 28, 228, 228), radius=42, outline="#2dd4bf", width=6)
draw.rounded_rectangle((58, 64, 198, 184), radius=24, fill="#f8fafc")
draw.line((76, 86, 180, 86), fill="#2dd4bf", width=8)
draw.line((76, 162, 180, 162), fill="#2dd4bf", width=8)

try:
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 48)
except OSError:
    font = ImageFont.load_default()

text = "OCR"
bbox = draw.textbbox((0, 0), text, font=font)
text_width = bbox[2] - bbox[0]
draw.text(((size - text_width) / 2, 103), text, fill="#141a22", font=font)

for x in (78, 128, 178):
    draw.ellipse((x - 9, 198, x + 9, 216), fill="#2dd4bf")
draw.line((78, 198, 128, 178, 178, 198), fill="#2dd4bf", width=7)

output = ASSETS / "ocr_avatar.png"
image.save(output)
print(output)
