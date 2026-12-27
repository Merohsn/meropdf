#!/usr/bin/env python3
"""Compose MeroPDF Editor's icon set from his master artwork and write it into the app's resources.

  python3 tools/icon_from_master.py

The design is his own. On 27 December 2026, after three sizes were put in front of him, he picked the
one labelled A: his artwork whole and uncropped, as big as the tile takes it, on a pure solid white
plate, with no shadow. The same treatment carries to the artwork he sent that evening.

  PLATE  rgb(255,255,255) - pure white, edge to edge. 1.0.10 sat the art on rgb(250,250,251), which
         reads as grey next to his white; he asked for a pure solid white plate.
  ART    whole and uncropped, fitted to the canvas by its height at 0.92, centred. His phone's launcher
         draws this asset for a squircle tile, and he asked for the drawing 20% bigger than what it showed
         him, so 0.92 is what he sees. It leaves a white margin all round and trims nothing on a squircle. His master is a
         logo on a white field, not a full-bleed card: its own margins are trimmed to the drawing's
         bounding box first, because the empty white around it is not part of the drawing and would
         shrink it back to the size he already called too small. The drawing itself loses nothing.
  CARD   no card, no corner mask: the artwork is a logo now, so it sits on the plate itself rather
         than on a rounded tile of its own.
  SHADOW none.

At full size a launcher mask trims the wordmark's ends on a circle, less on a squircle, which is what
any square icon gets from a round launcher. The M, the pen, the badge and the star always survive.

Writes five PNGs into the app's drawable-nodpi: the adaptive icon's background layer (the plate) and
foreground layer (the card), plus the splash mark, the in-app mark and the Open with bitmap, which
are the finished picture at three sizes. Run this, then bump the version in
apps/pdfcraft-android/android/gradle.properties, commit, push, and dispatch.
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "app-icon", "meropdf-editor-2048.png")
RES = os.path.join(ROOT, "apps", "pdfcraft-android", "android", "app", "src", "main", "res",
                   "drawable-nodpi")

N = 1024
# A round launcher masks the whole 108 dp tile with a circle, which is the circle he was shown when he said the round
# icon was cropped. A drawing that must not be trimmed by it has to fit inside that circle corner and all, so its
# height is the circle's diameter divided by the drawing's own diagonal ratio. (A launcher that masked tighter than the
# tile, down to the 72 dp safe zone, would need the drawing at 51% instead of 77%; none of the ones this ships for do.)
ROUND_SAFE = 1.0
# The drawing's height as a fraction of the canvas: the rest is his solid white plate, edge to edge. 1.00 is as large
# as the drawing goes on a square canvas without cropping any of it - he chose exactly this on 27 December 2026, after
# being shown that the wordmark is what caps it at 1.00 and that dropping it would allow 30-42% more.
ART = 0.92
PLATE = (255, 255, 255)


def drawing(master):
    """His artwork alone: the master trimmed to the drawing's bounding box, so its own empty margins
    do not shrink it. Every non-white pixel of the drawing is kept."""
    a = np.asarray(master).astype(int)
    ink = (a.sum(axis=2) < 720)
    ys, xs = np.nonzero(ink)
    return master.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))


def round_height(piece):
    """The tallest the drawing goes with its whole bounding box inside the round mask's circle."""
    ratio = piece.width / piece.height
    diameter = N * ROUND_SAFE
    return int(diameter / (1.0 + ratio * ratio) ** 0.5 * 0.98)


def build():
    master = Image.open(MASTER).convert("RGB")
    piece = drawing(master)
    # Fitted by height at ART of the canvas, centred: as big as the plate takes it with a white margin all round,
    # so the drawing sits on the plate instead of running off its edges. He asked for a solid white background with
    # no border of any kind: the margin is what makes the plate read as a plate.
    h = int(round(N * ART))
    w = int(round(piece.width * h / piece.height))
    art = piece.resize((w, h), Image.LANCZOS)

    fg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fg.paste(art.convert("RGBA"), ((N - w) // 2, (N - h) // 2))

    plate = Image.new("RGBA", (N, N), PLATE + (255,))
    finished = Image.alpha_composite(plate, fg).convert("RGB")

    # The round icon: the same composition as the square one. A separate, smaller round drawing was shipped in 1.0.15
    # and he photographed the icon looking smaller than the sheet: his launcher draws roundIcon for a squircle tile.
    # One size for every shape beats a second asset that some launchers pick and others ignore.
    rh = round_height(piece)
    rw = int(round(piece.width * rh / piece.height))
    round_art = piece.resize((rw, rh), Image.LANCZOS)
    round_fg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    round_fg.paste(round_art.convert("RGBA"), ((N - rw) // 2, (N - rh) // 2))
    round_finished = Image.alpha_composite(plate, round_fg).convert("RGB")
    return finished, fg, plate.convert("RGB"), round_finished, round_fg


def main():
    finished, fg, plate, round_finished, round_fg = build()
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

    a = np.asarray(finished).astype(int)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    red = (R > 100) & ((R - G) > 55) & ((R - B) > 45)
    ys, xs = np.where(red)
    print("card in the finished icon: %dx%d, %.1f%% of the canvas"
          % (xs.max() - xs.min() + 1, ys.max() - ys.min() + 1,
             100 * (xs.max() - xs.min() + 1) / N))
    print("plate colour:", plate.getpixel((0, 0)), "art layer %d px wide, %d px tall on a %d canvas"
          % (fg.getbbox()[2] - fg.getbbox()[0], fg.getbbox()[3] - fg.getbbox()[1], N))
    print("round icon: art %d x %d, %.1f%% of the square icon's drawing"
          % (round_fg.getbbox()[2] - round_fg.getbbox()[0], round_fg.getbbox()[3] - round_fg.getbbox()[1],
             100.0 * (round_fg.getbbox()[3] - round_fg.getbbox()[1]) / (fg.getbbox()[3] - fg.getbbox()[1])))


if __name__ == "__main__":
    main()
