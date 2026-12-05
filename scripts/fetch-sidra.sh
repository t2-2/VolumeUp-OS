#!/usr/bin/env bash
# Download the current Sidra .deb on the BUILD HOST and verify its SHA-512 against the release's own
# latest-linux.yml (electron-builder metadata). Refuses to continue if it cannot be verified.
# (Done here, not in the chroot, because unauthenticated api.github.com calls are rate-limited on shared CI IPs.)
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO=wimpysworld/sidra
tag="$(curl -fsSLI --retry 3 -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest" | sed 's|.*/tag/||')"
[ -n "$tag" ] && [[ "$tag" != http* ]] || { echo "cannot determine latest Sidra release" >&2; exit 1; }
deb="Sidra-${tag}-linux-amd64.deb"
base="https://github.com/$REPO/releases/download/$tag"
yml="$(mktemp)"; trap 'rm -f "$yml"' EXIT
curl -fsSL --retry 3 "$base/latest-linux.yml" -o "$yml"
want="$(awk -v u="$deb" '$1=="-" && $2=="url:" {cur=$3} $1=="sha512:" && cur==u {print $2}' "$yml")"
[ -n "$want" ] || { echo "no sha512 for $deb in latest-linux.yml; refusing to install unverified software" >&2; exit 1; }
install -d os/config/packages.chroot os/config/includes.chroot/var/lib/volumeup/updates os/config/includes.chroot/usr/share/volumeup
curl -fL --retry 3 -o "os/config/packages.chroot/$deb" "$base/$deb"
have="$(openssl dgst -sha512 -binary "os/config/packages.chroot/$deb" | base64 -w0)"
[ "$want" = "$have" ] || { echo "SHA-512 mismatch for $deb" >&2; rm -f "os/config/packages.chroot/$deb"; exit 1; }
cp "os/config/packages.chroot/$deb" "os/config/includes.chroot/var/lib/volumeup/updates/$deb"
echo "$tag" > os/config/includes.chroot/usr/share/volumeup/sidra-release
echo "Sidra $tag downloaded and verified ($(du -h "os/config/packages.chroot/$deb" | cut -f1)); sha512 OK"
