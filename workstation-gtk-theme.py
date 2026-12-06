"""Build the EmanueleF GTK 3 theme from the Adwaita dark stylesheet.

Usage: workstation-gtk-theme.py <gtk-contained-dark.css> <overrides.css> <output gtk.css>
Adwaita compiles its colours into the stylesheet, so a few overrides are not
enough. Neutral greys become navy tones, the selection blue becomes cyan, and
design/gtk-emanuelef.css adds gradients and glass details on top.
"""
from pathlib import Path
import re
import sys

source, overrides, output = map(Path, sys.argv[1:4])

BLUES = {
    "15539e": "1d8fc9", "1b6acb": "2bb0e6", "0f3b71": "136b9c", "3584e4": "3fe0ff",
    "1f76e1": "2bb8e8", "030c17": "041520", "092444": "0b3550", "16447c": "17608f",
    "155099": "1c86bd", "1c5fb2": "21a0d6", "2a76c6": "2bb0e6",
}


def navy(r, g, b):
    if max(r, g, b) - min(r, g, b) > 12:
        return r, g, b
    v = (r + g + b) / 3
    if v >= 128:
        return round(v * .93), round(v * .96), min(255, round(v * 1.04))
    return round(v * .42), round(v * .52), min(255, round(v * .95 + 4))


def hex_colour(match):
    value = match.group(1).lower()
    if value in BLUES:
        return "#" + BLUES[value]
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % navy(r, g, b)


def rgba_colour(match):
    r, g, b = (int(x) for x in match.group(1, 2, 3))
    key = "%02x%02x%02x" % (r, g, b)
    if key in BLUES:
        r, g, b = (int(BLUES[key][i:i + 2], 16) for i in (0, 2, 4))
    else:
        r, g, b = navy(r, g, b)
    return f"rgba({r}, {g}, {b}, {match.group(4)})"


css = source.read_text()
# Pure black and white stay as they are: shadows and highlights.
css = re.sub(r"#([0-9a-fA-F]{6})\b", lambda m: m.group(0) if m.group(1).lower() in ("000000", "ffffff")
             else hex_colour(m), css)
css = re.sub(r"rgba\((\d+), (\d+), (\d+), ([0-9.]+)\)", lambda m: m.group(0)
             if m.group(1, 2, 3) in (("0", "0", "0"), ("255", "255", "255")) else rgba_colour(m), css)
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(css + "\n\n" + overrides.read_text())
