# Changelog
## 1.0.0-dev
- Project renamed to **VolumeUp OS** (previously the working title "AppleStation OS"). Technical identifiers were renamed together with the brand because nothing had been released or installed yet; Sidra's own identifiers (`sidra`, `org.mpris.MediaPlayer2.sidra`, `wimpysworld/sidra`) are intentionally unchanged.
- Fixed `setup`: the earlier script used `{a,b}` brace expansion under `/bin/sh` (dash), which does not expand braces, so a literal directory named `{package-lists,...` was created and file writes failed. The new `scripts/setup.sh` is a bash script (`set -euo pipefail`) with an explicit directory list, `install -D` writes, and a validation phase.
