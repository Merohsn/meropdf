"""Shared settings for the MeroPDF build pipeline.

The token, the keystore and its passphrase are never in this repo. They live outside it and are
pointed at here; override any of them with the environment variable named beside it.
"""
import json
import os
import urllib.error
import urllib.request

OWNER, REPO = "Merohsn", "meropdf"
WORKFLOW = "release.yml"
BRANCH = "main"

TOKEN_FILE = os.environ.get(
    "MEROPDF_TOKEN_FILE",
    os.path.expanduser("~/.vault/github-token-for-mero-launcher-build-fb4f77/password"),
)
KEYSTORE = os.environ.get("MEROPDF_KEYSTORE", "/workspace/meropdf/keys/meropdf.p12")
STOREPASS_FILE = os.environ.get("MEROPDF_STOREPASS", "/workspace/meropdf/keys/storepass.txt")
KEY_ALIAS = "meropdf"


def token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def api(method, path, body=None):
    """Call the GitHub API with the build token. Returns (status, parsed body or error text)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("https://api.github.com" + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token())
    req.add_header("Accept", "application/vnd.github+json")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:400]
