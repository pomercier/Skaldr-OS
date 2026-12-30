#!/usr/bin/env python3
"""Patch Calamares to use KPMcore 26.12 untranslated filesystem names.

KPMcore 26.12 (KDE bug #524092) deprecated FileSystem::nameForType(t, {"C"})
and FileSystem::typeForName(s, {"C"}) and changed them to ignore the language
argument, returning localized display names ("Btrfs", "FAT32", "Linux swap").
Calamares's Python modules (fstab, initcpiocfg, bootloader) compare
partition["fs"] case-sensitively against untranslated names ("btrfs", "fat32"),
so Btrfs installations lost rootflags=subvol=/@ and failed Switch Root on boot.

This fail-closed patch switches Calamares to KPMcore 26.12's official
untranslated APIs (untranslatedNameForType / typeForUntranslatedName) and fixes
the cScopedAssignment overwrite bug in PartUtils::canonicalFilesystemName().
"""
import sys
from pathlib import Path

FILESYSTEM_OLD = """\
    default:
        return FileSystem::nameForType( t, { QStringLiteral( "C" ) } );"""

FILESYSTEM_NEW = """\
    default:
        return FileSystem::untranslatedNameForType( t );"""

PARTUTILS_OLD = """\
    QStringList fsLanguage { QLatin1String( "C" ) };  // Required language list to turn off localization

    if ( ( type = FileSystem::typeForName( fsName, fsLanguage ) ) != FileSystem::Unknown )
    {
        return fsName;
    }

    // Second pass: try case-insensitive
    const auto fstypes = FileSystem::types();
    for ( FileSystem::Type t : fstypes )
    {
        if ( 0 == QString::compare( fsName, FileSystem::nameForType( t, fsLanguage ), Qt::CaseInsensitive ) )
        {
            QString fsRealName = FileSystem::nameForType( t, fsLanguage );
            if ( fsType )
            {
                *fsType = t;
            }
            return fsRealName;
        }
    }"""

PARTUTILS_NEW = """\
    if ( ( type = FileSystem::typeForUntranslatedName( fsName ) ) != FileSystem::Unknown )
    {
        return fsName;
    }

    // Second pass: try case-insensitive against both untranslated and display names
    const auto fstypes = FileSystem::types();
    for ( FileSystem::Type t : fstypes )
    {
        const QString untranslated = FileSystem::untranslatedNameForType( t );
        if ( 0 == QString::compare( fsName, untranslated, Qt::CaseInsensitive )
             || 0 == QString::compare( fsName, FileSystem::nameForType( t ), Qt::CaseInsensitive ) )
        {
            type = t;
            return untranslated;
        }
    }"""

PARTUTILS_DEBUG_OLD = """\
            d << TR( static_cast< int >( t ), FileSystem::nameForType( t, fsLanguage ) );"""

PARTUTILS_DEBUG_NEW = """\
            d << TR( static_cast< int >( t ), FileSystem::untranslatedNameForType( t ) );"""

CHOICEPAGE_OLD = """\
        if ( m_config->installChoice() == InstallChoice::Erase && m_eraseFsTypesChoiceComboBox )
        {
            m_encryptWidget->setFilesystem( FileSystem::typeForName( m_eraseFsTypesChoiceComboBox->currentText() ) );
        }
        else if ( m_config->installChoice() == InstallChoice::Replace && m_replaceFsTypesChoiceComboBox )
        {
            m_encryptWidget->setFilesystem( FileSystem::typeForName( m_replaceFsTypesChoiceComboBox->currentText() ) );
        }"""

CHOICEPAGE_NEW = """\
        if ( m_config->installChoice() == InstallChoice::Erase && m_eraseFsTypesChoiceComboBox )
        {
            FileSystem::Type eraseFs = FileSystem::Unknown;
            PartUtils::canonicalFilesystemName( m_eraseFsTypesChoiceComboBox->currentText(), &eraseFs );
            m_encryptWidget->setFilesystem( eraseFs );
        }
        else if ( m_config->installChoice() == InstallChoice::Replace && m_replaceFsTypesChoiceComboBox )
        {
            FileSystem::Type replaceFs = FileSystem::Unknown;
            PartUtils::canonicalFilesystemName( m_replaceFsTypesChoiceComboBox->currentText(), &replaceFs );
            m_encryptWidget->setFilesystem( replaceFs );
        }"""


def _replace_once_or_already_fixed(source: str, old: str, new: str, *, label: str) -> str:
    if new in source and old not in source:
        return source
    count = source.count(old)
    if count != 1:
        raise ValueError(
            f"Unexpected upstream Calamares source for {label}: expected 1 match, found {count}"
        )
    return source.replace(old, new, 1)


def patch_filesystem_cpp(source: str) -> str:
    return _replace_once_or_already_fixed(
        source, FILESYSTEM_OLD, FILESYSTEM_NEW, label="FileSystem.cpp untranslatedFS"
    )


def patch_partutils_cpp(source: str) -> str:
    updated = _replace_once_or_already_fixed(
        source, PARTUTILS_OLD, PARTUTILS_NEW, label="PartUtils.cpp canonicalFilesystemName"
    )
    return _replace_once_or_already_fixed(
        updated, PARTUTILS_DEBUG_OLD, PARTUTILS_DEBUG_NEW, label="PartUtils.cpp DEBUG_FILESYSTEMS"
    )


def patch_choicepage_cpp(source: str) -> str:
    return _replace_once_or_already_fixed(
        source, CHOICEPAGE_OLD, CHOICEPAGE_NEW, label="ChoicePage.cpp setFilesystem"
    )


def patch_tree(calamares_dir: Path) -> None:
    targets = (
        (calamares_dir / "src/libcalamares/partition/FileSystem.cpp", patch_filesystem_cpp),
        (calamares_dir / "src/modules/partition/core/PartUtils.cpp", patch_partutils_cpp),
        (calamares_dir / "src/modules/partition/gui/ChoicePage.cpp", patch_choicepage_cpp),
    )
    for path, patcher in targets:
        if not path.is_file():
            raise FileNotFoundError(f"Expected Calamares source file not found: {path}")
        original = path.read_text(encoding="utf-8")
        patched = patcher(original)
        if patched != original:
            path.write_text(patched, encoding="utf-8")
            print(f"Skaldr: patched {path.relative_to(calamares_dir)} for KPMcore 26.12", flush=True)
        else:
            print(f"Skaldr: {path.relative_to(calamares_dir)} already compatible with KPMcore 26.12", flush=True)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"Usage: {argv[0]} <calamares-source-dir>", file=sys.stderr)
        return 2
    patch_tree(Path(argv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
