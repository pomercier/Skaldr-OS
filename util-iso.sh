#!/bin/bash
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; version 2 of the License.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

error_function() {
    if [[ -p $logpipe ]]; then
        rm "$logpipe"
    fi
    # first exit all subshells, then print the error
    if (( ! BASH_SUBSHELL )); then
        error "A failure occurred in %s()." "$1"
        plain "Aborting..."
    fi
    umount_fs
    umount_img
    exit 2
}

run_safe() {
    local restoretrap func="$1"
    set -e
    set -E
    restoretrap=$(trap -p ERR)
    trap 'error_function $func' ERR

    if ${verbose}; then
        run_log "$func"
    else
        "$func"
    fi

    eval $restoretrap
    set +E
    set +e
}

check_umount() {
    if mountpoint -q "$1"; then
        umount -l "$1"
    fi
}

trap_exit() {
    local sig=$1; shift
    error "$@"
    umount_fs
    trap -- "$sig"
    kill "-$sig" "$$"
}

generate_motd() {
    cat << 'EOF' > ${src_dir}/archiso/airootfs/etc/motd
Skaldr OS — an independent, CachyOS-based Linux distribution.

Install and test Skaldr OS:
https://github.com/pomercier/Skaldr-OS

Release notes and support:
https://github.com/pomercier/Skaldr-OS/releases
https://github.com/pomercier/Skaldr-OS/blob/master/docs/HARDWARE-TESTING.md

This is a development preview. Back up your data before installing.
The live KDE Plasma environment will start shortly.

Based on CachyOS and Arch Linux. Their upstream credits are retained
in the project documentation and source repository.
EOF
}

fetch_cachyos_mirrorlist() {
    mkdir -p ${src_dir}/archiso/airootfs/etc/pacman.d
    local _mirrorlist_url="https://github.com/CachyOS/CachyOS-PKGBUILDS/raw/master/cachyos-mirrorlist/cachyos-mirrorlist"

    curl -sSL "${_mirrorlist_url}" > ${src_dir}/archiso/airootfs/etc/pacman.d/cachyos-mirrorlist
}

change_grub_version() {
    local _version="$1"
    sed -i "s/CACHYOS_VERSION=\".*\"/CACHYOS_VERSION=\"${_version}\"/" ${src_dir}/archiso/grub/grub.cfg
}

generate_environment() {
    local _profile="$1"
    if [ "$_profile" == "desktop" ]; then
        cat << 'EOF' > ${src_dir}/archiso/airootfs/etc/environment
ZPOOL_VDEV_NAME_PATH=1
EOF
    fi
}

generate_version_tag() {
    local _profile="$1"
    local _version="$2"
    if [ "$_profile" == "desktop" ]; then
        echo "${_version}" > ${src_dir}/archiso/airootfs/etc/version-tag
    fi
}

generate_edition_tag() {
    local _edition="$1"
    echo "${_edition}" > ${src_dir}/archiso/airootfs/etc/edition-tag
}

modify_mkarchiso() {
    local _is_hack_applied="$(grep -q 'archlinux-keyring-wkd-sync.timer' /usr/bin/mkarchiso; echo $?)"
    if [ $_is_hack_applied -ne 0 ]; then
        msg "Patching mkarchiso with disabled arch keyrings timer..."

        sudo sed 's/_run_once _make_customize_airootfs/_run_once _make_customize_airootfs\n\trm -f "${pacstrap_dir}\/usr\/lib\/systemd\/system\/timers.target.wants\/archlinux-keyring-wkd-sync.timer"\n/' -i /usr/bin/mkarchiso
    else
        msg "mkarchiso is already patched!"
    fi
}

prepare_profile(){
    profile=$1

    info "Profile: [%s]" "${profile}"

    local _iso_version="$(date +%y%m%d)"
    change_grub_version "${_iso_version}"

    # Fetch up-to-date version of CachyOS repo mirrorlist
    fetch_cachyos_mirrorlist

    # mask cachyos-rate-mirrors timer
    ln -sf /dev/null ${src_dir}/archiso/airootfs/etc/systemd/system/cachyos-rate-mirrors.timer

    generate_motd

    rm -f ${src_dir}/archiso/airootfs/etc/systemd/system/display-manager.service
    if [ "$profile" == "desktop" ]; then
        cp ${src_dir}/archiso/packages_desktop.x86_64 ${src_dir}/archiso/packages.x86_64
        ln -sf /usr/lib/systemd/system/plasmalogin.service ${src_dir}/archiso/airootfs/etc/systemd/system/display-manager.service
    else
        die "Unknown profile: [%s]" "${profile}"
    fi

    generate_environment "${profile}"

    # Write out version to be able to check ISO version
    generate_version_tag "${profile}" "${_iso_version}"

    # Write out edition to be able to check ISO edition
    generate_edition_tag "${profile}"

    iso_file=$(gen_iso_fn).iso
}

run_build() {
    prepare_profile "$1"
    local _profile="$1"

    msg "Prepare [work: ${work_dir}, out: ${outFolder}]"

    if $verbose; then
        msg2 "Making mkarchiso verbose"
        sudo sed -i 's/quiet="y"/quiet="n"/g' /usr/bin/mkarchiso
    fi

    if $clean_first; then
        msg2 "Deleting the build folder if one exists - takes some time"
        umount_fs
        [ -d ${work_dir} ] && sudo rm -rf ${work_dir}
    fi

    msg2 "Copying the Archiso folder to build work"
    mkdir -p ${work_dir}
    cp -r archiso ${work_dir}/archiso

    # Build-only local package repository: holds the CI-rebuilt Calamares
    # (when SKALDR_CALAMARES_REPO is set) and the verified ArtCraft Arch package.
    local skaldr_local_repo="${SKALDR_CALAMARES_REPO:-${work_dir}/skaldr-local-repo}"
    [[ "${skaldr_local_repo}" = /* ]] || die "Local build repo path must be absolute"
    if [[ -n "${SKALDR_CALAMARES_REPO:-}" ]]; then
        [[ -s "${SKALDR_CALAMARES_REPO}/skaldr-local.db.tar.gz" ]] || die "Calamares repo database missing"
    fi

    # Generate the build identity inside the staging tree, not the Git source.
    local skaldr_iso_version
    skaldr_iso_version="$(python3 "${src_dir}/scripts/skaldr-version.py" --field iso_version)"
    python3 "${src_dir}/scripts/skaldr-version.py" --install-to "${work_dir}/archiso/airootfs"
    bash "${src_dir}/scripts/skaldr-make-wallpaper.sh" "${work_dir}/archiso/airootfs"
    # Preserve vector source art for sharp Calamares branding at every DPI.
    install -Dm644 "${src_dir}/assets/skaldr-logo.svg" \
        "${work_dir}/archiso/airootfs/usr/share/pixmaps/skaldr-logo.svg"
    python3 "${src_dir}/scripts/skaldr-make-boot-splash.py" "${work_dir}/archiso"
    bash "${src_dir}/scripts/skaldr-stage-artcraft.sh" "${work_dir}/archiso/airootfs" "${skaldr_local_repo}"
    python3 "${src_dir}/scripts/skaldr-stage-calamares-repo.py" \
        "${work_dir}/archiso/pacman.conf" "${skaldr_local_repo}"
    sed -i "s/^iso_version=.*/iso_version=\"${skaldr_iso_version}\"/" "${work_dir}/archiso/profiledef.sh"
    iso_file="skaldr-${skaldr_iso_version}-x86_64.iso"

    msg "Start [Build ISO]"

    # insert removal of archlinux keyrings timer on the ISO before pack
    modify_mkarchiso

    [ -d "$outFolder/$_profile" ] || mkdir -p "$outFolder/$_profile"
    cd ${work_dir}/archiso/
    sudo mkarchiso -v -w ${work_dir} -o "$outFolder/$_profile" ${work_dir}/archiso/
    sudo chown $USER $outFolder

    cp ${work_dir}/iso/arch/pkglist.x86_64.txt "$outFolder/$_profile/$(gen_iso_fn).pkgs.txt"
    # Read only static metadata: sourcing the ArchISO profile here
    # reinterprets its associative array and can fail after ISO creation.
    local iso_name iso_version iso_arch built_iso
    iso_name="$(sed -n 's/^iso_name="\([^"]*\)"/\1/p' "${work_dir}/archiso/profiledef.sh" | head -n 1)"
    iso_arch="$(sed -n 's/^arch="\([^"]*\)"/\1/p' "${work_dir}/archiso/profiledef.sh" | head -n 1)"
    iso_version="$(sed -n 's/^iso_version="\([^"]*\)"/\1/p' "${work_dir}/archiso/profiledef.sh" | head -n 1)"
    [[ -n "$iso_name" && -n "$iso_arch" ]] || die "Invalid ArchISO profile identity"
    built_iso="$outFolder/$_profile/${iso_name}-${iso_version}-${iso_arch}.iso"
    if [[ ! -f "$built_iso" ]]; then
        die "Expected ISO was not produced: %s" "$built_iso"
    fi
    if [[ "$built_iso" != "$outFolder/$_profile/${iso_file}" ]]; then
        mv -- "$built_iso" "$outFolder/$_profile/${iso_file}"
    fi

    msg "Done [Build ISO] ${iso_file}"
    msg "Finished building [%s]" "${_profile}"

    cd "$outFolder/$_profile"
    for f in $(find . -maxdepth 1 -name '*.iso' | cut -d'/' -f2); do
        if [[ ! -e $f.sha256 ]]; then
            create_chksums $f
        elif [[ $f -nt $f.sha256 ]]; then
            create_chksums $f
        else
            info "checksums for [$f] already created"
        fi
        if [[ ! -e $f.sig ]]; then
            sign_with_key $f
        elif [[ $f -nt $f.sig ]]; then
            rm $f.sig
            sign_with_key $f
        else
            info "signature file for [$f] already created"
        fi
    done
    show_elapsed_time "${FUNCNAME}" "${timer_start}"
    if [[ "$build_in_ram" == "true" && "$remove_build_dir" == "false" ]]; then
        msg "!!! Remember to remove $work_dir !!!"
        msg2 "sudo rm -rf $work_dir"
    fi
    if [[ "$remove_build_dir" == "true" ]]; then
        msg "Automatically removing build directory ($work_dir)..."
        umount_fs
        [ -d ${work_dir} ] && sudo rm -rf ${work_dir}
        msg2 "Removed"
    fi
}

gen_iso_fn(){
    local vars=() name
    vars+=("skaldr")
    [[ -n ${profile} ]] && vars+=("${profile}")

    vars+=("linux")
    vars+=("$(date +%y%m%d)")

    for n in ${vars[@]}; do
        name=${name:-}${name:+-}${n}
    done

    echo $name
}
