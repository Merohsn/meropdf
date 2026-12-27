#!/usr/bin/env python3
"""Check a built APK from the inside, before anything is published or installed.

  python3 tools/verify_apk.py /downloads/MeroPDF-Editor-1.0.10-arm64.apk

Prints the file's size and sha256, the package, versionName and versionCode read out of the binary
manifest, whether the APK carries the MeroPDF keystore's certificate, and the icon resources it
actually contains with the size of the card in the adaptive foreground layer.
"""
import hashlib
import io
import os
import struct
import subprocess
import sys

from PIL import Image
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_icons_in_apk as V
from common import KEYSTORE, KEY_ALIAS, STOREPASS_FILE

ICONS = ("ic_launcher_backdrop", "ic_launcher_foreground", "ic_app_mark", "ic_splash_mark",
         "ic_open_with")


def manifest(z):
    man = z.read("AndroidManifest.xml")
    strings, version = [], ("?", "?")
    pos = struct.unpack_from("<HHI", man, 0)[1]
    while pos < len(man) - 8:
        t, h, sz = struct.unpack_from("<HHI", man, pos)
        if t == 0x0001:
            strings = V.string_pool(man, pos)
        elif t == 0x0102:
            ns, nm = struct.unpack_from("<II", man, pos + 16)
            a_start, a_size, a_count = struct.unpack_from("<HHH", man, pos + 24)
            if nm < len(strings) and strings[nm] == "manifest":
                ap = pos + 16 + a_start
                name = code = "?"
                for _ in range(a_count):
                    a_ns, a_name, a_raw, a_ts, a_res0, a_type, a_data = struct.unpack_from(
                        "<IIIHBBI", man, ap)
                    key = strings[a_name] if a_name < len(strings) else ""
                    if key == "versionName" and a_type == 0x03:
                        name = strings[a_data]
                    elif key == "versionCode" and a_type == 0x10:
                        code = a_data
                    ap += 20
                version = (name, code)
        pos += sz
    package = next((s for s in strings if s.startswith("com.") and s.count(".") == 2), "?")
    return package, version


def main():
    apk = sys.argv[1]
    blob = open(apk, "rb").read()
    print("file    ", apk)
    print("size    ", len(blob), "bytes", "sha256", hashlib.sha256(blob).hexdigest())

    import zipfile
    z = zipfile.ZipFile(apk)
    package, (name, code) = manifest(z)
    print("package ", package, " versionName", name, " versionCode", code)

    with open(STOREPASS_FILE) as f:
        pw = f.read().strip()
    subprocess.run(["keytool", "-exportcert", "-keystore", KEYSTORE, "-storetype", "PKCS12",
                    "-alias", KEY_ALIAS, "-storepass", pw, "-file", "/tmp/meropdf-cert.der"],
                   check=True, stdout=subprocess.DEVNULL)
    der = open("/tmp/meropdf-cert.der", "rb").read()
    print("signed  ", "the MeroPDF keystore's certificate is in the signing block" if der in blob
          else "NOT signed with the MeroPDF keystore")

    table = V.entries(z.read("resources.arsc"))
    for want in ICONS:
        hit = table.get(("drawable", want))
        if not hit:
            print("  MISSING drawable/%s" % want)
            continue
        raw = z.read(hit[0])
        im = Image.open(io.BytesIO(raw))
        line = "  %-24s %-14s %-6s %8d bytes" % (want, "%dx%d" % im.size, im.mode, len(raw))
        if want == "ic_launcher_foreground":
            a = np.asarray(im.convert("RGBA")).astype(int)
            R, G, B = a[..., 0], a[..., 1], a[..., 2]
            red = (R > 100) & ((R - G) > 55) & ((R - B) > 45) & (a[..., 3] > 200)
            ys, xs = np.where(red)
            line += "  card %d px = %.1f%% of the canvas" % (
                xs.max() - xs.min() + 1, 100 * (xs.max() - xs.min() + 1) / im.size[0])
        if want == "ic_launcher_backdrop":
            line += "  colour %s" % (Image.open(io.BytesIO(raw)).convert("RGB").getpixel((0, 0)),)
        print(line)


if __name__ == "__main__":
    main()
