from vu_services import hwreport


def _mk(tmp, rel, text=""):
    p = tmp / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_firmware_log_parsing_groups_by_subsystem():
    log = ("[ 3.1] iwlwifi 0000:00:14.3: Direct firmware load for iwlwifi-9000-pu-b0-jf-b0-46.ucode failed with error -2\n"
           "[ 3.5] bluetooth hci0: Direct firmware load for intel/ibt-18-16-1.sfi failed with error -2\n"
           "[ 4.0] foo: Direct firmware load for vendor/unknown.bin failed with error -2\n")
    groups, other = hwreport.missing_firmware(log)
    assert groups["wifi"] == ["iwlwifi-9000-pu-b0-jf-b0-46.ucode"] and groups["bluetooth"] == ["intel/ibt-18-16-1.sfi"]
    assert other == ["vendor/unknown.bin"]


def test_report_statuses(tmp_path):
    s, p = tmp_path / "sys", tmp_path / "proc"
    _mk(s, "class/power_supply/BAT0/type", "Battery"); _mk(s, "class/power_supply/BAT0/capacity", "80")
    _mk(s, "class/backlight/intel_backlight/brightness", "1")
    _mk(s, "class/drm/card0-eDP-1/status", "connected"); _mk(s, "class/drm/card0-eDP-1/modes", "1920x1280\n1280x800")
    (s / "class/drm/card0").mkdir(parents=True)
    _mk(s, "power/mem_sleep", "[s2idle]")
    _mk(s, "class/bluetooth/hci0/x"); _mk(s, "bus/usb/devices/usb1/x")
    _mk(p, "asound/cards", " 0 [sofhdadsp ]: sof-hda-dsp - sof-hda-dsp\n")
    _mk(p, "asound/card0/pcm0p/info"); _mk(p, "asound/card0/pcm0c/info")
    devs = [{"name": "IPTS Touch", "touch": True, "keys": set(), "rel": False},
            {"name": "Keys", "touch": False, "keys": {"KEY_A", "KEY_VOLUMEUP"}, "rel": False}]
    log = "iwlwifi: Direct firmware load for iwlwifi-x.ucode failed with error -2"
    rep = hwreport.build(str(s), str(p), log, devs, tested={"battery"})
    st = {i["id"]: i for i in rep["items"]}
    assert st["touch"]["status"] == "detected_untested" and st["battery"]["status"] == "tested"
    assert st["bluetooth"]["status"] == "detected_untested" and st["audio_out"]["status"] == "detected_untested"
    assert st["microphone"]["status"] == "detected_untested" and st["volume_buttons"]["status"] == "detected_untested"
    assert st["display"]["detail"].startswith("eDP-1 1920x1280") and st["sleep"]["detail"] == "[s2idle]"
    assert st["wifi"]["status"] == "not_detected"            # no wireless interface appeared
    assert [i["id"] for i in rep["items"]] == hwreport.IDS
    assert "touch" in hwreport.as_text(rep)


def test_missing_firmware_marks_category(tmp_path):
    s, p = tmp_path / "sys", tmp_path / "proc"
    _mk(s, "class/net/wlan0/wireless/x"); (s / "proc").mkdir(parents=True, exist_ok=True)
    rep = hwreport.build(str(s), str(p), "mwifiex: Direct firmware load for mrvl/sd8897_uapsta.bin failed with error -2", [], tested=())
    w = {i["id"]: i for i in rep["items"]}["wifi"]
    assert w["status"] == "driver_or_firmware_missing" and w["firmware_missing"] == ["mrvl/sd8897_uapsta.bin"]
