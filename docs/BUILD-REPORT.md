# Build and validation report (authoring sandbox, 2026-12-04)

## What was run here
```
$ bash scripts/setup.sh   (twice)      -> OK, "validation OK (49 checks, mode=generated)" both times
$ bash tests/run.sh
validation OK (78 checks, mode=all)
shell syntax OK
shellcheck OK
.........................                                                [100%]
25 passed in 0.42s
```
Also done here: `scripts/stage.sh` dry run (Python packages, recovery tools and generated artwork staged), `bash -n` + shellcheck on all shell scripts, the GTK4 shell rendered under a virtual X display (`docs/screenshots/`; these show the shell on an emulated 1280x800 display, not on the target device and not under Cage; backends that need system services show their error text).

## What was NOT run (cannot be claimed)
| Item | Why | Next step |
|---|---|---|
| `lb build` / the ISO | The authoring sandbox cannot reach Debian mirrors and has only an Ubuntu fork of live-build; the ISO is built by the CI workflow | Run workflow *Build VolumeUp OS ISO*; fix any live-build option errors the first run reveals |
| ISO integrity checks (`scripts/check-iso.sh`) | needs the ISO | runs in CI after the build |
| Boot, Plymouth, Cage, touch, Wi-Fi, Bluetooth, audio, Sidra launch, Apple Music login/DRM | needs the built ISO and the device | `docs/HARDWARE-CHECKLIST.md` |
| Calamares installer | needs the ISO | after first boot test |
| Performance numbers | needs the device | `scripts/measure.sh` |

## Verification results
- Old branding: none in user-facing files (test `test_no_old_brand_in_user_facing_files`). Remaining mention: `CHANGELOG.md` (documents the rename).
- Sidra is the default client (`etc/volumeup/player.conf`, test `test_sidra_is_default_player`). Sidra identifiers (`sidra`, `org.mpris.MediaPlayer2.sidra`, `wimpysworld/sidra`) are unchanged on purpose.
- Cage is the compositor and no desktop environment is in the package list (test `test_cage_is_the_compositor_and_no_desktop_environment`).
- VolumeUp Music is not in any code or config; it appears only in README and ROADMAP (test `test_volumeup_music_is_not_shipped`).

## Implemented / tested / pending
| Feature | Implemented | Tested |
|---|---|---|
| Setup/validation scripts, idempotent | yes | yes (automated) |
| Settings backends (Wi-Fi, Bluetooth, audio, brightness, power, system) | yes | parsers only; real devices pending |
| Supervisor restart policy, safe mode, gestures detector, key map, hwdetect, caches, updater logic | yes | logic unit-tested; runtime on device pending |
| GTK shell incl. on-screen keyboard and error screen | yes | rendered under Xvfb only |
| live-build config, hooks, Plymouth theme, Calamares branding | yes | untested until ISO exists |
| Runtime rotation | no (Cage limitation) | - |
