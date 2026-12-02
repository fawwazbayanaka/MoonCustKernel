# CustomKernel — Redmi 13 (moon)

Build kernel lewat GitHub Actions (repo private `fawwazbayanaka/MoonCustKernel`).

## Fakta device (dari stock `boot.img`)
- Kernel: `Linux 6.6.118-android15-8-ge56cf6b09cca-ab15511674-4k`
- **GKI** Android 15 / 6.6, KMI `6.6-android15-8`, halaman 4K
- `boot.img` = kernel GKI saja (header v4, ramdisk 0); ramdisk ada di `init_boot`
- `vendor_boot.img` = DTB + modul vendor
- Root sekarang SukiSU mode LKM (di atas kernel stock)
- Verity/verification sudah OFF, slot `a`

## Kenapa GKI, bukan source Xiaomi
- `MiCode/Xiaomi_Kernel_OpenSource` branch `moon-u-oss` = Linux **5.10.198** (Android 14)
- Tidak cocok dengan kernel device (6.6 GKI Android 15/16)
- Jadi basis build: AOSP `kernel/common` branch `android15-6.6` (manifest `common-android15-6.6`)

## Alur build (`.github/workflows/build-kernel.yml`)
1. runner `ubuntu-22.04`, disk dibersihkan dulu (`free-disk-space`)
2. `repo init/sync` manifest kernel `common-android15-6.6`
3. `tools/bazel run //common:kernel_aarch64_dist -- --destdir=dist`
4. `scripts/repack_boot.py` → ganti kernel di header stock (`stock/boot_header.bin`, 4 KB
   halaman pertama boot.img) lalu pad ke 64 MiB → `dist/boot.img`
5. upload artifact: `Image`, `Image.gz`, `Image.lz4`, `boot.img`, `System.map`, `SHA256SUMS.txt`

Trigger: tab **Actions → Build kernel (moon / GKI 6.6) → Run workflow**
(input `config` mis. `fast`, `lto` default `thin`).

## Catatan
- `stock/boot_header.bin` = 4096 byte pertama `boot.img` stock, dipakai supaya
  `os_version`, `cmdline`, `header_version`, page size identik dengan stock.
- `repack_boot.py` meng-gzip `Image` (mtime 0) dan mengisi `kernel_size` di header.
- Menu build pertama hanya kernel GKI murni (belum ada patch KSU / governor).
  SukiSU tetap jalan sebagai LKM, jadi tidak wajib build ulang.

## Flash & rollback
```powershell
adb reboot bootloader
fastboot flash boot boot.img
fastboot reboot
```
Rollback: `fastboot flash boot <stock boot.img>` dari
`ModRom/input/moon_global_images_OS3.0.304.0.WNTMIXM_.../images/boot.img`.

Risiko: kalau KMI tidak cocok, vendor module gagal load → bootloop. Selalu siap
`fastboot flash boot` stock.

## Batasan
- Actions private repo: kuota menit gratis 2.000/menit per bulan (Linux 1x).
  Satu build ±1–2 jam.
- Disk runner setelah cleanup ±45 GB; source + bazel output ±25–35 GB.
