#!/usr/bin/env python3
"""Generate the original VolumeUp OS artwork (no third-party or Apple assets): logo, icon, wallpaper.
Usage: generate.py <output-dir>"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BG, CHARCOAL, GRAPHITE, WHITE, GRAY = "#0b0b0c", "#161618", "#323237", "#f2f2f3", "#8e8e93"
SS = 4  # supersampling for smooth edges


def font(size):
    for p in ("/usr/share/fonts/truetype/inter/Inter-Bold.ttf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def icon(size=512):
    s = size * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=CHARCOAL, outline=GRAPHITE, width=max(2, s // 128))
    u = s / 100.0
    # speaker body + cone
    d.rectangle([22 * u, 41 * u, 34 * u, 59 * u], fill=WHITE)
    d.polygon([(34 * u, 41 * u), (52 * u, 27 * u), (52 * u, 73 * u), (34 * u, 59 * u)], fill=WHITE)
    # three rising sound arcs
    for i, r in enumerate((16, 26, 36)):
        box = [52 * u - r * u, 50 * u - r * u, 52 * u + r * u, 50 * u + r * u]
        d.arc(box, -45, 45, fill=WHITE if i < 3 else GRAY, width=int(4.2 * u))
    return im.resize((size, size), Image.LANCZOS)


def logo():
    ic = icon(220)
    w, h = 760, 260
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im.alpha_composite(ic, (20, 20))
    d = ImageDraw.Draw(im)
    d.text((270, 78), "VolumeUp", font=font(84), fill=WHITE)
    d.text((274, 168), "OS", font=font(40), fill=GRAY)
    return im


def wallpaper(w=1920, h=1080):
    im = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(im)
    for i in range(6):  # faint concentric arcs
        r = 260 + i * 150
        d.arc([w - r - 80, h // 2 - r, w - 80 + r, h // 2 + r], 135, 225, fill=CHARCOAL, width=6)
    return im


def bar(w=24, h=240):
    """White pill used by the animated boot splash (equalizer bars); the splash scales it each frame."""
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=w * SS // 2, fill=WHITE)
    return im.resize((w, h), Image.LANCZOS)


def grub_background(w=1920, h=1080):
    im = Image.new("RGB", (w, h), BG)
    lg = logo()
    im.paste(lg, ((w - lg.width) // 2, (h - lg.height) // 2 - 40), lg)
    return im


def main(out):
    os.makedirs(out, exist_ok=True)
    logo().save(os.path.join(out, "logo.png"))
    icon(512).save(os.path.join(out, "icon-512.png"))
    icon(128).save(os.path.join(out, "icon-128.png"))
    wallpaper().save(os.path.join(out, "wallpaper-1920x1080.png"))
    bar().save(os.path.join(out, "bar.png"))
    grub_background().save(os.path.join(out, "grub-bg.png"))
    print("branding written to", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/branding")
