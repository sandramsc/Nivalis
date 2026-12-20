"""Render Nivalis's envelope and individual antique stationery letters."""
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT_DIR = Path(__file__).resolve().parent / "fonts"
INK = "#433020"
LETTER_SIZE = (1024, 1024)


def font(name, size):
    return ImageFont.truetype(str(FONT_DIR / name), size)


def png(image):
    stream = BytesIO()
    image.save(stream, format="PNG")
    stream.seek(0)
    return stream


def envelope():
    with Image.open(ASSETS / "envelope.png") as original:
        return png(original.convert("RGB").resize(LETTER_SIZE, Image.Resampling.LANCZOS))


def wrap(draw, text, f, width):
    lines = []
    line = ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=f) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def letter_card(body):
    with Image.open(ASSETS / "letter-template.png") as template:
        image = template.convert("RGB").resize(LETTER_SIZE, Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(image)
    # Coordinates measured on the square antique stationery.
    left, top, right, bottom = 315, 365, 900, 730
    for size in range(29, 13, -1):
        f = font("DejaVuSerif.ttf", size)
        line_height = round(size * 1.36)
        gap = round(size * 0.8)
        paragraphs = [
            wrap(draw, p, f, right - left)
            for p in body.split("\n\n")
            if p.strip()
        ]
        lines = [line for p in paragraphs for line in p]
        height = len(lines) * line_height + max(0, len(paragraphs) - 1) * gap
        if height <= bottom - top and all(
            draw.textlength(line, font=f) <= right - left for line in lines
        ):
            break
    else:
        raise ValueError("Letter text is too long to fit the stationery.")

    y = top
    for paragraph in paragraphs:
        for line in paragraph:
            draw.text((left, y), line, font=f, fill=INK, anchor="lt")
            y += line_height
        y += gap
    return png(image)
