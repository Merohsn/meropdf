#!/usr/bin/env python3
"""Show both icon surfaces from an APK's own resources, before anything is installed.

  python3 verify_icons_107.py <apk> <out.png>

Draws, from the APK's own PNGs and its own resource table:
  - the adaptive launcher tile: background layer + foreground layer at its inset, at 192 px and 48 px
  - the same tile as a launcher shows it: the 72 dp viewport, masked to a rounded square
  - the "Open with" row, from the plain bitmap the activity's android:icon points at
and prints what it read from the resource table and the binary manifest as evidence.
"""
import io
import struct
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def string_pool(data, off):
    ctype, hsize, csize = struct.unpack_from("<HHI", data, off)
    count, style_count, flags, ss, styles_start = struct.unpack_from("<IIIII", data, off + 8)
    utf8 = bool(flags & (1 << 8))
    offsets = struct.unpack_from("<%dI" % count, data, off + 28)
    base = off + ss
    out = []
    for o in offsets:
        p = base + o
        if utf8:
            n = data[p]; p += 1
            if n & 0x80:
                n = ((n & 0x7F) << 8) | data[p]; p += 1
            n2 = data[p]; p += 1
            if n2 & 0x80:
                p += 1
            out.append(data[p:p + n].decode("utf-8", "replace"))
        else:
            n = struct.unpack_from("<H", data, p)[0]; p += 2
            out.append(data[p:p + n * 2].decode("utf-16-le", "replace"))
    return out


def entries(arsc):
    """(type, key) -> (path, resource id) for every simple value the table names."""
    ctype, hsize, csize = struct.unpack_from("<HHI", arsc, 0)
    pkg_id = None
    strings = string_pool(arsc, hsize)
    found = {}
    pos = hsize
    while pos < len(arsc) - 8:
        t, h, s = struct.unpack_from("<HHI", arsc, pos)
        if t == 0x0200:
            pkg_id = struct.unpack_from("<I", arsc, pos + 8)[0]
            type_off, last_type, key_off, last_key = struct.unpack_from("<IIII", arsc, pos + 268)
            type_names = string_pool(arsc, pos + type_off)
            key_names = string_pool(arsc, pos + key_off)
            cpos = pos + h
            while cpos < pos + s - 8:
                t2, h2, s2 = struct.unpack_from("<HHI", arsc, cpos)
                if t2 == 0x0201:
                    tid = arsc[cpos + 8]
                    entry_count, entries_start = struct.unpack_from("<II", arsc, cpos + 12)
                    offs = struct.unpack_from("<%dI" % entry_count, arsc, cpos + h2)
                    tname = type_names[tid - 1] if tid - 1 < len(type_names) else "?%d" % tid
                    for i, eo in enumerate(offs):
                        if eo == 0xFFFFFFFF:
                            continue
                        e = cpos + entries_start + eo
                        esize, eflags, ekey = struct.unpack_from("<HHI", arsc, e)
                        key = key_names[ekey] if ekey < len(key_names) else "?%d" % ekey
                        vsize, res0, dtype, vdata = struct.unpack_from("<HBBI", arsc, e + esize)
                        if dtype == 0x03:
                            found[(tname, key)] = (strings[vdata],
                                                   (pkg_id << 24) | (tid << 16) | i)
                cpos += s2
        pos += s
    return found



def axml_inset(xml):
    """The android:inset value in dp from the <inset> element of a binary XML, or None."""
    ctype, hsize, csize = struct.unpack_from("<HHI", xml, 0)
    strings, resmap = [], []
    pos = hsize
    while pos < len(xml) - 8:
        t, h, s = struct.unpack_from("<HHI", xml, pos)
        if t == 0x0001:
            strings = string_pool(xml, pos)
        elif t == 0x0180:
            n = (s - h) // 4
            resmap = list(struct.unpack_from("<%dI" % n, xml, pos + h))
        elif t == 0x0102:
            ns, name = struct.unpack_from("<II", xml, pos + 16)
            attr_start, attr_size, attr_count = struct.unpack_from("<HHH", xml, pos + 24)
            el = strings[name] if name < len(strings) else "?"
            if el == "inset":
                ap = pos + 16 + attr_start
                for _ in range(attr_count):
                    a_ns, a_name, a_raw, a_tsize, a_res0, a_type, a_data = struct.unpack_from("<IIIHBBI", xml, ap)
                    key = strings[a_name] if a_name < len(strings) else ""
                    if key == "inset" and a_type == 0x05:      # TYPE_DIMENSION: (value << 8) | unit
                        unit = a_data & 0xFF
                        value = a_data >> 8
                        print("  inset attribute: %d, unit code %d (1 = dp)" % (value, unit))
                        return value
                    ap += 20          # ns, name, rawValue, typedValue(size, res0, dataType, data)
        pos += s
    return None


def png(z, path):
    return Image.open(io.BytesIO(z.read(path))).convert("RGBA")


def masked(img, px, radius=0.22):
    m = Image.new("L", (px, px), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, px - 1, px - 1), radius=int(px * radius), fill=255)
    out = img.copy()
    out.putalpha(m)
    return out


def main():
    apk, out = sys.argv[1], sys.argv[2]
    z = zipfile.ZipFile(apk)
    table = entries(z.read("resources.arsc"))

    icon_xml, icon_id = table[("mipmap", "ic_launcher")]
    print("mipmap/ic_launcher -> %s (0x%08x)" % (icon_xml, icon_id))
    xml = z.read(icon_xml)
    layers = {}
    for name in ("ic_launcher_backdrop", "ic_launcher_foreground", "ic_open_with"):
        if ("drawable", name) in table:
            layers[name] = table[("drawable", name)]
            print("drawable/%-24s -> %s (0x%08x)" % (name, layers[name][0], layers[name][1]))
    for name in ("ic_launcher_backdrop", "ic_launcher_foreground", "ic_launcher_icon"):
        if ("drawable", name) not in table:
            print("drawable/%-24s absent" % name)

    # the inset the adaptive foreground is drawn at, parsed out of the binary icon XML
    inset = axml_inset(xml)
    print("foreground inset read from the icon XML:", inset, "dp")

    # what the manifest says the activity's icon is
    man = z.read("AndroidManifest.xml")
    for name in ("ic_open_with", "ic_launcher"):
        if ("drawable", name) in table:
            rid = table[("drawable", name)][1]
            print("manifest references drawable/%s (0x%08x): %s"
                  % (name, rid, struct.pack("<I", rid) in man))

    bg = png(z, layers["ic_launcher_backdrop"][0])
    fg = png(z, layers["ic_launcher_foreground"][0])

    S = 1024
    canvas = bg.resize((S, S), Image.LANCZOS).copy()
    inner = int(round(S * (108 - 2 * (inset or 0)) / 108.0))
    off = (S - inner) // 2
    canvas.alpha_composite(fg.resize((inner, inner), Image.LANCZOS), (off, off))
    view = canvas.crop((off, off, off + inner, off + inner))

    W, H = 1180, 780
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    h1 = ImageFont.truetype(FB, 27)
    lab = ImageFont.truetype(F, 22)
    cap = ImageFont.truetype(F, 20)
    d.text((56, 34), "MeroPDF Editor 1.0.7 - both icon surfaces, from the APK's own resources", font=h1, fill=(25, 25, 25))

    # row 1: 192
    d.text((56, 96), "layers composited", font=lab, fill=(90, 90, 90))
    d.text((336, 96), "72 dp viewport, masked (shape approximate)", font=lab, fill=(90, 90, 90))
    tile192 = canvas.resize((192, 192), Image.LANCZOS)
    sheet.paste(tile192, (56, 128), tile192)
    view192 = masked(view.resize((192, 192), Image.LANCZOS), 192)
    sheet.paste(view192, (336, 128), view192)

    # row 2: 48, actual size
    d.text((56, 350), "the same two at 48 px, the size a home screen uses", font=lab, fill=(90, 90, 90))
    tile48 = canvas.resize((48, 48), Image.LANCZOS)
    sheet.paste(tile48, (56, 382), tile48)
    view48 = masked(view.resize((48, 48), Image.LANCZOS), 48)
    sheet.paste(view48, (136, 382), view48)

    # the Open with row, from the activity's own bitmap
    d.text((56, 470), "Open with row, from the plain bitmap the activity's icon points at", font=lab, fill=(90, 90, 90))
    row_icon = masked(png(z, layers["ic_open_with"][0]).resize((144, 144), Image.LANCZOS), 144)
    y = 508
    sheet.paste(row_icon, (60, y), row_icon)
    d.text((220, y + 18), "Open in MeroPDF Editor", font=ImageFont.truetype(F, 38), fill=(30, 30, 30))
    d.text((220, y + 70), "MeroPDF Editor", font=ImageFont.truetype(F, 28), fill=(110, 110, 110))
    d.ellipse((W - 96, y + 50, W - 52, y + 94), outline=(150, 150, 150), width=4)

    d.text((56, H - 46),
           "Drawn from this APK's own PNGs and resource table at the sizes shown - not a device screenshot.",
           font=cap, fill=(125, 125, 125))
    sheet.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
