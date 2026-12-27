#!/usr/bin/env python3
"""Start the MeroPDF build again and print the newest runs."""
import json, time, urllib.request, urllib.error

from common import token

T = token()


def api(m, p, b=None):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request("https://api.github.com" + p, data=d, method=m)
    r.add_header("Authorization", "Bearer " + T)
    r.add_header("Accept", "application/vnd.github+json")
    if d:
        r.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


print(api("POST", "/repos/Merohsn/meropdf/actions/workflows/release.yml/dispatches", {"ref": "main"}))
time.sleep(8)
c, runs = api("GET", "/repos/Merohsn/meropdf/actions/runs?per_page=2")
for r in runs.get("workflow_runs", []):
    print(r["id"], r["status"], r["conclusion"], r["html_url"])
