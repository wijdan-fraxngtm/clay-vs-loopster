"""Draws og-image.png (1200x630) in the site brand colours. Needs Pillow: pip install pillow"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
NAME, INITIALS = "Wijdan Timoor", "WT"
BG, INK, MUTED, ACCENT, LINE = "#FAFAF7", "#111111", "#6B7280", "#0F766E", "#E5E7EB"


def font(size, bold=False):
    for f in (["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]):
        for d in ("C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(d + f, size)
            except OSError:
                pass
    sys.exit("No usable font found")


img = Image.new("RGB", (1200, 630), BG)
d = ImageDraw.Draw(img)
d.rectangle([0, 0, 14, 630], fill=ACCENT)

# Monogram and name
d.ellipse([90, 80, 170, 160], fill=ACCENT)
d.text((130, 120), INITIALS, font=font(32, True), fill="#FFFFFF", anchor="mm")
d.text((192, 104), NAME, font=font(30, True), fill=INK, anchor="lm")
d.text((192, 140), "GTM Engineering", font=font(24), fill=MUTED, anchor="lm")

# Title
d.text((90, 290), "Your Clay vs Loopster", font=font(76, True), fill=INK, anchor="ls")
d.text((90, 385), "report", font=font(76, True), fill=ACCENT, anchor="ls")

# Footer line
d.line([90, 490, 1110, 490], fill=LINE, width=2)
d.text((90, 535), "A short comparison for your situation", font=font(28), fill=MUTED, anchor="lm")
d.text((1110, 535), "Independent comparison", font=font(22), fill=MUTED, anchor="rm")

img.save(ROOT / "og-image.png", optimize=True)
print("wrote og-image.png")
