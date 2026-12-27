#!/usr/bin/env python3
"""Compose MeroPDF Editor's icon set from his master artwork and write it into the app's resources.

  python3 tools/icon_from_master.py

The design is his own. On 27 December 2026 he was shown the two sizes his artwork allows and picked the
one labelled 1: the whole drawing, wordmark included, at the largest size a square canvas takes it with
nothing cropped.

  PLATE  rgb(255,255,255) - pure white, edge to edge. 1.0.10 sat the art on rgb(250,250,251), which
         reads as grey next to his white; he asked for a pure solid white plate.
  ART    whole and uncropped, fitted to the canvas by its height at 1.00, centred. 1.0.13 shipped 0.88,
         1.0.14 and 1.0.16 shipped 0.92; at 1.00 the drawing's own ink spans the full canvas height, so
         every element of it is 8.7% taller than in 1.0.16. His master is a logo on a white field, not a
         full-bleed card: its own margins are trimmed to the drawing's bounding box first, because the
         empty white around it is not part of the drawing and would shrink it back to the size he
         already called too small. The drawing itself loses nothing.
  CARD   no card, no corner mask: the artwork is a logo now, so it sits on the plate itself rather
         than on a rounded tile of its own.
  SHADOW none.

Measured on the 1024 canvas at 1.00, with the drawing 820 x 1024: a squircle mask with a 30% corner
radius trims 0.002% of the drawing's ink (nothing anyone can see), and a full circle trims 1.92%, which
is the two ends of the wordmark. He uses the squircle; the circle figure is what a round-icon setting
would cost, and at 0.96 it would be 0.62% instead.

LEGACY  the same picture as a plain bitmap in mipmap-mdpi through mipmap-xxxhdpi, the drawing at 0.94 of
        each bitmap so that a rounded box or a hair of rounding cannot cut it. It is there for surfaces
        that want a finished picture rather than an adaptive icon's layers. Note that on API 26 and up a
        consumer asking PackageManager for the app icon still resolves the adaptive icon in mipmap-anydpi
        ahead of any density bitmap, so these bitmaps do not change what those surfaces draw; see the
        note in res/mipmap-anydpi/ic_launcher.xml.

Writes the app's drawable-nodpi layers and marks, plus the five legacy density bitmaps. Run this, then
bump the version in apps/pdfcraft-android/android/gradle.properties, commit, push, and dispatch.
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "app-icon", "meropdf-editor-2048.png")
RES = os.path.join(ROOT, "apps", "pdfcraft-android", "android", "app", "src", "main", "res",
                   "drawable-nodpi")

N = 1024
# The drawing's height as a fraction of the canvas: the rest is his solid white plate, edge to edge. 1.00 is as large
# as the drawing goes on a square canvas without cropping any of it - he chose exactly this on 27 December 2026, after
# being shown that the wordmark is what caps it at 1.00 and that dropping it would allow 30-42% more.
ART = 1.00
# The drawing's height inside each legacy density bitmap. Four percent of plate on every side: at 48 px that is one
# pixel, invisible, and it is what keeps a rounded box from cutting the wordmark's ends.
LEGACY = 0.94
PLATE = (255, 255, 255)

# density directory -> pixel size of the bitmap
LEGACY_SIZES = {
    "mipmap-mdpi": 48,
    "mipmap-hdpi": 72,
    "mipmap-xhdpi": 96,
    "mipmap-xxhdpi": 144,
    "mipmap-xxxhdpi": 192,
}


def drawing(master):
    """His artwork alone: the master trimmed to the drawing's bounding box, so its own empty margins
    do not shrink it. Every non-white pixel of the drawing is kept."""
    a = np.asarray(master).astype(int)
    ink = (a.sum(axis=2) < 720)
    ys, xs = np.nonzero(ink)
    return master.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def compose(piece, height_fraction):
    """The finished picture on a square canvas: his solid white plate, the drawing fitted by height at
    height_fraction of the canvas, centred, nothing cropped."""
    h = int(round(N * height_fraction))
    w = int(round(piece.width * h / piece.height))
    art = piece.resize((w, h), Image.LANCZOS)
    fg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fg.paste(art.convert("RGBA"), ((N - w) // 2, (N - h) // 2))
    plate = Image.new("RGBA", (N, N), PLATE + (255,))
    return Image.alpha_composite(plate, fg).convert("RGB"), fg


def build():
    master = Image.open(MASTER).convert("RGB")
    piece = drawing(master)
    finished, fg = compose(piece, ART)
    plate = Image.new("RGB", (N, N), PLATE)
    legacy, _ = compose(piece, LEGACY)
    return finished, fg, plate, legacy


def main():
    finished, fg, plate, legacy = build()
    out = {
        "ic_launcher_backdrop.png": plate.resize((216, 216), Image.LANCZOS),
        "ic_launcher_foreground.png": fg,
        "ic_app_mark.png": finished,
        "ic_splash_mark.png": finished,
        "ic_open_with.png": finished.resize((512, 512), Image.LANCZOS),
    }
    for name, im in out.items():
        path = os.path.join(RES, name)
        im.save(path)
        print("wrote", path, im.size, im.mode)

    for d, size in LEGACY_SIZES.items():
        dpath = os.path.join(os.path.dirname(RES), d)
        os.makedirs(dpath, exist_ok=True)
        path = os.path.join(dpath, "ic_launcher.png")
        legacy.resize((size, size), Image.LANCZOS).save(path, optimize=True)
        print("wrote", path, (size, size), "RGB")

    a = np.asarray(finished).astype(int)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    red = (R > 100) & ((R - G) > 55) & ((R - B) > 45)
    ys, xs = np.where(red)
    print("card in the finished icon: %dx%d, %.1f%% of the canvas"
          % (xs.max() - xs.min() + 1, ys.max() - ys.min() + 1,
             100 * (xs.max() - xs.min() + 1) / N))
    print("plate colour:", plate.getpixel((0, 0)), "art layer %d px wide, %d px tall on a %d canvas (%.1f%% of it)"
          % (fg.getbbox()[2] - fg.getbbox()[0], fg.getbbox()[3] - fg.getbbox()[1], N,
             100.0 * (fg.getbbox()[3] - fg.getbbox()[1]) / N))


if __name__ == "__main__":
    main()
