#!/usr/bin/env python3
"""Print the state of a MeroPDF workflow run."""
import json, sys, urllib.request

from common import token

T = token()
RUN = sys.argv[1]


def api(p):
    r = urllib.request.Request("https://api.github.com" + p)
    r.add_header("Authorization", "Bearer " + T)
    r.add_header("Accept", "application/vnd.github+json")
    return json.loads(urllib.request.urlopen(r, timeout=60).read())


run = api("/repos/Merohsn/meropdf/actions/runs/%s" % RUN)
print("run", run["id"], run["status"], run["conclusion"], run["html_url"])
for j in api("/repos/Merohsn/meropdf/actions/runs/%s/jobs" % RUN).get("jobs", []):
    done = [s["name"] + ":" + s["status"] for s in j["steps"] if s["status"] != "pending"]
    print(j["name"], j["status"], j["conclusion"], "|", ", ".join(done))
