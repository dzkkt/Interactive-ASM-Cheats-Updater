import json
from pathlib import Path
from typing import Optional

from utilities.exception import MainNSOError
from utilities.nso_codec import (
    ConversionError,
    HashMismatchError,
    MAX_INPUT,
    read_nso,
    decompress_nso,
    refresh_hashes,
)

MAX_NSO_SIZE = MAX_INPUT


def bytearray_slice(bytearray, loc, byteorderbig = False):
    byte_4 = bytearray[4*loc : 4+4*loc]
    if byteorderbig:
        byte_4.reverse()
    return byte_4

def bytes_to_int(bytearray):
    return int.from_bytes(bytearray, byteorder='big', signed=False)

generate_msg = lambda x:'\n'.join(eval(x))


class MainNSOStruct:
    def __init__(self, file_path: str, globalInfo) -> None:
        self.file_path = file_path
        self.logger = globalInfo.logger
        self.msg_map = globalInfo.msg_map

        self.Magic = ''
        self.Flags = bytearray(4)
        self.textFileOffset = bytearray(4)  # text base address in main file
        self.textMemoryOffset = bytearray(4)  # text base address in console memory
        self.textDecompSize = bytearray(4)
        self.ModuleNameOffset = bytearray(4)  # only text_addr in ModuleName needed
        self.rodataFileOffset = bytearray(4)  # rodata base address in main file
        self.rodataMemoryOffset = bytearray(4)  # rodata base address in console memory
        self.rodataDecompSize = bytearray(4)
        self.ModuleId = ''  # build_id
        self.textFileEnd = bytearray(4)
        self.codeCaveStart = bytearray(4)
        self.codeCaveEnd = bytearray(4)

        self.NSORaw = bytearray()
        self.NSORaw4Mod = bytearray()
        self.mainFuncFile = bytearray()

    def process_file(self, data: Optional[bytes] = None, allow_stale_hashes: bool = False) -> bool:
        if data is None:
            try:
                data = read_nso(self.file_path)
            except ConversionError as exc:
                raise MainNSOError(str(exc)) from exc
        if data[:4] != b'NSO0':
            raise MainNSOError(generate_msg(self.msg_map['NOT NSO File']))
        try:
            decoded = decompress_nso(data, verify=not allow_stale_hashes)
        except HashMismatchError:
            raise
        except ConversionError as exc:
            raise MainNSOError(str(exc)) from exc
        flags = int.from_bytes(data[12:16], 'little')
        if flags & 7:
            self.logger.info(generate_msg(self.msg_map['NSO file decompressed']))
        self.NSORaw = bytearray(decoded)
        self.get_struct_from_file()
        self.mainFuncFile = self.NSORaw[bytes_to_int(self.textFileOffset):bytes_to_int(self.textFileEnd)]
        return True

    def export_bytes(self) -> bytes:
        """Return a valid uncompressed NSO0 with refreshed checked hashes."""
        try:
            return refresh_hashes(self.NSORaw4Mod)
        except ConversionError as exc:
            raise MainNSOError(str(exc)) from exc

    def save(self, file_path: str) -> None:
        Path(file_path).write_bytes(self.export_bytes())

    def get_struct_from_file(self):
        buf = self.NSORaw
        self.NSORaw4Mod = buf.copy()

        self.Magic = bytearray_slice(buf, 0, byteorderbig = False).decode('unicode_escape')
        self.Flags = bytearray_slice(buf, 3, byteorderbig = False)
        self.textFileOffset = bytearray_slice(buf, 4, byteorderbig = True)
        self.textMemoryOffset = bytearray_slice(buf, 5, byteorderbig = True)
        self.textDecompSize = bytearray_slice(buf, 6, byteorderbig = True)
        self.ModuleNameOffset = bytearray_slice(buf, 7, byteorderbig = True)
        self.rodataFileOffset = bytearray_slice(buf, 8, byteorderbig = True)
        self.rodataMemoryOffset = bytearray_slice(buf, 9, byteorderbig = True)
        self.rodataDecompSize = bytearray_slice(buf, 10, byteorderbig = True)

        offset = 16
        self.ModuleId = ''.join('{:02x}'.format(x) for x in buf[4*offset : 8+4*offset])
        self.textFileEnd = (bytes_to_int(self.textFileOffset) +
                            bytes_to_int(self.textDecompSize)).to_bytes(4, byteorder='big', signed=False)

        if self.has_code_cave():
            self.codeCaveStart = (bytes_to_int(self.textMemoryOffset) +
                                  bytes_to_int(self.textDecompSize)).to_bytes(4, byteorder='big', signed=False)
            self.codeCaveEnd = self.rodataMemoryOffset
        else:
            self.codeCaveStart = bytearray.fromhex('00000000')
            self.codeCaveEnd = bytearray.fromhex('00000000')

    def is_NSO_file(self):
        with open(self.file_path, 'rb') as fp:
            magic = fp.read(4)
        self.Magic = magic.decode('ascii', errors='replace')
        return magic == b'NSO0'

    def is_Compressed(self):
        with open(self.file_path, 'rb') as fp:
            fp.seek(12)
            self.Flags = bytearray(fp.read(4))
        # Only bits 0..2 mean a segment is compressed. Hash bits, the
        # ExecuteOnlyMemory bit and the ZBIC selector bit are not "compressed"
        # on their own.
        return bool(int.from_bytes(self.Flags, 'little') & 7)

    def is_main_addr(self, addr):
        return addr in range(bytes_to_int(self.textFileOffset), bytes_to_int(self.textFileEnd))

    def has_code_cave(self):
        return (bytes_to_int(self.rodataMemoryOffset) -
                (bytes_to_int(self.textDecompSize) +
                 bytes_to_int(self.textMemoryOffset))) > 0

    def modify(self, addr, bytes_content, in_code_cave = False):
        if in_code_cave and not self.has_code_cave():
            return

        self.NSORaw4Mod[bytes_to_int(self.textFileOffset) + addr :
                        bytes_to_int(self.textFileOffset) + addr + len(bytes_content)] = bytes_content

    def to_Json(self, file_path: Optional[str] = None):
        code_cave = {
                        "start": self.codeCaveStart.hex(),
                        "end": self.codeCaveEnd.hex()
                    } if self.has_code_cave() else None
        json_data = {
                        "Magic": self.Magic,
                        "Flags": self.Flags.hex(),
                        "textFileOffset": self.textFileOffset.hex(),
                        "textMemoryOffset": self.textMemoryOffset.hex(),
                        "textDecompSize": self.textDecompSize.hex(),
                        "ModuleNameOffset": self.ModuleNameOffset.hex(),
                        "rodataFileOffset": self.rodataFileOffset.hex(),
                        "rodataMemoryOffset": self.rodataMemoryOffset.hex(),
                        "rodataDecompSize": self.rodataDecompSize.hex(),
                        "ModuleId": self.ModuleId,
                        "textFileEnd": self.textFileEnd.hex(),
                        "codeCave":code_cave
                    }
        if file_path is not None:
            with open(f'{file_path}.json', 'w') as result_file:
                json.dump(json_data, result_file, indent=1)
        return json_data
