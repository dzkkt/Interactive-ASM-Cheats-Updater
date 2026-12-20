# Code Updater for Nintendo Switch

![DeviceTag](https://img.shields.io/badge/device-switch-red.svg)  ![LanguageTag](https://img.shields.io/badge/language-python3.9+-blue.svg) [![Compatibility tests](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/actions/workflows/compatibility.yml/badge.svg?branch=Active-Branch)](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/actions/workflows/compatibility.yml)  ![LicenseTag](https://img.shields.io/badge/license-GPL_3.0-orange.svg)

Unlocks your ability of updating ASM codes for Nintendo Switch.

> **Unofficial compatibility fork (`v1.1.4-compat.1`)** maintained by [dzkkt](https://github.com/dzkkt), based on [zzpong v1.1.4](https://github.com/zzpong/Interactive-ASM-Cheats-Updater).
> Windows EXE downloads and release notes: [GitHub Releases](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/releases). See [CHANGELOG.md](CHANGELOG.md) for the full change list. No working key values are distributed; the release archive includes a placeholder `prod.keys` to overwrite with your own dump.

![image](program_capture.png)

## Table of Contents
- [Functions](#functions)
- [Quick Start Guide](#quick-start-guide)
  	- [Pre-Requisites](#pre-requisites)
  	- [Downloading](#downloading)
  	- [Usage](#usage)
- [Building from Source](#building-from-source)
    - [Pre-Requisites For Build](#pre-requisites-for-build)
  	- [Usage For Build](#usage-for-build)
- [Trouble Shooting](#trouble-shooting)
- [Contribution](#contribution)
- [Credits](#credits)
- [License](#license)


## Functions

![image](program_icon.jpg)

Now supports:
- [x] Migrate codes to games from different distribution areas
- [x] Upgrade or degrade codes for all available game versions
- [x] XCZ/XCI/NSP/NSZ game packages auto extraction
- [x] NUP v1 game packages for Nintendo Switch and Switch 2, with base/update selection
- [x] ARM64/ARM32 codes update with automatic sorting
- [x] Recognize branch codes and modify their pointer
- [x] Update multiple code cave codes with precisely structures
- [x] Save modified .txt or .NSO file as you like

What's new:
- [x] Catchy tool title (which is very important)
- [x] Faster code feature localization algorithm
- [x] Support master/normal code cross branches
- [x] Support codes in .rodata
- [x] Customizable code type recognization
- [x] Detailed logs if error occurs

## Compatibility Updates (Unofficial)

This fork combines the NUP v1 loader from [AlexanderGatesDev/Interactive-ASM-Cheats-Updater](https://github.com/AlexanderGatesDev/Interactive-ASM-Cheats-Updater) with the NSO/key compatibility fixes from the [Eiffel2018 fork](https://github.com/Eiffel2018/Interactive-ASM-Cheats-Updater) and additional fixes:

- **Switch firmware 22.0.0+ ZBIC-compressed NSO files** are decoded in memory along with LZ4 and uncompressed segments (including mixed segments). The legacy `nsnsotool.exe` tool is no longer required.
- Only NSO header compression bits 0..2 mark compression; hash flags (bits 3..5), `ExecuteOnlyMemory` (bit 6) and `UseZbicCompression` (bit 7) are handled correctly.
- **Load verifies SHA-256 hashes strictly** for segments whose hash-check flags are set. If an externally edited NSO has stale hashes, the GUI asks whether to load it anyway (skipping hash verification for that file); accepting recalculates all hashes on save.
- **SaveNSO writes a separate, uncompressed NSO0** with all three hash-check flags enabled (`0x38`) and fresh SHA-256 digests (matching `nso2elf --recalc-hashes` and the original tool's validated output), preserving Build ID, segment RVAs, module name, BSS and `ExecuteOnlyMemory`. The input file is never modified.
- **NUP v1 archives** (unencrypted) are supported with base/update selection; a NUP can be loaded on both sides to choose different versions.
- **Key file handling**: the recommended location is **`prod.keys` in the application folder (next to the EXE)**. The lookup order is application-folder `prod.keys`, then `~/.switch/prod.keys` (optional fallback), then legacy `keys.txt`. Names are normalized (case, UTF-8 BOM, comments), and `nsz` 5.x is used for modern key generations. No working key values are bundled; the release archive includes only a non-functional placeholder `prod.keys` to overwrite.
  - Upstream v1.1.4 hardcoded the application-folder key filename as `keys.txt` and bundled an older `keys.txt` (master keys up to 13); users with a modern LockpickRCM `prod.keys` had to rename it to `keys.txt`. This fork standardizes on **`prod.keys`** in the application/EXE folder, removes working bundled keys from the repository and releases (the release archive contains only a placeholder `prod.keys`), and keeps `keys.txt` only as a legacy fallback. Do not rename or substitute `title.keys` as `prod.keys`.
- NSZ 5.x has no published checksum for the newest `master_key_16` (Switch 23.0.0+); the key is still loaded and derived, with an "Unconfirmed" notice in the log. Use a complete `prod.keys` dumped from your console.
- `main_en.exe` and `main_cn.exe` can be built from the same source with the Windows build script below.

### Validation Status (v1.1.4-compat.1)

- Automated tests: **24/24 passed** on Windows with Python 3.12.5 (`python -m unittest discover -s tests -v`); Windows CI runs the same tests, builds both EXEs and runs `--self-test`.
- Real-file validation performed during development (not part of CI; game files and keys are not distributed):
  - `.nsp`: Dragon Quest Monsters – The Withered World update, Hollow Knight Silksong update
  - `.nsz`: One Piece Pirate Warriors 4
  - `.xci`: Tomodachi Life: Living the Dream
  - `.nup`: Mario Tennis Fever (base + update), Pokemon Pokopia (update)
  - Repository example mains (`main1.0`, `main1.4`) and synthetic raw/LZ4/ZBIC/mixed fixtures
- Packaged `main_en.exe` and `main_cn.exe` were validated with `--self-test` and real-file `--verify`; both GUI builds launched successfully.
- **Not validated with real samples:** `.xcz` archives, retail ZBIC-compressed NSOs (ZBIC was validated with synthetic frames and the `zbic` library), loading saved NSO files on retail Switch hardware/emulators, and the inherited macOS build script. Windows EXEs are unsigned, so SmartScreen may warn.


## Quick Start Guide

If you need a Chinese version introduction, please refer [here](https://www.91tvg.com/thread-293794-1-1.html). 中文版请参考[此帖](https://www.91tvg.com/thread-293794-1-1.html)。

### Pre-Requisites

* Windows 10/11 (tested on Windows 11 with the supplied EXE builds); Windows 7 is not supported
* Apple Silicon macOS ([inherited native build script](#apple-silicon-macos), not independently validated for this release) and Linux (requires rebuilding from source)
* Built Windows apps do not require a separate Python environment.

### Downloading

Download the release archive **`Code.Updater.for.Nintendo.Switch.v1.1.4-compat.1.zip`** from the [Releases page](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/releases), extract it, and run `main_en.exe` (English) or `main_cn.exe` (Chinese) from the extracted folder. The archive contains only `main_en.exe`, `main_cn.exe` and a placeholder `prod.keys`; documentation and license notices are kept in this repository. The packaged EXEs do not require Python. Overwrite/replace the **non-functional placeholder `prod.keys`** next to the EXEs with your own `prod.keys` dump to use encrypted packages (`.nsp`/`.nsz`/`.xci`/`.xcz`), or place your own `prod.keys` next to the EXE / in `%USERPROFILE%\.switch\prod.keys` (optional fallback). Direct NSO files and `.nup` archives need no keys. The placeholder contains no key values and is not a working key file.

#### Why the archive has fewer files than upstream v1.1.4

The upstream folder ships `capstone.dll`, `keystone.dll`, `config.py`, `tools\nsnsotool.exe`, `keys.txt` and `log\` next to the EXEs. This fork's EXEs are self-contained PyInstaller onefile builds, so those separate files are unnecessary:

- `capstone.dll` and `keystone.dll` are bundled inside each EXE and extracted to a temporary `_MEI...` folder at runtime.
- `config.py` is embedded as bundled bytecode (an external `config.py` next to the EXE is not read; rebuild from source to change settings/messages).
- `nsnsotool.exe` is no longer used; NSO raw/LZ4/ZBIC decoding and uncompressed, hash-refreshed `SaveNSO` are handled in-process.
- `log\CodeUpdaterLog.log` is created automatically next to the EXE at runtime.
- `nsz`, `zbic`, `lz4`, `zstandard`, `cryptography` and `utilities/NszDecompressor` are bundled inside the EXEs.
- Upstream's old working `keys.txt` is not shipped; overwrite the placeholder `prod.keys` with your own dump (`keys.txt` is legacy fallback only).
- `README.md`, `CHANGELOG.md`, `LICENSE` and `licenses/nso2elf-MIT.txt` remain in this repository and are not in the release archive.

### Usage

#### Load main file or gamepackages, and then copy your cheat codes to "Input Old Codes"
Build ID of the old main file will be shown after loading. Please make sure it is the same with the old codes file name.
* **Old Main File**: dump from the game which old cheat runs on
* **New main File**: dump from the game which you want to update the old cheat to

For an unencrypted [NUP v1 archive](https://github.com/a55uka/nup/blob/meow/SPEC.md), use either **Load** button and choose the base game or update if more than one contains `exefs/main`. You can load the same archive on both sides and choose different versions. The picker shows the numeric content version; the build ID appears after loading. NUPs require no keys, and the updater reads only the archive index and the selected executable, without unpacking RomFS or changing the archive.

The selected `main` must be an NSO0 executable. LZ4 and ZBIC NSO segments are decompressed in memory without modifying the input. **SaveNSO** writes a separate, uncompressed NSO, not a modified NUP.

** Please unpack game packages and load main files manually if automatic dumping process failed to work.

#### Interactively updating the cheat codes
Logs window has everything you need when updating cheat codes.
* **Generate**: Generate one code or title
* **Skip**: Skip one code or title, especially for pointer cheats.
* **Undo**: Undo the last operation.
* **Restart**: Restart the whole process.
* **Wing Length**: Decide how many asm code lines are extracted as code features before and after the target address. Supported input type like array [left_side, right_side] and integer "single_input" are listed below:

|  Type  |  Left Side  |  Right Side  |  Support Single Input  |
| :------------------: | :------------------: | :------------------: | :------------------: |
| Normal ASM code | feature lines before ASM address | feature lines after ASM address | :heavy_check_mark: | 
| Branch to code cave | feature lines before bl address | feature lines after bl address | :heavy_check_mark: | 
| Branch with target address | wing length for bl address | wing length for bl target address | :x: | 

* **Regenerate**: Useful when logs window show "address not found". Please change wing length and regenerate until single hit, or maybe double.
* **Force ARM64**: Force the tool to disassemble codes as ARM64.

#### Save cheat codes with "SaveCHT" button


## Building from Source

### Pre-Requisites For Build
* 64-bit Python 3.9+ (Windows EXEs in this fork were built and tested with Python 3.12.5)
* Packages in requirements.txt
* [upx](https://github.com/upx/upx) (optional, for the Windows build)

### Apple Silicon macOS

Use native arm64 Python with Tk (tested with Python 3.13) and Xcode Command Line Tools. From the repository root:

```sh
bash scripts/build-macos-arm64.sh
open "dist/Interactive ASM Cheats Updater.app"
```

The script builds Keystone natively and bundles Python and Tk into the app. Rosetta and UPX are not needed. The macOS app stores logs under `~/Library/Application Support/Interactive ASM Cheats Updater/`. For encrypted packages only, put your own `prod.keys` in that application data folder or use `~/.switch/prod.keys`; `keys.txt` is only a legacy fallback. This macOS script is inherited from the AlexanderGatesDev fork and has not been independently validated for this release. No working key values are included in the bundle.

### Usage For Build

#### Windows (English and Chinese EXEs)

Use 64-bit Python 3.9+ (tested with Python 3.12.5) from the repository root.

Install dependencies:

```powershell
cd "Interactive ASM Cheats Updater"
python -m pip install -r requirements.txt
```

Build both EXEs from the repository root with the helper script:

```powershell
cd ..
powershell -ExecutionPolicy Bypass -File scripts/build-windows.ps1
```

Or build directly with PyInstaller from the `Interactive ASM Cheats Updater` folder:

```powershell
python -m PyInstaller --onefile --windowed --name main_en --icon xcw.ico `
    --collect-all keystone --collect-all zbic --collect-submodules nsz `
    --hidden-import utilities.NszDecompressor main_en.py
python -m PyInstaller --onefile --windowed --name main_cn --icon xcw.ico `
    --collect-all keystone --collect-all zbic --collect-submodules nsz `
    --hidden-import utilities.NszDecompressor main_cn.py
```

`--collect-all keystone` is required because PyInstaller's default analysis does not bundle `keystone.dll` from the keystone-engine wheel. UPX is optional; add `--upx-dir` to the PyInstaller command if you use it. The built EXEs are placed in `dist/`. Copy them anywhere; place your own `prod.keys` next to the EXE (recommended; `%USERPROFILE%\.switch\prod.keys` is an optional fallback) only if you need encrypted NSP/NSZ/XCI/XCZ extraction. NUP archives and direct NSO files do not need keys. No working key values are included in builds; the release archive adds a placeholder `prod.keys` for users to overwrite.

#### Run the project from source

From the `Interactive ASM Cheats Updater` folder:

```powershell
python main_en.py
# or: python main_cn.py
```

`python main_en.py --self-test=report.txt` runs a packaged-module smoke test without opening the GUI and writes its report to `report.txt`.


## Trouble Shooting
1. Why my new codes doesn't work?
  
    A: On most cases, they are pointer cheat codes that can be recognized from the logs window. Please update these cheats with [EdiZon SE](https://github.com/tomvita/EdiZon-SE) or [SE tools](https://gbatemp.net/threads/se-tools-all-your-game-memory-hacking-needs-in-one-package.575131/).

2. Why my new codes break the game?

    A: Game developer will make a huge change for some specific version of games, like adding new function or improving code efficiency. In these cases, the ASM cheat codes need to be refind. 

3. Why this application repeating same title over and over again?

    A: This can happen when Capstone fails to recognize the byte patterns. Check that the selected executable and build ID match your cheats. If the problem persists, [create an issue](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/issues/new).

4. What does "main file" stand for?

    A: "main file" is the executable game file dumped from NSP or XCI, which is located in the exefs folder. It can be dumped automatically with the latest version.

5. What does "wing length" stand for?

    A: "wing length" represents the number of code lines before and after the target area. Here is the diagram for a better view:
    
    ![image](wing_length.png)

6. What code cave remake brings between version 0.3 and 0.4?

    A: In the new version, the code cave structure strictly follows the one from the original cheat code instead of previous "relocate every code cave automatically". Therefore, code caves in cheat codes like [EXP 2X]/[EXP 4X]/[EXP 8X] will only demand identical addresses and nothing more.

7. I have fully run the program and never see any warning, but still no luck. Why?

    A: In most cases, the "master code" which has a title within "{}" takes the responsibility. Some code creater prefer use them as "default function that should run with the game start". These codes and some non "master code" titled like "recovery code" always have links with other ASM codes like "BL #0xADDR". Please add these code contents to other parts of the cheat codes that don't work properly and run the program again.


## Contributing

Feel free to dive in! For this fork, [open an issue](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/issues/new) or [submit PRs](https://github.com/dzkkt/Interactive-ASM-Cheats-Updater/pulls). The original upstream project is [zzpong/Interactive-ASM-Cheats-Updater](https://github.com/zzpong/Interactive-ASM-Cheats-Updater).

Thank you to the upstream contributors:

<a href="https://github.com/zzpong/Interactive-ASM-Cheats-Updater/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=zzpong/Interactive-ASM-Cheats-Updater" />
</a>

Additional compatibility work in this fork builds on [Eiffel2018/Interactive-ASM-Cheats-Updater](https://github.com/Eiffel2018/Interactive-ASM-Cheats-Updater) (ZBIC/LZ4 NSO, NSZ 5 keys, nso2elf) and [AlexanderGatesDev/Interactive-ASM-Cheats-Updater](https://github.com/AlexanderGatesDev/Interactive-ASM-Cheats-Updater) (NUP v1 loader, UI improvements).

## Credits

**Interactive ASM Cheats Updater** is based on

a.) [Keystone Engine](https://github.com/keystone-engine/keystone) and [Capstone Engine](https://github.com/capstone-engine/capstone): Without their brilliant work, Interactive ASM Cheats Updater will never be born.

b.) [nsnsotool](https://github.com/0CBH0/nsnsotool): This tiny program helps a lot on transforming nso files, made by 0CBH0.

c.) [nsz](https://github.com/nicoboss/nsz): Light my day, created by nicoboss.

d.) getMain: main file extraction for IDA Pro by [Eiffel2018](https://gbatemp.net/members/eiffel2018.536592/).

e.) python AES128 implementation: written by SciresM.

**Also thanks to:**

[Eiffel2018](https://gbatemp.net/members/eiffel2018.536592/), [donghui2199](https://github.com/FantasyDH), [怪盗B](https://www.91tvg.com/space-uid-2230670.html), [Geminize](https://www.91tvg.com/space-uid-2337434.html), [Konia1234](https://www.91tvg.com/space-uid-2300061.html) and [lulu](https://www.91tvg.com/space-uid-2776736.html) for their testing.

All cheat makers that sparing no effort in creating and updating cheat codes, you ARE the true heros!

All the helpers for bringing this project to life!

## License

This project is licensed under GNU General Public License v3.0.
<a href="https://www.gnu.org/licenses/gpl-3.0.en.html"><image src="http://www.gnu.org/graphics/gplv3-127x51.png" align="right"></a>

Refer the [LICENSE](LICENSE) file for more details.
