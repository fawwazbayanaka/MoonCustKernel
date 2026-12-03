# CustomKernel — Redmi 13 (moon)

Build kernel lewat GitHub Actions (repo public `fawwazbayanaka/MoonCustKernel`).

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
3. `tools/bazel build //common:kernel_aarch64 --lto=none --jobs=3`
4. ambil `Image` dari `bazel-bin`, `scripts/repack_boot.py` → ganti kernel di header
   stock (`stock/boot_header.bin`, 4 KB halaman pertama boot.img) lalu pad ke 64 MiB
   → `dist/boot.img`
5. upload artifact: `Image`, `Image.gz`, `boot.img`, `SHA256SUMS.txt`

Trigger: tab **Actions → Build kernel (moon / GKI 6.6) → Run workflow**
(input `config` mis. `fast`, `lto` default `none`, `jobs` default `3`).

Setiap build yang **sukses** otomatis dibuat GitHub Release:
tag `kernel-<run_number>`, asset `boot.img`, `Image`, `Image.gz`, `SHA256SUMS.txt`.
Rilis: https://github.com/fawwazbayanaka/MoonCustKernel/releases

## Catatan
- `stock/boot_header.bin` = 4096 byte pertama `boot.img` stock, dipakai supaya
  `os_version`, `cmdline`, `header_version`, page size identik dengan stock.
- `repack_boot.py` meng-gzip `Image` (mtime 0) dan mengisi `kernel_size` di header.
- Menu build pertama hanya kernel GKI murni (belum ada patch KSU / governor).
  SukiSU tetap jalan sebagai LKM, jadi tidak wajib build ulang.

## Hasil build pertama (run #5, sukses)
- Kernel: `Linux 6.6.144-android15-8-maybe-dirty-4k`, KMI `6.6-android15-8` (sama dengan stock 6.6.118)
- `Image` 37.001.728 B / `Image.gz` 14.737.073 B
- `boot.img` 67.108.864 B, header identik stock kecuali `kernel_size`, kernel gzip di offset 4096
- SHA256 `boot.img`: `398fea6b51e7dce86612576279eaab1ff6971eed82b62f55722a9aadd3a7d44f`
- Cek lokal: `python scripts/check_boot.py out/moon-kernel-5/boot.img stock/boot_header.bin`

Catatan: suffix `maybe-dirty` muncul karena pohon source hasil `repo sync` tidak bersih
saat build; tidak mempengaruhi fungsi.

## Hasil build kedua (run #8, sukses) — rfkill builtin
- Kernel: `6.6.144-android15-8-maybe-dirty-4k`
- `Image` 37.067.264 B / `Image.gz` 14.753.860 B / `boot.img` 67.108.864 B
- SHA256 `boot.img`: `c925694d7145370e68ed3fb802f03b486d2237a5a0a5255d337dbfa6077503ac`
- Cek lokal: `python scripts/check_boot.py out/moon-kernel-8/moon-kernel-8/boot.img stock/boot_header.bin` → OK

Perubahan dari run #5:
- `CONFIG_RFKILL=y` (builtin). Di run #5 `rfkill=m`, dan modul `rfkill.ko` dari
  `/system_dlkm` gagal dimuat (`EPERM`), sehingga `cfg80211.ko` gagal resolve
  `rfkill_*` → `mac80211`/`wlan_drv_gen4m` tidak load → WiFi mati.
- `net/rfkill/rfkill.ko` dihapus dari `common/modules.bzl`; kalau tidak, Kleaf
  gagal di `modules_install` karena file `.ko` itu tidak lagi diproduksi.
- Build target `//common:kernel_aarch64` langsung (bukan `_dist`) supaya tidak
  terikat daftar modul paket GKI.

Catatan: WiFi tetap belum jalan di #8 karena `libarc4.ko` dari `system_dlkm`
ditolak `CONFIG_MODULE_SIG_PROTECT` (`exports protected symbol arc4_crypt`).

## Hasil build #14 (sukses) — WiFi fix + tuning aman
- Release: https://github.com/fawwazbayanaka/MoonCustKernel/releases/tag/kernel-14
- Kernel: `6.6.144-android15-8-maybe-dirty-4k`
- `Image` 36.481.536 B / `Image.gz` 14.682.511 B / `boot.img` 67.108.864 B
- SHA256 `boot.img`: `05c92b7b2a28ff2618fb3aacfe80f065d03d2176b96b007cbfb19b117fe651c1`
- Cek lokal: `python scripts/check_boot.py out/moon-kernel-14/boot.img stock/boot_header.bin` → OK

Perubahan:
- `MODULE_SIG_PROTECT` off → `libarc4.ko` dari `system_dlkm` bisa load, jadi
  rantai `cfg80211` → `mac80211` → `wlan_drv_gen4m` tidak diblokir.
- `CONFIG_RFKILL=y` + `rfkill.ko` dihapus dari `modules.bzl`.
- `CONFIG_INIT_ON_ALLOC_DEFAULT_ON` off (default `n`), TCP default **BBR**,
  qdisc default **fq**.
- `KASAN`/`KASAN_HW_TAGS`/`KFENCE`/`SCHEDSTATS`/`SCHED_DEBUG` **tetap aktif**.
  Modul vendor moon memakai `kasan_flag_enabled`, `sched_feat_keys`, dan
  `__traceiter_sched_stat_*`; mematikannya membuat `cfg80211`, `mali`, dan
  `scheduler.ko` gagal load.
- Jangan generate `gki_defconfig` dengan `make` di runner: toolchain host tidak
  mendukung ARMv8.5 MTE sehingga `KASAN_HW_TAGS` hilang dan KMI rusak.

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
