# Skaldr OS release numbering

Skaldr OS is a personal, independent, public CachyOS-based project. Its own
release version tracks **Skaldr customization**, not the Arch package version.

## Developer builds

`0.1.0-dev.N+gSHA`

- `0.1.0`: the next intended public release line (read from root `VERSION`).
- `dev`: clearly marks an unvalidated developer build.
- `N`: number of *first-parent* commits since the fork point
  `3215497d2e8c5fea90e185affcf973dfa2cf790b`. It increases when we
  integrate a fix, feature or upstream merge, but does not count thousands
  of inherited CachyOS commits.
- `gSHA`: first eight characters of the exact source Git commit.
- Build date in UTC is stored **separately** and never replaces the version.

Example (illustrative): `0.1.0-dev.24+g1234abcd`.

The ISO filename uses `skaldr-0.1.0-dev.N-x86_64.iso`.
The full source revision, build date, fork point, architecture and project
change count are embedded in `/usr/share/skaldr/build.json`, and the release
appears in `/etc/skaldr-release` and `/etc/os-release`.

Each installed user sees the full version and short Git revision on their
**first login** via the `skaldr-welcome` dialog. It is also available
through `skaldr-version` or `skaldr-version --json`.

## Validated public releases

The first public **development preview** is [v0.1.0-preview.1](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.1), published November 13, 2026 from validated commit `b391fc35f4eaade3c1ff5231c33c10f63770bda6`. Its ISO embeds build version `0.1.0-dev.62`; the public preview tag and internal build number serve different purposes.

The successive, publicly distributed and VM-validated development previews are:

| Public tag | Embedded ISO | Validation |
| --- | --- | --- |
| [v0.1.0-preview.1](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.1) | `dev.62` | Published and independently reconstructed |
| [v0.1.0-preview.2](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.2) | `dev.129` | 148 source tests and full VM matrix |
| [v0.1.0-preview.3](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.3) | `dev.149` | 154 source tests, 5/5 ISO jobs, independent public reassembly |
| [v0.1.0-preview.142](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.142) | `dev.207` | [5/5 ISO/VM tests](https://github.com/pomercier/Skaldr-OS/actions/runs/45095760918) and [public SHA-256 reassembly](https://github.com/pomercier/Skaldr-OS/actions/runs/45099745890) |
| [v0.1.0-preview.144](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.144) | `dev.217` | [5/5 ISO/VM tests](https://github.com/pomercier/Skaldr-OS/actions/runs/45245780889) and [independently reconstructed public ISO](https://github.com/pomercier/Skaldr-OS/actions/runs/45252577846) |
| [v0.1.0-preview.148](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.148) | `dev.226` | [6/6 real VM jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/45333165571), including BIOS install, and [independent public ISO reconstruction](https://github.com/pomercier/Skaldr-OS/actions/runs/45342872881) |
| [v0.1.0-preview.151](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.151) | `dev.231` | [6/6 ISO and installed-VM jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/45462762559), [independent public reassembly](https://github.com/pomercier/Skaldr-OS/actions/runs/45469323148) |
| [v0.1.0-preview.171](https://github.com/pomercier/Skaldr-OS/releases/tag/v0.1.0-preview.171) | `dev.259` | [8/8 ISO and installed-VM jobs](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762548), [post-release public reassembly](https://github.com/pomercier/Skaldr-OS/actions/runs/52850905382), [independent public verification](https://github.com/pomercier/Skaldr-OS/actions/runs/52907133129) |

The preview.3 release was published on November 18, 2026 from exact source
`1b4c3d0c4be1b828edbfd3e202e97a13f0ddb89f` (SHA-256
`e29503551ba643d93e5d0137c06ba0ea22dbeb55c6fde335537bebc7f92cd4f9`).
It is **not hardware-certified**; later development commits are not silently
part of that published ISO. See the [release readiness evidence
register](RELEASE-READINESS.md).

The most recent completed [eight-job release-mode VM qualification](https://github.com/pomercier/Skaldr-OS/actions/runs/52843762499)
passed on exact source `17b517ef28d32efe192988330970c5190ea7022f` for `skaldr-0.1.0-x86_64.iso`
with verified SHA-256 `df5888762166e4778ed0cdfad9bfb6cad639bd6ec1c268dc17ddfb399bb614c2`.
This temporary test artifact is **not** the stable v1.0.0 release.

The next long-term milestone is a genuine public stable `v1.0.0`, not a relabelled preview ISO. The root `VERSION` remains `0.1.0` until a separately tested release-mode image, actual physical hardware evidence, recovery tests and explicit stable-release approval exist. The current stable publishing workflow intentionally rejects releases without these prerequisites. A new feature increments MINOR, compatible fixes increment PATCH, and breaking architectural changes can increment MAJOR.

The development counter is a traceability aid, **not a statement that the ISO
has passed installation tests**. A build tag and checksums are linked to an
exact source revision. Never silently replace a published release.

## DistroWatch: optional, not a prerequisite

A DistroWatch mention would be a welcome bonus, not a project KPI. The focus
is a useful desktop distribution and honest public documentation.

Once a stable ISO is independently verified, keep clear release notes, a
download link, checksums, screenshots, support guidance and a concise summary
of what Skaldr changes compared with CachyOS. Do not submit the project as
completed until the software is genuinely installable.
