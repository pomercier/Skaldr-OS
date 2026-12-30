#!/usr/bin/env bash
# Rebuild official CachyOS Calamares against the current Arch Boost ABI.
# Temporary local package repository is used during ISO creation only.
set -euo pipefail

repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
work="$repo/.skaldr-calamares-build"
local_repo="$repo/.skaldr-local"
pkgbuild_revision="3a5a8b48aec0004aad7c617ec50259c61729fd98"
# Resolve the source directly from the official CachyOS Calamares branch on
# EVERY build, then record/verify the exact commit that makepkg actually used.
# This makes the external source auditable while keeping the installer rebuild
# aligned with upstream CachyOS-Live-ISO (cachyos-calamares).
calamares_branch="cachyos"
calamares_upstream="https://github.com/CachyOS/cachyos-calamares.git"

# Require exactly one installer package, matching the pinned official rebuild.
installer_packages="$(grep -E '^cachyos-calamares($|-)' "$repo/archiso/packages_desktop.x86_64" || true)"
if [[ "$installer_packages" != "cachyos-calamares" ]]; then
    echo "ISO Calamares package selection does not match the official cachyos-calamares rebuild" >&2
    exit 1
fi

command -v makepkg >/dev/null || { echo "makepkg is required" >&2; exit 1; }
command -v repo-add >/dev/null || { echo "repo-add (pacman-contrib) is required" >&2; exit 1; }
command -v readelf >/dev/null || { echo "readelf (binutils) is required to verify Boost ABI" >&2; exit 1; }
command -v git >/dev/null || { echo "git is required to verify Calamares source" >&2; exit 1; }
mkdir -p "$work" "$local_repo"
expected_revision=""
for attempt in 1 2 3; do
    expected_revision="$(git ls-remote --exit-code "$calamares_upstream" "refs/heads/$calamares_branch" | awk '{print $1}')" || :
    [[ "$expected_revision" =~ ^[0-9a-f]{40}$ ]] && break
    sleep "$((attempt * 5))"
done
[[ "$expected_revision" =~ ^[0-9a-f]{40}$ ]] || {
    echo "Could not resolve the official Calamares branch revision" >&2
    exit 1
}
echo "Official Calamares ($calamares_branch) commit before build: $expected_revision"
curl --fail --location --silent --show-error --retry 3 \
  "https://raw.githubusercontent.com/CachyOS/CachyOS-PKGBUILDS/$pkgbuild_revision/cachyos-calamares/PKGBUILD" \
  -o "$work/PKGBUILD"

grep -q '^pkgname=cachyos-calamares$' "$work/PKGBUILD"
grep -q '^pkgrel=10$' "$work/PKGBUILD"
grep -q '#branch=cachyos' "$work/PKGBUILD"
# Bump pkgrel slightly so [skaldr-local] takes precedence over the prebuilt
# upstream package whenever Arch bumps boost-libs ahead of CachyOS mirrors.
sed -i 's/^pkgrel=10$/pkgrel=10.1/' "$work/PKGBUILD"
# A previous experimental BootLoaderModel model-reset patch is intentionally
# QUARANTINED: actual BIOS CI builds lost bootloader model entries and could
# not advance from partitioning. Keep that Qt model patch disabled.
#
# KPMcore 26.12 (KDE bug #524092) deprecated nameForType(t, {"C"}) /
# typeForName(s, {"C"}) and began returning display names ("Btrfs", "FAT32"),
# breaking Btrfs rootflags=subvol=/@ and fstab/initcpiocfg detection. Patch
# Calamares in prepare() to use KPMcore's official untranslatedNameForType /
# typeForUntranslatedName APIs while preserving upstream git HEAD provenance.
kpmcore_patch="$repo/scripts/skaldr-patch-calamares-kpmcore-fs.py"
[[ -f "$kpmcore_patch" ]] || { echo "Missing KPMcore compatibility patcher: $kpmcore_patch" >&2; exit 1; }
grep -q 'CALAMARES_VERSION_RC 0' "$work/PKGBUILD"
python3 - "$work/PKGBUILD" "$kpmcore_patch" <<'PY'
from pathlib import Path
import shlex
import sys

pkgbuild = Path(sys.argv[1])
patcher = sys.argv[2]
text = pkgbuild.read_text(encoding="utf-8")
marker = '    sed -i -e "s|CALAMARES_VERSION_RC 1|CALAMARES_VERSION_RC 0|g" CMakeLists.txt\n'
if text.count(marker) != 1:
    raise SystemExit("Unexpected PKGBUILD prepare() structure when wiring KPMcore compatibility patch")
hook = f'{marker}    python3 {shlex.quote(patcher)} "${{srcdir}}/calamares"\n'
pkgbuild.write_text(text.replace(marker, hook, 1), encoding="utf-8")
PY
echo "Building official CachyOS Calamares branch $calamares_branch against current Boost and KPMcore"

# Build the installer for portable x86-64 regardless of the GitHub runner CPU.
# This prevents native-host optimizations from leaking into a distributable ISO.
# Preserve upstream hardening flags; the final -march/-mtune take precedence.
cp /etc/makepkg.conf "$work/skaldr-makepkg.conf"
cat >> "$work/skaldr-makepkg.conf" <<'MAKEPKG_PORTABLE'

# Skaldr OS: a rebuilt installer must not depend on the CI runner ISA.
CFLAGS+=" -march=x86-64 -mtune=generic"
CXXFLAGS+=" -march=x86-64 -mtune=generic"
MAKEPKG_PORTABLE

jobs="$(nproc 2>/dev/null || echo 2)"
if (( jobs > 4 )); then
    jobs=4
fi

(
  cd "$work"
  export MAKEFLAGS="-j$jobs"
  export CMAKE_BUILD_PARALLEL_LEVEL="$jobs"
  makepkg --config "$work/skaldr-makepkg.conf" --syncdeps --noconfirm --needed --cleanbuild
)
actual_revision="$(git -C "$work/src/calamares" rev-parse HEAD)"
[[ "$actual_revision" == "$expected_revision" ]] || {
    echo "Calamares source changed during build: expected $expected_revision, got $actual_revision" >&2
    exit 1
}
printf '%s\n' "$actual_revision" > "$local_repo/calamares-source.sha"
echo "PASS: exact Calamares source commit $actual_revision verified and recorded"
packages=("$work"/cachyos-calamares-*.pkg.tar.zst)
[[ -f "${packages[0]}" ]] || { echo "No rebuilt Calamares package found" >&2; exit 1; }
cp -- "${packages[0]}" "$local_repo/"
repo-add "$local_repo/skaldr-local.db.tar.gz" "$local_repo/$(basename "${packages[0]}")"
[[ -e "$local_repo/skaldr-local.db" ]] || { echo "Local repository index is missing" >&2; exit 1; }

# Dynamically verify ELF contents against the container's current Boost Python
# SONAME. Never fake ABI compatibility with symlinks or rely on hardcoded versions.
boost_soname="$(find /usr/lib -maxdepth 1 -type f -name 'libboost_python*.so.*' -printf '%f\n' | sort -u)"
[[ -n "$boost_soname" && "$(printf '%s\n' "$boost_soname" | wc -l)" -eq 1 ]] || {
    echo "Expected a unique installed Boost Python SONAME, found: $boost_soname" >&2
    exit 1
}
inspector="$work/abi-inspection"
rm -rf "$inspector"
mkdir -p "$inspector"
bsdtar -xf "${packages[0]}" -C "$inspector"
linked_boost="$(find "$inspector/usr" -type f \( -name '*.so*' -o -perm /111 \) -exec readelf -d {} + 2>/dev/null \
    | sed -n 's/.*Shared library: \[\(libboost_python[^]]*\)\].*/\1/p' | sort -u || true)"
[[ -n "$linked_boost" ]] || {
    echo "Rebuilt Calamares did not link against any libboost_python SONAME" >&2
    exit 1
}
while IFS= read -r needed; do
    if [[ "$needed" != "$boost_soname" ]]; then
        echo "Rebuilt Calamares links mismatched Boost ABI: $needed (expected $boost_soname)" >&2
        exit 1
    fi
done <<< "$linked_boost"
echo "Calamares local rebuild ready ($boost_soname): $(basename "${packages[0]}")"
