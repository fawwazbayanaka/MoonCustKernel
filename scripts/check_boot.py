#!/usr/bin/env python3
"""Sanity check a repacked boot.img against the stock header."""

import gzip
import hashlib
import pathlib
import re
import struct
import sys

HEADER_PAGE = 4096


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: check_boot.py <boot.img> <stock boot_header.bin>")
        return 2

    boot_path, header_path = map(pathlib.Path, sys.argv[1:])
    boot = boot_path.read_bytes()
    stock = header_path.read_bytes()
    ok = True

    if boot[:8] != b"ANDROID!":
        print("FAIL magic header"); ok = False
    if len(boot) % HEADER_PAGE:
        print("FAIL ukuran bukan kelipatan page"); ok = False
    if boot[4096:4098] != b"\x1f\x8b":
        print("FAIL kernel bukan gzip di offset 4096"); ok = False

    kernel_size = struct.unpack_from("<I", boot, 8)[0]
    raw = gzip.decompress(boot[HEADER_PAGE:HEADER_PAGE + kernel_size])
    if raw[0x38:0x3C] != b"ARMd":
        print("FAIL hasil dekompresi bukan arm64 Image"); ok = False

    diffs = [i for i in range(HEADER_PAGE) if stock[i] != boot[i]]
    if diffs and (diffs[0] < 8 or diffs[-1] > 11):
        print(f"FAIL header berubah di luar kernel_size: {diffs[:10]}"); ok = False

    m = re.search(rb"Linux version [ -~]{10,200}", raw)
    print("size boot   :", len(boot))
    print("kernel_size :", kernel_size)
    print("Image       :", len(raw), "bytes")
    print("version     :", m.group(0).decode() if m else "tidak ditemukan")
    print("sha256      :", hashlib.sha256(boot).hexdigest())
    print("hasil       :", "OK" if ok else "GAGAL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
