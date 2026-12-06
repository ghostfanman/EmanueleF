"""Render the EmanueleF artwork: desktop, login, installer, GRUB and Plymouth.

The Classic edition keeps its lamella background (--classic).
"""
from pathlib import Path
import math
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).parent
LAMELLEN = HERE / "design" / "lamellen.jpg"
CORE = HERE / "design" / "ki-kern.jpg"
WORDMARK = HERE / "design" / "fonts" / "Orbitron-Bold.ttf"

NIGHT = (7, 10, 20)
DEEP = (12, 18, 36)
CYAN = (63, 224, 255)
VIOLET = (140, 108, 255)
TEXT = (230, 236, 255)
MUTED = (139, 151, 189)


def fit(path, size):
    with Image.open(path) as source:
        return ImageOps.fit(source.convert("RGB"), size, Image.Resampling.LANCZOS)


def gradient(size, start, end, angle=45):
    """Linear gradient from start to end colour; angle in degrees."""
    w, h = size
    ramp = Image.linear_gradient("L").rotate(-angle - 90, expand=True)
    ramp = ImageOps.fit(ramp, size, Image.Resampling.BICUBIC)
    return Image.composite(Image.new("RGB", size, end), Image.new("RGB", size, start), ramp)


def font(size, wordmark=False):
    if wordmark:
        return ImageFont.truetype(str(WORDMARK), size)
    return ImageFont.truetype("DejaVuSans.ttf", size)


def emblem(size):
    """Glass tile with a neural E. Drawn at 4x and reduced for clean edges."""
    S = 1024
    out = Image.new("RGBA", (S, S))
    pad = 60
    box = (pad, pad, S - pad, S - pad)
    radius = 250

    shadow = Image.new("L", (S, S))
    ImageDraw.Draw(shadow).rounded_rectangle((pad + 20, pad + 50, S - pad - 20, S - pad + 30),
                                             radius=radius, fill=200)
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    out.paste((0, 0, 0, 255), (0, 0), shadow)

    body = Image.new("L", (S, S))
    ImageDraw.Draw(body).rounded_rectangle(box, radius=radius, fill=255)
    fill = gradient((S, S), (24, 32, 66), (6, 8, 18), angle=90)
    out.paste(fill, (0, 0), body)

    # Gradient rim, brighter towards the top left like a lit glass edge.
    inner = Image.new("L", (S, S))
    ImageDraw.Draw(inner).rounded_rectangle((pad + 14, pad + 14, S - pad - 14, S - pad - 14),
                                            radius=radius - 14, fill=255)
    rim = ImageChops.subtract(body, inner)
    out.paste(gradient((S, S), CYAN, VIOLET, angle=45), (0, 0), rim)

    # Soft gloss on the upper half.
    gloss = Image.new("L", (S, S))
    ImageDraw.Draw(gloss).ellipse((-S * .25, -S * .78, S * 1.25, S * .46), fill=46)
    gloss = ImageChops.multiply(gloss.filter(ImageFilter.GaussianBlur(30)), inner)
    out.paste((255, 255, 255), (0, 0), gloss)

    # Neural E: a spine, three bars, glowing nodes and faint synapses.
    glyph = Image.new("L", (S, S))
    g = ImageDraw.Draw(glyph)
    x0, w = 330, 64
    ys = (316, 512, 708)
    ends = (720, 640, 720)
    g.rounded_rectangle((x0 - w // 2, ys[0] - w // 2, x0 + w // 2, ys[2] + w // 2), radius=w // 2, fill=255)
    for y, x1 in zip(ys, ends):
        g.rounded_rectangle((x0 - w // 2, y - w // 2, x1, y + w // 2), radius=w // 2, fill=255)
    links = Image.new("L", (S, S))
    l = ImageDraw.Draw(links)
    nodes = [(x1, y) for x1, y in zip(ends, ys)]
    l.line([nodes[0], nodes[1], nodes[2]], fill=150, width=10, joint="curve")
    l.line([(nodes[1][0], nodes[1][1]), (800, 512)], fill=150, width=10)
    nodes.append((800, 512))

    colour = gradient((S, S), CYAN, VIOLET, angle=35)
    halo = glyph.filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * .85)
    out.paste(colour, (0, 0), halo)
    out.paste(colour, (0, 0), links)
    out.paste(colour, (0, 0), glyph)
    shine = Image.new("L", (S, S))
    ImageDraw.Draw(shine).rectangle((0, 0, S, 470), fill=70)
    out.paste((255, 255, 255), (0, 0), ImageChops.multiply(shine.filter(ImageFilter.GaussianBlur(40)), glyph))
    for i, (x, y) in enumerate(nodes):
        r = 46 if i < 3 else 34
        glow = Image.new("L", (S, S))
        ImageDraw.Draw(glow).ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=210)
        out.paste(CYAN if i != 1 else VIOLET, (0, 0), glow.filter(ImageFilter.GaussianBlur(22)))
        d = ImageDraw.Draw(out)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*TEXT, 255))
        d.ellipse((x - r * .45, y - r * .45, x + r * .45, y + r * .45), fill=(255, 255, 255, 255))
    return out.resize((size, size), Image.Resampling.LANCZOS)


def wordmark(height, subtitle=None, colour=TEXT):
    face = font(height, wordmark=True)
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    box = probe.textbbox((0, 0), "EmanueleF", font=face)
    sub = font(round(height * .34)) if subtitle else None
    sub_h = round(height * .62) if subtitle else 0
    width = box[2] + 8
    if subtitle:
        width = max(width, probe.textbbox((0, 0), subtitle, font=sub)[2] + 8)
    img = Image.new("RGBA", (width, box[3] + sub_h + 8))
    ImageDraw.Draw(img).text((0, 0), "EmanueleF", font=face, fill=(*colour, 255))
    if subtitle:
        ImageDraw.Draw(img).text((3, box[3] + round(height * .26)), subtitle, font=sub,
                                 fill=(*CYAN, 235))
    return img


def lockup(height, subtitle=None):
    """Emblem next to the wordmark."""
    mark = emblem(round(height * 1.5))
    text = wordmark(height, subtitle)
    gap = round(height * .45)
    img = Image.new("RGBA", (mark.width + gap + text.width, max(mark.height, text.height)))
    img.alpha_composite(mark, (0, (img.height - mark.height) // 2))
    img.alpha_composite(text, (mark.width + gap, (img.height - text.height) // 2 + round(height * .06)))
    return img


def scenery(size, shade=0):
    img = fit(CORE, size).convert("RGBA")
    if shade:
        img = Image.blend(img, Image.new("RGBA", size, (*NIGHT, 255)), shade)
    return img


def vignette(img, strength=150):
    w, h = img.size
    mask = Image.new("L", (w, h), strength)
    ImageDraw.Draw(mask).ellipse((-w * .15, -h * .25, w * 1.15, h * 1.25), fill=0)
    img.paste((*NIGHT, 255), (0, 0), mask.filter(ImageFilter.GaussianBlur(min(w, h) // 6)))
    return img


def desktop(size):
    img = vignette(scenery(size))
    w, h = size
    mark = lockup(round(h * .052), "Lokale KI  ·  Linux  ·  Open Source")
    # 14 % from the left keeps the lockup visible when 4:3 and 16:10 screens crop the sides.
    img.alpha_composite(mark, (round(w * .14), round(h * .44)))
    return img.convert("RGB")


def nine_slice(path, radius, fill, border=None, border_width=2, margin=0):
    """GRUB box pieces <path>_{nw,n,ne,w,c,e,sw,s,se}.png. GRUB draws the
    corners outside the item, so corner size equals radius plus margin."""
    c = radius + margin
    S = 2 * c + 16
    img = Image.new("RGBA", (S, S))
    if margin:
        m = Image.new("L", (S, S))
        ImageDraw.Draw(m).rounded_rectangle((1, 1, S - 2, S - 2), radius=radius + margin - 1, fill=255)
        img.paste((*CYAN, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(margin / 2)).point(lambda v: v * .45))
    body = Image.new("L", (S, S))
    ImageDraw.Draw(body).rounded_rectangle((margin, margin, S - 1 - margin, S - 1 - margin), radius=radius, fill=255)
    if isinstance(fill, Image.Image):
        img.paste(fill.resize((S, S)), (0, 0), body)
    else:
        img.paste(fill, (0, 0), body)
    if border:
        inner = Image.new("L", (S, S))
        w = border_width
        ImageDraw.Draw(inner).rounded_rectangle((margin + w, margin + w, S - 1 - margin - w, S - 1 - margin - w),
                                                radius=max(1, radius - w), fill=255)
        img.paste(border, (0, 0), ImageChops.subtract(body, inner))
    parts = {"nw": (0, 0, c, c), "n": (c, 0, S - c, c), "ne": (S - c, 0, S, c),
             "w": (0, c, c, S - c), "c": (c, c, S - c, S - c), "e": (S - c, c, S, S - c),
             "sw": (0, S - c, c, S), "s": (c, S - c, S - c, S), "se": (S - c, S - c, S, S)}
    for name, box in parts.items():
        img.crop(box).save(f"{path}_{name}.png")


def grub_theme(theme):
    theme.mkdir(parents=True, exist_ok=True)
    w, h = 1920, 1080
    bg = vignette(scenery((w, h), shade=.35), 190)
    mark = lockup(60, "Lokale KI  ·  Linux  ·  Open Source")
    bg.alpha_composite(mark, (160, 190))
    bg.convert("RGB").save(theme / "background.png")
    nine_slice(theme / "menu", 20, (12, 18, 36, 205), border=(63, 224, 255, 70), border_width=2)
    sel = gradient((64, 64), (28, 112, 160), (84, 62, 178), angle=0).convert("RGBA")
    sel.putalpha(240)
    nine_slice(theme / "select", 8, sel, border=(160, 240, 255, 200), border_width=1, margin=4)


def plymouth(theme):
    theme.mkdir(parents=True, exist_ok=True)
    w = h = 1600
    bg = Image.new("RGBA", (w, h), (*NIGHT, 255))
    glow = Image.new("L", (w, h))
    ImageDraw.Draw(glow).ellipse((w / 2 - 480, h / 2 - 500, w / 2 + 480, h / 2 + 380), fill=60)
    bg.paste(DEEP + (255,), (0, 0), glow.filter(ImageFilter.GaussianBlur(160)))
    bg.convert("RGB").save(theme / "background.png")
    emblem(220).save(theme / "logo.png")
    wordmark(46).save(theme / "wordmark.png")

    # Orbit ring: a comet arc fading from cyan to transparent, rotated by the script.
    R = 420
    big = Image.new("RGBA", (R * 2, R * 2))
    for i in range(240):
        t = i / 240
        a0, a1 = -90 + t * 270, -90 + (i + 1) / 240 * 270 + .8
        col = tuple(round(CYAN[k] * t + VIOLET[k] * (1 - t)) for k in range(3))
        ImageDraw.Draw(big).arc((24, 24, R * 2 - 24, R * 2 - 24), a0, a1,
                                fill=(*col, round(255 * t ** 1.6)), width=9)
    head = (R + (R - 24 - 4) * math.cos(math.radians(180)), R + (R - 24 - 4) * math.sin(math.radians(180)))
    hg = Image.new("L", (R * 2, R * 2))
    ImageDraw.Draw(hg).ellipse((head[0] - 30, head[1] - 30, head[0] + 30, head[1] + 30), fill=255)
    big.paste((*CYAN, 255), (0, 0), hg.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(big).ellipse((head[0] - 9, head[1] - 9, head[0] + 9, head[1] + 9), fill=(255, 255, 255, 255))
    big.resize((R, R), Image.Resampling.LANCZOS).save(theme / "ring.png")

    halo = Image.new("L", (400, 400))
    ImageDraw.Draw(halo).ellipse((80, 80, 320, 320), fill=255)
    halo_img = Image.new("RGBA", (400, 400), (*CYAN, 0))
    halo_img.putalpha(halo.filter(ImageFilter.GaussianBlur(50)).point(lambda v: v * .55))
    halo_img.save(theme / "halo.png")

    Image.new("RGBA", (360, 4), (255, 255, 255, 38)).save(theme / "track.png")
    gradient((360, 4), CYAN, VIOLET, 0).convert("RGBA").save(theme / "bar.png")
    dot = Image.new("RGBA", (40, 40))
    dm = Image.new("L", (40, 40))
    ImageDraw.Draw(dm).ellipse((10, 10, 30, 30), fill=255)
    dot.paste((*CYAN, 255), (0, 0), dm.filter(ImageFilter.GaussianBlur(4)))
    ImageDraw.Draw(dot).ellipse((15, 15, 25, 25), fill=(255, 255, 255, 255))
    dot.save(theme / "spark.png")
    field = Image.new("RGBA", (420, 52))
    ImageDraw.Draw(field).rounded_rectangle((1, 1, 418, 50), radius=14, fill=(12, 18, 36, 235),
                                            outline=(*CYAN, 150), width=2)
    field.save(theme / "entry.png")
    bullet = Image.new("RGBA", (18, 18))
    ImageDraw.Draw(bullet).ellipse((2, 2, 15, 15), fill=(*CYAN, 255))
    bullet.save(theme / "bullet.png")


def icons(root):
    for px in (16, 22, 24, 32, 48, 64, 128, 256):
        target = root / f"{px}x{px}" / "apps"
        target.mkdir(parents=True, exist_ok=True)
        mark = emblem(px)
        # The Cinnamon menu button and "start-here" show the EmanueleF emblem.
        for name in ("fanizzae", "emanuelef", "start-here", "cinnamon-symbolic"):
            mark.save(target / f"{name}.png")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "--classic":
        output = Path(sys.argv[2])
        output.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(LAMELLEN) as source:
            classic = ImageOps.fit(source.convert("RGB"), (1024, 768), Image.Resampling.LANCZOS)
        output.write_bytes(classic.tobytes("raw", "BGRX"))
    elif mode == "--boot":
        plymouth(Path(sys.argv[2]))
    elif mode == "--grub":
        grub_theme(Path(sys.argv[2]))
    elif mode == "--icons":
        icons(Path(sys.argv[2]))
    else:
        output, branding = map(Path, sys.argv[1:3])
        output.parent.mkdir(parents=True, exist_ok=True)
        branding.mkdir(parents=True, exist_ok=True)
        desktop((1920, 1080)).save(output)
        login = vignette(scenery((1920, 1080), shade=.25), 170)
        login.convert("RGB").save(output.with_name("Anmeldung.png"))
        emblem(128).save(branding / "fanizzae-icon.png")
        welcome = desktop((934, 560))
        welcome.resize((467, 280), Image.Resampling.LANCZOS).save(branding / "fanizzae-welcome.png")
