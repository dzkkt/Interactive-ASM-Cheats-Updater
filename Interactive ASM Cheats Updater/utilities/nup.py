from dataclasses import dataclass
from hashlib import sha256
from struct import Struct
from typing import BinaryIO, Iterator, Optional

import zstandard

from utilities.exception import GamePackageError
from utilities.main_file import MAX_NSO_SIZE


# NUP v1: https://github.com/a55uka/nup/blob/meow/SPEC.md
_SUPERBLOCK = Struct('<4sHHQQ32sQQII48x')
_TOC = Struct('<4sIQQQQ8x')
_PACKAGE = Struct('<8xII4xIBB38x')
_DIR = Struct('<IIII8x')
_FILE = Struct('<IIQQQ32sBB14x')
_CHILD = Struct('<I')
_NO_DIR = 0xFFFFFFFF
_MAX_TOC_SIZE = 64 * 1024 * 1024


@dataclass(frozen=True)
class NupMain:
    is_update: bool
    version: int
    _file_index: int


class NupArchive:
    """Read only the base/update executables from an unencrypted NUP."""

    def __init__(self, stream: BinaryIO):
        self._stream = stream
        self._file_size = stream.seek(0, 2)
        header = self._read(0, _SUPERBLOCK.size)
        (magic, header_size, revision, toc_offset, toc_size, toc_hash,
         self._blob_offset, size, package_count, flags) = _SUPERBLOCK.unpack(header)
        if (magic, header_size, revision, flags) != (b'NUP\x01', _SUPERBLOCK.size, 1, 0):
            raise GamePackageError('Unsupported NUP header; expected the unencrypted NUP v1 format.')
        if (size != self._file_size or package_count == 0 or toc_offset != header_size
                or not _TOC.size <= toc_size <= _MAX_TOC_SIZE
                or not toc_offset + toc_size <= self._blob_offset <= size
                or self._blob_offset % 16):
            raise GamePackageError('Invalid NUP container or TOC size.')
        self._toc = self._read(toc_offset, toc_size)
        if sha256(self._toc).digest() != toc_hash:
            raise GamePackageError('NUP table of contents checksum does not match.')

        (magic, records, self._dir_count, self._file_count,
         self._strings, self._strings_size) = _TOC.unpack_from(self._toc)
        self._dirs = _TOC.size + records * _PACKAGE.size
        self._files = self._dirs + self._dir_count * _DIR.size
        self._children = self._files + self._file_count * _FILE.size
        if (magic != b'TOC\x01' or records != package_count or self._strings < self._children
                or (self._strings - self._children) % _CHILD.size
                or self._strings + self._strings_size > toc_size):
            raise GamePackageError('Invalid NUP table of contents layout.')
        self._child_count = (self._strings - self._children) // _CHILD.size
        self.mains = tuple(sorted(self._find_mains(records), key=lambda main: (main.is_update, main.version)))
        if not self.mains:
            raise GamePackageError('No exefs/main found in a base game or update in this NUP.')

    def _read(self, offset: int, size: int) -> bytes:
        if not 0 <= offset <= offset + size <= self._file_size:
            raise GamePackageError('NUP data extends outside the file.')
        self._stream.seek(offset)
        data = self._stream.read(size)
        if len(data) != size:
            raise GamePackageError('Truncated NUP data.')
        return data

    def _find_mains(self, records: int) -> Iterator[NupMain]:
        for index in range(records):
            root, exefs, version, kind, flags = _PACKAGE.unpack_from(self._toc, _TOC.size + index * _PACKAGE.size)
            if kind >= 5 or flags & ~1:
                raise GamePackageError('Unsupported NUP package kind or flags.')
            if kind not in (0, 1) or exefs == _NO_DIR:
                continue
            if root >= self._dir_count or exefs >= self._dir_count:
                raise GamePackageError('Invalid NUP ExeFS directory index.')
            file_index = self._find_main(exefs)
            if file_index is not None:
                yield NupMain(kind == 1, version, file_index)

    def _find_main(self, exefs: int) -> Optional[int]:
        _, _, first, count = _DIR.unpack_from(self._toc, self._dirs + exefs * _DIR.size)
        if first + count > self._child_count:
            raise GamePackageError('Invalid NUP ExeFS child range.')
        main_index = None
        for slot in range(first, first + count):
            node, = _CHILD.unpack_from(self._toc, self._children + slot * _CHILD.size)
            if node < self._dir_count:
                continue
            index = node - self._dir_count
            if index >= self._file_count:
                raise GamePackageError('Invalid NUP ExeFS file index.')
            name, length = _FILE.unpack_from(self._toc, self._files + index * _FILE.size)[:2]
            if name + length > self._strings_size:
                raise GamePackageError('Invalid filename offset in NUP.')
            if length == 4 and self._toc[self._strings + name:self._strings + name + length] == b'main':
                if main_index is not None:
                    raise GamePackageError('NUP ExeFS contains more than one main file.')
                main_index = index
        return main_index

    def read_main(self, main: NupMain) -> bytes:
        (_, _, size, offset, stored_size, digest, codec, flags) = _FILE.unpack_from(
            self._toc, self._files + main._file_index * _FILE.size)
        if flags or codec not in (0, 1):
            raise GamePackageError('Unsupported codec for NUP exefs/main.')
        if (not 0 < size <= MAX_NSO_SIZE or not 0 < stored_size <= MAX_NSO_SIZE
                or offset < self._blob_offset or offset % 16 or (codec == 0 and size != stored_size)):
            raise GamePackageError('Invalid or oversized NUP exefs/main extent.')
        data = self._read(offset, stored_size)
        if codec == 1:
            try:
                if zstandard.frame_content_size(data) != size:
                    raise GamePackageError('NUP exefs/main has an incorrect Zstandard frame size.')
                data = zstandard.ZstdDecompressor().decompress(data, allow_extra_data=False)
            except zstandard.ZstdError as exc:
                raise GamePackageError(f'Cannot decompress NUP exefs/main: {exc}') from exc
        if len(data) != size or sha256(data).digest() != digest:
            raise GamePackageError('NUP exefs/main checksum or size does not match.')
        return data
