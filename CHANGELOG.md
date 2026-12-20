# Changelog

All notable changes to this unofficial fork are documented here. The base
application is [zzpong/Interactive-ASM-Cheats-Updater](https://github.com/zzpong/Interactive-ASM-Cheats-Updater)
v1.1.4 (GPL-3.0).

## [1.1.4-compat.1] - 2026-12-21

First public compatibility release of this fork (`dzkkt/Interactive-ASM-Cheats-Updater`).
It combines ideas and code from the Eiffel2018 and AlexanderGatesDev forks with
additional fixes found by source review and real-file testing.

### Added

- **NSO0 ZBIC/LZ4/raw in-memory decoder** (`utilities/nso_codec.py`) for Switch
  firmware 22.0.0+ NSO files:
  - decodes raw, LZ4 and ZBIC segments, including mixed compressed/uncompressed
    modules and modules with empty segments (e.g. zero-size `.data`);
  - handles header flags bit 6 (`ExecuteOnlyMemory`), bit 7
    (`UseZbicCompression`) and hash-check bits 3..5 without treating hash/exec
    bits as compression;
  - bounded input/decoded sizes and overlap/bounds validation;
  - fast `lz4.block` path with pure-Python fallback; `zbic==1.0.1.post1` for ZBIC.
- **NSO hash policy**:
  - loading verifies SHA-256 strictly for hash-flagged segments by default;
  - if an externally edited NSO has stale header hashes, the GUI asks whether
    to load anyway (skipping hash verification for that file); accepting
    recalculates all hashes on save;
  - `SaveNSO` writes a separate uncompressed NSO0 with all three hash-check
    flags enabled (`0x38`) and fresh SHA-256 digests, preserving Build ID,
    segment RVAs, module name, BSS and `ExecuteOnlyMemory`; the input file is
    never modified.
- **NUP v1 support** (`utilities/nup.py`, from the AlexanderGatesDev fork):
  - reads unencrypted NUP v1 archives (`NUP\x01`) with raw/zstd `exefs/main`;
  - validates superblock, TOC SHA-256, bounds and per-file SHA-256;
  - lets the user pick base/update executables, ignores addons/DLC, requires
    no keys, never modifies the NUP, and reads only the selected executable.
- **Key handling and NSZ 5**:
  - `nsz>=5.0.0,<6`;
  - key file selection order: app `prod.keys` -> `~/.switch/prod.keys` ->
    legacy app `keys.txt`;
  - normalized key names (case, UTF-8 BOM, comments, conflicting duplicates);
  - precise error messages naming missing/invalid key names and the selected
    key file (never key values); NSZ stdout is captured safely for windowed
    EXEs (`sys.stdout = None`);
  - lazy NSZ imports with sanitized `sys.argv` so NSZ's import-time argument
    parser cannot consume app arguments.
- **Windows builds**: `main_en.py` / `main_cn.py` entry points,
  `scripts/build-windows.ps1`, and `utilities/self_test.py` with
  `--self-test=<report>` and `--verify=<path>` for packaged-build validation.
- **Tests**: `tests/` with 24 unit tests covering codecs, hash policy, keys,
  NUP, GUI callbacks, helper routing, and packaged-module checks.
- **Docs**: this changelog, updated README, release notes, and `licenses/nso2elf-MIT.txt`.

### Fixed / Changed

- **Packaging fix**: `utilities.NszDecompressor` was imported dynamically and
  was missing from frozen EXEs (`ModuleNotFoundError` on `.nsz`/`.xcz`). It is
  now imported via a literal lazy helper, passed as
  `--hidden-import utilities.NszDecompressor` in the build script/README, and
  checked by `--self-test`.
- **Keystone DLL packaging**: build script uses `--collect-all keystone` and
  `--collect-all zbic` plus `--collect-submodules nsz`; without this the EXE
  fails at startup with `fail to load the dynamic library`.
- **Package extraction**:
  - `.tik` lookup is recursive and case-insensitive (fixes XCI ticket lookup);
  - NSZ container factory dispatch normalizes the suffix case;
  - decompressed `.nca` path uses `with_suffix('.nca')` instead of string
    slicing;
  - extraction errors restore redirected stdout; `open_main_file` shows errors.
- **UI/app**:
  - `GamePackage` is created lazily on package load (app starts without keys);
  - icon is extracted to a temporary directory instead of modifying cwd;
  - SaveNSO dialog cancellation and write errors are handled;
  - source runs resolve the app folder independently of the shell cwd; frozen
    Windows builds use the EXE folder for keys/logs.
- **Dependencies** (`Interactive ASM Cheats Updater/requirements.txt`):
  - `nsz>=5.0.0,<6` (was `>=4.2.1`);
  - added `zbic==1.0.1.post1`, `lz4>=4.3,<5`, `zstandard>=0.22`;
  - updated `cryptography>=51.0.1,<52` (was `~=41.0.1`);
  - removed unused `chardet`.
- **Keys hygiene**: removed the stale upstream `keys.txt` from the repository
  working tree; added `prod.keys`, `keys.txt`, `*.keys`, `dist/`, `build/` to
  `.gitignore`. No real key files or key values are included in commits, builds
  or release assets; the release archive contains only a non-functional
  placeholder `prod.keys` (from `prod.keys.template`) that users overwrite with
  their own dump.
- **Key filename guidance**: clarified that upstream v1.1.4 hardcoded the
  app-folder key file as `keys.txt` and bundled an older copy, while this fork
  standardizes on `prod.keys` (application/EXE folder or
  `%USERPROFILE%\.switch\prod.keys`) and keeps `keys.txt` only as a legacy
  fallback. UI messages and the README now refer to `prod.keys` and warn
  that `title.keys` is not a substitute.
- **Release archive layout vs upstream v1.1.4**: the upstream folder ships
  `capstone.dll`, `keystone.dll`, `config.py`, `tools\nsnsotool.exe`, `keys.txt`
  and `log\` next to the EXEs. This fork's release archive contains only
  `main_en.exe`, `main_cn.exe` and the non-functional placeholder `prod.keys`
  because both EXEs are self-contained PyInstaller onefile builds:
  - `capstone.dll` and `keystone.dll` are bundled inside each EXE (extracted
    automatically to a temporary `_MEI...` directory at runtime);
  - `config.py` is embedded as bundled bytecode (editing an external
    `config.py` next to the EXE has no effect; rebuild from source to change
    settings/messages);
  - `nsnsotool.exe` is no longer used: NSO raw/LZ4/ZBIC decoding and the
    uncompressed, hash-refreshed `SaveNSO` output are handled in-process;
  - `log\CodeUpdaterLog.log` is created automatically next to the EXE at runtime;
  - `nsz`, `zbic`, `lz4`, `zstandard`, `cryptography` and
    `utilities/NszDecompressor` are bundled inside the EXEs;
  - upstream's old working `keys.txt` is not shipped; users overwrite the
    placeholder `prod.keys` with their own dump (`keys.txt` is legacy fallback
    only);
  - `README.md`, `CHANGELOG.md`, `LICENSE` and `licenses/nso2elf-MIT.txt`
    remain in the GitHub repository and are not included in the release archive.

### Validation performed

- `python -m unittest discover -s tests -v`: 24/24 passed.
- Real-file tests (with a user-supplied `prod.keys` placed outside git):
  - `.nsp`: Dragon Quest Monsters update; Hollow Knight Silksong update;
  - `.nsz`: One Piece Pirate Warriors 4 (NCZ decompression path);
  - `.xci`: Tomodachi Life Living the Dream;
  - `.nup`: Mario Tennis Fever (base + update); Pokemon Pokopia (update);
  - repository example mains (`main1.0`, `main1.4`) and synthetic
    raw/LZ4/ZBIC fixtures (including mixed masks and empty segments).
- Packaged `main_en.exe` / `main_cn.exe`: `--self-test` passed and verified
  against the real `.nsp`, `.nsz`, `.xci` and `.nup` files above (exit 0).
- GUI launched successfully for both English and Chinese EXEs.

### Known limitations / not validated

- `.xcz` has no real sample tested (shares the XCI container and NCZ
  decompressor paths, which were tested separately).
- All real-game NSO samples tested were LZ4-compressed; retail ZBIC NSOs were
  validated with synthetic frames and the `zbic` library only.
- Saved uncompressed NSO0 files were verified by strict re-parsing/hash checks
  but not loaded on a retail Switch or emulator.
- `nsz` 5.0.0 has no published CRC32 checksum for `master_key_16` (Switch
  23.0.0+); such keys are loaded and derived with an `Unconfirmed` notice.
- Windows EXEs are unsigned; SmartScreen may warn.

### Credits / License

- Upstream: zzpong/Interactive-ASM-Cheats-Updater (GPL-3.0).
- ZBIC/LZ4 NSO and modern NSZ key work: Eiffel2018 fork and
  `Eiffel2018/nso2elf` (MIT notice in `licenses/nso2elf-MIT.txt`, adapted from
  HY-Leung/nso2elf).
- NUP v1 reader and UI refactor: AlexanderGatesDev fork.
- Third-party libraries: Keystone Engine, Capstone Engine, NSZ (nicoboss),
  zbic (kinnay), lz4, zstandard, cryptography.
