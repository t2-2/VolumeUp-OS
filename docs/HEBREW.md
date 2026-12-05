# Hebrew and English
- **Default:** Hebrew (`he_IL.UTF-8`), RTL, time zone Asia/Jerusalem, keyboard layouts `il,us` (Alt+Shift toggles). English (`en_US.UTF-8`, layouts `us,il`) is selectable under *Language*; the session restarts to apply it (`/etc/volumeup/session.env`, written by the whitelisted helper `volumeup-config-root`).
- **Shell UI:** all strings go through `vu_ui/i18n.py` (Hebrew dictionary; a test fails if any UI string lacks a translation or placeholders differ). GTK default direction is RTL for Hebrew; sliders and transport buttons stay left-to-right. Date/time formatting follows the locale. On-screen keyboard has Hebrew and English rows.
- **Fonts:** Inter + Noto Sans Hebrew (`fonts-noto-core`) via fontconfig; DejaVu fallback.
- **Music client:** the supervisor passes `--lang=he|en-US` to Sidra. What Apple Music itself shows depends on Apple's service/storefront (unverified).
- **Installer:** Calamares starts in the session language (Hebrew by default; Calamares ships a Hebrew translation - unverified in our build). Recovery screens are part of the shell, so they are Hebrew too.
- **Not translated:** GRUB menu and kernel/boot text (no RTL support there), command output from system tools.
- **Status:** strings/RTL/fonts implemented and rendered under a virtual display (docs/screenshots/he-*.png); not yet seen on the device. The sandbox lacked the he_IL locale, so those screenshots show an English date.
