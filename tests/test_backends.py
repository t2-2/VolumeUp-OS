import json
import pytest
from vu_settings import network, bluetooth, audio, display, power, system
from vu_services import hwdetect


def test_nmcli_terse_escaping():
    assert network.split_terse(r"*:My\:Net:80:WPA2") == ["*", "My:Net", "80", "WPA2"]


def test_wifi_list_dedupes_and_sorts():
    text = "\n".join([" :Cafe:40:WPA2", " :Cafe:70:WPA2", "*:Home:55:WPA2", " :Open:90:", " ::30:WPA2"])
    nets = network.parse_wifi_list(text)
    assert [n.ssid for n in nets] == ["Home", "Open", "Cafe"]
    assert nets[2].signal == 70 and not nets[1].secured and nets[0].in_use


def test_bluetooth_parse_and_mac_validation():
    devs = bluetooth.parse_devices("Device AA:BB:CC:DD:EE:FF My Speaker\nGarbage line")
    assert devs == [{"mac": "AA:BB:CC:DD:EE:FF", "name": "My Speaker"}]
    with pytest.raises(ValueError):
        bluetooth.disconnect("AA:BB; rm -rf /")


def test_audio_volume_and_sinks():
    assert audio.parse_volume("Volume: 0.45 [MUTED]") == (0.45, True)
    dump = json.dumps([
        {"id": 1, "type": "PipeWire:Interface:Metadata", "metadata": [{"key": "default.audio.sink", "value": {"name": "spk"}}]},
        {"id": 5, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Audio/Sink", "node.name": "spk", "node.description": "Speakers"}}},
        {"id": 6, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Audio/Source", "node.name": "mic"}}}])
    s = audio.parse_sinks(dump)
    assert len(s) == 1 and s[0].default and s[0].description == "Speakers"


def test_brightness_parse():
    assert display.parse_brightness("intel_backlight,backlight,2400,50%,4800\n") == 50


def test_battery_text_and_profiles():
    assert "charging" in power.format_battery(80, 1, 0)
    assert "1h 30m" in power.format_battery(50, 2, 5400)
    assert power.parse_profiles("* balanced:\n    Driver: x\n  power-saver:\n") == ["balanced", "power-saver"]


def test_meminfo():
    assert system.parse_meminfo("MemTotal: 1024 kB\nMemAvailable: 512 kB")["MemTotal"] == 1024 * 1024


def test_hwdetect_fake_sysfs(tmp_path):
    (tmp_path / "sys/class/dmi/id").mkdir(parents=True)
    (tmp_path / "sys/class/dmi/id/sys_vendor").write_text("Microsoft Corporation")
    (tmp_path / "sys/class/dmi/id/product_name").write_text("Surface Go 2")
    (tmp_path / "sys/class/backlight/intel").mkdir(parents=True)
    (tmp_path / "proc/bus/input").mkdir(parents=True)
    (tmp_path / "proc/bus/input/devices").write_text('N: Name="IPTS Touch"\n\nN: Name="Synaptics TouchPad"\n')
    hw = hwdetect.detect(str(tmp_path / "sys"), str(tmp_path / "proc"))
    assert hw["is_surface"] and hw["touch"] and hw["backlight"] and not hw["battery"] and not hw["bluetooth"]
    assert not hwdetect.parse_input_devices('N: Name="Elan Touchpad"\n')
