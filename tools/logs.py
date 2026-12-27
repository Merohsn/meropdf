#!/usr/bin/env python3
"""Print the compile errors (or the tail) of a finished MeroPDF run's job log."""
import json, sys, urllib.request, urllib.error

from common import token

T = token()
RUN = sys.argv[1]


def api(p):
    r = urllib.request.Request("https://api.github.com" + p)
    r.add_header("Authorization", "Bearer " + T)
    r.add_header("Accept", "application/vnd.github+json")
    return json.loads(urllib.request.urlopen(r, timeout=60).read())


job = api("/repos/Merohsn/meropdf/actions/runs/%s/jobs" % RUN)["jobs"][0]
print("job", job["id"], job["status"], job["conclusion"])
req = urllib.request.Request("https://api.github.com/repos/Merohsn/meropdf/actions/jobs/%s/logs" % job["id"])
req.add_header("Authorization", "Bearer " + T)
try:
    log = urllib.request.urlopen(req, timeout=120).read().decode("utf-8", "replace")
except urllib.error.HTTPError as e:
    sys.exit("log not available: %s" % e.code)
lines = log.splitlines()
errs = [l for l in lines if " e: file" in l or "##[error]" in l or "FAILURE:" in l]
print("\n".join(errs[:40]) if errs else "\n".join(lines[-25:]))
