"""Regression tests for deterministic, KDE-first display manager selection.

Upstream CachyOS moved dmcheck into cachyos-calamares and removed live
/usr/local/bin/dmcheck. Skaldr enforces KDE-first display-manager priority
directly in skaldr-postinstall so plasma-login-manager always wins over SDDM.
"""
from pathlib import Path
import runpy
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
POSTINSTALL = REPO / "archiso/airootfs/usr/local/bin/skaldr-postinstall"
NAMESPACE = runpy.run_path(str(POSTINSTALL), run_name="skaldr_dm_test")
ENSURE_DM = NAMESPACE["ensure_kde_display_manager"]


class DisplayManagerSelectionTests(unittest.TestCase):
    def select_dm(self, installed):
        installed_set = set(installed)
        with tempfile.TemporaryDirectory(prefix="skaldr-dm-") as directory:
            root = Path(directory)
            selected = ENSURE_DM(root, is_installed=lambda pkg: pkg in installed_set)
            link = root / "etc/systemd/system/display-manager.service"
            target = str(link.readlink()) if link.is_symlink() else None
            return selected, target

    def test_plasma_login_manager_takes_priority_over_sddm(self):
        selected, target = self.select_dm(["sddm", "plasma-login-manager", "gdm"])
        expected = "/usr/lib/systemd/system/plasmalogin.service"
        self.assertEqual(selected, expected)
        self.assertEqual(target, expected)

    def test_sddm_is_kde_fallback(self):
        selected, target = self.select_dm(["sddm", "gdm"])
        expected = "/usr/lib/systemd/system/sddm.service"
        self.assertEqual(selected, expected)
        self.assertEqual(target, expected)

    def test_no_kde_manager_installed_does_not_touch_systemd(self):
        selected, target = self.select_dm(["gdm"])
        self.assertIsNone(selected)
        self.assertIsNone(target)

    def test_removed_upstream_live_dmcheck_and_removeun_stay_absent(self):
        for obsolete in ("dmcheck", "removeun", "removeun-online"):
            self.assertFalse((REPO / "archiso/airootfs/usr/local/bin" / obsolete).exists())
        self.assertIn("ensure_kde_display_manager()", POSTINSTALL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
