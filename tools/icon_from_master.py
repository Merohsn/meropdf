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

LEGACY  the same finished picture as a plain bitmap in mipmap-mdpi through mipmap-xxxhdpi, at the same
        100% scale as the adaptive layer. It is there for the surfaces that draw an icon without a mask:
        they split the adaptive icon into its layers and scale the foreground up, which cut his artwork
        in Samsung's file manager exactly as it cut it in the system's "Open with" row. android:icon
        points at these bitmaps and android:roundIcon stays on the adaptive icon, so his launcher keeps
        the masked tile and everything else gets a finished picture. On API 26 and up a density bitmap is
        only ever used when a resource name resolves to it, which is why android:icon names these
        directly rather than sharing the adaptive icon's name.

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
# The drawing's height inside each legacy density bitmap: the same 100% as the adaptive layer, so the two can never
# disagree about how big the drawing is. Nothing of the drawing reaches a bitmap corner (the ink starts 13% in from
# each side and its corners are plate), so a rounded box clips white and never the artwork.
LEGACY = 1.00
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
        path = os.path.join(dpath, "ic_launcher_legacy.png")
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
