"""Brightness (brightnessctl) and connected display info (sysfs DRM)."""
import glob
import os
from .util import run, have


def parse_brightness(text):
    """`brightnessctl -m` -> 'dev,class,cur,NN%,max' -> NN"""
    first = text.strip().splitlines()[0]
    return int(first.split(",")[3].rstrip("%"))


def available():
    if not have("brightnessctl"):
        return False
    try:
        return bool(run(["brightnessctl", "-m", "-c", "backlight", "info"]).strip())
    except Exception:
        return False


def get_brightness():
    return parse_brightness(run(["brightnessctl", "-m", "-c", "backlight", "info"]))


def set_brightness(percent):
    percent = max(1, min(100, int(percent)))  # never 0: a black screen is unrecoverable by touch
    run(["brightnessctl", "-c", "backlight", "set", f"{percent}%"])


def connected_displays(drm_root="/sys/class/drm"):
    out = []
    for status in sorted(glob.glob(os.path.join(drm_root, "card*-*", "status"))):
        d = os.path.dirname(status)
        try:
            if open(status).read().strip() != "connected":
                continue
            modes = open(os.path.join(d, "modes")).read().split()
        except OSError:
            continue
        out.append({"name": os.path.basename(d).split("-", 1)[1], "mode": modes[0] if modes else "?"})
    return out
