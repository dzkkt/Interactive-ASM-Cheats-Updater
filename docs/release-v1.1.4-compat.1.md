> **Unofficial fork** maintained by [dzkkt](https://github.com/dzkkt), based on [zzpong/Interactive-ASM-Cheats-Updater](https://github.com/zzpong/Interactive-ASM-Cheats-Updater) v1.1.4 (GPL-3.0). This is not an official zzpong release. No working key values are included in this release; the archive contains only a placeholder `prod.keys` to overwrite with your own dump.

## Downloads

| Asset | SHA-256 |
|---|---|
| `Code.Updater.for.Nintendo.Switch.v1.1.4-compat.1.zip` | `0256e261c1c56305ab4fe1f03cd4ca3b102418c18bd78e5de16501c260dba4b4` |

Extract the archive and run `main_en.exe` (English UI) or `main_cn.exe` (Chinese UI) on 64-bit Windows. The archive contains only the `Code Updater for Nintendo Switch v1.1.4-compat.1/` folder with `main_en.exe`, `main_cn.exe` and the placeholder `prod.keys`; documentation and license notices remain in the repository. The EXEs are self-contained and do not require Python. They are unsigned, so Windows SmartScreen may show a warning. **The included `prod.keys` contains no key values and is not a working key file — overwrite it with your own dump for encrypted packages.**

## Key file (not included)

Overwrite/replace the **placeholder `prod.keys` included in the archive** (same folder as the EXE) with your own `prod.keys` dumped from your console. An optional fallback is `%USERPROFILE%\.switch\prod.keys`; the legacy filename `keys.txt` in the application folder is still accepted only as a fallback. Do **not** substitute `title.keys`. No working keys are included in the repository, EXEs or release assets; the only key-named file is the non-functional placeholder template.

The upstream application hardcoded the app-folder key name as `keys.txt` and bundled an older working `keys.txt` (master keys up to 13). This fork standardizes on `prod.keys`, removes working bundled keys from the repository and releases, and ships only a placeholder `prod.keys` for users to overwrite.

## Release archive contents vs upstream v1.1.4

The upstream v1.1.4 folder ships `capstone.dll`, `keystone.dll`, `config.py`, `tools\nsnsotool.exe`, `keys.txt` and `log\` next to the EXEs. This fork's release archive contains only the folder `Code Updater for Nintendo Switch v1.1.4-compat.1/` with `main_en.exe`, `main_cn.exe` and the non-functional placeholder `prod.keys`, because both EXEs are self-contained PyInstaller **onefile** builds:

- `capstone.dll` and `keystone.dll` are bundled inside each EXE (extracted automatically to a temporary `_MEI...` directory at runtime); no external DLL files are needed.
- `config.py` is embedded as bundled bytecode. Editing or placing an external `config.py` next to the EXE has no effect; change settings/messages in the source and rebuild.
- `nsnsotool.exe` is no longer used: NSO raw/LZ4/ZBIC decoding and the uncompressed, hash-refreshed `SaveNSO` output are handled in-process.
- `log\CodeUpdaterLog.log` is created automatically next to the EXE at runtime.
- `nsz`, `zbic`, `lz4`, `zstandard`, `cryptography` and `utilities/NszDecompressor` are bundled inside the EXEs.
- Upstream's old working `keys.txt` is not shipped. Overwrite the placeholder `prod.keys` with your own dump (`keys.txt` is accepted only as a legacy fallback).
- `README.md`, `CHANGELOG.md`, `LICENSE` and `licenses/nso2elf-MIT.txt` remain in the GitHub repository and are not included in the release archive.

## What's changed in this version

### NSO0 decoding (Switch firmware 22.0.0+ / ZBIC)
- In-memory decoding of raw, LZ4 and ZBIC-compressed NSO0 segments, including mixed compressed/uncompressed segments and zero-size segments.
- Correct flag handling: only bits 0..2 mean compression; `ExecuteOnlyMemory` (bit 6), `UseZbicCompression` (bit 7) and hash-check bits 3..5 are handled separately.
- Bounded input/decoded sizes, segment overlap/bounds validation, fast `lz4.block` path with pure-Python fallback, `zbic==1.0.1.post1` for ZBIC.
- Legacy `nsnsotool.exe` is no longer required.

### NSO SHA-256 policy and SaveNSO
- Loading verifies SHA-256 strictly for hash-flagged segments by default.
- If an externally edited NSO has stale header hashes, the GUI asks for confirmation before loading; accepting skips verification for that file and recalculates all hashes on save.
- `SaveNSO` writes a separate **uncompressed NSO0** with all three hash-check flags enabled (`0x38`) and fresh SHA-256 digests, preserving Build ID, segment RVAs, module name, BSS and `ExecuteOnlyMemory`. The input file is never modified. Output matches `nso2elf --recalc-hashes` / the original tool's validated hash guarantees.

### NUP v1 archives
- Reads unencrypted NUP v1 archives (`NUP\x01`) with raw or zstd `exefs/main`.
- Validates superblock, TOC SHA-256, bounds and per-file SHA-256.
- Base/update selection dialog; ignores addons/DLC, requires no keys, reads only the selected executable and never modifies the NUP.

### Keys, NSZ 5 and package extraction
- `nsz>=5.0.0,<6`; key lookup order: application-folder `prod.keys` -> `~/.switch/prod.keys` -> legacy `keys.txt`.
- Normalized key names (case, UTF-8 BOM, comments, conflicting duplicates); clear diagnostics naming missing/invalid key names (never key values); NSZ stdout captured safely for windowed EXEs (`sys.stdout=None`).
- Lazy NSZ imports with sanitized `sys.argv` so NSZ's import-time parser does not consume app arguments.
- Fixed XCI ticket lookup (recursive, case-insensitive), suffix-case handling for package factory, `.nca` path handling, and error/stdout restoration.
- **Packaging fix:** `utilities.NszDecompressor` is now bundled in the frozen EXEs (`--hidden-import utilities.NszDecompressor` + self-test check), fixing `ModuleNotFoundError` on `.nsz`/`.xcz` extraction.
- Keystone DLL is bundled via `--collect-all keystone`; `zbic` and NSZ submodules are collected as well.

### UI, build and dependencies
- Lazy `GamePackage` initialization (app starts without keys), temporary icon extraction, SaveNSO cancel/error handling, error dialogs.
- `main_en.py` / `main_cn.py` entry points, `scripts/build-windows.ps1`, package self-test `--self-test=<report>` and `--verify=<path>`.
- Dependencies: `nsz>=5.0.0,<6`, `zbic==1.0.1.post1`, `lz4>=4.3,<5`, `zstandard>=0.22`, `cryptography>=51.0.1,<52`; removed unused `chardet`.
- Removed upstream's bundled `keys.txt` from the repository; `.gitignore` excludes `prod.keys`, `keys.txt`, `*.keys`, `dist/`, `build/`.

## Validation performed

- Unit tests: **24/24 passed** on Windows with Python 3.12.5.
- Real-file validation during development (real files/keys are not distributed):
  - `.nsp`: Dragon Quest Monsters – The Withered World update; Hollow Knight Silksong update
  - `.nsz`: One Piece Pirate Warriors 4
  - `.xci`: Tomodachi Life: Living the Dream
  - `.nup`: Mario Tennis Fever (base + update); Pokemon Pokopia (update)
  - Repository example mains (`main1.0`, `main1.4`) and synthetic raw/LZ4/ZBIC/mixed fixtures
- Packaged `main_en.exe` and `main_cn.exe`: `--self-test` passed; real-file `--verify` passed for the `.nsp`, `.nsz`, `.xci` and `.nup` files above (exit 0). Both GUI builds launched successfully.
- GitHub Actions (`compatibility.yml`): Windows Python 3.12 tests, EXE build and packaged `--self-test` smoke test (synthetic only; no keys or game files).

## Known limitations / not validated

- No real `.xcz` sample was available for testing (shares the XCI container and NCZ decompressor paths validated separately).
- All real-game NSO samples tested were LZ4-compressed; retail ZBIC NSOs were not available and were validated with synthetic frames and the `zbic` library only.
- Saved uncompressed NSO0 output was verified with strict re-parsing and SHA-256 checks, but was not loaded on retail Switch hardware or an emulator.
- `nsz` 5.0.0 has no published CRC32 checksum for `master_key_16` (Switch 23.0.0+); the key is loaded and derived with an `Unconfirmed` notice in the log.
- The inherited Apple Silicon macOS build script was not independently validated for this release.

## Credits / License

- Upstream: [zzpong/Interactive-ASM-Cheats-Updater](https://github.com/zzpong/Interactive-ASM-Cheats-Updater) (GPL-3.0).
- ZBIC/LZ4 NSO and modern NSZ key work: [Eiffel2018/Interactive-ASM-Cheats-Updater](https://github.com/Eiffel2018/Interactive-ASM-Cheats-Updater) and [Eiffel2018/nso2elf](https://github.com/Eiffel2018/nso2elf) (MIT notice in `licenses/nso2elf-MIT.txt`, adapted from HY-Leung/nso2elf).
- NUP v1 reader and UI refactor: [AlexanderGatesDev/Interactive-ASM-Cheats-Updater](https://github.com/AlexanderGatesDev/Interactive-ASM-Cheats-Updater).
- Libraries: Keystone Engine, Capstone Engine, NSZ (nicoboss), zbic (kinnay), lz4, zstandard, cryptography.
