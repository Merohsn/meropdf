#!/usr/bin/env python3
"""Download the run's artifact zip without leaking the token to the blob host."""
import json, sys, urllib.request, urllib.error

from common import token

T = token()
RUN = sys.argv[1]


def api(p):
    r = urllib.request.Request("https://api.github.com" + p)
    r.add_header("Authorization", "Bearer " + T)
    r.add_header("Accept", "application/vnd.github+json")
    return json.loads(urllib.request.urlopen(r, timeout=60).read())


a = api("/repos/Merohsn/meropdf/actions/runs/%s/artifacts" % RUN)["artifacts"][0]
print("artifact", a["name"], a["size_in_bytes"])


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None


op = urllib.request.build_opener(NoRedirect)
req = urllib.request.Request(a["archive_download_url"])
req.add_header("Authorization", "Bearer " + T)
try:
    op.open(req, timeout=60)
    sys.exit("expected a redirect")
except urllib.error.HTTPError as e:
    loc = e.headers["Location"]
print("blob host:", loc.split("?")[0][:70])
data = urllib.request.urlopen(loc, timeout=600).read()
open("/tmp/meropdf-artifact.zip", "wb").write(data)
print("saved", len(data), "bytes")

# unpack it, so the caller has the APK itself to check, render and publish
import hashlib, os, shutil, zipfile
out = "/tmp/art"
shutil.rmtree(out, ignore_errors=True)
os.makedirs(out)
with zipfile.ZipFile("/tmp/meropdf-artifact.zip") as z:
    z.extractall(out)
for f in sorted(os.listdir(out)):
    if f.lower().endswith(".apk"):
        path = os.path.join(out, f)
        blob = open(path, "rb").read()
        print("APK", path, len(blob), "bytes", "sha256", hashlib.sha256(blob).hexdigest())
