import ast
import os
import re
from vu_ui import i18n

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEBREW = re.compile(r"[\u0590-\u05FF]")
SAME_OK = {"Bluetooth", "USB", "English", "Shift"}


def _ui_strings():
    tree = ast.parse(open(os.path.join(ROOT, "ui/vu_ui/app.py")).read())
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "_" and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            out.add(n.args[0].value)
    return out


def test_every_ui_string_has_a_hebrew_translation():
    strings = _ui_strings()
    assert len(strings) > 80
    missing = sorted(s for s in strings if s not in i18n.HE)
    assert not missing, missing


def test_translations_are_hebrew_and_keep_placeholders():
    for en, he in i18n.HE.items():
        assert he.strip(), en
        if en not in SAME_OK and en not in {"Wi-Fi", "HE/EN"}:
            assert HEBREW.search(he), f"not Hebrew: {en!r} -> {he!r}"
        assert set(re.findall(r"{(\w+)}", en)) == set(re.findall(r"{(\w+)}", he)), en


def test_hebrew_is_default_and_english_available():
    assert i18n.detect({}) == "he"
    assert i18n.detect({"LANG": "C"}) == "he"
    assert i18n.detect({"LANG": "he_IL.UTF-8"}) == "he"
    assert i18n.detect({"LANG": "en_US.UTF-8"}) == "en"
    assert i18n.detect({"LC_ALL": "en_GB.UTF-8", "LANG": "he_IL.UTF-8"}) == "en"
    i18n.set_language("en"); assert i18n._("Retry") == "Retry" and not i18n.is_rtl()
    i18n.set_language("he"); assert i18n._("Retry") == "נסה שוב" and i18n.is_rtl()


def test_hebrew_keyboard_rows_cover_all_letters():
    from vu_ui.app import HE_ROWS
    letters = set("".join(HE_ROWS)) - set("1234567890")
    assert letters == set("אבגדהוזחטיכלמנסעפצקרשתךםןףץ")


def test_system_defaults_are_hebrew_with_il_us_layouts():
    env = open(os.path.join(ROOT, "os/config/includes.chroot/etc/volumeup/session.env")).read()
    assert "LANG=he_IL.UTF-8" in env and "XKB_DEFAULT_LAYOUT=il,us" in env and "grp:alt_shift_toggle" in env
    cfg = open(os.path.join(ROOT, "os/auto/config")).read()
    for needle in ("live-config.locales=he_IL.UTF-8", "live-config.keyboard-layouts=il,us", "live-config.timezone=Asia/Jerusalem"):
        assert needle in cfg
    hook = open(os.path.join(ROOT, "os/config/hooks/live/0200-volumeup.hook.chroot")).read()
    assert "he_IL.UTF-8 UTF-8" in hook and "en_US.UTF-8 UTF-8" in hook
    pk = open(os.path.join(ROOT, "os/config/package-lists/volumeup.list.chroot")).read().split()
    assert "fonts-noto-core" in pk and "locales" in pk
    assert "Noto Sans Hebrew" in open(os.path.join(ROOT, "os/config/includes.chroot/etc/fonts/local.conf")).read()


def test_supervisor_passes_language_to_player():
    from vu_services.supervisor import lang_flag
    assert lang_flag({"LANG": "he_IL.UTF-8"}) == "--lang=he" and lang_flag({"LANG": "en_US.UTF-8"}) == "--lang=en-US" and lang_flag({}) == "--lang=he"
