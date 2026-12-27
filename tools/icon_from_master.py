#!/usr/bin/env python3
"""Compose MeroPDF Editor's icon set from his master artwork and write it into the app's resources.

  python3 tools/icon_from_master.py

The design is his own. On 27 December 2026, after three sizes were put in front of him, he picked the
one labelled A: his artwork at its own size, exactly as his master has it, on a pure solid white
plate, with no shadow.

  PLATE  rgb(255,255,255) - pure white, edge to edge. 1.0.10 sat the card on rgb(250,250,251), which
         reads as grey next to his white; he asked for a pure solid white plate.
  CARD   1.00 of the canvas - his master placed whole, 1:1 with the 108 dp canvas. The card fills the
         tile and the plate shows only through its four rounded corners; there is no white rim. That
         is what he chose: 1.0.10 had it at 79.7%, and he said the artwork was too small.
  RADIUS 0.191 of the card - his card's own corner radius, measured on the master.
  SHADOW none. 1.0.10 had a soft drop shadow under the card; he asked for it gone.

At full size a launcher mask trims the card's four rounded corners - on his phone's squircle a little,
on a circle more - which is what any square icon gets from a round launcher. His red, his lettering and
everything inside the card are never cut: they sit well inside the mask. Do not "fix" that by shrinking
the card; he chose this size from a sheet that showed exactly this.

Writes five PNGs into the app's drawable-nodpi: the adaptive icon's background layer (the plate) and
foreground layer (the card), plus the splash mark, the in-app mark and the Open with bitmap, which
are the finished picture at three sizes. Run this, then bump the version in
apps/pdfcraft-android/android/gradle.properties, commit, push, and dispatch.
"""
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "app-icon", "meropdf-editor-1024.png")
RES = os.path.join(ROOT, "apps", "pdfcraft-android", "android", "app", "src", "main", "res",
                   "drawable-nodpi")

N = 1024
CARD = N
RADIUS = int(round(CARD * 0.191))
PLATE = (255, 255, 255)


def build():
    card = Image.open(MASTER).convert("RGB").resize((CARD, CARD), Image.LANCZOS)
    # his card's own rounded outline, so the plate shows through its corners
    alpha = Image.new("L", (CARD * 4, CARD * 4), 0)
    ImageDraw.Draw(alpha).rounded_rectangle((0, 0, CARD * 4 - 1, CARD * 4 - 1),
                                            radius=RADIUS * 4, fill=255)
    alpha = alpha.resize((CARD, CARD), Image.LANCZOS)
    card_rgba = card.convert("RGBA")
    card_rgba.putalpha(alpha)

    fg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fg.alpha_composite(card_rgba, ((N - CARD) // 2, (N - CARD) // 2))

    plate = Image.new("RGBA", (N, N), PLATE + (255,))
    finished = Image.alpha_composite(plate, fg).convert("RGB")
    return finished, fg, plate.convert("RGB")


def main():
    finished, fg, plate = build()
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
    print("plate colour:", plate.getpixel((0, 0)), "card layer %d px, corner radius %d px"
          % (CARD, RADIUS))


if __name__ == "__main__":
    main()
