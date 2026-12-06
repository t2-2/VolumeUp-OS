import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = "os/config/includes.chroot/usr/share/plymouth/themes/volumeup"
R = lambda p: open(os.path.join(ROOT, p)).read()  # noqa: E731


def test_splash_script_is_balanced_and_animated():
    s = R(f"{THEME}/volumeup.script")
    assert s.count("{") == s.count("}") and s.count("(") == s.count(")")
    for needle in ("Image(\"logo.png\")", "Image(\"bar.png\")", "Plymouth.SetRefreshFunction(refresh)",
                   "Plymouth.SetBootProgressFunction", "Math.Sin", "SetOpacity", ".Scale("):
        assert needle in s, needle
    assert "Window.SetBackgroundTopColor" in s


def test_theme_descriptor_points_to_script_module():
    d = R(f"{THEME}/volumeup.plymouth")
    assert "ModuleName=script" in d and "ScriptFile=/usr/share/plymouth/themes/volumeup/volumeup.script" in d
    assert "Name=VolumeUp OS" in d


def test_stage_installs_splash_art_and_grub_background(tmp_path):
    out = tmp_path / "b"
    subprocess.run(["python3", "branding/generate.py", str(out)], cwd=ROOT, check=True, capture_output=True)
    for f in ("logo.png", "bar.png", "grub-bg.png"):
        assert (out / f).stat().st_size > 200, f
    st = R("scripts/stage.sh")
    assert 'build/branding/bar.png "$THEME/bar.png"' in st and "grub-bg.png" in st
    g = R("os/config/includes.chroot/etc/default/grub.d/volumeup.cfg")
    assert "GRUB_BACKGROUND=" in g and "splash" in g


def test_splash_is_applied_before_initramfs_is_built():
    h = R("os/config/hooks/live/0200-volumeup.hook.chroot")
    assert h.index("plymouth-set-default-theme volumeup") < h.index("update-initramfs -c -k all")
    assert re.search(r"quiet splash", R("os/auto/config"))
