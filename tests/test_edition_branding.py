"""Regression checks for Skaldr's KDE-only branding and release defaults."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import yaml

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "archiso/airootfs"
PREPARE = ROOT / "usr/local/bin/skaldr-cal-config"


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    return target


class CalamaresBrandingChecks(unittest.TestCase):
    def make_fixture(self, root, broken=False):
        original = """---
instances:
- id: desktop
  module: packagechooser
  config: packagechooser_desktop.conf
sequence:
- show:
  - welcome@online
  - packagechooser@desktop
  - netinstall
branding: cachyos
"""
        write(root, "usr/share/calamares/settings_online.conf", original)
        write(root, "etc/calamares/settings.conf", original)
        write(root, "etc/calamares/modules/netinstall.yaml", """---
- name: "CachyOS required (hidden)"
  hidden: true
  selected: true
  packages:
    - cachyos-keyring
- name: "CachyOS Packages"
  selected: true
  description: "needed CachyOS packages"
  packages:
    - cachyos-hello
    - cachyos-wallpapers
    - cachyos-settings
- name: "Base-devel + Common packages"
  selected: true
  packages:
    - networkmanager
- name: "KDE-Desktop"
  selected: false
  critical: true
  packages:
    - plasma-desktop
    - haruna
- name: "GNOME-Desktop"
  selected: false
  packages:
    - gnome-shell
- name: "Xfce4"
  selected: false
  packages:
    - xfce4
""")
        write(root, "etc/calamares/modules/netinstall.conf",
              "groupsUrl:\n - https://example.invalid\n")
        write(root, "etc/calamares/modules/packagechooser_bootloader.conf",
              "---\nmode: required\nmethod: legacy\ndefault: limine\nitems:\n    - id: grub\n      name: \"GRUB\"\n      description: \"A mature bootloader\"\n      screenshot: \"/etc/calamares/images/bootloaders/grub.jxl\"\n    - id: refind\n      name: \"rEFInd\"\n      efiOnly: true\n      description: \"A graphical boot manager\"\n      screenshot: \"/etc/calamares/images/bootloaders/refind.jxl\"\n    - id: systemd-boot\n      name: \"systemd-boot\"\n      efiOnly: true\n      description: \"A minimal boot manager\"\n      screenshot: \"/etc/calamares/images/bootloaders/systemd-boot.jxl\"\n    - id: limine\n      name: \"Limine\"\n      description: \"A bootloader with Btrfs snapshots\"\n      screenshot: \"/etc/calamares/images/bootloaders/limine.jxl\"\n")
        write(root, "etc/calamares/modules/packagechooser_desktop.conf",
              "default: KDE-Desktop\n")
        if not broken:
            write(root, "etc/calamares/modules/welcome_online.conf",
                  "requirements:\n    internetCheckUrl: https://wiki.cachyos.org\n")
        write(root, "usr/share/pixmaps/skaldr-logo.png", "mock-logo")
        write(root, "usr/share/wallpapers/Skaldr/contents/images/3840x2160.svg",
              "<svg xmlns='http://www.w3.org/2000/svg' width='3840' height='2160'/>")
        brand = REPO / "archiso/airootfs/usr/share/skaldr/installer"
        for source in brand.iterdir():
            target = root / "usr/share/skaldr/installer" / source.name
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copyfile(source, target)

    def invoke(self, root):
        return subprocess.run([sys.executable, str(PREPARE), "--root", str(root)],
                              capture_output=True, text=True, check=False)

    def test_keeps_only_kde_and_stops_upstream_log_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            result = self.invoke(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            config = yaml.safe_load(
                (root / "etc/calamares/settings.conf").read_text())
            self.assertEqual(config["branding"], "skaldr")
            show = config["sequence"][0]["show"]
            self.assertNotIn("packagechooser@desktop", show)
            self.assertIn("netinstall", show)
            # The single KDE desktop is installed by the netinstall manifest,
            # not by a redundant packagechooser wizard page.
            groups = yaml.safe_load(
                (root / "etc/calamares/modules/netinstall.yaml").read_text())
            names = [x["name"] for x in groups]
            self.assertIn("KDE-Desktop", names)
            self.assertNotIn("GNOME-Desktop", names)
            self.assertNotIn("Xfce4", names)
            self.assertTrue(next(x for x in groups if x["name"] == "KDE-Desktop")["selected"])
            self.assertTrue(next(x for x in groups if x["name"] == "KDE-Desktop")["hidden"])
            kde = next(x for x in groups if x["name"] == "KDE-Desktop")
            self.assertEqual(kde["packages"].count("pyside6"), 1)
            self.assertNotIn("haruna", kde["packages"])
            self.assertIn("vlc", (REPO / "archiso/airootfs/usr/share/skaldr/packages.txt").read_text().splitlines())
            base = next(x for x in groups if x["name"] == "Skaldr OS base packages")
            self.assertNotIn("cachyos-hello", base["packages"])
            self.assertNotIn("cachyos-wallpapers", base["packages"])
            self.assertIn("cachyos-settings", base["packages"])
            netinstall = (root / "etc/calamares/modules/netinstall.conf").read_text()
            self.assertNotIn("https://", netinstall)
            boots = yaml.safe_load(
                (root / "etc/calamares/modules/packagechooser_bootloader.conf").read_text())
            self.assertEqual(boots["default"], "limine")
            self.assertEqual([x["id"] for x in boots["items"]],
                             ["grub", "refind", "systemd-boot", "limine"])
            self.assertTrue(boots["items"][1]["efiOnly"])
            for loader in boots["items"]:
                preview = "/usr/share/calamares/branding/skaldr/bootloaders/" + loader["id"] + ".svg"
                self.assertEqual(loader["screenshot"], preview)
                installed_preview = root / preview.lstrip("/")
                original_preview = REPO / ("archiso/airootfs/usr/share/skaldr/installer/"
                                           "bootloaders/" + loader["id"] + ".svg")
                self.assertEqual(installed_preview.read_bytes(), original_preview.read_bytes())
            branding = yaml.safe_load(
                (root / "usr/share/calamares/branding/skaldr/branding.desc").read_text())
            self.assertEqual(branding["strings"]["productName"], "Skaldr OS")
            self.assertEqual(branding["uploadServer"]["type"], "none")
            installed = root / "usr/share/calamares/branding/skaldr/welcome.svg"
            self.assertTrue(installed.is_file())
            expected = REPO / "archiso/airootfs/usr/share/skaldr/installer/welcome.svg"
            self.assertEqual(installed.read_bytes(), expected.read_bytes())
            self.assertNotIn('width="3840"', installed.read_text())
            before = (root / "etc/calamares/modules/netinstall.yaml").read_bytes()
            before_boot = (root / "etc/calamares/modules/packagechooser_bootloader.conf").read_bytes()
            second = self.invoke(root)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual((root / "etc/calamares/modules/netinstall.yaml").read_bytes(),
                             before)
            self.assertEqual((root / "etc/calamares/modules/packagechooser_bootloader.conf").read_bytes(),
                             before_boot)
            kde_second = next(x for x in yaml.safe_load(
                (root / "etc/calamares/modules/netinstall.yaml").read_text())
                if x["name"] == "KDE-Desktop")
            self.assertEqual(kde_second["packages"].count("pyside6"), 1)
            self.assertNotIn("haruna", kde_second["packages"])


    def test_bootloader_previews_are_vector_illustrations_without_cachyos_identity(self):
        source = PREPARE.read_text()
        self.assertIn("brand_bootloader_chooser", source)
        quicktest = (REPO / "testcases/cachyos/dailylive/test_install_calamares").read_text()
        self.assertIn('qt_wait_for_text "$FUNCNAME" "Appearance varies by configuration" 8 3',
                      quicktest)
        assets = REPO / "archiso/airootfs/usr/share/skaldr/installer/bootloaders"
        for name in ("grub", "refind", "systemd-boot", "limine"):
            svg = assets / (name + ".svg")
            self.assertTrue(svg.is_file(), name)
            content = svg.read_text()
            self.assertIn("SKALDR OS", content)
            self.assertIn("Illustrative preview", content)
            title = {"refind": "rEFInd", "systemd-boot": "systemd-boot"}.get(name, name.upper())
            self.assertIn(title, content)
            self.assertNotIn("CachyOS", content)
            root = ET.fromstring(content)
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertEqual(root.attrib["viewBox"], "0 0 960 540")
            self.assertNotIn("<image", content)

    def test_missing_bootloader_preview_aborts_before_installer_configuration_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            (root / "usr/share/skaldr/installer/bootloaders/limine.svg").unlink()
            settings = root / "etc/calamares/settings.conf"
            before = settings.read_bytes()
            result = self.invoke(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("limine.svg", result.stderr)
            self.assertEqual(settings.read_bytes(), before)

    def test_unrecognized_upstream_bootloader_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            boot = root / "etc/calamares/modules/packagechooser_bootloader.conf"
            boot.write_text(boot.read_text().replace("id: limine", "id: unknown-boot"))
            settings = root / "etc/calamares/settings.conf"
            before = settings.read_bytes()
            result = self.invoke(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unknown Calamares bootloader", result.stderr)
            self.assertEqual(settings.read_bytes(), before)

    def test_missing_calamares_file_fails_without_mutating_installer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root, broken=True)
            conf = root / "etc/calamares/settings.conf"
            original = conf.read_bytes()
            result = self.invoke(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(conf.read_bytes(), original)

    def test_no_desktop_step_and_chooser_config_not_rewritten(self):
        # KDE is a hidden, selected netinstall group.  Desktop GUI options
        # and the unused upstream chooser configuration must stay untouched.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            unused_chooser = root / "etc/calamares/modules/packagechooser_desktop.conf"
            old_bytes = unused_chooser.read_bytes()
            result = self.invoke(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            settings = yaml.safe_load((root / "etc/calamares/settings.conf").read_text())
            show = settings["sequence"][0]["show"]
            self.assertNotIn("packagechooser@desktop", show)
            self.assertEqual(show, ["welcome@online", "netinstall"])
            self.assertEqual(unused_chooser.read_bytes(), old_bytes)
            packages = yaml.safe_load((root / "etc/calamares/modules/netinstall.yaml").read_text())
            kde = next(x for x in packages if x["name"] == "KDE-Desktop")
            self.assertTrue(kde["selected"])
            self.assertTrue(kde["hidden"])
            self.assertIn("plasma-desktop", kde["packages"])

    def test_unexpected_desktop_step_fails_before_runtime_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            online = root / "usr/share/calamares/settings_online.conf"
            online.write_text(online.read_text().replace(
                "packagechooser@desktop", "packagechooser@unsupported"))
            settings = root / "etc/calamares/settings.conf"
            original = settings.read_bytes()
            result = self.invoke(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unexpected Calamares desktop chooser", result.stderr)
            self.assertEqual(settings.read_bytes(), original)

    def test_calamare_welcome_is_self_contained_scalable_banner_not_wallpaper(self):
        brand = REPO / "archiso/airootfs/usr/share/skaldr/installer"
        view = (brand / "show.qml").read_text()
        config = PREPARE.read_text()
        banner = (brand / "welcome.svg").read_text()
        document = ET.fromstring(banner)
        self.assertEqual(document.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(document.attrib["width"], "880")
        self.assertEqual(document.attrib["height"], "340")
        self.assertEqual(document.attrib["viewBox"], "0 0 880 340")
        self.assertIn("SKALDR", banner)
        self.assertIn("PERFORMANCE BY INTENTION", banner)
        self.assertNotIn("<image", banner)
        self.assertNotIn("data:image", banner)
        self.assertIn('brand_source / "welcome.svg"', config)
        self.assertIn('shutil.copyfile(splash, brand_target / "welcome.svg")', config)
        self.assertNotIn('shutil.copyfile(wallpaper, brand_target / "welcome.svg")', config)
        self.assertIn('file:///usr/share/calamares/branding/skaldr/welcome.svg', view)
        self.assertIn("Image.PreserveAspectFit", view)
        self.assertIn("width: 880", view)
        self.assertIn("height: 340", view)

    def test_missing_dedicated_splash_fails_without_mutating_calamares(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_fixture(root)
            splash = root / "usr/share/skaldr/installer/welcome.svg"
            splash.unlink()
            settings = root / "etc/calamares/settings.conf"
            before = settings.read_bytes()
            run = self.invoke(root)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(str(splash), run.stderr)
            self.assertEqual(settings.read_bytes(), before)

    def test_vector_wallpapers_and_boot_splashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logo = root / "usr/share/pixmaps/skaldr-logo.png"
            logo.parent.mkdir(parents=True)
            shutil.copyfile(REPO / "assets/skaldr-logo.png", logo)
            script = REPO / "scripts/skaldr-make-wallpaper.sh"
            result = subprocess.run(["bash", str(script), str(root)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for resolution in ("3840x2160", "5120x2160"):
                image = root / f"usr/share/wallpapers/Skaldr/contents/images/{resolution}.svg"
                self.assertTrue(image.is_file())
                document = ET.parse(image)
                self.assertEqual(document.getroot().attrib["width"],
                                 resolution.split("x")[0])
                self.assertNotIn("data:image/png", image.read_text())
            boot = subprocess.run([sys.executable,
                                   str(REPO / "scripts/skaldr-make-boot-splash.py"),
                                   str(root)], capture_output=True, text=True)
            self.assertEqual(boot.returncode, 0, boot.stderr)
            for filename in ("grub/splash.png", "syslinux/splash.png", "syslinux/splash1.png"):
                data = (root / filename).read_bytes()
                self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertEqual(struct.unpack(">II", data[16:24]), (640, 480))

    def test_visible_boot_entries_are_skaldr_branded(self):
        for filename in (
            "archiso/grub/grub.cfg",
            "archiso/grub/loopback.cfg",
            "archiso/syslinux/archiso_sys-linux.cfg",
            "archiso/syslinux/archiso_pxe-linux.cfg",
            "archiso/efiboot/loader/entries/01-archiso-linux.conf",
            "archiso/efiboot/loader/entries/02-archiso-linux-cachyos.conf",
            "archiso/efiboot/loader/entries/fallback.conf",
        ):
            with self.subTest(filename=filename):
                source = (REPO / filename).read_text()
                self.assertNotIn("Welcome to CachyOS", source)
                self.assertNotIn("MENU LABEL CachyOS", source)
                self.assertNotIn("title   CachyOS", source)
        self.assertIn('PRETTY_NAME="Skaldr OS"',
                      (ROOT / "etc/os-release").read_text())

    def test_artcraft_bundled_with_pinned_hash_and_no_web_fallback(self):
        stage = (REPO / "scripts/skaldr-stage-artcraft.sh").read_text()
        self.assertIn("76ea267f292be4ce0b73bee958efd28e520523c1193ee9f79c6db5643309cabe",
                      stage)
        self.assertIn("1445e91336979f03e57a7c187224da0cf3ba1cb9d3d8a2b9206d32d21637f07f",
                      stage)
        self.assertIn("sha256sum --check --status", stage)
        for name in ("LICENSE-APACHE", "LICENSE-MIT", "NOTICE"):
            self.assertIn(name, stage)
        launch = (ROOT / "usr/local/bin/skaldr-artcraft").read_text()
        self.assertIn('app="/usr/bin/artcraft-launcher"', launch)
        self.assertIn('"$app" "$@"', launch)
        self.assertIn('exit "$result"', launch)
        self.assertNotIn("APPIMAGE_EXTRACT_AND_RUN", launch)
        self.assertIn('--diagnose', launch)
        self.assertNotIn("xdg-open", launch)
        self.assertNotIn("releases", launch)
        injected = (ROOT / "usr/local/bin/skaldr-cal-inject").read_text()
        self.assertIn("/opt/skaldr/packages/artcraft-launcher-0.21.3-linux-x86_64.pkg.tar.zst", injected)
        builder = (REPO / "util-iso.sh").read_text()
        self.assertIn("skaldr-stage-artcraft.sh", builder)
        self.assertIn("skaldr-make-boot-splash.py", builder)


if __name__ == "__main__":
    unittest.main()
