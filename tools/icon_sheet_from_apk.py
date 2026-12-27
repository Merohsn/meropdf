#!/usr/bin/env python3
"""Render the finished icon set from the APK's own resources.

  python3 tools/icon_sheet_from_apk.py <apk> <out.png>

Everything drawn here comes out of the APK: the adaptive layers, the Open with bitmap, the splash
mark and the status bar silhouette. It is a render, not a device screenshot.
"""
import io
import os
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icon_sheet_lib as S
import verify_icons_in_apk as V

F, FB = S.F, S.FB
MASKS = S.MASKS


def png(z, path):
    return Image.open(io.BytesIO(z.read(path))).convert("RGBA")


def main():
    apk, out = sys.argv[1], sys.argv[2]
    z = zipfile.ZipFile(apk)
    man = z.read("AndroidManifest.xml")
    VERSION = "?"
    import struct as _s
    strings = []; pos = _s.unpack_from("<HHI", man, 0)[1]
    while pos < len(man) - 8:
        t, h, sz = _s.unpack_from("<HHI", man, pos)
        if t == 0x0001:
            strings = V.string_pool(man, pos)
        elif t == 0x0102:
            ns, nm = _s.unpack_from("<II", man, pos + 16)
            a_start, a_size, a_count = _s.unpack_from("<HHH", man, pos + 24)
            if nm < len(strings) and strings[nm] == "manifest":
                ap = pos + 16 + a_start
                for _ in range(a_count):
                    a_ns, a_name, a_raw, a_ts, a_res0, a_type, a_data = _s.unpack_from("<IIIHBBI", man, ap)
                    if a_name < len(strings) and strings[a_name] == "versionName" and a_type == 0x03:
                        VERSION = strings[a_data]
                    ap += 20
        pos += sz
    table = V.entries(z.read("resources.arsc"))

    def res(kind, name):
        return table[(kind, name)][0]

    backdrop = png(z, res("drawable", "ic_launcher_backdrop"))
    foreground = png(z, res("drawable", "ic_launcher_foreground"))
    open_with = png(z, res("drawable", "ic_open_with"))
    splash = png(z, res("drawable", "ic_splash_mark"))
    stat = png(z, res("drawable", "ic_stat_meropdf"))

    # the adaptive canvas the launcher draws, then the 72 dp viewport it shows
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    canvas.alpha_composite(backdrop.resize((1024, 1024), Image.LANCZOS))
    inset = V.axml_inset(z.read(res("mipmap", "ic_launcher")))
    inner = int(round(1024 * (108 - 2 * (inset or 0)) / 108.0)); off = (1024 - inner) // 2
    canvas.alpha_composite(foreground.resize((inner, inner), Image.LANCZOS), (off, off))
    view = canvas.crop((off, off, off + inner, off + inner))

    # The round icon is its own adaptive icon in this APK: a drawing sized to clear the circle. A round launcher draws
    # that one, not the square icon under a circular mask, so the circle tile below uses it.
    round_canvas = None
    try:
        round_backdrop = png(z, res("drawable", "ic_launcher_round_backdrop"))
        round_foreground = png(z, res("drawable", "ic_launcher_round_foreground"))
        round_canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        round_canvas.alpha_composite(round_backdrop.resize((1024, 1024), Image.LANCZOS))
        round_canvas.alpha_composite(round_foreground.resize((inner, inner), Image.LANCZOS), (off, off))
    except Exception as e:
        print("no separate round icon in this APK:", e)
    print("foreground inset in this APK:", inset, "dp")

    W, H = 1260, 760
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.text((26, 18), "MeroPDF Editor %s - the icon set, drawn from the built APK" % VERSION, font=ImageFont.truetype(FB, 26), fill=(25, 25, 25))
    d.text((26, 52), "launcher as his phone draws it (the layer at the icon box), splash, status bar, in-app mark, Open with row", font=ImageFont.truetype(F, 17), fill=(120, 120, 120))

    # launcher under every mask, light and dark
    y = 88
    for wallpaper, name in (((247, 244, 240), "launcher, light wallpaper"), ((24, 24, 26), "launcher, dark wallpaper")):
        d.text((26, y), name, font=ImageFont.truetype(FB, 18), fill=(60, 60, 60))
        y += 26
        x = 26
        for shape in MASKS:
            source = round_canvas if (shape == "circle" and round_canvas is not None) else canvas
            tile = source.resize((150, 150), Image.LANCZOS)
            tile.putalpha(S.mask_for(shape, 150))
            d.rectangle((x - 6, y - 6, x + 156, y + 156), fill=wallpaper)
            sheet.paste(tile, (x, y), tile)
            label = shape + " (round icon)" if (shape == "circle" and round_canvas is not None) else shape
            d.text((x, y + 158), label, font=ImageFont.truetype(F, 14), fill=(110, 110, 110))
            x += 226
        y += 190

    # splash, status bar, About/header mark, Open with row
    d.text((26, y), "splash, status bar, in-app mark, Open with row", font=ImageFont.truetype(FB, 18), fill=(60, 60, 60))
    y += 30
    # splash
    d.rectangle((26, y, 286, y + 200), fill=(227, 230, 233))
    mark = splash.resize((150, 150), Image.LANCZOS)
    mark.putalpha(S.mask_for("circle", 150))
    sheet.paste(mark, (26 + (260 - 150) // 2, y + 25), mark)
    d.text((26, y + 206), "splash", font=ImageFont.truetype(F, 14), fill=(110, 110, 110))
    # status bar
    d.rectangle((316, y, 576, y + 60), fill=(18, 18, 20))
    for i, px in enumerate((24, 20)):
        ic = stat.resize((px, px), Image.LANCZOS)
        white = Image.new("RGBA", ic.size, (255, 255, 255, 255))
        white.putalpha(ic.split()[3])
        sheet.paste(white, (330 + i * 40, y + 18), white)
    d.text((316, y + 66), "status bar and notification", font=ImageFont.truetype(F, 14), fill=(110, 110, 110))
    # in-app mark (header 28 dp, About 72 dp)
    # 1.0.9 dropped ic_launcher_tile; the in-app mark is ic_app_mark now
    try:
        tile = png(z, res("drawable", "ic_launcher_tile"))
    except KeyError:
        tile = png(z, res("drawable", "ic_app_mark"))
    for i, (px, label) in enumerate(((28, "header"), (72, "About"))):
        im = tile.resize((px, px), Image.LANCZOS)
        mask = Image.new("L", (px, px), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, px - 1, px - 1), radius=max(2, px // 6), fill=255)
        im.putalpha(mask)
        sheet.paste(im, (606 + i * 100, y + (72 - px) // 2), im)
        d.text((606 + i * 100, y + 76), label, font=ImageFont.truetype(F, 14), fill=(110, 110, 110))
    # open with row
    row = open_with.resize((120, 120), Image.LANCZOS)
    row.putalpha(S.mask_for("rounded square", 120))
    sheet.paste(row, (810, y), row)
    d.text((946, y + 24), "Open in MeroPDF Editor", font=ImageFont.truetype(F, 22), fill=(30, 30, 30))
    d.text((946, y + 56), "MeroPDF Editor", font=ImageFont.truetype(F, 17), fill=(110, 110, 110))
    d.text((810, y + 126), "Open with row", font=ImageFont.truetype(F, 14), fill=(110, 110, 110))

    d.text((26, H - 22), "Drawn from this APK's own resources at the sizes shown - not a device screenshot.",
           font=ImageFont.truetype(F, 16), fill=(125, 125, 125))
    sheet.save(out)
    print("saved", out, sheet.size)


if __name__ == "__main__":
    main()
