from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
SAMPLES.mkdir(exist_ok=True)


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype("DejaVuSans.ttf", size)


image = Image.new("RGB", (1200, 760), "#fbfbf7")
draw = ImageDraw.Draw(image)

draw.rectangle((0, 0, 1200, 760), outline="#1f2933", width=6)
draw.text((56, 42), "SiliconFlow OCR Test", fill="#111827", font=font(54))
draw.text((58, 130), "Song: Spring River", fill="#111827", font=font(38))
draw.text((58, 184), "Key: C Major    Time: 4/4    Tempo: 92 BPM", fill="#111827", font=font(34))
draw.text((58, 250), "Lyrics: Flowing light over quiet water", fill="#111827", font=font(34))

staff_top = 360
for i in range(5):
    y = staff_top + i * 32
    draw.line((80, y, 1120, y), fill="#111827", width=3)

notes = [
    (210, staff_top + 96, "C"),
    (330, staff_top + 80, "D"),
    (450, staff_top + 64, "E"),
    (570, staff_top + 48, "F"),
    (690, staff_top + 64, "E"),
    (810, staff_top + 80, "D"),
    (930, staff_top + 96, "C"),
]

for x, y, label in notes:
    draw.ellipse((x - 22, y - 15, x + 22, y + 15), fill="#111827")
    draw.line((x + 22, y, x + 22, y - 110), fill="#111827", width=5)
    draw.text((x - 13, staff_top + 178), label, fill="#111827", font=font(28))

draw.text((82, staff_top + 220), "Expected text: SiliconFlow OCR Test / Spring River / C Major / 4/4 / 92 BPM", fill="#374151", font=font(26))

image.save(SAMPLES / "test_ocr.png")
print(SAMPLES / "test_ocr.png")
