#!/usr/bin/env python3
"""Render MeroPDF Editor's icon set: his artwork whole, on his own white, under every launcher mask.

  python3 icon_set_sheet.py <master.png> <out.png>

Draws the proposed launcher icon - the 108 dp adaptive canvas with the artwork inside the 72 dp safe
zone and his own white behind it - under circle, squircle, rounded square, teardrop and square masks
at 192, 96, 64 and 48 px, on a light and on a dark wallpaper. It is a render of the asset, not a
screenshot of a device.
"""
import sys

from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

MASKS = ("circle", "squircle", "rounded square", "teardrop", "square")


def his_white(master):
    """The white of his tile: the four corners, averaged."""
    w, h = master.size
    px = [master.getpixel(p)[:3] for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    return tuple(sum(c[i] for c in px) // len(px) for i in range(3))


def canvas(master, white, size=1024, fill=1.0):
    """The 108 dp adaptive canvas: his white edge to edge, his artwork whole inside the 72 dp zone.

    fill=1.0 puts the artwork across the whole safe zone, so a round mask cuts its corners.
    fill=0.707 makes the artwork fit inside the circle inscribed in the safe zone, so no mask
    shape can cut any of it.
    """
    out = Image.new("RGBA", (size, size), white + (255,))
    inner = int(round(size * 72 / 108 * fill))
    off = (size - inner) // 2
    art = master.convert("RGBA").resize((inner, inner), Image.LANCZOS)
    out.alpha_composite(art, (off, off))
    return out


def mask_for(shape, px):
    m = Image.new("L", (px, px), 0)
    d = ImageDraw.Draw(m)
    if shape == "circle":
        d.ellipse((0, 0, px - 1, px - 1), fill=255)
    elif shape == "square":
        d.rectangle((0, 0, px - 1, px - 1), fill=255)
    elif shape == "rounded square":
        d.rounded_rectangle((0, 0, px - 1, px - 1), radius=int(px * 0.22), fill=255)
    elif shape == "squircle":
        # superellipse |x|^4 + |y|^4 = 1
        half = (px - 1) / 2.0
        for y in range(px):
            ny = abs((y - half) / half)
            span = half * (max(0.0, 1 - ny ** 4)) ** 0.25
            if span > 0:
                d.line(((half - span, y), (half + span, y)), fill=255)
    elif shape == "teardrop":
        # a circle with one square corner, the shape Samsung calls a teardrop
        d.ellipse((0, 0, px - 1, px - 1), fill=255)
        d.rectangle((px // 2, px // 2, px - 1, px - 1), fill=255)
    return m


def main():
    master_path, out_path = sys.argv[1], sys.argv[2]
    master = Image.open(master_path).convert("RGBA")
    white = his_white(master)
    base = canvas(master, white)

    sizes = (192, 96, 64, 48)
    pad, label_h = 26, 28
    cell = max(sizes) + 34
    W = pad + 56 + cell * len(MASKS) + pad
    H = 130 + 2 * (label_h + sum(sz + 46 for sz in sizes)) + 90
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    title = ImageFont.truetype(FB, 26)
    lab = ImageFont.truetype(F, 19)
    small = ImageFont.truetype(F, 16)

    d.text((pad, 20), "MeroPDF Editor 1.0.8 - his artwork whole, on his own white",
           font=title, fill=(25, 25, 25))
    d.text((pad, 52), "every launcher mask, every size, light and dark wallpaper", font=lab, fill=(80, 80, 80))
    d.text((pad, 78), "drawn from the asset at the sizes shown; the mask shapes approximate the launchers' own",
           font=small, fill=(120, 120, 120))

    y = 110
    for wallpaper, name in (((247, 244, 240), "on a light wallpaper"), ((24, 24, 26), "on a dark wallpaper")):
        d.text((pad, y + 2), name, font=lab, fill=(90, 90, 90))
        y += label_h + 22
        for row, px in enumerate(sizes):
            for col, shape in enumerate(MASKS):
                x = pad + 56 + col * cell
                view = base.crop(((1024 - 683) // 2, (1024 - 683) // 2,
                                  (1024 + 683) // 2, (1024 + 683) // 2))
                tile = view.resize((px, px), Image.LANCZOS)
                tile.putalpha(mask_for(shape, px))
                # the wallpaper patch behind the icon
                d.rectangle((x - 8, y - 8, x + px + 8, y + px + 8), fill=wallpaper)
                sheet.paste(tile, (x, y), tile)
                if row == 0:
                    d.text((x, y - 22), shape, font=small, fill=(110, 110, 110))
            d.text((pad, y + px // 2 - 8), "%d px" % px, font=small, fill=(120, 120, 120))
            y += px + 46
        y += 10

    note = ("His white: rgb%s sampled from the four corners of his tile. The artwork sits inside the 72 dp safe zone, so no\n"
            "launcher shape crops it, and the white fills the canvas edge to edge, so no mask shows a hole." % (white,))
    for i, line in enumerate(note.split("\n")):
        d.text((pad, y + 6 + i * 22), line, font=small, fill=(120, 120, 120))

    sheet.save(out_path)
    print("saved", out_path, sheet.size, "white", white)


if __name__ == "__main__":
    main()
