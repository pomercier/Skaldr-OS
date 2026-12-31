<p align="center">
  <img src="assets/skaldr-logo.svg" alt="Skaldr OS — crisp vector Nordic raven emblem" width="280" height="280">
</p>

<h1 align="center">Skaldr OS</h1>

<p align="center"><strong>Performance by intention. Freedom by design.</strong></p>

<p align="center">
  An independent, CachyOS-based Linux desktop — created as a personal project and shared openly in case it helps someone else.
</p>

<p align="center">
  <a href="https://github.com/pomercier/Skaldr-OS/actions/workflows/skaldr-checks.yml"><img alt="Source checks" src="https://github.com/pomercier/Skaldr-OS/actions/workflows/skaldr-checks.yml/badge.svg"></a>
  <a href="https://github.com/pomercier/Skaldr-OS/actions/workflows/build.yml"><img alt="ISO build" src="https://github.com/pomercier/Skaldr-OS/actions/workflows/build.yml/badge.svg"></a>
  <a href="https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.151"><img alt="Public development preview" src="https://img.shields.io/badge/release-v0.1.0--preview.151-orange"></a>
  <img alt="Architecture x86-64" src="https://img.shields.io/badge/architecture-x86__64-5a6881">
</p>

<p align="center">
  <a href="#public-download--skaldr-os-v010-preview151">Download verified preview.151</a> ·
  <a href="#latest-vm-validated-development-iso--dev149">Archived dev.149 ISO</a> ·
  <a href="#download-skaldr-os-v010-preview2">Public preview.2</a> ·
  <a href="#download-and-verify-the-public-preview">Public preview</a> ·
  <a href="#why-skaldr">Why Skaldr?</a> ·
  <a href="#the-desktop">The desktop</a> ·
  <a href="#versions-you-can-trace">Versioning</a> ·
  <a href="#build-it-yourself">Build</a> ·
  <a href="#project-status">Project status</a>
</p>

---

## A desktop built around the things that matter

Skaldr OS grew from a simple idea: **build the Linux system I actually want to use every day** — fast, flexible, comfortable for gaming and development, and maintainable without rebuilding everything from scratch.

It is built on the work of **[CachyOS](https://cachyos.org/)** and **[Arch Linux](https://archlinux.org/)**. The goal isn't to pretend to replace these projects. It is to add an opinionated, cohesive desktop experience while preserving broad hardware compatibility and upstream improvements.

> **[Skaldr OS v0.1.0-preview.151](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.151) is the latest publicly available VM-validated preview.** Its exact `skaldr-0.1.0-dev.231-x86_64.iso` was built from [commit `88521c2`](https://github.com/pomercier/Skaldr-OS/commit/88521c22c9e1d9cf5e4d5c79fb09413eca8f85a7). [All six ISO/VM jobs passed](https://github.com/pomercier/Skaldr-OS/actions/runs/45462762559), including UEFI GRUB/ext4, UEFI Limine/Btrfs and legacy BIOS GRUB/ext4 installation tests, and the [public release was independently reconstructed and SHA-256 checked](https://github.com/pomercier/Skaldr-OS/actions/runs/45469323148). This is a **development preview**, not a physical-hardware-certified stable release.

## Why Skaldr?

| Built to feel fast | Ready to do more | Hardware-aware |
| :--- | :--- | :--- |
| CachyOS foundations, a preferred `scx_lavd` Gaming profile, performance mode, and ZRAM support. | KDE Plasma, gaming tools, media applications, creative tools, native development and QEMU/KVM. | Detect NVIDIA, AMD, Intel and hybrid graphics; ask before making driver changes. |

| Your everyday workspace | Recover when necessary | No mystery builds |
| :--- | :--- | :--- |
| Brave, LibreOffice Fresh, `yay`, `kcalc`, CMake, Make, fakeroot and other practical utilities. | Btrfs snapshots when applicable, recovery boot options and diagnostic tools. | Each developer ISO records its Skaldr change count, Git revision and UTC build date. |

### What Skaldr deliberately avoids

No mandatory NVIDIA, AMD or Intel driver. No automatic GPU overclock. No Flatpak, Snap or Docker in the default distribution. No forced passwordless `sudo` or insecure installed-system login. No rebranding that hides the upstream work.

The preference for permanent performance settings is intentional, but compatibility checks and recovery paths must take precedence over a system that fails to boot.

## The desktop

**KDE Plasma is the only desktop environment offered by Skaldr OS.** Other environments can be installed manually later using the Arch package manager. Skaldr favors a clean desktop with NumLock enabled, normal authentication preserved, and a native toolbox for checking system health, GPU drivers and performance settings.

- **Gaming:** Steam, GameMode, MangoHud, Gamescope and compatibility tools are part of the current package selection.
- **Multimedia and work:** VLC, FFmpeg, LibreOffice Fresh, Brave and other native utilities.
- **Development:** Git, Python, Rust, CMake, Make, Ninja, fakeroot, yay and related tools.
- **Virtualization:** QEMU/KVM and Virt-Manager, when the hardware supports them.
- **Graphics:** CachyOS `chwd` discovers applicable drivers; a first-boot assistant asks before installing them. LACT is available only where supported.
- **Recovery and diagnostics:** Snapper integration on Btrfs, `skaldr-doctor` and the new native Qt6 Control Center with a KDE fallback. The interface keeps privileged changes behind confirmation and polkit.

**Performance/security choice:** the requested `mitigations=off` kernel option is currently used for normal boot entries. It disables some CPU security mitigations and is not appropriate for every threat model. A fallback boot entry without this setting is retained.

## Versions you can trace

A rolling-release base can change every day, but **Skaldr's own release number should still mean something**.

Development builds use:

```text
Skaldr OS 0.1.0-dev.N+gSHA
```

Here `N` counts first-parent commits since the original CachyOS fork point; `SHA` identifies the exact source revision. The UTC build date and full 40-character SHA are recorded in the installed build metadata. Upstream CachyOS history is not incorrectly counted as Skaldr development.

On first login, a welcome screen shows this version and build provenance. Later, the same facts are available from:

```bash
skaldr-version
skaldr-version --json
skaldr-doctor --json
```

The public [`v0.1.0-preview.2` tag](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.2) points to validated source `e37fdd25`, and its ISO retains embedded build version `0.1.0-dev.129`. The previous preview.1 embeds `dev.62`. A stable v1.0.0 is a separate milestone: the public VM-tested previews do not yet prove physical NVIDIA/AMD/Intel compatibility, suspend/resume, recovery and release-mode installation. The stable release gate must remain closed until the evidence register is complete. See [the versioning policy](docs/VERSIONING.md).

## Build it yourself

Skaldr is currently a source-first project. Building its ISO requires a supported Arch/CachyOS environment, sufficient disk space, and access to the package mirrors.

```bash
sudo pacman -Syu --needed archiso mkinitcpio-archiso git squashfs-tools grub
git clone https://github.com/pomercier/Skaldr-OS.git
cd Skaldr-OS
./buildiso.sh -h
sudo ./buildiso.sh -p desktop -v -w
```

The expected output is in `out/desktop/`. The build includes a version manifest and generates SHA-256 checksums. **Do not assume the generated image is installable until its build and VM tests pass.** You can follow the [ISO build workflow](https://github.com/pomercier/Skaldr-OS/actions/workflows/build.yml).

## Public download — Skaldr OS v0.1.0-preview.171

**[Download the eight permanent release assets](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.171)**. This is the VM-tested `skaldr-0.1.0-dev.259-x86_64.iso`, built from commit [`17b517e`](https://github.com/pomercier/Skaldr-OS/commit/17b517ef28d32efe192988330970c5190ea7022f), **not** an untested snapshot of the rolling `master` branch.

Download the following **eight files from the same preview.171 release**, without renaming or mixing versions:

1. `skaldr-0.1.0-dev.259-x86_64.iso.part001`
2. `skaldr-0.1.0-dev.259-x86_64.iso.part002`
3. `skaldr-0.1.0-dev.259-x86_64.iso.part003`
4. `SHA256SUMS`
5. `SHA256SUMS.parts`
6. `ASSEMBLE.txt`
7. `reassemble-skaldr-iso.py`
8. `reassemble-skaldr-iso.sh`

Keep these files in one directory and run:

```sh
python3 reassemble-skaldr-iso.py reassemble --directory .
# Or on Linux/macOS with POSIX shell:
# sh reassemble-skaldr-iso.sh
sha256sum -c SHA256SUMS
```

The reconstruction script checks the three downloaded parts against `SHA256SUMS.parts` and the complete ISO against `SHA256SUMS`. **Only flash or attach the verified, reassembled `.iso` file**—never a `.partNNN` file.

**Evidence:** [8/8 full ISO and VM jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762548), [post-release public ISO reconstruction](https://github.com/pomercier/Skaldr-OS/actions/runs/52850905382), and [independent public release verification](https://github.com/pomercier/Skaldr-OS/actions/runs/52907133129). Physical NVIDIA/AMD/Intel compatibility, Secure Boot and encrypted installations are not certified.

## Latest independently verified release-mode ISO — not stable

[Release-mode qualification](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762499)
passed **all eight VM jobs** on the same exact source as public preview.171,
[commit `17b517e`](https://github.com/pomercier/Skaldr-OS/commit/17b517ef28d32efe192988330970c5190ea7022f):
UEFI GRUB/ext4, UEFI systemd-boot/ext4, UEFI rEFInd/ext4, UEFI Limine/Btrfs (+ Btrfs rollback),
legacy BIOS GRUB/ext4 installed cold boot (with native ArtCraft `v0.21.3` Arch package and KDE Control Center),
BIOS live boot and complete ISO reconstruction.

The non-development test image `skaldr-0.1.0-x86_64.iso` has SHA-256
`df5888762166e4778ed0cdfad9bfb6cad639bd6ec1c268dc17ddfb399bb614c2`, extracted from the archived CI manifest. It is a
**temporary GitHub Actions artifact, not a public stable release**.

The public `v0.1.0-preview.171` ISO, `skaldr-0.1.0-dev.259-x86_64.iso`,
has SHA-256 `fc5e60ef2fa65415bafeaa575128c11f5da5a01ad36fc27619d10ea0b7bd124f`. Its eight assets
were [independently downloaded and verified](https://github.com/pomercier/Skaldr-OS/actions/runs/52850905382)
(and re-verified via [run 52907133129](https://github.com/pomercier/Skaldr-OS/actions/runs/52907133129)).
These machine-virtualized results do not certify real NVIDIA, AMD or Intel
hardware, suspend/resume or physical recovery; the v1 stable gate remains closed.

## Release readiness and physical test gate

A [machine-readable release evidence register](docs/RELEASE-EVIDENCE.json)
and [release-readiness policy](docs/RELEASE-READINESS.md) distinguish the
validated public preview from the **unverified physical hardware** criteria.
The evidence-audit workflow reports missing checks without claiming to
perform them. Stable publication remains explicitly blocked pending a separate,
physically tested, release-mode ISO and manual review.

For manual virtual-machine tests, follow the [10-step VM acceptance checklist](docs/VM-ACCEPTANCE.md). A screenshot of the live desktop is useful evidence of boot, not proof of completed installation or cold reboot.

## Archived VM-validated development ISO — dev.149

**[Download the complete `dev.149` ISO artifact](https://github.com/pomercier/Skaldr-OS/actions/runs/44164284698/artifacts/14364619884)** from the fully successful
[November 17, 2026 CI run](https://github.com/pomercier/Skaldr-OS/actions/runs/44164284698).
The ZIP contains the complete `skaldr-0.1.0-dev.149-x86_64.iso`,
`SHA256SUMS`, `calamares-source.sha`, and its package audit.
This download is **not** a permanent GitHub Release, and you may need to log in.

On CachyOS or Arch Linux, GitHub CLI offers reproducible direct retrieval:

```sh
sudo pacman -S --needed github-cli
gh auth login
mkdir -p "$HOME/Downloads/Skaldr-OS"
gh run download 44164284698 --repo pomercier/Skaldr-OS --name skaldr-os-x86_64-261117 --dir "$HOME/Downloads/Skaldr-OS"
cd "$HOME/Downloads/Skaldr-OS"
sha256sum -c SHA256SUMS
```

The expected complete `dev.149` ISO SHA-256 is:

```text
e29503551ba643d93e5d0137c06ba0ea22dbeb55c6fde335537bebc7f92cd4f9
```

The source is [`1b4c3d0c`](https://github.com/pomercier/Skaldr-OS/commit/1b4c3d0c4be1b828edbfd3e202e97a13f0ddb89f);
the actual upstream Calamares installer revision, verified after makepkg and
recorded alongside the ISO, is `255a96ed16dbb73ceb535ddf2e18b5f07f0b2cc7`.
**154/154 source tests and all five ISO jobs passed**: BIOS live desktop,
GRUB/ext4 KDE installation and native ArtCraft GUI, Limine/Btrfs KDE
installation and offline rollback, and complete independent SHA-256
reassembly. [Full evidence and known limits](docs/CI-VALIDATED-DEV149.md).

For now, use a disposable VM or spare drive. **Do not overwrite your current
CachyOS installation or imply physical RTX 3080 compatibility was tested.**

## Download Skaldr OS v0.1.0-preview.2

**[Official public development-preview downloads](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.2)**

Download **all seven release assets** to the same directory: three files named
`skaldr-0.1.0-dev.129-x86_64.iso.part001`, `.part002`, and `.part003`;
plus `SHA256SUMS`, `SHA256SUMS.parts`, `ASSEMBLE.txt`, and
`reassemble-skaldr-iso.py`. The image is split because each public GitHub
Release asset must fit below 2 GiB. **Do not write a `.part` file to USB.**

Use Python 3 to verify the parts and reconstruct the original ISO:

```sh
python3 reassemble-skaldr-iso.py reassemble --directory .
sha256sum -c SHA256SUMS
```

On Windows, `py` can replace `python3`; the included script independently
verifies the downloaded files and full assembled image. The expected SHA-256 of
`skaldr-0.1.0-dev.129-x86_64.iso` is:

```text
177b5667b29338db66473ebefb739551ee35edb116cd6b650e2ec6d9f4517b2e
```

The source revision is
[`e37fdd25`](https://github.com/pomercier/Skaldr-OS/commit/e37fdd25e01e9564223f426c3ff4000dbdd5ef5b):
[148 passing source tests](https://github.com/pomercier/Skaldr-OS/actions/runs/43924758916)
and [five passing ISO jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/43924758899).
The [release publication and independent reconstruction](https://github.com/pomercier/Skaldr-OS/actions/runs/43996058008)
also passed **both jobs**. The public files' individual SHA-256 values matched
the pinned original CI evidence and reproduced the same full-size ISO.

Use a spare SSD or a non-production test machine and consult the
[physical-hardware checklist](docs/HARDWARE-TESTING.md). Installed KDE Plasma
Login branding, GRUB/ext4 and Limine/Btrfs installs, BIOS live boot and
offline Btrfs rollback were validated in QEMU; physical graphics, Secure
Boot, encryption and legacy BIOS **installation** are not certified.

## Archive: previous public preview.1

**[Skaldr OS v0.1.0-preview.1 — seven release files](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.1)**

This November 13, 2026 preview contains a validated 4.14 GB ISO, based on
[commit b391fc35](https://github.com/pomercier/Skaldr-OS/commit/b391fc35f4eaade3c1ff5231c33c10f63770bda6).
It passed [source checks](https://github.com/pomercier/Skaldr-OS/actions/runs/43507232909)
and [five ISO validation jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/43507233020).

Download every asset into the **same folder**: three pieces named
`skaldr-0.1.0-dev.62-x86_64.iso.part001`, `.part002`, `.part003`;
`SHA256SUMS`, `SHA256SUMS.parts`, `reassemble-skaldr-iso.py`, and `ASSEMBLE.txt`.
The ISO is split to respect GitHub Releases' per-file size limit.

Run from that folder with Python 3 installed:

```sh
python3 reassemble-skaldr-iso.py reassemble --directory .
```

Use `py` instead of `python3` on Windows if appropriate. The utility verifies
each part and the original complete ISO **before** making it available.
Expected final ISO SHA-256:

```text
b553c0e4cfe01e1de0c857f1dc4c70ac89d41a762bdb01750c770bb77069ec49
```

**Flash only the verified `.iso`, never an individual part.** Use a spare drive
or non-production test machine and read the
[physical-hardware test checklist](docs/HARDWARE-TESTING.md).
All seven release assets were uploaded. Independent download, checksum checks
and full ISO reconstruction of the publicly released preview.1 also passed on
[a separate Ubuntu runner](https://github.com/pomercier/Skaldr-OS/actions/runs/43780766882).

## Project status

**The newest public VM-validated preview is [`v0.1.0-preview.171`](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.171) (embedded `dev.259`)**: [8/8 ISO and VM validation jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762548), including installation checks for UEFI GRUB/ext4, UEFI systemd-boot/ext4, UEFI rEFInd/ext4, UEFI Limine/Btrfs (+ rollback) and legacy BIOS GRUB/ext4, plus [post-release public ISO reconstruction](https://github.com/pomercier/Skaldr-OS/actions/runs/52850905382) and [independent public verification](https://github.com/pomercier/Skaldr-OS/actions/runs/52907133129).
Older previews (`v0.1.0-preview.151`, `v0.1.0-preview.3`, `v0.1.0-preview.2`) remain archived. Physical hardware, Secure Boot and untested storage layouts remain uncertified.

| Area | Current state |
| --- | --- |
| Base | Public CachyOS Live ISO fork (`pacman 7.1`), upstream-compatible |
| KDE and software profile | Defined in the Live and target manifests |
| Driver selection | Hardware-aware assistant implemented; real-device matrix still required |
| Performance and Btrfs policies | Initial implementation; platform testing ongoing |
| Version provenance | Implemented in build tooling and first-login welcome |
| CI source validation | Automated on `master` (322 unit tests + Ruff + ShellCheck; [run 52843762517](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762517)) |
| Public preview | **Published** [v0.1.0-preview.171](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.171), eight assets from exact VM-tested `17b517e`; older previews are archived |
| Independent public download and reassembly | **Passed** for preview.171, independently downloaded and reconstructed with verified ISO SHA-256 ([post-release run 52850905382](https://github.com/pomercier/Skaldr-OS/actions/runs/52850905382) and [independent verification run 52907133129](https://github.com/pomercier/Skaldr-OS/actions/runs/52907133129)) |
| Full ISO build and VM installation | **Passed 8/8** on `17b517e` ([Desktop ISO](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762548) and [release-mode qualification](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762499)), including `pacman 7.1`, KPMcore 26.12-patched official `cachyos-calamares`, true `systemd-boot/ext4`, `rEFInd/ext4`, `Limine/Btrfs` + rollback, `GRUB/ext4` UEFI & BIOS. Physical hardware, encrypted storage and physical legacy BIOS **installation** remain untested |
| Installed Plasma Login and ArtCraft | **Passed** in both UEFI GRUB/ext4 and BIOS GRUB/ext4 VMs on `17b517e`, including native Arch package `ai.storyteller.artcraft-launcher` `v0.21.3` SHA-256 and native catalog GUI ([run 52843762548](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762548)) |
| Physical hardware and final appearance approval | Not yet certified; testing checklist and `skaldr-physical-evidence --format markdown` available |

The project's priorities and gaps are tracked in [the development roadmap](docs/ROADMAP.md). Use [safe update, power and diagnostic controls](docs/SAFE-CONTROLS.md), the [hardware test checklist](docs/HARDWARE-TESTING.md) and the [community compatibility report template](docs/HARDWARE-COMPATIBILITY.md).

## Built personally. Shared publicly.

Skaldr OS is **a personal passion project**, not a business, not a paid product, and not a promise to support every possible device forever.

If the configuration helps another Linux user, that is already a good reason to keep the source public. Contributions and thoughtful bug reports may help improve it over time. Reproducible reports should include the version from `skaldr-version`, hardware details and relevant logs — not passwords or private files.

A future mention on [DistroWatch](https://distrowatch.com/) would be a pleasant milestone, **not a requirement or a measure of success**. The software should earn that attention by being useful, honest and consistently maintained.

## Credits

This project stands on the work of **CachyOS**, **Arch Linux**, the **KDE** community, **Calamares** and the many developers behind the included free and open-source packages. Skaldr OS is **not an official CachyOS project or endorsed edition**.

The original authorship, licenses and credits of upstream files are retained. See [LICENSE](LICENSE).

<p align="center"><em>Make it fast. Keep it usable. Share what works.</em></p>
