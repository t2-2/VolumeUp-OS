"""Regression tests for the failed CI build (Surface packages not locatable, swallowed lb exit code, ISO not found)."""
import os
import re
import subprocess
import tempfile
import time
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda p: open(os.path.join(ROOT, p)).read()  # noqa: E731


def test_lb_config_is_correct_for_trixie_uefi():
    c = R("os/auto/config")
    for needle in ('--distribution trixie', '--architectures amd64', '--debootstrap-options "--include=ca-certificates,gnupg"',
                   '--bootloaders grub-efi', '--iso-volume "VOLUMEUP"', 'non-free-firmware'):
        assert needle in c, needle


def test_lb_build_cannot_hide_failures():
    b = R("os/auto/build")
    assert b.startswith("#!/bin/bash") and "pipefail" in b      # `lb build | tee` must propagate lb's exit status


def test_surface_repository_and_key_setup():
    p = R("scripts/prepare.sh")
    assert "gpg --dearmor" in p and "pkg.surfacelinux.com/debian release main" in p
    assert "surface.key.chroot" in p and "includes.chroot_before_packages/etc/apt/trusted.gpg.d/linux-surface.gpg" in p
    assert "master/pkg/keys/surface.asc" in p
    assert "[arch=amd64]" in p


def test_surface_packages_are_required_and_verified_not_dropped():
    pre = R("scripts/preflight.sh")
    assert "linux-image-surface" in pre and "iptsd" in pre and "libwacom-surface" in pre
    assert "VOLUMEUP_ALLOW_GENERIC_KERNEL" in pre            # documented fallback, opt-in only
    assert "apt-get \"${APT[@]}\" -s install" in pre         # dependency simulation
    base = R("os/config/package-lists/volumeup.list.chroot")
    assert "linux-image-surface" not in base                 # resolved (and required) by preflight, never silently removed
    assert "FATAL: linux-image-surface not found" in pre


def test_kernel_is_selected_deterministically_and_live_build_kernel_step_is_not_disabled():
    assert "--linux-packages none" not in R("os/auto/config")          # that skipped the kernel in the live tree
    h = R("os/config/hooks/live/0200-volumeup.hook.chroot")
    assert 'vmlinuz-$KV-amd64' in h and 'initrd.img-$KV-amd64' in h and "dpkg -L" in h
    assert "FATAL: linux-image-surface is not installed" in h             # never silently ship the stock kernel
    b = R("scripts/build.sh")
    assert "os/binary/live/vmlinuz" in b and "os/binary/live/initrd" in b


def test_sidra_is_fetched_and_verified_on_host():
    f = R("scripts/fetch-sidra.sh")
    assert "latest-linux.yml" in f and "sha512" in f and "mismatch" in f
    h = R("os/config/hooks/live/0100-sidra.hook.chroot")
    assert "/opt/Sidra/sidra" in h and "not found" in h      # ldd check fails the build on missing libraries


def test_build_script_detects_iso_and_checksums():
    b = R("scripts/build.sh")
    assert "find os -maxdepth 2 -name '*.iso' -size +1M" in b and "sha256sum -c" in b and "ERROR: live-build finished but produced no ISO" in b


def test_workflow_builds_on_trixie_and_uploads_artifacts():
    wf = yaml.safe_load(R(".github/workflows/build-iso.yml"))
    job = wf["jobs"]["build-iso"]
    runs = "\n".join(s.get("run", "") for s in job["steps"])
    assert "debian:trixie" in runs and "--privileged" in runs and "scripts/ci-build.sh" in runs
    ups = [s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact")]
    assert any("*.iso" in s["with"]["path"] and "*.sha256" in s["with"]["path"] for s in ups)
    assert any(s.get("if") == "failure()" and "build.log" in s["with"]["path"] for s in ups)
    ci = R("scripts/ci-build.sh")
    assert 'VERSION_CODENAME" = trixie' in ci and "dpkg --print-architecture" in ci and "check-iso.sh" in ci


def _run(script, args, env_sub=None):
    text = R(script)
    for a, b in (env_sub or {}).items():
        text = text.replace(a, b)
    with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as f:
        f.write(text)
    try:
        return subprocess.run(["sh", f.name, *args], capture_output=True, text=True).returncode
    finally:
        os.unlink(f.name)


def test_config_helper_refuses_bad_input():
    s = "os/config/includes.chroot/usr/local/sbin/volumeup-config-root"
    for args in (["language", "fr"], ["language"], ["timezone", "../../etc/passwd"], ["timezone", "Asia/Jerusalem; reboot"],
                 ["timezone", ""], ["rm"], []):
        assert _run(s, args) == 2, args


def test_recover_helper_refuses_unknown_action():
    assert _run("recovery/volumeup-recover-root", ["format-disk"]) == 2


def test_install_guard_requires_fresh_confirmation(tmp_path):
    s = "os/config/includes.chroot/usr/local/sbin/volumeup-install-guard"
    sub = {"/run/user": str(tmp_path)}
    assert _run(s, [], sub) == 1                                  # nothing confirmed -> abort before any disk change
    (tmp_path / "1000").mkdir()
    f = tmp_path / "1000" / "volumeup-install-confirmed"; f.write_text("/dev/mmcblk0 1")
    assert _run(s, [], sub) == 0                                  # fresh confirmation
    old = time.time() - 3 * 3600; os.utime(f, (old, old))
    assert _run(s, [], sub) == 1                                  # stale confirmation


def test_installer_never_erases_without_explicit_choice():
    p = yaml.safe_load(R("os/config/includes.chroot/etc/calamares/modules/partition.conf"))
    assert p["initialPartitioningChoice"] == "none" and p["defaultPartitionTableType"] == "gpt" and p["efiSystemPartition"] == "/boot/efi"
    s = yaml.safe_load(R("os/config/includes.chroot/etc/calamares/settings.conf"))
    assert s["prompt-install"] is True and s["branding"] == "volumeup"
    ex = [x for blk in s["sequence"] if "exec" in blk for x in blk["exec"]]
    assert ex.index("shellprocess@guard") < ex.index("partition")
    assert ex.index("bootloader") < ex.index("shellprocess@efifallback") and "unpackfs" in ex
    assert {i["id"] for i in s["instances"]} == {"guard", "postinstall", "efifallback"}


def test_installed_system_boots_into_volumeup():
    post = R("os/config/includes.chroot/usr/local/sbin/volumeup-postinstall")
    assert "useradd" in post and "volumeup-session.service" in post and "session.env" in post
    assert "volumeup-install-confirmed" not in post


def test_disk_parser_excludes_live_usb_and_loops():
    from vu_settings.disks import parse_disks
    js = '{"blockdevices":[{"name":"mmcblk0","size":"62537072640","model":"","type":"disk","rm":false,"tran":null},' \
         '{"name":"sda","size":"16000000000","model":"USB Stick","type":"disk","rm":true,"tran":"usb"},' \
         '{"name":"loop0","size":"1","type":"loop","rm":false}]}'
    d = parse_disks(js, live_disks={"sda"})
    assert [x["name"] for x in d] == ["mmcblk0"] and d[0]["size_gb"] == 62.5
    assert parse_disks(js)[1]["removable"] is True
