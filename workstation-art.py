"""Render EmanueleF desktop and installer artwork plus the Classic background."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

SOURCE = Path(__file__).parent / "design" / "lamellen.jpg"
MINT = "#a9f2d7"
GRAPHITE = "#171e20"


def scenery(size):
    with Image.open(SOURCE) as source:
        return ImageOps.fit(source.convert("RGB"), size, Image.Resampling.LANCZOS)


def emblem(size):
    mark = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(mark)
    draw.rounded_rectangle((4, 4, 251, 251), radius=62, fill=GRAPHITE)
    draw.polygon([(78, 64), (207, 64), (189, 91), (104, 91),
                  (93, 124), (168, 124), (150, 151), (85, 151),
                  (67, 206), (34, 206)], fill=MINT)
    return mark.resize((size, size), Image.Resampling.LANCZOS)


def signature(canvas, x, y, height):
    # Keep the wordmark legible over the polished edges at different crop ratios.
    fade = Image.new("L", (canvas.width, 1))
    fade.putdata([round(180 * max(0, min(1, (0.57 - i / canvas.width) / .20)))
                  for i in range(canvas.width)])
    canvas.paste("#10191d", (0, 0, *canvas.size), fade.resize(canvas.size))
    mark = emblem(height)
    canvas.paste(mark, (x, y), mark)
    face = ImageFont.truetype("DejaVuSans.ttf", round(height * .76))
    ImageDraw.Draw(canvas).text((x + round(height * 1.24), y + height // 2),
                                "EmanueleF", font=face, anchor="lm", fill="#edf6f1")


if sys.argv[1] == "--classic":
    output = Path(sys.argv[2])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(scenery((1024, 768)).tobytes("raw", "BGRX"))
elif sys.argv[1] == "--boot":
    theme = Path(sys.argv[2])
    logo = Image.new("RGBA", (540, 104))
    mark = emblem(96)
    logo.paste(mark, (0, 4), mark)
    face = ImageFont.truetype("DejaVuSans.ttf", 75)
    ImageDraw.Draw(logo).text((116, 52), "EmanueleF", font=face,
                              anchor="lm", fill="#edf6f1")
    logo.save(theme / "logo.png")
    for name in ("frill", "glow"):
        Image.new("RGBA", (16, 16)).save(theme / f"{name}.png")
else:
    output, branding = map(Path, sys.argv[1:])
    output.parent.mkdir(parents=True, exist_ok=True)
    branding.mkdir(parents=True, exist_ok=True)
    wallpaper = scenery((1920, 1080))
    signature(wallpaper, 380, 506, 64)
    wallpaper.save(output)
    emblem(128).save(branding / "fanizzae-icon.png")
    welcome = scenery((934, 560))
    signature(welcome, 76, 254, 53)
    welcome.resize((467, 280), Image.Resampling.LANCZOS).save(branding / "fanizzae-welcome.png")
