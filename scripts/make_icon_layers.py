#!/usr/bin/env python3
"""1.0.5 icon layers, built only from his own tile.

background  the tile's own edge pixels extended outward to the tile edge: the left/right bands are
            the artwork's left/right edge profiles, the top/bottom bands are its top/bottom edge
            profiles, so every join is the same colour as the pixel it meets. Corner quadrants blend
            the two adjacent bands, and the artwork area is a left-to-right blend of the two profiles
            (it is only visible through the artwork's rounded corners).
foreground  the same tile with the white margin outside its rounded frame made transparent, so the
            launcher's mask cuts only background and the artwork is drawn whole inside 72 dp.
"""
from PIL import Image
import numpy as np

TILE = "/workspace/meropdf/fork/assets/app-icon/meropdf-editor-1024.png"
RES = "/workspace/meropdf/fork/apps/pdfcraft-android/android/app/src/main/res"
BG_OUT = "/tmp/ic_launcher_backdrop.png"
FG_OUT = "/tmp/ic_launcher_foreground.png"

S = 216                 # 108 dp at 2x
INSET = S // 6          # 18 dp
ART = S - 2 * INSET
CORNER_ART = 26         # the artwork's own rounded corner, in artwork pixels, kept clear when sampling

tile = Image.open(TILE).convert("RGB")
art = np.asarray(tile.resize((ART, ART), Image.LANCZOS)).astype(int)

LEFT_C, RIGHT_C = 2, ART - 3
TOP_R = 2
# the bottom band: a flat pale taken from the artwork's own band, so the wordmark and the gold line
# under EDITOR are never replicated into the ring
band = art[ART - 12:ART - 1].reshape(-1, 3)
BOT_COL = [int(v) for v in np.median(band[band.min(axis=1) > 190], axis=0)]
lo = INSET + CORNER_ART
hi = INSET + ART - 1 - CORNER_ART


def cl(v, l=lo, h=hi):
    return l if v < l else (h if v > h else v)


canvas = np.zeros((S, S, 3), dtype=int)
for y in range(S):
    for x in range(S):
        inart = INSET <= x <= INSET + ART - 1 and INSET <= y <= INSET + ART - 1
        top = art[TOP_R, cl(x) - INSET]
        bot = BOT_COL
        lef = art[cl(y) - INSET, LEFT_C]
        rig = art[cl(y) - INSET, RIGHT_C]
        if inart:                                    # behind the artwork: blend of the two side profiles
            k = (x - INSET) / (ART - 1)
            canvas[y, x] = [int(lef[i] + (rig[i] - lef[i]) * k) for i in range(3)]
        elif y < INSET and x < INSET:                # top-left quadrant
            canvas[y, x] = [(int(top[i]) + int(lef[i])) // 2 for i in range(3)]
        elif y < INSET and x > INSET + ART - 1:
            canvas[y, x] = [(int(top[i]) + int(rig[i])) // 2 for i in range(3)]
        elif y > INSET + ART - 1 and x < INSET:
            canvas[y, x] = [(int(bot[i]) + int(lef[i])) // 2 for i in range(3)]
        elif y > INSET + ART - 1 and x > INSET + ART - 1:
            canvas[y, x] = [(int(bot[i]) + int(rig[i])) // 2 for i in range(3)]
        elif y < INSET:
            canvas[y, x] = top
        elif y > INSET + ART - 1:
            canvas[y, x] = bot
        elif x < INSET:
            canvas[y, x] = lef
        else:
            canvas[y, x] = rig
        if y < INSET:      # a shallow ramp above the artwork, so the top band is not a flat plank
            f = 0.90 + 0.10 * (y / max(INSET - 1, 1))
            canvas[y, x] = [int(v * f) for v in canvas[y, x]]

bg = Image.fromarray(canvas.astype("uint8"), "RGB")
bg.save(BG_OUT, "PNG", optimize=True)
print("background", bg.size, BG_OUT)
print("  ring top", tuple(canvas[0, S // 2]), "bottom", tuple(canvas[S - 1, S // 2]),
      "left", tuple(canvas[S // 2, 0]), "right", tuple(canvas[S // 2, S - 1]))
print("  corner TL", tuple(canvas[0, 0]), "TR", tuple(canvas[0, S - 1]),
      "BL", tuple(canvas[S - 1, 0]), "BR", tuple(canvas[S - 1, S - 1]))

# ---- foreground: drop the white margin above the artwork's rounded top edge
# The white sits only above the frame's top curve (y < ~180); below that the frame runs to the edges,
# and at the bottom the pale band reaches them. So the cut is seeded from the top border only, with a
# loose tolerance so the antialiased pale-pink fringe along the curve goes too, never the band.
full = np.asarray(tile).astype(int)
h, w = full.shape[:2]
TOPZONE = 200
whiteish = (full.min(axis=2) >= 212) & ((full.max(axis=2) - full.min(axis=2)) <= 25)
outside = np.zeros((h, w), dtype=bool)
seen = np.zeros((h, w), dtype=bool)
stack = [(0, x) for x in range(w)] + [(y, 0) for y in range(TOPZONE)] + [(y, w - 1) for y in range(TOPZONE)]
while stack:
    y, x = stack.pop()
    if y < 0 or x < 0 or y >= TOPZONE or x >= w or seen[y, x] or not whiteish[y, x]:
        continue
    seen[y, x] = True
    outside[y, x] = True
    stack.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))

for _ in range(2):                      # two more pixels, so no antialiased rim is left behind
    grown = outside.copy()
    grown[1:, :] |= outside[:-1, :]
    grown[:-1, :] |= outside[1:, :]
    grown[:, 1:] |= outside[:, :-1]
    grown[:, :-1] |= outside[:, 1:]
    outside = grown
outside[TOPZONE:] = False

ys, xs = np.where(outside)
print("foreground: %d px of white margin made transparent (%.2f%%), x %d..%d y %d..%d"
      % (outside.sum(), 100.0 * outside.sum() / (h * w), xs.min(), xs.max(), ys.min(), ys.max()))
# give the transparent margin the colour of the background under it, so no scaler (ours or the
# launcher's) can turn it into a white halo
bgfull = np.asarray(bg.resize((ART, ART), Image.LANCZOS)).astype(int)
yy, xx = np.mgrid[0:h, 0:w]
bx = np.clip((INSET + xx * ART / w).astype(int), 0, S - 1)
by = np.clip((INSET + yy * ART / h).astype(int), 0, S - 1)
under = bgfull[np.clip(by - INSET, 0, ART - 1), np.clip(bx - INSET, 0, ART - 1)]
rgb = full.copy()
rgb[outside] = under[outside]

rgba = np.dstack([rgb.astype("uint8"), np.where(outside, 0, 255).astype("uint8")])
Image.fromarray(rgba, "RGBA").save(FG_OUT, "PNG", optimize=True)
print("foreground", FG_OUT)

# 1.0.6: the icon the app ships is the two layers composed, so that a system surface which draws only
# one layer of the adaptive icon (the "Open with" row) still shows the whole, uncropped picture.
from PIL import Image as _Image
_S = 1024
_bg = _Image.open(BG_OUT).convert("RGB").resize((_S, _S), _Image.LANCZOS)
_fg = _Image.open(FG_OUT).convert("RGBA").resize((_S, _S), _Image.LANCZOS)
_icon = _bg.copy()
_icon.paste(_fg, (0, 0), _fg)
_icon.save(RES + "/drawable-nodpi/ic_launcher_icon.png", "PNG", optimize=True)
print("icon", RES + "/drawable-nodpi/ic_launcher_icon.png")
