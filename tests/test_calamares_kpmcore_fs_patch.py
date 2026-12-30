"""Tests for the fail-closed Calamares KPMcore 26.12 filesystem name patch."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/skaldr-patch-calamares-kpmcore-fs.py"
spec = importlib.util.spec_from_file_location("kpmcore_fs_patch", SCRIPT)
MOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MOD)

SAMPLE_FILESYSTEM = (
    "QString\nuntranslatedFS( FileSystem::Type t )\n{\n"
    "    switch ( t )\n    {\n    case FileSystem::Type::ReiserFS:\n"
    '        return QStringLiteral( "reiserfs" );\n'
    + MOD.FILESYSTEM_OLD
    + "\n    }\n}\n"
)

SAMPLE_PARTUTILS = (
    "QString\ncanonicalFilesystemName( const QString& fsName, FileSystem::Type* fsType )\n{\n"
    "    cScopedAssignment type( fsType );\n"
    + MOD.PARTUTILS_OLD
    + "\n#ifdef DEBUG_FILESYSTEMS\n"
    + MOD.PARTUTILS_DEBUG_OLD
    + "\n#endif\n    type = FileSystem::Unknown;\n}\n"
)

SAMPLE_CHOICEPAGE = (
    "void ChoicePage::onActionChanged()\n{\n    if ( m_enableEncryptionWidget )\n    {\n"
    + MOD.CHOICEPAGE_OLD
    + "\n    }\n}\n"
)


class CalamaresKpmcoreFsPatchTests(unittest.TestCase):
    def _populate_tree(self, root: Path) -> None:
        files = {
            "src/libcalamares/partition/FileSystem.cpp": SAMPLE_FILESYSTEM,
            "src/modules/partition/core/PartUtils.cpp": SAMPLE_PARTUTILS,
            "src/modules/partition/gui/ChoicePage.cpp": SAMPLE_CHOICEPAGE,
        }
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_patches_all_three_files_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            tree = Path(td)
            self._populate_tree(tree)

            first = subprocess.run(
                ["python3", str(SCRIPT), str(tree)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn("patched src/libcalamares/partition/FileSystem.cpp", first.stdout)

            fs_cpp = (tree / "src/libcalamares/partition/FileSystem.cpp").read_text(encoding="utf-8")
            pu_cpp = (tree / "src/modules/partition/core/PartUtils.cpp").read_text(encoding="utf-8")
            cp_cpp = (tree / "src/modules/partition/gui/ChoicePage.cpp").read_text(encoding="utf-8")

            self.assertIn("FileSystem::untranslatedNameForType( t )", fs_cpp)
            self.assertNotIn('nameForType( t, { QStringLiteral( "C" ) } )', fs_cpp)
            self.assertIn("FileSystem::typeForUntranslatedName( fsName )", pu_cpp)
            self.assertIn("type = t;", pu_cpp)
            self.assertNotIn("*fsType = t;", pu_cpp)
            self.assertIn("PartUtils::canonicalFilesystemName( m_eraseFsTypesChoiceComboBox->currentText(), &eraseFs )", cp_cpp)

            # Re-running against an already-patched (or upstream-fixed) tree succeeds cleanly.
            second = subprocess.run(
                ["python3", str(SCRIPT), str(tree)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("already compatible", second.stdout)

    def test_fails_closed_on_unexpected_upstream_drift(self):
        with self.assertRaises(ValueError):
            MOD.patch_filesystem_cpp("QString untranslatedFS() { return {}; }")
        with self.assertRaises(ValueError):
            MOD.patch_partutils_cpp("QString canonicalFilesystemName() { return {}; }")
        with self.assertRaises(ValueError):
            MOD.patch_choicepage_cpp("void ChoicePage::onActionChanged() {}")

    def test_build_script_wires_kpmcore_patch_in_prepare(self):
        build_script = (ROOT / "scripts/skaldr-build-calamares.sh").read_text(encoding="utf-8")
        self.assertIn("scripts/skaldr-patch-calamares-kpmcore-fs.py", build_script)
        self.assertIn('${{srcdir}}/calamares', build_script)


if __name__ == "__main__":
    unittest.main()
