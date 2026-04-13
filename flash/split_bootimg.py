#!/usr/bin/env python3
"""Split PMOS boot.img into separate kernel-only and ramdisk-only images
for Huawei hi6250 devices with separate kernel/ramdisk partitions."""

import struct
import sys
import os

BOOT_MAGIC = b'ANDROID!\x00\x00\x00\x00\x00\x00\x00\x00'

def make_bootimg(kernel_data, ramdisk_data, cmdline, base, kernel_offset,
                 ramdisk_offset, second_offset, tags_offset, pagesize):
    """Create a minimal Android boot image."""
    # Header
    magic = b'ANDROID!'
    kernel_size = len(kernel_data)
    kernel_addr = base + kernel_offset
    ramdisk_size = len(ramdisk_data)
    ramdisk_addr = base + ramdisk_offset
    second_size = 0
    second_addr = base + second_offset
    tags_addr = base + tags_offset

    # Pad cmdline to 512 bytes + 1024 bytes extra
    cmdline_bytes = cmdline.encode('ascii')[:511]
    cmdline_padded = cmdline_bytes + b'\x00' * (512 - len(cmdline_bytes))

    # Build header (1 page)
    header = struct.pack('<8sIIIIIIII',
        magic,
        kernel_size,
        kernel_addr,
        ramdisk_size,
        ramdisk_addr,
        second_size,
        second_addr,
        tags_addr,
        pagesize
    )
    # Add unused fields and name
    header += b'\x00' * 4  # unused
    header += b'\x00' * 16  # name
    header += cmdline_padded
    header += b'\x00' * 32  # id/hash
    header += b'\x00' * 1024  # extra cmdline

    # Pad header to page size
    header_padded = header + b'\x00' * (pagesize - (len(header) % pagesize)) if len(header) % pagesize else header

    # Pad kernel to page boundary
    kernel_padded = kernel_data
    if len(kernel_data) % pagesize:
        kernel_padded += b'\x00' * (pagesize - (len(kernel_data) % pagesize))

    # Pad ramdisk to page boundary
    ramdisk_padded = ramdisk_data
    if len(ramdisk_data) % pagesize:
        ramdisk_padded += b'\x00' * (pagesize - (len(ramdisk_data) % pagesize))

    return header_padded + kernel_padded + ramdisk_padded


def main():
    base = 0x00478000
    kernel_offset = 0x00008000
    ramdisk_offset = 0x07b88000
    second_offset = 0x00e88000
    tags_offset = 0x07988000
    pagesize = 2048

    unpacked_dir = '/home/cldhd/PMOS/flash/unpacked'
    output_dir = '/home/cldhd/PMOS/flash'

    cmdline = ('loglevel=4 coherent_pool=512K page_tracker=on slub_min_objects=12 '
               'unmovable_isolate1=2:192M,3:224M,4:256M '
               'printktimer=0xfff0a000,0x534,0x538 '
               'androidboot.selinux=enforcing buildvariant=user '
               'pmos_boot_uuid=e536110e-58f5-4f19-8b19-b7cd4dfc92a0 '
               'pmos_root_uuid=e8bb85d8-d1a8-44f3-adf8-1dbe0d3009fa '
               'pmos_rootfsopts=defaults')

    with open(os.path.join(unpacked_dir, 'kernel'), 'rb') as f:
        kernel_data = f.read()
    with open(os.path.join(unpacked_dir, 'ramdisk'), 'rb') as f:
        ramdisk_data = f.read()

    # Kernel-only image (empty ramdisk)
    kernel_img = make_bootimg(kernel_data, b'', cmdline,
                              base, kernel_offset, ramdisk_offset,
                              second_offset, tags_offset, pagesize)
    kernel_path = os.path.join(output_dir, 'pmos-leland-kernel.img')
    with open(kernel_path, 'wb') as f:
        f.write(kernel_img)
    print(f'Kernel-only image: {kernel_path} ({len(kernel_img)/1024/1024:.1f}MB)')

    # Ramdisk-only image (minimal/empty kernel stub)
    # Use a tiny 1-byte kernel stub since we can't have truly empty kernel
    ramdisk_img = make_bootimg(b'\x00', ramdisk_data, 'buildvariant=user',
                               base, kernel_offset, ramdisk_offset,
                               second_offset, tags_offset, pagesize)
    ramdisk_path = os.path.join(output_dir, 'pmos-leland-ramdisk.img')
    with open(ramdisk_path, 'wb') as f:
        f.write(ramdisk_img)
    print(f'Ramdisk-only image: {ramdisk_path} ({len(ramdisk_img)/1024/1024:.1f}MB)')


if __name__ == '__main__':
    main()
