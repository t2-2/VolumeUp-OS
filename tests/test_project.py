"""Project-level checks: branding, architecture decisions and the 'no fake features' rules."""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_FACING = ["README.md", "docs", "ui", "branding", "os/config/includes.chroot/etc", "os/auto", "installer",
               "os/config/package-lists", "os/config/hooks", ".github/workflows"]


def _files(paths):
    for p in paths:
        full = os.path.join(ROOT, p)
        if os.path.isfile(full):
            yield full
        else:
            for dp, _, fns in os.walk(full):
                for fn in fns:
                    if fn.endswith((".png", ".pyc")):
                        continue
                    yield os.path.join(dp, fn)


def test_no_old_brand_in_user_facing_files():
    bad = [f for f in _files(USER_FACING) if re.search(r"apple\s*station", open(f, errors="ignore").read(), re.I)]
    assert not bad, bad


def test_product_name_everywhere():
    assert 'NAME="VolumeUp OS"' in open(os.path.join(ROOT, "os/config/includes.chroot/etc/os-release")).read()
    assert '"VolumeUp OS"' in open(os.path.join(ROOT, "os/auto/config")).read()
    assert 'iso-volume "VOLUMEUP"' in open(os.path.join(ROOT, "os/auto/config")).read()
    assert "VolumeUp OS" in open(os.path.join(ROOT, "os/config/includes.chroot/usr/share/plymouth/themes/volumeup/volumeup.plymouth")).read()


def test_cage_is_the_compositor_and_no_desktop_environment():
    unit = open(os.path.join(ROOT, "os/config/includes.chroot/etc/systemd/system/volumeup-session.service")).read()
    assert "/usr/bin/cage" in unit
    pkgs = open(os.path.join(ROOT, "os/config/package-lists/volumeup.list.chroot")).read().split()
    assert "cage" in pkgs
    for banned in ("gnome-shell", "plasma-desktop", "kde-plasma-desktop", "xfce4", "task-gnome-desktop", "sway"):
        assert banned not in pkgs


def test_volumeup_music_is_not_shipped():
    """VolumeUp Music is a future, separate project: nothing may reference it as a feature."""
    hits = []
    for f in _files(["ui", "settings", "music", "services", "os", "installer", "recovery", "scripts"]):
        if re.search(r"volumeup[\s_-]*music", open(f, errors="ignore").read(), re.I):
            hits.append(f)
    assert not hits, hits
    assert "VolumeUp Music" in open(os.path.join(ROOT, "docs/ROADMAP.md")).read()


def test_setup_is_idempotent_and_validates():
    for _ in range(2):
        r = subprocess.run(["bash", "scripts/setup.sh"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert "validation OK" in r.stdout


def test_validator_detects_missing_file():
    target = os.path.join(ROOT, "recovery/volumeup-recover")
    data = open(target).read()
    os.remove(target)
    try:
        r = subprocess.run(["bash", "scripts/validate.sh", "generated"], cwd=ROOT, capture_output=True, text=True)
        assert r.returncode != 0 and "volumeup-recover" in r.stdout
    finally:
        open(target, "w").write(data); os.chmod(target, 0o755)


def test_branding_generates(tmp_path):
    subprocess.run(["python3", "branding/generate.py", str(tmp_path)], cwd=ROOT, check=True, capture_output=True)
    assert (tmp_path / "logo.png").stat().st_size > 1000
