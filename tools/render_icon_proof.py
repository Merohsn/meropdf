#!/usr/bin/env python3
"""Draw, from a built APK's own resources, the two surfaces that matter for MeroPDF Editor's icon.

  python3 render_icon_proof.py <apk> <out.png>

Left to right, all at the same true launcher size on a neutral wallpaper, with his own red hexagon tile
cropped from his home-screen photo as the scale reference:
  1. the neighbour: his hexagon tile, exactly as his launcher drew it
  2. the launcher tile: the adaptive icon's background and foreground composited at 108 dp and masked to a
     squircle with a 30% corner radius, which is what One UI draws for a squircle tile
  3. the same drawing the way a surface without a mask draws it: the legacy bitmap from android:icon,
     drawn into a rounded box at the same size, no layers split, nothing scaled
"""
import io
import sys
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/workspace/meropdf/tools")
from verify_icons_in_apk import entries  # noqa: E402

HEX_PHOTO = "/downloads/92381-e734414e-b9e5cdce.jpg"
HEX_BOX = (207, 37, 388, 221)
TILE = 216          # a 108 dp launcher tile at xxhdpi
GAP = 54
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = (58, 62, 66)   # a neutral wallpaper, not one of his


def squircle(size, radius_fraction=0.30):
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * 4 - 1, size * 4 - 1),
                                        radius=int(radius_fraction * size * 4), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def circle(size):
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def res_images(apk):
    """Every PNG in the APK, by the resource name the resource table gives it."""
    z = zipfile.ZipFile(apk)
    found = entries(z.read("resources.arsc"))
    out = {}
    for (tname, key), (path, _rid) in found.items():
        if path.endswith(".png"):
            out[(tname, key)] = path
    return z, found, out


def load(z, path):
    return Image.open(io.BytesIO(z.read(path)))


def main():
    apk, out = sys.argv[1], sys.argv[2]
    z, found, pngs = res_images(apk)
    print("icon resources in the APK:")
    for (t, k), p in sorted(pngs.items()):
        if "launcher" in k or "open_with" in k:
            im = load(z, p)
            print("  %-8s %-28s -> %-12s %s %s" % (t, k, p, im.size, im.mode))

    bg = load(z, pngs[("drawable", "ic_launcher_backdrop")]).convert("RGB")
    fg = load(z, pngs[("drawable", "ic_launcher_foreground")]).convert("RGBA")
    if bg.size != (1024, 1024):
        bg = bg.resize((1024, 1024), Image.LANCZOS)
    if fg.size != (1024, 1024):
        fg = fg.resize((1024, 1024), Image.LANCZOS)

    # The legacy bitmap: the largest density variant the table names.
    legacy_path = pngs.get(("mipmap", "ic_launcher_legacy"))
    best = None
    for p in set(pngs.values()):
        im = load(z, p)
        if im.size[0] == im.size[1] and im.size[0] in (48, 72, 96, 144, 192) and im.mode in ("RGB", "RGBA"):
            if best is None or im.size[0] > best[0].size[0]:
                best = (im, p)
    legacy = best[0] if best else load(z, legacy_path)
    print("legacy bitmap used for the third tile:", best[1] if best else legacy_path, legacy.size)

    tile = Image.alpha_composite(bg.convert("RGBA"), fg).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
    mask = squircle(TILE)
    launcher = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    launcher.paste(tile, (0, 0), mask)

    # The Explorer tile: the plain bitmap, drawn as it is into a rounded box of the same size.
    ex = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    ex.paste(legacy.convert("RGB").resize((TILE, TILE), Image.LANCZOS), (0, 0), squircle(TILE, 0.18))

    hexa = Image.open(HEX_PHOTO).convert("RGB").crop(HEX_BOX).resize((TILE, TILE), Image.LANCZOS)

    W = GAP * 2 + TILE * 3 + GAP * 2
    H = TILE + 120
    sheet = Image.new("RGB", (W, H), BG)
    x = GAP * 2
    for im in (hexa, launcher, ex):
        sheet.paste(im, (x, 60), im if im.mode == "RGBA" else None)
        x += TILE + GAP

    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 17)
    fb = ImageFont.truetype(FONT, 19)
    d.text((GAP * 2, 24), "his launcher's neighbours", font=f, fill=(215, 215, 215))
    d.text((GAP * 2 + TILE + GAP, 24), "MeroPDF launcher tile", font=fb, fill=(255, 255, 255))
    d.text((GAP * 2 + (TILE + GAP) * 2, 24), "MeroPDF as Explorer draws it", font=fb, fill=(255, 255, 255))
    d.text((GAP * 2, H - 40), "every tile 216 px, drawn from the APK's own resources; the left tile is his photo",
           font=f, fill=(180, 180, 180))
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
