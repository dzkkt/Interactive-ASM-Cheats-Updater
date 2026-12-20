import io
import struct
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1] / "Interactive ASM Cheats Updater"
sys.path.insert(0, str(APP))

import lz4.block
import zbic
import zstandard

import config
from utilities.exception import GamePackageError, MainNSOError
from utilities.interface import CodeUpdaterInterface
from utilities.main_file import MainNSOStruct
from utilities.nso_codec import MAX_DECODED, parse_nso
from utilities.nup import NupArchive


def make_nso(build_id, compress=None):
    text = bytes.fromhex('1F2003D5') * 64
    header = bytearray(0x100)
    header[:4] = b'NSO0'
    header[0x40:0x48] = build_id
    flags = 0x48  # Check the text hash, and preserve the execute-only flag.
    flags |= 0x81 if compress is zbic.compress else int(compress is not None)
    payload = compress(text) if compress else text
    struct.pack_into('<I', header, 0xC, flags)
    struct.pack_into('<III', header, 0x10, 0x100, 0, len(text))
    struct.pack_into('<III', header, 0x20, 0x104 + len(payload), 0x1000, 4)
    struct.pack_into('<I', header, 0x60, len(payload))
    header[0xA0:0xC0] = sha256(text).digest()
    return bytes(header) + payload + b'gap!' + b'ro!!'


def make_nup(entries):
    """Make a v1 fixture with distinct ExeFS child slots for each package."""
    count = len(entries)
    packages, dirs, files, children, blobs = (bytearray() for _ in range(5))
    names = b'exefsmain'
    pool_offset = 0x30 + count * (0x40 + 2 * 0x18 + 0x50 + 2 * 4)
    blob_offset = (0x80 + pool_offset + len(names) + 15) & ~15
    for index, (kind, version, nso, codec) in enumerate(entries):
        packages.extend(struct.pack('<QIIIIBB6xQI20x', 0x0400000000002000,
                                    index * 2, index * 2 + 1, 0xFFFFFFFF, version, kind, 0, 0, 0))
        dirs.extend(struct.pack('<IIII8xIIII8x', 0, 0, index * 2, 1, 0, 5, index * 2 + 1, 1))
        children.extend(struct.pack('<II', index * 2 + 1, count * 2 + index))
        stored = zstandard.ZstdCompressor().compress(nso) if codec == 1 else nso
        files.extend(struct.pack('<IIQQQ32sBB14x', 5, 4, len(nso), blob_offset + len(blobs),
                                 len(stored), sha256(nso).digest(), codec, 0))
        blobs.extend(stored)
        if index < count - 1:
            blobs.extend(bytes((-len(blobs)) % 16))
    toc = struct.pack('<4sIQQQQ8x', b'TOC\x01', count, count * 2, count, pool_offset, len(names))
    toc += packages + dirs + files + children + names
    superblock = struct.pack('<4sHHQQ32sQQII48x', b'NUP\x01', 0x80, 1, 0x80, len(toc),
                            sha256(toc).digest(), blob_offset, blob_offset + len(blobs), count, 0)
    return superblock + toc + bytes(blob_offset - 0x80 - len(toc)) + blobs


def make_info():
    return SimpleNamespace(logger=Mock(), **config.localization['loc_EN'])


class NupTests(unittest.TestCase):
    def setUp(self):
        self.base = make_nso(b'base0000')
        self.update = make_nso(b'update00', zbic.compress)
        self.nup = make_nup([(1, 65536, self.update, 1), (2, 0, self.base, 0), (0, 0, self.base, 0)])

    def test_reads_raw_and_zstd_executables_and_ignores_dlc(self):
        archive = NupArchive(io.BytesIO(self.nup))
        base, update = archive.mains
        self.assertFalse(base.is_update)
        self.assertEqual(update.version, 65536)
        self.assertEqual(archive.read_main(base), self.base)
        self.assertEqual(archive.read_main(update), self.update)

    def test_rejects_bad_toc_and_executable_checksums(self):
        bad_toc = bytearray(self.nup)
        bad_toc[0x80] ^= 1
        with self.assertRaisesRegex(GamePackageError, 'contents checksum'):
            NupArchive(io.BytesIO(bad_toc))

        bad_main = bytearray(self.nup)
        bad_main[-1] ^= 1
        archive = NupArchive(io.BytesIO(bad_main))
        with self.assertRaisesRegex(GamePackageError, 'main checksum'):
            archive.read_main(archive.mains[0])

    def test_reports_missing_executable_and_truncated_extent(self):
        with self.assertRaisesRegex(GamePackageError, 'No exefs/main'):
            NupArchive(io.BytesIO(make_nup([(2, 0, self.base, 0)])))

        truncated = bytearray(self.nup[:-1])
        struct.pack_into('<Q', truncated, 0x40, len(truncated))
        archive = NupArchive(io.BytesIO(truncated))
        with self.assertRaisesRegex(GamePackageError, 'outside the file'):
            archive.read_main(archive.mains[0])

    def test_loads_both_versions_from_one_nup_without_keys_and_preserves_cancel(self):
        with tempfile.TemporaryDirectory() as workdir:
            path = Path(workdir) / 'Title.NUP'
            path.write_bytes(self.nup)
            ui = CodeUpdaterInterface.__new__(CodeUpdaterInterface)
            ui.globalInfo = make_info()
            ui.hints_map = ui.globalInfo.hints_map
            ui.msg_map = ui.globalInfo.msg_map
            ui.mainWin = Mock()
            ui.update_old_file_entry = Mock()
            ui.update_new_file_entry = Mock()
            ui.input_cheats_script = Mock()
            ui.output_cheats_script = Mock()
            with patch('utilities.interface.GamePackage') as legacy, \
                    patch('utilities.interface.messagebox.showinfo'), \
                    patch('utilities.interface.NupVersionDialog') as picker:
                picker.return_value.result = 0
                self.assertTrue(ui.load_file(str(path)))
                picker.return_value.result = 1
                self.assertTrue(ui.load_file(str(path), is_old_file=False))
                legacy.assert_not_called()
                self.assertEqual(ui.old_main_file.ModuleId, b'base0000'.hex())
                self.assertEqual(ui.new_main_file.ModuleId, b'update00'.hex())
                ui.update_new_file_entry.assert_called_once_with(f'{path} [Update - 65536]')
                old = ui.old_main_file
                picker.return_value.result = None
                self.assertFalse(ui.load_file(str(path)))
                self.assertIs(ui.old_main_file, old)
                self.assertEqual(path.read_bytes(), self.nup)
                self.assertEqual(list(Path(workdir).iterdir()), [path])


class NsoTests(unittest.TestCase):
    def test_loads_lz4_and_zbic_without_modifying_input_and_saves_valid_nso(self):
        for compress in (lambda data: lz4.block.compress(data, store_size=False), zbic.compress):
            with self.subTest(compress=compress), tempfile.TemporaryDirectory() as workdir:
                source = Path(workdir) / 'main'
                result = Path(workdir) / 'modified'
                original = make_nso(b'build-id', compress)
                source.write_bytes(original)
                nso = MainNSOStruct(str(source), make_info())
                self.assertTrue(nso.process_file())
                self.assertEqual(nso.mainFuncFile, bytes.fromhex('1F2003D5') * 64)
                self.assertEqual(source.read_bytes(), original)
                parsed = parse_nso(nso.NSORaw, MAX_DECODED)
                self.assertEqual(parsed.segments[0].data, bytes.fromhex('1F2003D5') * 64)
                self.assertEqual(parsed.segments[1].data, b'ro!!')
                self.assertEqual(nso.Flags[0], 0x48)

                nso.modify(0, b'\0' * 4)
                nso.save(str(result))
                reloaded = MainNSOStruct(str(result), make_info())
                self.assertTrue(reloaded.process_file())
                self.assertEqual(reloaded.mainFuncFile[:4], b'\0' * 4)
                self.assertEqual(reloaded.NSORaw[0xA0:0xC0], sha256(reloaded.mainFuncFile).digest())
                self.assertEqual(reloaded.ModuleId, nso.ModuleId)

    def test_rejects_segments_outside_nso(self):
        nso = MainNSOStruct('main', make_info())
        with self.assertRaisesRegex(MainNSOError, 'outside file|segment offset|outside'):
            nso.process_file(make_nso(b'bad-size')[:-1])

    def test_repository_example_mains_are_supported(self):
        for name in ['main1.0', 'main1.4']:
            path = APP / 'example' / name
            if not path.is_file():
                continue
            with self.subTest(name=name):
                raw = path.read_bytes()
                nso = MainNSOStruct(str(path), make_info())
                self.assertTrue(nso.process_file())
                self.assertEqual(nso.ModuleId, raw[0x40:0x48].hex())
                self.assertTrue(nso.mainFuncFile)
                saved = nso.export_bytes()
                again = MainNSOStruct(str(path), make_info())
                self.assertTrue(again.process_file(saved))
                self.assertEqual(again.mainFuncFile, nso.mainFuncFile)
                self.assertEqual(path.read_bytes(), raw)


class PackagingHelperTests(unittest.TestCase):
    def test_ticket_lookup_is_recursive_case_insensitive(self):
        from utilities.game_package import GamePackage
        with tempfile.TemporaryDirectory() as workdir:
            ticket = Path(workdir) / 'secure' / 'nested' / 'ABC.TIK'
            ticket.parent.mkdir(parents=True)
            ticket.write_bytes(b'tik')
            package = GamePackage.__new__(GamePackage)
            self.assertEqual(package.check_ticket(Path(workdir)), str(ticket))
            self.assertEqual(package.check_ticket(ticket), str(ticket))
            self.assertIsNone(package.check_ticket(Path(workdir) / 'missing'))


if __name__ == '__main__':
    unittest.main()
