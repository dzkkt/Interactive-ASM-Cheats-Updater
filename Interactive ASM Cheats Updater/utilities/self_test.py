"""Packaged-build smoke test for the --self-test=<report path> switch."""
import hashlib
import io
import os
import struct
import sys
import tempfile
import traceback
from binascii import crc32
from pathlib import Path
from types import SimpleNamespace

import config


class _Logger:
    def __init__(self):
        self.messages = []

    def info(self, message):
        self.messages.append(str(message))

    def warning(self, message):
        self.messages.append(str(message))

    def exception(self, message):
        self.messages.append(str(message))


def _check(condition, label):
    if not condition:
        raise AssertionError(label)
    return f"OK {label}"


def _nso_fixture(codec, extra_flags=0):
    import lz4.block
    import zbic

    text = bytes.fromhex('1f2003d5') * 1024
    rodata = (b'selftest strings\x00' * 128)
    data = bytes(range(256)) * 4
    blocks = [text, rodata, data]
    name = b'selftest\x00'
    header = bytearray(256)
    header[:4] = b'NSO0'
    struct.pack_into('<I', header, 0xC, 0)  # filled below
    struct.pack_into('<I', header, 0x1C, 256)
    struct.pack_into('<I', header, 0x2C, len(name))
    struct.pack_into('<I', header, 0x3C, 0x1000)  # BSS
    header[0x40:0x60] = hashlib.sha256(b'selftest-' + codec.encode()).digest()
    flags = 0x38 | extra_flags | (0x80 if codec == 'zbic' else 0)
    out = bytearray(header)
    out.extend(name)
    for index, block in enumerate(blocks):
        encoded = block
        if codec == 'zbic':
            flags |= 1 << index
            encoded = zbic.compress(block)
        elif codec == 'lz4':
            flags |= 1 << index
            encoded = lz4.block.compress(block, store_size=False)
        rva = index * 0x10000
        struct.pack_into('<III', out, 0x10 + index * 0x10, len(out), rva, len(block))
        struct.pack_into('<I', out, 0x60 + index * 4, len(encoded))
        out[0xA0 + index * 0x20:0xC0 + index * 0x20] = hashlib.sha256(block).digest()
        out.extend(encoded)
    struct.pack_into('<I', out, 0xC, flags)
    return bytes(out), blocks


def _nup_fixture(entries):
    import zstandard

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
                                 len(stored), hashlib.sha256(nso).digest(), codec, 0))
        blobs.extend(stored)
        if index < count - 1:
            blobs.extend(bytes((-len(blobs)) % 16))
    toc = struct.pack('<4sIQQQQ8x', b'TOC\x01', count, count * 2, count, pool_offset, len(names))
    toc += packages + dirs + files + children + names
    superblock = struct.pack('<4sHHQQ32sQQII48x', b'NUP\x01', 0x80, 1, 0x80, len(toc),
                             hashlib.sha256(toc).digest(), blob_offset,
                             blob_offset + len(blobs), count, 0)
    return superblock + toc + bytes(blob_offset - 0x80 - len(toc)) + blobs


def _run_checks(language):
    import capstone
    import keystone
    import lz4.block
    import nsz
    import zbic
    import zstandard
    from utilities.game_package import GamePackage
    from utilities.main_file import MainNSOStruct
    from utilities.nso_codec import MAX_DECODED, parse_nso
    from utilities.nup import NupArchive
    from utilities import NszDecompressor

    assert capstone and keystone and nsz and zbic and zstandard and lz4.block
    assert callable(NszDecompressor.decompress)
    checks = [_check(True, 'NSZ NCZ decompressor module bundled')]
    msg_map = config.localization[language]['msg_map']
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        log = _Logger()
        info = SimpleNamespace(logger=log, msg_map=msg_map)
        for codec, extra in [('raw', 0x40), ('lz4', 0x40), ('zbic', 0x40), ('zbic', 0)]:
            label = f'{codec}+0x{extra:02x}'
            raw, blocks = _nso_fixture(codec, extra)
            source = tmp / f'main_{codec}_{extra:02x}.nso'
            source.write_bytes(raw)
            loader = MainNSOStruct(str(source), info)
            loader.process_file()
            assert bytes(loader.mainFuncFile) == blocks[0]
            assert loader.ModuleId == raw[0x40:0x48].hex()
            assert source.read_bytes() == raw
            loader.modify(0, b'\0\0\0\0')
            saved = tmp / f'saved_{codec}_{extra:02x}.nso'
            loader.save(str(saved))
            parsed = parse_nso(saved.read_bytes(), MAX_DECODED)
            assert parsed.segments[0].data[:4] == b'\0\0\0\0'
            assert parsed.segments[1].data == blocks[1]
            assert parsed.segments[2].data == blocks[2]
            checks.append(_check(True, f'NSO {label} load/modify/save/reload'))

        base_raw, _ = _nso_fixture('raw')
        update_raw, blocks = _nso_fixture('zbic', 0x40)
        nup_bytes = _nup_fixture([(1, 65536, update_raw, 1), (2, 0, base_raw, 0), (0, 0, base_raw, 0)])
        nup_path = tmp / 'test.nup'
        nup_path.write_bytes(nup_bytes)
        with open(nup_path, 'rb') as stream:
            archive = NupArchive(stream)
            assert [m.is_update for m in archive.mains] == [False, True]
            assert archive.read_main(archive.mains[0]) == base_raw
            assert archive.read_main(archive.mains[1]) == update_raw
        nup_loader = MainNSOStruct(str(nup_path), info)
        nup_loader.process_file(update_raw)
        assert bytes(nup_loader.mainFuncFile) == blocks[0]
        checks.append(_check(True, 'NUP v1 raw/zstd + ZBIC main'))

        from nsz.nut import Keys
        base_names = ['aes_kek_generation_source', 'aes_key_generation_source', 'titlekek_source',
                      'key_area_key_application_source', 'key_area_key_ocean_source',
                      'key_area_key_system_source']
        master_names = [f'master_key_{i:02x}' for i in range(23)]
        names = base_names + master_names
        dummy = {name: bytes([(i % 251) + 1]) * 16 for i, name in enumerate(names)}
        checksums = {name: crc32(dummy[name]) for name in names if name != 'master_key_16'}
        key_root = tmp / 'keytest'
        key_root.mkdir()
        (key_root / 'prod.keys').write_text('\n'.join(f'{k} = {v.hex()}' for k, v in dummy.items()))
        key_log = _Logger()
        package = GamePackage(SimpleNamespace(root_path=str(key_root), logger=key_log, msg_map=msg_map))
        saved_checksums = Keys.crc32_checksum.copy()
        saved_stdout = sys.stdout
        try:
            Keys.crc32_checksum.clear()
            Keys.crc32_checksum.update(checksums)
            sys.stdout = None  # Simulate a windowed PyInstaller build.
            package.load_nsz_keys()
            assert Keys.keys_loaded
            assert Keys.existsMasterKey(22)
            assert len(Keys.titleKeks) == 23
            assert Keys.keyAreaKeys[22][0] is not None
            assert any('Unconfirmed' in line and 'master_key_16' in line for line in key_log.messages)
        finally:
            sys.stdout = saved_stdout
            Keys.crc32_checksum.clear()
            Keys.crc32_checksum.update(saved_checksums)
        checks.append(_check(True, 'NSZ 5 key load with master_key_16 (windowed stdout=None)'))

        # Optional: validate the user's own key file in the application folder.
        # The report records only counts/names, never key values or checksums.
        from utilities.key_file import select_key_file
        app_root = (Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False)
                    else Path(__file__).resolve().parents[1])
        try:
            selected = select_key_file(app_root)
        except FileNotFoundError:
            checks.append('SKIP no prod.keys/keys.txt in application folder')
        else:
            real_log = _Logger()
            real_package = GamePackage(SimpleNamespace(root_path=str(app_root), logger=real_log, msg_map=msg_map))
            real_keys = real_package.keys
            saved_checksums = Keys.crc32_checksum.copy()
            saved_stdout = sys.stdout
            try:
                sys.stdout = None
                real_package.load_nsz_keys()
                assert Keys.keys_loaded
                state = (len(real_keys), len(Keys.loaded_keys_revisions), Keys.existsMasterKey(22))
            finally:
                sys.stdout = saved_stdout
                Keys.crc32_checksum.clear()
                Keys.crc32_checksum.update(saved_checksums)
            checks.append(_check(True, 'application key file load (selected=%s, keys=%d, revisions=%d, master_key_16=%s)'
                                 % (selected.name, state[0], state[1], state[2])))
    return checks


def _verify_path(path_str, root, msg_map):
    """Optional packaged-build verification of a real NSO/package/NUP path."""
    from utilities.main_file import MainNSOStruct
    from utilities.nso_codec import MAX_DECODED, parse_nso, u32
    from utilities.nup import NupArchive

    path = Path(path_str)
    info = SimpleNamespace(logger=_Logger(), msg_map=msg_map)
    suffix = path.suffix.lower()
    if suffix == '.nup':
        with open(path, 'rb') as stream:
            archive = NupArchive(stream)
            mains = archive.mains
            results = []
            for main in mains:
                data = archive.read_main(main)
                loader = MainNSOStruct(str(path), info)
                loader.process_file(data)
                saved = loader.export_bytes()
                parsed = parse_nso(saved, MAX_DECODED)
                assert parsed.segments[0].data == loader.mainFuncFile
                results.append((main.is_update, main.version, len(data), loader.ModuleId))
        return f'OK verify NUP {path.name} mains={results}'
    if suffix in ('.nsp', '.nsz', '.xci', '.xcz'):
        import io
        from utilities.game_package import GamePackage
        package = GamePackage(SimpleNamespace(root_path=str(root), logger=info.logger, msg_map=msg_map))
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            result = package.get_main_file(str(path))
        finally:
            sys.stdout = old_stdout
        if result is None:
            raise AssertionError('package extraction returned None')
        raw = Path(result).read_bytes()
        parsed = parse_nso(raw, MAX_DECODED)
        loader = MainNSOStruct(result, info)
        loader.process_file()
        saved = loader.export_bytes()
        reparsed = parse_nso(saved, MAX_DECODED)
        assert reparsed.segments[0].data == loader.mainFuncFile
        return (f'OK verify package {path.name} -> BID={loader.ModuleId.upper()} flags=0x{u32(raw, 12):02x} '
                f'codecs={[s.codec for s in parsed.segments]} size={len(raw)} saved={len(saved)}')
    raw = path.read_bytes()
    parsed = parse_nso(raw, MAX_DECODED)
    loader = MainNSOStruct(str(path), info)
    loader.process_file()
    saved = loader.export_bytes()
    reparsed = parse_nso(saved, MAX_DECODED)
    assert reparsed.segments[0].data == loader.mainFuncFile
    return f'OK verify NSO {path.name} BID={loader.ModuleId.upper()} codecs={[s.codec for s in parsed.segments]}'


def run_self_test(output_path: str, language: str = 'loc_EN', verify_paths=None) -> int:
    lines = []
    status = 'FAILED'
    error = None
    saved_argv = sys.argv
    try:
        sys.argv = saved_argv[:1]  # Keep NSZ's import-time argv parser neutral.
        checks = _run_checks(language)
        lines.extend(checks)
        if verify_paths:
            app_root = (Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False)
                        else Path(__file__).resolve().parents[1])
            msg_map = config.localization[language]['msg_map']
            for path in verify_paths:
                lines.append(_verify_path(path, app_root, msg_map))
        status = 'OK'
    except Exception:
        error = traceback.format_exc()
        lines.append(error)
    finally:
        sys.argv = saved_argv
        try:
            import importlib.metadata as metadata
            versions = []
            for name in ['nsz', 'zbic', 'lz4', 'zstandard', 'cryptography', 'capstone', 'keystone-engine', 'pyinstaller']:
                try:
                    versions.append(f'{name}={metadata.version(name)}')
                except Exception:
                    pass
        except Exception:
            versions = []
        report = [
            f'status: {status}',
            f'language: {language}',
            f'executable: {sys.executable}',
            f'frozen: {bool(getattr(sys, "frozen", False))}',
            f'python: {sys.version.split()[0]}',
            'modules: ' + ', '.join(versions),
        ]
        report.extend(lines)
        if error:
            report.append('traceback:\n' + error)
        try:
            Path(output_path).write_text('\n'.join(report) + '\n', encoding='utf-8')
        except OSError:
            pass
    return 0 if status == 'OK' else 1
