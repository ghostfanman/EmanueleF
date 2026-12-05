from PIL import Image, ImageDraw, ImageFont

# German letters after printable ASCII; desktop.c maps UTF-8 to these indices.
EXTRA = "ÄÖÜäöüß"

for name, font_file in (
    ("regular", "DejaVuSansMono.ttf"),
    ("bold", "DejaVuSansMono-Bold.ttf"),
):
    font = ImageFont.truetype(font_file, 14)
    codes = list(range(32, 127)) + [ord(c) for c in EXTRA]
    print(f"static const unsigned short {name}[{len(codes)}][16] = {{")
    for code in codes:
        glyph = Image.new("1", (9, 16))
        ImageDraw.Draw(glyph).text((0, 0), chr(code), font=font, fill=1)
        rows = [
            sum(int(glyph.getpixel((x, y)) != 0) << x for x in range(9))
            for y in range(16)
        ]
        print("    {" + ", ".join(map(str, rows)) + "},")
    print("};")

# Fixed labels in the launcher use the same proportional type as the desktop artwork.
wordmark_font = ImageFont.truetype("DejaVuSans.ttf", 39)
wordmark = Image.new("RGB", (195, 50), "#20282a")
ImageDraw.Draw(wordmark).text((0, 0), "FanizzaE", font=wordmark_font, fill="#ecf4ef")
print("static const unsigned int wordmark[50][195] = {")
for row in range(wordmark.height):
    colors = [wordmark.getpixel((x, row)) for x in range(wordmark.width)]
    print("{" + ",".join("0x%02x%02x%02x" % rgb for rgb in colors) + "},")
print("};")
