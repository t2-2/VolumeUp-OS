#!/usr/bin/env python3
"""SIMULATED preview of the animated boot splash (not real Plymouth output): mirrors the math in volumeup.script.
Usage: preview_splash.py <branding-dir-with-logo.png-and-bar.png> <out.png> [width height]"""
import math
import sys

from PIL import Image

NB = 9


def frame(logo, bar, sw, sh, frame_no, progress):
    k = min(1.0, sw * 0.8 / logo.width, sh * 0.45 / logo.height)
    lg = logo.resize((int(logo.width * k), int(logo.height * k)), Image.LANCZOS) if k < 1 else logo
    lw, lh = lg.size
    lx, ly = (sw - lw) / 2, sh * 0.5 - lh * 0.8
    bw = max(6, int(lw * 0.035)); gap = int(bw * 0.9)
    bx0 = (sw - (NB * bw + (NB - 1) * gap)) / 2
    max_h, min_h = int(lh * 0.55), int(bw * 1.3)
    base_y = int(ly + lh + max_h + lh * 0.12)
    t = frame_no / 50.0
    fade = min(1.0, t / 0.9)
    energy = 0.35 + 0.65 * min(1.0, progress)
    im = Image.new("RGB", (sw, sh), (11, 11, 12))
    a = lg.copy(); a.putalpha(a.getchannel("A").point(lambda v: int(v * fade)))
    im.paste(a, (int(lx), int(ly)), a)
    for i in range(NB):
        f = (0.6 * (0.5 + 0.5 * math.sin(t * 4.2 + i * 0.75)) + 0.4 * (0.5 + 0.5 * math.sin(t * 2.3 - i * 1.3))) * energy
        h = int(min_h + (max_h - min_h) * f)
        b = bar.resize((bw, h), Image.LANCZOS)
        b.putalpha(b.getchannel("A").point(lambda v: int(v * fade)))
        im.paste(b, (int(bx0 + i * (bw + gap)), base_y - h), b)
    return im


def main(src, out, sw=640, sh=400):
    logo = Image.open(f"{src}/logo.png").convert("RGBA"); bar = Image.open(f"{src}/bar.png").convert("RGBA")
    frames = [frame(logo, bar, sw, sh, n, p) for n, p in ((15, 0.0), (75, 0.3), (130, 0.6), (190, 0.9))]
    strip = Image.new("RGB", (sw * len(frames) + 8 * (len(frames) - 1), sh), (40, 40, 44))
    for i, f in enumerate(frames):
        strip.paste(f, (i * (sw + 8), 0))
    strip.save(out)
    print("preview written to", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *(int(x) for x in sys.argv[3:5]))
