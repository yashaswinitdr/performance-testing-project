"""Render the Locust final summary as a terminal-style PNG screenshot."""

from PIL import Image, ImageDraw, ImageFont

SRC = "results/final_summary_trimmed.txt"
OUT = "results/performance_test_screenshot.png"

with open(SRC, "r", encoding="utf-8") as f:
    lines = [ln.rstrip("\n") for ln in f.readlines()]

header = [
    "$ locust -f locustfile.py --headless -u 10 -r 2 -t 5m --csv=results/demoblaze --html=results/report.html",
    "Target: https://api.demoblaze.com   |   10 users, spawn rate 2/s, duration 5m",
    "",
]
lines = header + lines

font_size = 16
try:
    font = ImageFont.truetype("C:\\Windows\\Fonts\\consola.ttf", font_size)
except Exception:
    font = ImageFont.load_default()

pad = 24
line_height = font_size + 6
max_width = max(font.getlength(ln) for ln in lines) if lines else 800
width = int(max_width) + pad * 2
height = line_height * len(lines) + pad * 2

bg = (18, 18, 20)
fg_default = (220, 220, 220)
fg_green = (120, 220, 140)
fg_yellow = (230, 200, 100)
fg_red = (235, 110, 110)
fg_cyan = (110, 200, 230)

img = Image.new("RGB", (width, height), bg)
draw = ImageDraw.Draw(img)

y = pad
for ln in lines:
    color = fg_default
    if ln.startswith("$"):
        color = fg_cyan
    elif ln.startswith("Target:"):
        color = fg_cyan
    elif "Aggregated" in ln:
        color = fg_yellow
    elif "Error report" in ln or "unexpected status" in ln:
        color = fg_red
    elif ln.startswith("Response time percentiles"):
        color = fg_green
    draw.text((pad, y), ln, font=font, fill=color)
    y += line_height

img.save(OUT)
print(f"Saved {OUT} ({width}x{height})")
