#!/usr/bin/env python3
"""Publish the finished APK as a release asset on the fork (tag mero-<version>)."""
import json, os, sys, urllib.request, urllib.error

from common import token

T = token()
OWNER, REPO = "Merohsn", "meropdf"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "1.0.1"
APK = sys.argv[2] if len(sys.argv) > 2 else "/downloads/MeroPDF-Editor-1.0.1-arm64.apk"
# The asset is named after the app, whatever the file on disk is called: pdfcraft-android-*.apk reached his file
# manager and he was right that it is not the app's name. The ABI is arm64 unless the file says otherwise.
ARCH = "armeabi-v7a" if "armeabi-v7a" in os.path.basename(APK) else "arm64"
NAME = "MeroPDF-Editor-%s-%s.apk" % (VERSION, ARCH)


def api(m, p, b=None):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request("https://api.github.com" + p, data=d, method=m)
    r.add_header("Authorization", "Bearer " + T)
    r.add_header("Accept", "application/vnd.github+json")
    if d:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=120) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]


body = {
    "tag_name": "mero-%s" % VERSION,
    "name": "MeroPDF Editor %s (arm64)" % VERSION,
    "body": ("MeroPDF Editor %s, arm64. PdfCraft for Android's interface and Rust PDF engine, "
             "renamed and repackaged as com.mero.pdfcraft so it installs beside MeroPDF+ and the "
             "old MeroPDF Editor. Amr Hassan's own artwork as the launcher icon, whole and at its "
             "own size on a pure solid white plate. Signed with the MeroPDF key, so it installs "
             "over 1.0.10." % VERSION),
    "draft": False,
    "prerelease": True,
}
code, rel = api("POST", "/repos/%s/%s/releases" % (OWNER, REPO), body)
print("release:", code, rel.get("html_url") if code < 300 else rel)
if code >= 300:
    raise SystemExit(1)

upload = rel["upload_url"].split("{")[0] + "?name=" + NAME
data = open(APK, "rb").read()
req = urllib.request.Request(upload, data=data, method="POST")
req.add_header("Authorization", "Bearer " + T)
req.add_header("Content-Type", "application/vnd.android.package-archive")
try:
    with urllib.request.urlopen(req, timeout=600) as x:
        asset = json.loads(x.read())
    print("asset:", asset["name"], asset["size"], asset["browser_download_url"])
except urllib.error.HTTPError as e:
    print("upload failed:", e.code, e.read().decode()[:300])
