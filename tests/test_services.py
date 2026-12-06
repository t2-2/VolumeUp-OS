import json
import os
from vu_music import mpris, player, cache
from vu_services import supervisor, gestures, keys, updater


def test_restart_policy_backoff_then_give_up():
    p = supervisor.RestartPolicy(max_crashes=3, window=60)
    assert p.on_exit(0) == ("restart", 1.0)
    assert p.on_exit(5) == ("restart", 2.0)
    assert p.on_exit(10)[0] == "give_up"
    assert p.on_exit(200) == ("restart", 1.0)          # window reset after give-up


def test_restart_policy_old_crashes_expire():
    p = supervisor.RestartPolicy(max_crashes=3, window=60)
    p.on_exit(0); p.on_exit(10)
    assert p.on_exit(100)[0] == "restart"


def test_safe_mode(tmp_path):
    f = tmp_path / "cmdline"; f.write_text("boot=live quiet volumeup.safe=1")
    assert supervisor.safe_mode(str(f))
    f.write_text("boot=live quiet"); assert not supervisor.safe_mode(str(f))


def test_swipe_detector():
    d = gestures.SwipeDetector(height=1280)
    d.down(500, 10, 0.0); assert d.up(510, 300, 0.4)            # top-edge swipe down
    d.down(500, 600, 0.0); assert not d.up(500, 900, 0.4)       # not from the edge
    d.down(500, 10, 0.0); assert not d.up(500, 50, 0.4)         # too short
    d.down(500, 10, 0.0); assert not d.up(500, 300, 2.0)        # too slow
    d.down(10, 10, 0.0); assert not d.up(700, 200, 0.3)         # mostly horizontal


def test_key_actions():
    assert keys.action_for("KEY_PLAYPAUSE", 1) == ["playerctl", "play-pause"]
    assert keys.action_for("KEY_PLAYPAUSE", 2) is None           # no autorepeat for play/pause
    assert keys.action_for("KEY_VOLUMEUP", 2)[-1] == "5%+"
    assert keys.action_for("KEY_A", 1) is None and keys.action_for("KEY_MUTE", 0) is None


def test_mpris_metadata():
    t = mpris.parse_metadata({"xesam:title": "S", "xesam:artist": ["A", "B"], "xesam:album": "Al",
                              "mpris:artUrl": "https://x/y.jpg", "mpris:length": 215000000})
    assert (t.title, t.artist, t.length_us) == ("S", "A, B", 215000000)
    assert mpris.parse_metadata(None).title == ""


def test_sidra_is_default_player():
    conf = player.load_config("/nonexistent")
    assert conf["PLAYER_NAME"] == "Sidra" and conf["PLAYER_MPRIS"] == "org.mpris.MediaPlayer2.sidra"
    shipped = player.parse_conf(open("os/config/includes.chroot/etc/volumeup/player.conf").read())
    assert shipped["PLAYER_BIN"] == "sidra" and "--ozone-platform=wayland" in shipped["PLAYER_FLAGS"]
    assert player.build_command(shipped, resolver=lambda n: "/usr/bin/" + n)[0] == "/usr/bin/sidra"
    assert player.build_command(shipped, resolver=lambda n: None) is None


def test_ttl_cache(tmp_path):
    now = [0]
    c = cache.TtlCache(tmp_path / "c.json", 10, clock=lambda: now[0])
    c.set("k", {"a": 1}); assert c.get("k") == {"a": 1}
    now[0] = 11; assert c.get("k") is None
    assert cache.TtlCache(tmp_path / "c.json", 10, clock=lambda: 5).get("k") == {"a": 1}   # persisted


def test_art_cache_fetch_hit_and_prune(tmp_path):
    calls = []
    def fetch(u): calls.append(u); return b"x" * 100
    a = cache.ArtCache(tmp_path, max_bytes=250, fetch=fetch)
    p1 = a.get("https://a/1"); a.get("https://a/1"); assert len(calls) == 1
    a.get("https://a/2"); a.get("https://a/3")
    assert sum(f.stat().st_size for f in tmp_path.iterdir()) <= 250
    assert cache.ArtCache(tmp_path, fetch=lambda u: (_ for _ in ()).throw(OSError())).get("https://a/zzz") is None


def test_updater_asset_and_digest(tmp_path):
    rel = {"assets": [{"name": "Sidra-1.deb.sig"}, {"name": "Sidra-1-linux-amd64.deb", "digest": "sha256:" + "0" * 64}]}
    assert updater.pick_asset(rel)["name"].endswith("amd64.deb")
    f = tmp_path / "f"; f.write_bytes(b"abc")
    import hashlib
    good = "sha256:" + hashlib.sha256(b"abc").hexdigest()
    assert updater.verify_digest(str(f), good) is True
    assert updater.verify_digest(str(f), "sha256:" + "1" * 64) is False
    assert updater.verify_digest(str(f), None) is None
