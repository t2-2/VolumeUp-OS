"""VolumeUp OS shell: Now Playing, Wi-Fi, Bluetooth, Audio, Display, Power, Language, Hardware, System/Recovery,
Updates, Installer and the Error screen. GTK4, touch-first, dark, Hebrew (RTL) by default with English available.
Every control calls a real backend; controls for hardware the machine lacks are hidden."""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

from vu_music.cache import ArtCache  # noqa: E402
from vu_music.mpris import MprisClient  # noqa: E402
from vu_music.player import load_config  # noqa: E402
from vu_services import hwreport  # noqa: E402
from vu_settings import audio, bluetooth, disks, display, locale_settings, network, power, system  # noqa: E402

from .i18n import _, is_rtl  # noqa: E402

PRODUCT = "VolumeUp OS"
CSS = b"""
window, .page { background: #0b0b0c; color: #f2f2f3; font-family: Inter, "Noto Sans Hebrew", sans-serif; font-size: 18px; }
.title { font-size: 28px; font-weight: 700; } .sub { color: #8e8e93; } .big { font-size: 34px; font-weight: 700; }
button { min-height: 64px; min-width: 64px; padding: 6px 18px; border-radius: 16px; border: none;
         background: #232326; color: #f2f2f3; box-shadow: none; }
button:hover, button:focus { background: #323237; } button.primary { background: #f2f2f3; color: #0b0b0c; }
button.danger { background: #8b1e1e; color: #ffffff; } button.nav-on { background: #f2f2f3; color: #0b0b0c; }
scale trough { min-height: 10px; background: #323237; border-radius: 6px; } scale highlight { background: #f2f2f3; border-radius: 6px; }
scale slider { min-width: 34px; min-height: 34px; background: #f2f2f3; border-radius: 17px; }
entry { min-height: 56px; background: #161618; color: #f2f2f3; border-radius: 14px; padding: 0 14px; }
list, row { background: transparent; } row { padding: 4px; border-radius: 14px; } row:selected { background: #232326; }
.err { color: #ff9f0a; } .warn { color: #ff453a; font-weight: 700; } .ok { color: #30d158; }
"""
HE_ROWS = ["1234567890", "קראטוןםפ", "שדגכעיחלךף", "זסבהנמצתץ"]
EN_ROWS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm"]


def bg(fn, done):
    """Run fn in a thread; call done(result, error) on the GTK main loop."""
    def work():
        try:
            res, err = fn(), None
        except Exception as e:  # noqa: BLE001 - surfaced to the user
            res, err = None, e
        GLib.idle_add(done, res, err)
    threading.Thread(target=work, daemon=True).start()


def label(text, css=None):
    l = Gtk.Label(label=text, xalign=0.0, wrap=True)
    if css:
        l.add_css_class(css)
    return l


def button(text, cb, css=None):
    b = Gtk.Button(label=text)
    if css:
        b.add_css_class(css)
    b.connect("clicked", lambda *_a: cb())
    return b


def ltr(widget):
    """Media controls and sliders keep left-to-right orientation, as on every player."""
    widget.set_direction(Gtk.TextDirection.LTR)
    return widget


def vbox(spacing=12, margin=20):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    b.set_margin_top(margin); b.set_margin_bottom(margin); b.set_margin_start(margin); b.set_margin_end(margin)
    return b


def scrolled(child):
    s = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    s.set_child(child)
    s.add_css_class("page")
    return s


def clear(box):
    while (c := box.get_first_child()):
        box.remove(c)


class OSK(Gtk.Box):
    """On-screen keyboard (Cage provides none): Hebrew and English rows, appends to / deletes from the bound entry."""

    def __init__(self, entry, on_enter, hebrew=False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        ltr(self)
        self.entry, self.on_enter, self.shift, self.hebrew = entry, on_enter, False, hebrew
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.append(self.rows)
        self._build()

    def _row(self, names):
        r = ltr(Gtk.Box(spacing=6, homogeneous=True))  # physical key order stays left-to-right, also for Hebrew
        for n in names:
            lbl = {"SHIFT": _("Shift"), "SPACE": _("space"), "BKSP": _("Del"), "ENTER": _("OK"), "LANG": _("HE/EN")}.get(n, n)
            b = Gtk.Button(label=lbl)
            b.connect("clicked", self._press, n)
            r.append(b)
        self.rows.append(r)

    def _build(self):
        clear(self.rows)
        for row in (HE_ROWS if self.hebrew else EN_ROWS):
            self._row(list(row))
        self._row(["LANG", "SHIFT", ".", "-", "_", "@", "SPACE", "BKSP", "ENTER"])

    def _press(self, _b, n):
        t = self.entry.get_text()
        if n == "LANG":
            self.hebrew = not self.hebrew; self._build(); return
        if n == "SHIFT":
            self.shift = not self.shift
        elif n == "BKSP":
            self.entry.set_text(t[:-1])
        elif n == "SPACE":
            self.entry.set_text(t + " ")
        elif n == "ENTER":
            self.on_enter()
        else:
            self.entry.set_text(t + (n.upper() if self.shift and not self.hebrew else n))
            self.shift = False
        self.entry.set_position(-1)


class Shell(Gtk.ApplicationWindow):
    def __init__(self, app, screen, reason):
        super().__init__(application=app, title=PRODUCT)
        self.app_, self.reason = app, reason
        self.hw = self._hw()
        self.live = os.path.exists("/run/live")
        self.player = MprisClient(load_config()["PLAYER_MPRIS"])
        self.art = ArtCache(os.path.expanduser("~/.cache/volumeup/art"))
        self.nav = {}
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.add_css_class("page")
        head = Gtk.Box(spacing=12); head.set_margin_top(12); head.set_margin_start(20); head.set_margin_end(20)
        self.l_title = label(PRODUCT, "title"); self.l_title.set_hexpand(True)
        self.l_clock = label("", "sub")
        for w in (self.l_title, self.l_clock, button(_("Back to Music"), lambda: app.finish(0), "primary")):
            head.append(w)
        root.append(head)
        navrow = Gtk.Box(spacing=8)
        navrow.set_margin_start(20); navrow.set_margin_end(20); navrow.set_margin_top(8)
        navscroll = Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True)
        navscroll.set_child(navrow)
        root.append(navscroll)
        self.stack = Gtk.Stack(vexpand=True)
        root.append(self.stack)
        self.set_child(root)
        pages = [("now", _("Now Playing"), self.p_now), ("wifi", _("Wi-Fi"), self.p_wifi)]
        if self.hw.get("bluetooth", True):
            pages.append(("bt", _("Bluetooth"), self.p_bt))
        pages.append(("audio", _("Audio"), self.p_audio))
        if display.available():
            pages.append(("display", _("Display"), self.p_display))
        pages += [("power", _("Power"), self.p_power), ("lang", _("Language"), self.p_lang), ("hw", _("Hardware"), self.p_hw),
                  ("system", _("System"), self.p_system), ("updates", _("Updates"), self.p_updates)]
        if self.live:
            pages.append(("install", _("Install"), self.p_install))
        for key, title, fn in pages:
            self.stack.add_named(scrolled(fn()), key)
            b = button(title, lambda k=key: self.show(k)); self.nav[key] = b; navrow.append(b)
        self.stack.add_named(scrolled(self.p_error()), "error")
        self.set_default_size(1280, 800)  # fallback size when no compositor honours fullscreen
        self.fullscreen()
        self.show("error" if screen == "error" else screen if screen in self.nav else "now")
        self._clock()
        GLib.timeout_add_seconds(1, self._tick)
        GLib.timeout_add_seconds(30, self._clock)

    # ---- helpers
    def _hw(self):
        try:
            return json.load(open("/run/volumeup/hw.json"))
        except (OSError, ValueError):
            return {}

    def _clock(self):
        self.l_clock.set_label(locale_settings.format_now())
        return True

    def show(self, key):
        self.stack.set_visible_child_name(key)
        for k, b in self.nav.items():
            (b.add_css_class if k == key else b.remove_css_class)("nav-on")
        getattr(self, f"r_{key}", lambda: None)()

    def status(self, widget, text, error=False):
        widget.set_label(text)
        (widget.add_css_class if error else widget.remove_css_class)("err")

    # ---- Now Playing
    def p_now(self):
        b = vbox()
        self.art_pic = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, height_request=300, can_shrink=True)
        self.l_np_title, self.l_artist = label(_("Nothing playing"), "big"), label("", "sub")
        self.prog = ltr(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1))
        self.prog.set_draw_value(False)
        self.prog.connect("change-value", self._on_seek)
        row = ltr(Gtk.Box(spacing=12, homogeneous=True))
        self.b_play = button(_("Play"), lambda: self._ctl("play_pause"), "primary")
        for w in (button(_("Previous"), lambda: self._ctl("previous")), self.b_play, button(_("Next"), lambda: self._ctl("next"))):
            row.append(w)
        self.l_np_status = label("", "sub")
        self.vol = ltr(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1))
        self.vol.set_draw_value(False); self._vol_lock = False
        self.vol.connect("value-changed", lambda s: None if self._vol_lock else bg(lambda: audio.set_volume(s.get_value() / 100), lambda *_a: None))
        for w in (self.art_pic, self.l_np_title, self.l_artist, self.prog, row, label(_("Volume"), "sub"), self.vol,
                  button(_("Open Library, Search and Queue"), lambda: self.app_.finish(0)), self.l_np_status):
            b.append(w)
        return b

    def _ctl(self, name):
        bg(lambda: getattr(self.player, name)(),
           lambda _r, e: e and self.status(self.l_np_status, _("Player control failed: {err}").format(err=e), True))

    def _on_seek(self, _s, _t, value):
        try:
            self.player.seek_to(value)
        except Exception as e:  # noqa: BLE001
            self.status(self.l_np_status, _("Seek not supported: {err}").format(err=e), True)
        return False

    def _tick(self):
        if self.stack.get_visible_child_name() != "now":
            return True
        try:
            if not self.player.available():
                self.l_np_title.set_label(_("Music player not running")); self.l_artist.set_label("")
                return True
            t = self.player.track()
            self.l_np_title.set_label(t.title or _("Nothing playing"))
            self.l_artist.set_label(" - ".join(x for x in (t.artist, t.album) if x))
            self.b_play.set_label(_("Pause") if self.player.status() == "Playing" else _("Play"))
            if t.length_us:
                self.prog.set_range(0, t.length_us); self.prog.set_value(self.player.position_us())
            if t.art_url and t.art_url != getattr(self, "_art_url", None):
                self._art_url = t.art_url
                bg(lambda: self.art.get(t.art_url), lambda p, _e: p and self.art_pic.set_filename(str(p)))
            v, _m = audio.get_volume(); self._vol_lock = True; self.vol.set_value(v * 100); self._vol_lock = False
            self.l_np_status.set_label("")
        except Exception as e:  # noqa: BLE001
            self.status(self.l_np_status, str(e), True)
        return True

    # ---- Wi-Fi
    def p_wifi(self):
        b = vbox()
        self.wifi_status = label("", "sub")
        self.wifi_list = Gtk.ListBox(); self.wifi_list.connect("row-activated", self._wifi_pick)
        self.wifi_pw = Gtk.Entry(visibility=False, placeholder_text=_("Password")); self.wifi_ssid = None
        self.wifi_box = vbox(8, 0)
        self.wifi_box.append(self.wifi_pw); self.wifi_box.append(OSK(self.wifi_pw, self._wifi_connect)); self.wifi_box.set_visible(False)
        for w in (self.wifi_status, button(_("Scan for networks"), lambda: self.r_wifi(True)), self.wifi_list, self.wifi_box):
            b.append(w)
        return b

    def r_wifi(self, rescan=False):
        self.status(self.wifi_status, _("Scanning...") if rescan else _("Loading..."))
        def done(nets, err):
            if err:
                return self.status(self.wifi_status, _("Wi-Fi unavailable: {err}").format(err=err), True)
            clear(self.wifi_list)
            for n in nets:
                l = Gtk.Label(label=f"{'* ' if n.in_use else ''}{n.ssid}   {n.signal}%   {_('secured') if n.secured else _('open')}", xalign=0)
                l.ssid, l.secured = n.ssid, n.secured
                self.wifi_list.append(l)
            try:
                self.status(self.wifi_status, _("Connectivity: {state}").format(state=network.connectivity()))
            except Exception as e:  # noqa: BLE001
                self.status(self.wifi_status, str(e), True)
        bg(lambda: network.list_wifi(rescan), done)

    def _wifi_pick(self, _lb, row):
        w = row.get_child(); self.wifi_ssid = w.ssid; self.wifi_pw.set_text("")
        if w.secured:
            self.wifi_box.set_visible(True); self.status(self.wifi_status, _("Password for {ssid}:").format(ssid=w.ssid))
        else:
            self._wifi_connect()

    def _wifi_connect(self):
        ssid, pw = self.wifi_ssid, self.wifi_pw.get_text() or None
        self.status(self.wifi_status, _("Connecting to {ssid}...").format(ssid=ssid))
        def done(_r, err):
            self.wifi_box.set_visible(False)
            self.status(self.wifi_status, _("Could not connect: {err}").format(err=err) if err else _("Connected to {ssid}").format(ssid=ssid), bool(err))
        bg(lambda: network.connect_wifi(ssid, pw), done)

    # ---- Bluetooth
    def p_bt(self):
        b = vbox(); self.bt_status = label("", "sub"); self.bt_list = Gtk.ListBox()
        self.bt_list.connect("row-activated", self._bt_pick)
        self.bt_power = Gtk.Switch(halign=Gtk.Align.START)
        self.bt_power.connect("notify::active", lambda s, _p: bg(lambda: bluetooth.set_powered(s.get_active()), lambda *_a: None))
        for w in (self.bt_power, self.bt_status, button(_("Scan for devices (8 s)"), self._bt_scan), self.bt_list):
            b.append(w)
        return b

    def r_bt(self):
        def load():
            devs = bluetooth.devices()
            for d in devs:
                d["connected"] = bluetooth.device_info(d["mac"])["connected"]
            return bluetooth.powered(), devs
        def done(res, err):
            if err:
                return self.status(self.bt_status, _("Bluetooth unavailable: {err}").format(err=err), True)
            powered, devs = res
            self.bt_power.set_active(powered)
            clear(self.bt_list)
            for d in devs:
                l = Gtk.Label(label=f"{d['name']}   {_('connected') if d['connected'] else ''}", xalign=0); l.dev = d
                self.bt_list.append(l)
            self.status(self.bt_status, _("Tap a device to connect (pairs first if needed); tap a connected one to disconnect."))
        bg(load, done)

    def _bt_scan(self):
        self.status(self.bt_status, _("Scanning..."))
        bg(lambda: bluetooth.scan(8), lambda _r, e: self.r_bt() if not e else self.status(self.bt_status, str(e), True))

    def _bt_pick(self, _lb, row):
        d = row.get_child().dev
        self.status(self.bt_status, _("Working on {name}...").format(name=d["name"]))
        fn = (lambda: bluetooth.disconnect(d["mac"])) if d["connected"] else (lambda: bluetooth.pair_and_connect(d["mac"]))
        bg(fn, lambda _r, e: (self.status(self.bt_status, _("Failed: {err}").format(err=e), True) if e else self.r_bt()))

    # ---- Audio
    def p_audio(self):
        b = vbox(); self.au_status = label("", "sub"); self.au_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.au_vol = ltr(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)); self.au_vol.set_draw_value(False)
        self._au_lock = False
        self.au_vol.connect("value-changed", lambda s: None if self._au_lock else bg(lambda: audio.set_volume(s.get_value() / 100), lambda *_a: None))
        for w in (label(_("Volume"), "sub"), self.au_vol, button(_("Mute / unmute"), self._au_mute), label(_("Output device"), "sub"),
                  self.au_box, self.au_status):
            b.append(w)
        return b

    def r_audio(self):
        def done(res, err):
            if err:
                return self.status(self.au_status, _("Audio unavailable: {err}").format(err=err), True)
            (vol, _m), sinks = res
            self._au_lock = True; self.au_vol.set_value(vol * 100); self._au_lock = False
            clear(self.au_box)
            for s in sinks:
                self.au_box.append(button(("* " if s.default else "") + s.description,
                                          lambda sid=s.id: bg(lambda: audio.set_default_sink(sid), lambda *_a: self.r_audio())))
        bg(lambda: (audio.get_volume(), audio.list_sinks()), done)

    def _au_mute(self):
        def go():
            _v, m = audio.get_volume(); audio.set_mute(not m)
        bg(go, lambda _r, e: e and self.status(self.au_status, str(e), True))

    # ---- Display
    def p_display(self):
        b = vbox(); self.di_status = label("", "sub")
        self.di_scale = ltr(Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 100, 1)); self.di_scale.set_draw_value(False)
        self._di_lock = False
        self.di_scale.connect("value-changed", lambda s: None if self._di_lock else bg(lambda: display.set_brightness(s.get_value()), lambda *_a: None))
        for w in (label(_("Brightness"), "sub"), self.di_scale, self.di_status,
                  label(_("Screen rotation is fixed by the firmware/kernel panel orientation; runtime rotation is not available under Cage (see docs/LIMITATIONS.md)."), "sub")):
            b.append(w)
        return b

    def r_display(self):
        def done(res, err):
            if err:
                return self.status(self.di_status, str(err), True)
            self._di_lock = True; self.di_scale.set_value(res[0]); self._di_lock = False
            self.status(self.di_status, _("Displays: {list}").format(list=", ".join(f"{d['name']} {d['mode']}" for d in res[1])))
        bg(lambda: (display.get_brightness(), display.connected_displays()), done)

    # ---- Power
    def p_power(self):
        b = vbox(); self.pw_status = label("", "sub"); self.pw_prof = Gtk.Box(spacing=8, homogeneous=True)
        self._confirm = None
        self.b_restart = button(_("Restart"), lambda: self._confirm_do("reboot"))
        self.b_off = button(_("Shut down"), lambda: self._confirm_do("poweroff"))
        row = Gtk.Box(spacing=12, homogeneous=True); row.append(self.b_restart); row.append(self.b_off)
        for w in (self.pw_status, label(_("Power profile"), "sub"), self.pw_prof, row):
            b.append(w)
        return b

    def _battery_text(self, bt):
        txt = f"{bt['percentage']:.0f}% - {_(bt['state_name'])}"
        if bt["state"] == 2 and bt["seconds"] and bt["seconds"] > 0:
            h, m = divmod(int(bt["seconds"]) // 60, 60)
            txt += " (" + _("{h}h {m}m left").format(h=h, m=f"{m:02d}") + ")"
        return txt

    def r_power(self):
        self._confirm = None; self.b_restart.set_label(_("Restart")); self.b_off.set_label(_("Shut down"))
        def done(res, err):
            if err:
                return self.status(self.pw_status, str(err), True)
            batt, (names, cur) = res
            self.status(self.pw_status, _("Battery: {text}").format(text=self._battery_text(batt)) if batt else _("No battery detected (mains powered)"))
            clear(self.pw_prof)
            for n in names:
                self.pw_prof.append(button(("* " if n == cur else "") + _(n), lambda n=n: bg(lambda: power.set_profile(n), lambda *_a: self.r_power())))
        bg(lambda: (power.battery(), power.profiles()), done)

    def _confirm_do(self, what):
        if self._confirm != what:
            self._confirm = what
            (self.b_restart if what == "reboot" else self.b_off).set_label(_("Tap again to confirm"))
            return
        bg(getattr(power, what), lambda _r, e: e and self.status(self.pw_status, str(e), True))

    # ---- Language and region
    def p_lang(self):
        b = vbox(); self.la_status = label("", "sub")
        row = Gtk.Box(spacing=12, homogeneous=True)
        row.append(button(_("Hebrew"), lambda: self._set_lang("he"))); row.append(button(_("English"), lambda: self._set_lang("en")))
        self.tz_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for tz in locale_settings.COMMON_TIMEZONES:
            self.tz_box.append(button(tz, lambda tz=tz: self._set_tz(tz)))
        self.la_now = label("", "sub")
        for w in (label(_("Interface language"), "sub"), row, label(_("Keyboard: Hebrew and English, switch with Alt+Shift"), "sub"),
                  label(_("Time zone"), "sub"), self.tz_box, self.la_now, self.la_status):
            b.append(w)
        return b

    def r_lang(self):
        self.la_now.set_label(_("Current time: {t}").format(t=locale_settings.format_now()))

    def _set_lang(self, code):
        self.status(self.la_status, _("Language changed; restarting the interface..."))
        bg(lambda: locale_settings.set_language(code), lambda _r, e: e and self.status(self.la_status, str(e), True))

    def _set_tz(self, tz):
        bg(lambda: locale_settings.set_timezone(tz),
           lambda _r, e: self.status(self.la_status, str(e) if e else _("Time zone set to {tz}").format(tz=tz), bool(e)))

    # ---- Hardware report
    HW_NAMES = {"touch": "Touchscreen", "wifi": "Wi-Fi", "bluetooth": "Bluetooth", "audio_out": "Audio output",
                "microphone": "Microphone", "graphics": "Graphics", "backlight": "Brightness", "volume_buttons": "Volume buttons",
                "battery": "Battery", "sleep": "Sleep and resume", "input": "Keyboard and mouse", "usb": "USB", "display": "Screen"}

    def p_hw(self):
        b = vbox(8); self.hw_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); self.hw_status = label("", "sub")
        for w in (label(_("Hardware report"), "title"), label(_("Status: Tested = verified on a device by a person; Detected, untested = present but not verified."), "sub"),
                  self.hw_box, self.hw_status):
            b.append(w)
        return b

    def r_hw(self):
        def done(rep, err):
            if err:
                return self.status(self.hw_status, _("Hardware report unavailable: {err}").format(err=err), True)
            clear(self.hw_box)
            for it in rep["items"]:
                txt = f"{_(self.HW_NAMES[it['id']])}: {_(it['status'])}"
                if it["detail"]:
                    txt += f"  ({it['detail']})"
                if it["firmware_missing"]:
                    txt += "\n" + _("Missing firmware: {list}").format(list=", ".join(it["firmware_missing"]))
                l = label(txt, "ok" if it["status"] == "tested" else ("err" if it["status"] == "driver_or_firmware_missing" else None))
                self.hw_box.append(l)
        bg(lambda: json.load(open("/run/volumeup/hw-report.json")) if os.path.exists("/run/volumeup/hw-report.json") else hwreport.live_report(), done)

    # ---- System + recovery
    def p_system(self):
        b = vbox(); self.sy_info = label("", "sub"); self.sy_status = label("", "sub")
        b.append(self.sy_info)
        b.append(label(_("Recovery"), "title"))
        for text, act in ((_("Restart music player"), "player"), (_("Restart audio"), "audio"), (_("Restart network"), "network"),
                          (_("Restart Bluetooth"), "bluetooth"), (_("Restart interface"), "session")):
            b.append(button(text, lambda a=act: self._recover(a)))
        b.append(self.sy_status)
        return b

    def r_system(self):
        i = system.info()
        self.sy_info.set_label("\n".join([
            i["os"], _("Device: {x}").format(x=i["device"]), _("Kernel: {x}").format(x=i["kernel"]),
            _("Memory: {a} MB free of {t} MB").format(a=i["ram_available_mb"], t=i["ram_total_mb"]),
            _("Disk free: {x} GB").format(x=i["disk_free_gb"]), _("Uptime: {x} min").format(x=i["uptime_min"]),
            _("Music client: {n} ({v})").format(n=load_config()["PLAYER_NAME"], v=i["music_client"]),
            _("Running from Live USB (nothing is written to the internal drive)") if i["live"] else _("Installed system")]))

    def _recover(self, act):
        self.status(self.sy_status, _("Running: {act}...").format(act=act))
        bg(lambda: subprocess.run(["/usr/local/bin/volumeup-recover", act], check=True, capture_output=True),
           lambda _r, e: self.status(self.sy_status, _("Failed: {err}").format(err=e) if e else _("Done"), bool(e)))

    # ---- Installer (Live session only): explicit, typed confirmation before the real installer may erase a disk
    def p_install(self):
        b = vbox(12)
        self.in_status = label("", "sub"); self.in_disks = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.in_target = None
        self.in_entry = Gtk.Entry(placeholder_text="")
        self.in_prompt = label("", "sub")
        self.in_go = button(_("Erase disk and install VolumeUp OS"), self._install_go, "danger")
        self.in_go.set_sensitive(False)
        self.in_entry.connect("changed", lambda e: self.in_go.set_sensitive(bool(self.in_target) and e.get_text().strip() == self.in_target["name"]))
        self.in_osk = OSK(self.in_entry, lambda: None)
        for w in (label(_("Erase disk and install VolumeUp OS"), "title"),
                  label(_("WARNING: the selected disk will be completely erased. All data on it, including ChromeOS Flex, will be permanently lost. Nothing is erased until you confirm here AND confirm again in the installer."), "warn"),
                  label(_("Choose the disk to erase:"), "sub"), self.in_disks, self.in_prompt, self.in_entry, self.in_osk, self.in_go, self.in_status):
            b.append(w)
        return b

    def r_install(self):
        def done(ds, err):
            if err:
                return self.status(self.in_status, _("Disks: {err}").format(err=err), True)
            clear(self.in_disks)
            if not ds:
                self.in_disks.append(label(_("No internal disk found"), "err"))
            for d in ds:
                txt = f"{d['path']}  {d['size_gb']} GB  {d['model']}" + ("  " + _("(removable - this may be the USB stick you booted from)") if d["removable"] else "")
                self.in_disks.append(button(txt, lambda d=d: self._pick_disk(d)))
        bg(disks.list_disks, done)

    def _pick_disk(self, d):
        self.in_target = d
        self.in_entry.set_text("")
        self.in_prompt.set_label(_("Type the disk name ({name}) to confirm:").format(name=d["name"]))
        self.in_prompt.add_css_class("warn")

    def _install_go(self):
        d = self.in_target
        if not d or self.in_entry.get_text().strip() != d["name"]:
            return self.status(self.in_status, _("Disk name does not match."), True)
        rt = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
        with open(os.path.join(rt, "volumeup-install-confirmed"), "w") as f:
            f.write(f"{d['path']} {int(time.time())}\n")
        self.status(self.in_status, _("Launching installer...") + " " + _("In the installer choose 'Erase disk' and select {name}.").format(name=d["path"]))
        subprocess.Popen(["sudo", "-n", "-E", "/usr/bin/calamares"], env={**os.environ, "QT_QPA_PLATFORM": "wayland"})

    # ---- Updates
    def p_updates(self):
        b = vbox(); self.up_status = label(_("Updates cover the music client (Sidra). Checks need an internet connection."), "sub")
        for w in (self.up_status, button(_("Check for updates"), lambda: self._upd("check")), button(_("Install update"), lambda: self._upd("apply")),
                  button(_("Roll back to previous version"), lambda: self._upd("rollback"))):
            b.append(w)
        return b

    def _upd(self, cmd):
        self.status(self.up_status, _("Working..."))
        def go():
            r = subprocess.run(["sudo", "-n", "/usr/local/sbin/volumeup-update", cmd], capture_output=True, text=True, timeout=600)
            return json.loads(r.stdout or "{}") or {"ok": False, "error": r.stderr.strip()}
        bg(go, lambda res, e: self.status(self.up_status, str(e) if e else json.dumps(res, ensure_ascii=False), bool(e) or res.get("ok") is False))

    # ---- Error screen
    def p_error(self):
        b = vbox(16); self.er_title = label("", "big"); self.er_text = label("", "sub")
        for w in (self.er_title, self.er_text, button(_("Retry"), self._retry, "primary"),
                  button(_("Network settings"), lambda: self.show("wifi")), button(_("Restart music player"), lambda: self._recover_exit("player")),
                  button(_("System settings"), lambda: self.show("system"))):
            b.append(w)
        return b

    def r_error(self):
        t = {"network": (_("Connection lost"), _("Apple Music needs an internet connection. Check Wi-Fi, then Retry.")),
             "player-crash": (_("The music player stopped"), _("It crashed repeatedly. Retry, or restart the player.")),
             "unavailable": (_("Music player unavailable"), _("The configured music client is not installed or failed to start."))}
        title, text = t.get(self.reason, (_("Something went wrong"), ""))
        self.er_title.set_label(title); self.er_text.set_label(text)

    def _retry(self):
        if self.reason == "network":
            bg(lambda: network.connectivity(), lambda r, e: self.app_.finish(0) if (not e and r == "full") else self.status(self.er_text, _("Still offline."), True))
        else:
            self.app_.finish(0)

    def _recover_exit(self, act):
        bg(lambda: subprocess.run(["/usr/local/bin/volumeup-recover", act]), lambda *_a: self.app_.finish(0))


class App(Gtk.Application):
    def __init__(self, screen, reason):
        super().__init__(application_id="org.volumeup.Shell")
        self.screen, self.reason, self.code = screen, reason, 0

    def do_activate(self):
        if is_rtl():
            Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        css = Gtk.CssProvider(); css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        win = Shell(self, self.screen, self.reason)
        if self.screen == "error":
            win.r_error()
        win.present()

    def finish(self, code):
        self.code = code
        self.quit()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="volumeup-shell")
    ap.add_argument("--screen", default="now")
    ap.add_argument("--reason", default="")
    ap.add_argument("--lang", choices=["he", "en"], help="override the UI language (testing)")
    a = ap.parse_args(argv)
    if a.lang:
        from . import i18n
        i18n.set_language(a.lang)
    app = App(a.screen, a.reason)
    app.run([sys.argv[0]])
    return app.code
