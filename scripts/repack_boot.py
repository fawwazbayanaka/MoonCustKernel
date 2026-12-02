#!/usr/bin/env python3
"""Build a boot.img from a stock boot header page + a kernel Image.

The Redmi 13 (moon) boot.img is Android boot header v4, kernel-only
(ramdisk lives in init_boot). We keep the stock header page byte-for-byte
(so os_version, cmdline, header_version, page size stay untouched), replace
the kernel with a gzip-compressed Image and pad to the partition size.
"""

import gzip
import hashlib
import io
import pathlib
import struct
import sys

HEADER_PAGE = 4096
PARTITION_SIZE = 64 * 1024 * 1024


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        print("usage: repack_boot.py <boot_header.bin> <Image> <out boot.img>")
        return 2

    header_path, image_path, out_path = map(pathlib.Path, sys.argv[1:])
    header = bytearray(header_path.read_bytes())
    if len(header) != HEADER_PAGE:
        raise SystemExit(f"header must be exactly {HEADER_PAGE} bytes, got {len(header)}")
    if header[:8] != b"ANDROID!":
        raise SystemExit("header does not start with ANDROID!")
    if struct.unpack_from("<I", header, 40)[0] != 4:
        raise SystemExit("expected boot header version 4")
    if struct.unpack_from("<I", header, 12)[0] != 0:
        print("warning: stock header has a ramdisk; keeping bytes anyway")

    image = image_path.read_bytes()
    if len(image) < 1024 or image[0x38:0x3A] != b"ARMd":
        raise SystemExit(f"not an arm64 Image: {image_path}")

    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0, filename="") as gz:
        gz.write(image)
    kernel = buf.getvalue()

    struct.pack_into("<I", header, 8, len(kernel))  # kernel_size

    boot = bytearray(header) + kernel
    if len(boot) > PARTITION_SIZE:
        raise SystemExit(f"boot image {len(boot)} B exceeds partition {PARTITION_SIZE} B")
    boot += b"\x00" * (PARTITION_SIZE - len(boot))

    out_path.write_bytes(boot)
    print(f"kernel   : {image_path} ({len(image)} B)")
    print(f"gzip     : {len(kernel)} B")
    print(f"boot.img : {out_path} ({len(boot)} B)")
    print(f"sha256   : {hashlib.sha256(boot).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
