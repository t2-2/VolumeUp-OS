"""Update mechanism for the music client (Sidra) with verified download and rollback. Runs as root via sudo
(whitelisted). On a Live USB the changes are RAM-only; they persist only on an installed system.
OS-level updates use the Debian package manager (apt) after installation - see docs/UPDATES.md."""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

API = "https://api.github.com/repos/wimpysworld/sidra/releases/latest"
DIR = "/var/lib/volumeup/updates"
STATE = os.path.join(DIR, "state.json")


def pick_asset(release):
    for a in release.get("assets", []):
        if re.search(r"linux-amd64\.deb$", a.get("name", "")):
            return a
    return None


def verify_digest(path, digest):
    """True/False, or None when no digest is published (caller must refuse to proceed silently)."""
    if not digest or not digest.startswith("sha256:"):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest() == digest[7:]


def installed_version():
    r = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "sidra"], capture_output=True, text=True)
    return r.stdout.strip() or None


def _load_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {}


def _save_state(s):
    os.makedirs(DIR, exist_ok=True)
    json.dump(s, open(STATE, "w"))


def _fetch_release():
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json"})
    return json.load(urllib.request.urlopen(req, timeout=15))


def check():
    rel = _fetch_release()
    a = pick_asset(rel)
    return {"installed": installed_version(), "latest": rel.get("tag_name"), "asset": a and a["name"],
            "has_digest": bool(a and a.get("digest"))}


def _apt_install(path):
    return subprocess.run(["apt-get", "install", "-y", "--allow-downgrades", path]).returncode == 0


def _healthy():
    r = subprocess.run(["dpkg", "-s", "sidra"], capture_output=True, text=True)
    return r.returncode == 0 and "Status: install ok installed" in r.stdout


def apply():
    rel = _fetch_release()
    a = pick_asset(rel)
    if not a:
        return {"ok": False, "error": "no suitable package in latest release"}
    os.makedirs(DIR, exist_ok=True)
    dest = os.path.join(DIR, a["name"])
    urllib.request.urlretrieve(a["browser_download_url"], dest)
    ok = verify_digest(dest, a.get("digest"))
    if ok is not True:
        os.unlink(dest)
        return {"ok": False, "error": "digest mismatch" if ok is False else "no digest published; refusing to install"}
    state = _load_state()
    previous = state.get("current")
    if _apt_install(dest) and _healthy():
        _save_state({"current": dest, "previous": previous})
        return {"ok": True, "installed": installed_version(), "rolled_back": False}
    if previous and os.path.exists(previous):
        _apt_install(previous)
        return {"ok": False, "error": "install failed; rolled back", "rolled_back": True}
    return {"ok": False, "error": "install failed; no previous package to roll back to", "rolled_back": False}


def rollback():
    prev = _load_state().get("previous")
    if not prev or not os.path.exists(prev):
        return {"ok": False, "error": "no previous version available"}
    ok = _apt_install(prev)
    if ok:
        _save_state({"current": prev, "previous": None})
    return {"ok": ok}


def main(argv=None):
    argv = argv or sys.argv[1:]
    cmds = {"check": check, "apply": apply, "rollback": rollback}
    if len(argv) != 1 or argv[0] not in cmds:
        print("usage: volumeup-update {check|apply|rollback}", file=sys.stderr)
        return 2
    try:
        print(json.dumps(cmds[argv[0]]()))
        return 0
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
