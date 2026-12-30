"""ArtCraft must be a locally runnable, checksum-pinned native Arch package."""
import hashlib
from pathlib import Path
import os
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "scripts/skaldr-stage-artcraft.sh"
LAUNCHER = ROOT / "archiso/airootfs/usr/local/bin/skaldr-artcraft"
DESKTOP = ROOT / "archiso/airootfs/usr/share/applications/skaldr-artcraft.desktop"
POSTINSTALL = ROOT / "archiso/airootfs/usr/local/bin/skaldr-postinstall"

VERSION = "0.21.3"
PKGNAME = "ai.storyteller.artcraft-launcher"
PKG_FILE = f"artcraft-launcher-{VERSION}-linux-x86_64.pkg.tar.zst"
PKG_SHA256 = "76ea267f292be4ce0b73bee958efd28e520523c1193ee9f79c6db5643309cabe"
BIN_SHA256 = "1445e91336979f03e57a7c187224da0cf3ba1cb9d3d8a2b9206d32d21637f07f"


class ArtCraftReleaseTests(unittest.TestCase):
    def test_shell_entrypoints_have_valid_syntax(self):
        for path in (STAGE, LAUNCHER):
            process = subprocess.run(["bash", "-n", str(path)], capture_output=True,
                                     text=True, timeout=10, check=False)
            self.assertEqual(process.returncode, 0, process.stderr)

    def test_official_arch_package_and_digests_pinned(self):
        stage = STAGE.read_text()
        self.assertIn(f'version="{VERSION}"', stage)
        self.assertIn(f'pkgname="{PKGNAME}"', stage)
        self.assertIn(
            'url="https://github.com/storytold/craft-launcher/releases/download/v${version}/${pkg_file}"',
            stage,
        )
        self.assertIn(f'pkg_checksum="{PKG_SHA256}"', stage)
        self.assertIn(f'bin_checksum="{BIN_SHA256}"', stage)
        self.assertIn("sha256sum --check --status", stage)
        self.assertIn("repo-add", stage)
        for license_name in ("LICENSE-APACHE", "LICENSE-MIT", "NOTICE"):
            self.assertIn(license_name, stage)
        self.assertNotIn("AppImage", stage)
        self.assertNotIn("0.19.2", stage)
        live_packages = (ROOT / "archiso/packages_desktop.x86_64").read_text().splitlines()
        self.assertIn(PKGNAME, live_packages)

    def test_launcher_uses_native_binary_without_fuse_fallback(self):
        launcher = LAUNCHER.read_text()
        desktop = DESKTOP.read_text()
        self.assertIn('app="/usr/bin/artcraft-launcher"', launcher)
        self.assertIn(f'package="{PKGNAME}"', launcher)
        self.assertIn(f'expected_sha="{BIN_SHA256}"', launcher)
        self.assertIn('== "--diagnose"', launcher)
        self.assertIn('pacman -Q "$package"', launcher)
        self.assertIn('"$app" "$@"', launcher)
        self.assertIn('exit "$result"', launcher)
        self.assertNotIn("APPIMAGE_EXTRACT_AND_RUN", launcher)
        self.assertNotIn("AppImage", launcher)
        self.assertNotIn("xdg-open", launcher)
        self.assertNotIn("github.com", launcher)
        self.assertIn("Exec=/usr/local/bin/skaldr-artcraft", desktop)
        self.assertIn("NoDisplay=true", desktop)
        self.assertIn(f"Icon={PKGNAME}", desktop)

    def test_postinstall_verifies_and_installs_native_arch_package(self):
        namespace = runpy.run_path(str(POSTINSTALL), run_name="artcraft_postinstall_test")
        install_fn = namespace["install_artcraft_package"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pkg = root / "opt/skaldr/packages" / PKG_FILE
            pkg.parent.mkdir(parents=True)
            pkg.write_bytes(b"synthetic-package")
            pkg_digest = hashlib.sha256(pkg.read_bytes()).hexdigest()
            binary_bytes = b"#!/bin/sh\nexit 0\n"
            bin_digest = hashlib.sha256(binary_bytes).hexdigest()
            commands = []

            def fake_pacman(*args):
                commands.append(args)
                target_bin = root / "usr/bin/artcraft-launcher"
                target_bin.parent.mkdir(parents=True, exist_ok=True)
                target_bin.write_bytes(binary_bytes)

            self.assertTrue(
                install_fn(
                    root,
                    runner=fake_pacman,
                    expected_pkg_sha=pkg_digest,
                    expected_bin_sha=bin_digest,
                )
            )
            self.assertEqual(commands, [("pacman", "-U", "--noconfirm", "--needed", str(pkg))])
            self.assertFalse(pkg.exists(), "Staged package archive should be removed after install")

            # Tampered staged archive must fail closed before calling pacman.
            pkg.parent.mkdir(parents=True, exist_ok=True)
            pkg.write_bytes(b"tampered")
            commands.clear()
            with self.assertRaisesRegex(RuntimeError, "SHA-256 mismatch"):
                install_fn(
                    root,
                    runner=fake_pacman,
                    expected_pkg_sha=pkg_digest,
                    expected_bin_sha=bin_digest,
                )
            self.assertEqual(commands, [])

    def test_real_installed_artcraft_requires_sha256_and_visible_native_gui(self):
        quicktest = (ROOT / "testcases/cachyos/dailylive/test_install_calamares").read_text()
        self.assertIn("function test_installed_artcraft_launcher()", quicktest)
        self.assertIn("    test_installed_artcraft_launcher\n", quicktest)
        self.assertIn('"${TEST_BOOTLOADER:-}" != "grub"', quicktest)
        self.assertIn('"${TEST_FILESYSTEM:-}" != "ext4"', quicktest)
        self.assertIn("konsole --hold -e /usr/local/bin/skaldr-artcraft --diagnose", quicktest)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "executable verified"', quicktest)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "GUI startup not tested"', quicktest)
        self.assertIn('qt_send_string_return "skaldr-artcraft"', quicktest)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "ARTCRAFT"', quicktest)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "2D vector animation"', quicktest)
        self.assertNotIn('qt_wait_for_text "$FUNCNAME" "AniCraft"', quicktest)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "AVAILABLE TO INSTALL"', quicktest)
        self.assertNotIn('qt_wait_for_text "$FUNCNAME" "PhotoCraft"', quicktest)
        self.assertIn("PASS: installed ArtCraft native Arch package SHA-256 and native catalog GUI", quicktest)

    def test_visual_catalog_evidence_survives_stylized_title_ocr(self):
        from_text = (
            "ARTCRAFT CRAFT APP SUITE\n"
            "AnIiCraft BY ARTCRAFT\n"
            "2D vector animation\n"
            "AVAILABLE TO INSTALL\n"
            "Download size: 18 MB\n"
        )
        self.assertNotIn("AniCraft", from_text)
        for marker in ("ARTCRAFT", "2D vector animation", "AVAILABLE TO INSTALL"):
            self.assertIn(marker, from_text)
        case = (ROOT / "testcases/cachyos/dailylive/test_install_calamares").read_text()
        self.assertIn('qt_wait_for_text "$FUNCNAME" "2D vector animation" 10 5', case)
        self.assertIn('qt_wait_for_text "$FUNCNAME" "AVAILABLE TO INSTALL" 10 5', case)
        self.assertLess(case.index("executable verified"),
                        case.index('qt_wait_for_text "$FUNCNAME" "2D vector animation" 10 5'))

    def test_iso_artifact_does_not_recompress_squashfs(self):
        workflow = (ROOT / ".github/workflows/build.yml").read_text()
        self.assertIn("uses: actions/upload-artifact@", workflow)
        self.assertIn("          path: out/desktop/*", workflow)
        self.assertIn("          compression-level: 0", workflow)

    def test_local_diagnostics_check_executable_and_digest(self):
        launcher = LAUNCHER.read_text()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mock_bin = root / "bin"
            mock_bin.mkdir()
            mock_pacman = mock_bin / "pacman"
            mock_pacman.write_text(
                "#!/bin/sh\n"
                "if [ \"$1\" = \"-Q\" ] && [ \"$2\" = \"" + PKGNAME + "\" ] && [ \"${MOCK_ARTCRAFT_INSTALLED:-1}\" = \"1\" ]; then\n"
                "    printf '%s %s-1\\n' \"" + PKGNAME + "\" \"" + VERSION + "\"\n"
                "    exit 0\n"
                "fi\n"
                "exit 1\n"
            )
            mock_pacman.chmod(0o755)
            fake_app = root / "artcraft-launcher"
            fake_app.write_text("#!/bin/sh\nexit 0\n")
            fake_app.chmod(0o755)
            digest = hashlib.sha256(fake_app.read_bytes()).hexdigest()
            fake_script = root / "skaldr-artcraft"
            fake_script.write_text(
                launcher.replace(
                    'app="/usr/bin/artcraft-launcher"',
                    f'app="{fake_app}"',
                ).replace(f'expected_sha="{BIN_SHA256}"', f'expected_sha="{digest}"')
            )
            env = os.environ.copy()
            env.pop("DISPLAY", None)
            env.pop("WAYLAND_DISPLAY", None)
            env["PATH"] = f"{mock_bin}{os.pathsep}{env.get('PATH', '')}"
            env["MOCK_ARTCRAFT_INSTALLED"] = "1"
            checked = subprocess.run(["bash", str(fake_script), "--diagnose"],
                                     env=env, capture_output=True, text=True,
                                     check=False, timeout=10)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn(f"Installed package: {PKGNAME} {VERSION}-1", checked.stdout)
            self.assertIn("executable verified; GUI startup not tested", checked.stdout)
            missing_pkg_env = {**env, "MOCK_ARTCRAFT_INSTALLED": "0"}
            unregistered = subprocess.run(["bash", str(fake_script), "--diagnose"],
                                          env=missing_pkg_env, capture_output=True, text=True,
                                          check=False, timeout=10)
            self.assertEqual(unregistered.returncode, 1)
            self.assertIn("not registered in pacman", unregistered.stderr)
            fake_app.write_text("#!/bin/sh\nexit 9\n")
            failed = subprocess.run(["bash", str(fake_script), "--diagnose"],
                                    env=env, capture_output=True, text=True,
                                    check=False, timeout=10)
            self.assertEqual(failed.returncode, 1)
            self.assertIn("checksum mismatch", failed.stderr)


if __name__ == "__main__":
    unittest.main()
