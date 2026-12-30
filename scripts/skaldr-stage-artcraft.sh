#!/usr/bin/env bash
# Stage the pinned official ArtCraft Launcher native Arch package (.pkg.tar.zst).
# Verifies both the package archive SHA-256 and the embedded binary/licenses,
# installs the archive into airootfs for offline target installation via pacman -U,
# and optionally registers it in a build-only local pacman repo for the Live ISO.
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "Usage: skaldr-stage-artcraft.sh AIROOTFS [LOCAL_REPO]" >&2
    exit 2
fi

root="$1"
local_repo="${2:-}"

version="0.21.3"
pkgname="ai.storyteller.artcraft-launcher"
pkg_file="artcraft-launcher-${version}-linux-x86_64.pkg.tar.zst"
url="https://github.com/storytold/craft-launcher/releases/download/v${version}/${pkg_file}"
pkg_checksum="76ea267f292be4ce0b73bee958efd28e520523c1193ee9f79c6db5643309cabe"
bin_checksum="1445e91336979f03e57a7c187224da0cf3ba1cb9d3d8a2b9206d32d21637f07f"

dest_dir="$root/opt/skaldr/packages"
dest="$dest_dir/$pkg_file"
mkdir -p "$dest_dir"

tmp="$dest.download"
trap 'rm -f "$tmp"' EXIT

curl --fail --location --show-error --silent --retry 4 --retry-delay 4 \
     --connect-timeout 25 "$url" --output "$tmp"

printf '%s  %s\n' "$pkg_checksum" "$tmp" | sha256sum --check --status || {
    echo "ArtCraft Arch package SHA-256 mismatch; refusing unverified package" >&2
    exit 1
}

# Verify internal package identity, binary digest and upstream licenses.
extract_file() {
    local member="$1"
    if command -v bsdtar >/dev/null 2>&1; then
        bsdtar -xOf "$tmp" "$member"
    else
        tar --zstd -xOf "$tmp" "$member"
    fi
}

extract_file ".PKGINFO" | grep -Fxq "pkgname = ${pkgname}" || {
    echo "ArtCraft package metadata does not declare expected pkgname=${pkgname}" >&2
    exit 1
}
actual_bin_sha="$(extract_file "usr/bin/artcraft-launcher" | sha256sum | cut -d' ' -f1)"
[[ "$actual_bin_sha" == "$bin_checksum" ]] || {
    echo "ArtCraft embedded binary SHA-256 mismatch: $actual_bin_sha" >&2
    exit 1
}
for license_name in LICENSE-APACHE LICENSE-MIT NOTICE; do
    test -n "$(extract_file "usr/share/licenses/${pkgname}/${license_name}")" || {
        echo "ArtCraft package missing upstream license: ${license_name}" >&2
        exit 1
    }
done

install -m 0644 "$tmp" "$dest"

if [[ -n "$local_repo" ]]; then
    command -v repo-add >/dev/null || { echo "repo-add (pacman-contrib) is required" >&2; exit 1; }
    mkdir -p "$local_repo"
    install -m 0644 "$tmp" "$local_repo/$pkg_file"
    repo-add "$local_repo/skaldr-local.db.tar.gz" "$local_repo/$pkg_file"
    [[ -e "$local_repo/skaldr-local.db" ]] || {
        echo "Local repository index is missing after adding ArtCraft" >&2
        exit 1
    }
fi

echo "Staged verified native Arch package ${pkgname} v${version} (${pkg_file})"
