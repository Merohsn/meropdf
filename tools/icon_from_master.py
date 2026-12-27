#!/usr/bin/env python3
"""Compose MeroPDF Editor's icon set from his master artwork and write it into the app's resources.

  python3 tools/icon_from_master.py

The design is his own, settled 27 December 2026: his artwork, complete and uncropped, as a rounded
card on a white plate. The numbers below were measured from the three renders he sent that day, so
they are his proportions, not a guess:

  CARD   0.797 of the canvas - the size his own square render shows. At that size the card's rounded
         corners just meet a circular launcher mask, which is what his circle render shows.
  RADIUS 0.191 of the card - his card's own corner radius, measured on the master.
  PLATE  rgb(250,250,251) - the near-white his renders sit the card on.
  SHADOW a soft drop shadow under the card, about 10% black, fading out over 6% of the canvas.

Writes five PNGs into the app's drawable-nodpi: the adaptive icon's background layer (the plate) and
foreground layer (the card and its shadow), plus the splash mark, the in-app mark and the Open with
bitmap, which are the finished picture at three sizes. Run this, then bump the version in
apps/pdfcraft-android/android/gradle.properties, commit, push, and dispatch.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, "assets", "app-icon", "meropdf-editor-1024.png")
RES = os.path.join(ROOT, "apps", "pdfcraft-android", "android", "app", "src", "main", "res",
                   "drawable-nodpi")

N = 1024
CARD = 816
RADIUS = int(CARD * 0.191)
PLATE = (250, 250, 251)


def build():
    card = Image.open(MASTER).convert("RGB").resize((CARD, CARD), Image.LANCZOS)
    # his card's own rounded outline, so the plate and the shadow show through its corners
    alpha = Image.new("L", (CARD * 4, CARD * 4), 0)
    ImageDraw.Draw(alpha).rounded_rectangle((0, 0, CARD * 4 - 1, CARD * 4 - 1),
                                            radius=RADIUS * 4, fill=255)
    alpha = alpha.resize((CARD, CARD), Image.LANCZOS)
    card_rgba = card.convert("RGBA")
    card_rgba.putalpha(alpha)

    pad = 120
    sh = Image.new("L", (CARD + 2 * pad, CARD + 2 * pad), 0)
    sh.paste(alpha, (pad, pad))
    sh = sh.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.17))
    shadow = Image.new("RGBA", sh.size, (30, 26, 28, 0))
    shadow.putalpha(sh)

    fg = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    fg.alpha_composite(shadow, ((N - shadow.width) // 2, (N - shadow.height) // 2 + 5))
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


if __name__ == "__main__":
    main()
