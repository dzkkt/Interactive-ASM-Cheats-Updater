# Interactive ASM Cheats Updater — รุ่นปรับปรุงรองรับไฟล์รุ่นใหม่ (Unofficial v1.1.4-compat.1)

โปรเจกต์นี้สร้างใหม่จาก `zzpong/Interactive-ASM-Cheats-Updater` v1.1.4 โดยรวมงานปรับปรุงจาก
`Eiffel2018/Interactive-ASM-Cheats-Updater` และ `AlexanderGatesDev/Interactive-ASM-Cheats-Updater`
พร้อมแก้ไขเพิ่มเติมจากการตรวจ source code, library และ binary ด้วยตัวเอง

- **Repo:** https://github.com/dzkkst/Interactive-ASM-Cheats-Updater
- **ดาวน์โหลด EXE / Release notes:** https://github.com/dzkkst/Interactive-ASM-Cheats-Updater/releases
- **รายละเอียดการเปลี่ยนแปลงทั้งหมด:** ดู `CHANGELOG.md` (สำเนาใน `dist\CHANGELOG.md` เมื่อ build)

## สิ่งที่รองรับ/แก้ไข

- **NSO0 ของ Switch firmware 22.0.0+ (ZBIC compression, header flag bit 7)**
  - ถอดรหัส segment แบบ raw / LZ4 / ZBIC ได้ในหน่วยความจำ รวมถึงไฟล์ที่แต่ละ segment ใช้วิธีต่างกัน (mixed)
  - รองรับ `ExecuteOnlyMemory` (bit 6) และ hash flags (bit 3..5) โดยไม่ตีความว่าเป็น compression
  - ตรวจ SHA-256 ของ segment ตาม hash flags และคำนวณ hash ใหม่เมื่อบันทึก
  - ไม่ต้องใช้ `nsnsotool.exe` เดิมของ upstream (ซึ่งรองรับแค่ LZ4 และ reject flags ใหม่)
  - รองรับ segment ว่าง (เช่น `.data` size 0) และจำกัดขนาดไฟล์/memory อย่างปลอดภัย
- **NUP v1 (unencrypted)** รองรับการเลือก base/update ผ่านหน้า dialog และอ่าน `exefs/main` ได้โดยไม่ต้องใช้คีย์
- **แพ็กเกจ `.nsp`, `.nsz`, `.xci`, `.xcz`** ใช้ `nsz` 5.0.0 ในการ unpack/decompress
  - เลือกไฟล์คีย์จาก `prod.keys` ในโฟลเดอร์แอป → `%USERPROFILE%\.switch\prod.keys` → `keys.txt` เดิม (fallback)
  - normalize ชื่อคีย์ (ตัวพิมพ์เล็ก/ใหญ่, UTF-8 BOM, comments) และตรวจ duplicate ที่ขัดแย้งกัน
  - ตรวจสอบ extension แบบไม่สนตัวพิมพ์เล็ก/ใหญ่, หา `.tik` แบบ recursive (แก้ปัญหา XCI ที่ ticket อยู่ใน `secure`)
  - หลีกเลี่ยงปัญหา `sys.stdout is None` ของ NSZ ใน windowed EXE และปัญหา NSZ อ่าน command-line arguments ของแอป
- **การตรวจ SHA-256 ตอนโหลด**
  - ตรวจ hash แบบ strict สำหรับ segment ที่เปิด hash-check flag ไว้ (ค่าเริ่มต้น) เพื่อจับไฟล์เสีย/decode ผิด
  - ถ้าไฟล์ NSO ถูกแก้จากเครื่องมือภายนอกจน hash ใน header เดิม (stale) โปรแกรมจะถามยืนยันก่อน:
    - เลือก No → ยกเลิกการโหลด
    - เลือก Yes → โหลดต่อโดยข้ามการตรวจ hash ของไฟล์นั้น และจะคำนวณ hash ใหม่ทั้งหมดตอน `SaveNSO`
- **`SaveNSO`** เขียนเป็นไฟล์ NSO0 แบบ **uncompressed** แยกต่างหาก
  - ไม่แก้ไฟล์ input เดิม
  - คง Build ID, segment RVAs, module name, BSS และ `ExecuteOnlyMemory`
  - **เปิด hash-check flags ทั้ง 3 segment (`0x38`) และคำนวณ SHA-256 ใหม่ทั้งหมด** (เหมือน `nso2elf --recalc-hashes`
    และผลลัพธ์ของ `nsnsotool` ต้นฉบับ) เพื่อให้ loader/LayeredFS ตรวจ hash ผ่านแน่นอน
  - ไฟล์มีขนาดใหญ่กว่าแบบ compressed แต่เป็น NSO0 ที่ valid ตามรูปแบบ (สอดคล้องกับแนวทางของทั้ง Eiffel และ Alexander;
    ต้นทางเดิมใช้ `nsnsotool` recompress เป็น LZ4 ซึ่งไม่รองรับ ZBIC)
- **Library ที่ปรับปรุง**
  - `nsz>=5.0.0,<6` (จากเดิม `>=4.2.1`) รองรับคีย์/master key รุ่นใหม่และแก้ปัญหา decompression ของ NCZ/XCZ
  - เพิ่ม `zbic==1.0.1.post1` สำหรับ ZBIC
  - เพิ่ม `lz4>=4.3,<5` และ `zstandard>=0.22` (ใช้ decode/encode เร็วและรองรับ NUP zstd)
  - ปรับ `cryptography` เป็น `>=51.0.1,<52` (ทดสอบแล้วกับโค้ด AES ECB เดิม)
  - ลบ `chardet` ที่ไม่มีการใช้งานแล้ว
- **EXE**: build ได้ทั้ง `main_en.exe` และ `main_cn.exe` (PyInstaller onefile windowed) รวม DLL ของ
  `keystone`, `zbic`, `capstone`, `nsz` และ module ที่ต้องใช้ทั้งหมด

## วิธีวางไฟล์คีย์ `prod.keys`

**มาตรฐานของรุ่นนี้คือใช้ไฟล์ชื่อ `prod.keys` เท่านั้น** — ไม่มีไฟล์คีย์ฝังมาในโปรเจกต์หรือใน EXE (`prod.keys` / `keys.txt` อยู่ใน `.gitignore` และไม่มีใน release assets)

**ตำแหน่งที่แนะนำคือโฟลเดอร์เดียวกับ EXE** เช่น `dist\prod.keys` (หรือโฟลเดอร์ release ที่คุณย้าย EXE ไป)
- ถ้ารันจาก source: `Interactive ASM Cheats Updater\prod.keys`
- โปรแกรมจะค้นหาตามลำดับ: โฟลเดอร์เดียวกับ EXE → `%USERPROFILE%\.switch\prod.keys` → `keys.txt` (legacy)
- `%USERPROFILE%\.switch\prod.keys` (เช่น `C:\Users\DarkEagle\.switch\prod.keys`) เป็น **ทางเลือกสำรอง** ที่รองรับไว้ตามธรรมเนียมเดิมของ upstream/emulator — **ไม่จำเป็นต้องวาง** ถ้ามี `prod.keys` ข้าง EXE แล้ว โปรแกรมจะใช้ไฟล์ข้าง EXE ก่อน

> `keys.txt` ในโฟลเดอร์แอปยังรองรับเป็น **legacy fallback** เพื่อความเข้ากันได้กับผู้ใช้เวอร์ชันเดิมเท่านั้น ไม่แนะนำและไม่ต้องใช้หากมี `prod.keys`

### ทำไมต้นฉบับใช้ `keys.txt` แต่รุ่นนี้ใช้ `prod.keys`

- โค้ด upstream v1.1.4 ค้นหา `keys.txt` ในโฟลเดอร์แอปเป็นชื่อแรก และแจก `keys.txt` รุ่นเก่า (master key ถึง 13) ติดมากับ release; ถ้าผู้ใช้มี `prod.keys` จาก LockpickRCM ต้องเปลี่ยนชื่อเป็น `keys.txt` เอง (ยืนยันได้จาก issue #16 ของ upstream)
- `prod.keys` เป็นชื่อมาตรฐานที่เครื่องมือ dump รุ่นใหม่ใช้; รุ่นนี้จึงเลือก `prod.keys` ในโฟลเดอร์แอป/EXE เป็นชื่อหลัก และ **ไม่แจกไฟล์คีย์ใด ๆ ใน repo หรือ release**
- ห้ามใช้ `title.keys` แทน `prod.keys` — `title.keys` มีเฉพาะ title keys ไม่มีคีย์พื้นฐานสำหรับ derive/ถอดแพ็กเกจ และจะทำให้ขึ้น error ว่าขาดคีย์
- ผู้ใช้เวอร์ชันเดิมที่ยังมี `keys.txt` ใช้ต่อได้ผ่าน fallback แต่แนะนำให้เปลี่ยนมาเป็น `prod.keys` ที่ dump จากเครื่องให้ครบรุ่น firmware

หมายเหตุสำหรับคีย์รุ่นใหม่:
- สำหรับ firmware 22.x/23.x ควรใช้ `prod.keys` ที่ได้จากเครื่องที่มีคีย์ครบ เช่น `master_key_15`/`master_key_16`,
  `titlekek_15`/`titlekek_16`, `key_area_key_*_15`/`key_area_key_*_16`
- `nsz` 5.0.0 (รุ่นล่าสุด ณ ตอนนี้) ยังไม่มี CRC32 checksum ที่ประกาศไว้สำหรับ `master_key_16` (firmware 23.0.0+)
  โปรแกรมจะโหลดและ derive คีย์ต่อได้ แต่จะแสดงข้อความ `Unconfirmed: crc32(master_key_16) = ...` ใน log
  (ไม่ใช่ error; เป็นการแจ้งว่า NSZ ไม่สามารถตรวจความถูกต้องของคีย์นี้ได้)
- NSO เดี่ยวและ NUP ไม่ต้องใช้คีย์

### หากขึ้นข้อความ `NSZ could not validate the selected keys file`

ข้อความนี้หมายถึงไฟล์คีย์ที่เลือกใช้ไม่ผ่านการตรวจของ NSZ (ไม่ใช่ปัญหา NSO/ZBIC) รุ่นนี้จะระบุสาเหตุต่อท้ายให้ด้วย เช่น
`missing required keys: ...` (ไฟล์คีย์ขาดคีย์พื้นฐานที่ต้องใช้ derive เช่น `aes_kek_generation_source`,
`titlekek_source`) หรือ `incorrect key value/checksum: master_key_XX` (ค่าคีย์ไม่ตรงกับ checksum ที่ NSZ รู้จัก)
ให้ใช้ `prod.keys` ที่ dump จากเครื่องแบบครบถ้วน (ไม่ใช่ `title.keys` หรือไฟล์บางส่วน) และตรวจว่าวางไว้ในตำแหน่งที่ถูกต้อง

## การใช้งาน

- เปิด `dist\main_en.exe` (อังกฤษ) หรือ `dist\main_cn.exe` (จีน)
- โหลด Old Main / New Main:
  - ไฟล์ `main` (NSO0) เดี่ยว — รองรับ raw/LZ4/ZBIC
  - แพ็กเกจ `.nsp` / `.nsz` / `.xci` / `.xcz` — ต้องมีคีย์
  - ไฟล์ `.nup` — เลือก base/update ได้จาก dialog
- กด `SaveNSO` เพื่อบันทึก NSO0 แบบ uncompressed ที่แก้ไข cheat แล้ว (คนละไฟล์กับ input)

### Smoke test ของ EXE (ไม่เปิด GUI)

```powershell
.\dist\main_en.exe --self-test=report_en.txt
.\dist\main_cn.exe --self-test=report_th.txt
```

จะทดสอบ bundled modules (zbic/lz4/zstandard/nsz/keystone/capstone), NSO raw/LZ4/ZBIC, NUP + ZBIC main,
การโหลดคีย์ `master_key_16` ในโหมด windowed และ (ถ้ามี) `prod.keys` ในโฟลเดอร์แอป แล้วเขียนผลลงไฟล์ report

สามารถแนบ `--verify=<path>` เพื่อทดสอบไฟล์ NSO / `.nsp` / `.nsz` / `.xci` / `.xcz` / `.nup` จริงผ่าน EXE ได้ด้วย เช่น

```powershell
.\dist\main_en.exe --self-test=report.txt --verify="D:\path\to\game.nup" --verify="D:\path\to\update.nsp"
```

(สำหรับ `.nsp/.nsz/.xci/.xcz` ตัวโปรแกรมจะแตกไฟล์ชั่วคราวไว้ข้างไฟล์นั้นเหมือนการใช้งานปกติ; `.nup` และ NSO อ่านแบบไม่แก้ไฟล์)

## Build จาก source (Windows)

ต้องใช้ Python 3.9+ (64-bit; รุ่นนี้ build และทดสอบด้วย Python 3.12.5) และ PyInstaller:

```powershell
cd "Interactive ASM Cheats Updater"
python -m pip install -r requirements.txt
cd ..
powershell -ExecutionPolicy Bypass -File scripts/build-windows.ps1
```

หรือ build ตรงด้วย PyInstaller:

```powershell
cd "Interactive ASM Cheats Updater"
python -m PyInstaller --onefile --windowed --name main_en --icon xcw.ico `
    --collect-all keystone --collect-all zbic --collect-submodules nsz `
    --hidden-import utilities.NszDecompressor main_en.py
python -m PyInstaller --onefile --windowed --name main_cn --icon xcw.ico `
    --collect-all keystone --collect-all zbic --collect-submodules nsz `
    --hidden-import utilities.NszDecompressor main_cn.py
```

> ต้องมี `--collect-all keystone` เพราะตัว hook ของ PyInstaller ไม่ได้รวม `keystone.dll`;
> ถ้าไม่ใส่ EXE จะเปิดแล้ว error `fail to load the dynamic library`
> และต้องมี `utilities.NszDecompressor` (script นี้ระบุ `--hidden-import` ไว้แล้ว) สำหรับ decompress ไฟล์ `.nsz/.xcz`

## Run tests

```powershell
python -m pip install -r "Interactive ASM Cheats Updater\requirements.txt" -r requirements-dev.txt
python -m unittest discover -s tests -v
```

ชุดทดสอบครอบคลุม NSO raw/LZ4/ZBIC ทุก mask, การโหลด/แก้ไข/บันทึก/โหลดซ้ำ, การไม่แก้ไฟล์ input,
NSO ที่มี segment ว่าง, NUP v1 (raw/zstd main + ZBIC main + base/update picker), การเลือกไฟล์คีย์,
`master_key_16` ในโหมด windowed, การหาไฟล์ `.tik` แบบ recursive และ example main ของ repo

## Credits / License

- ต้นทาง: [zzpong/Interactive-ASM-Cheats-Updater](https://github.com/zzpong/Interactive-ASM-Cheats-Updater) (GPL-3.0)
- แนวทาง ZBIC/LZ4 NSO + modern NSZ keys: [Eiffel2018/Interactive-ASM-Cheats-Updater](https://github.com/Eiffel2018/Interactive-ASM-Cheats-Updater)
  และ [nso2elf](https://github.com/Eiffel2018/nso2elf) (MIT notice อยู่ใน `licenses/nso2elf-MIT.txt`)
- แนวทาง NUP v1 loader + UI: [AlexanderGatesDev/Interactive-ASM-Cheats-Updater](https://github.com/AlexanderGatesDev/Interactive-ASM-Cheats-Updater)
- Libraries: Keystone, Capstone, NSZ, zbic (kinnay/zbic), lz4, zstandard, cryptography
- โปรเจกต์นี้อยู่ภายใต้ GPL-3.0 เช่นเดียวกับต้นทาง; โค้ด decode NSO จาก nso2elf อยู่ภายใต้ MIT notice ที่แนบไว้
