#!/usr/bin/env python3
"""Split PMOS boot.img into separate kernel-only and ramdisk-only images
matching the exact stock header format for Huawei Honor 9 Lite.

Usage: split_bootimg_v2.py <boot.img> <kernel_out> <ramdisk_out>

Reads the cmdline, kernel, and ramdisk from the input boot.img and produces
two separate Android boot images for the split kernel/ramdisk partitions."""

import struct
import sys
import os


def parse_bootimg(path):
    """Parse Android boot image header and extract components."""
    with open(path, 'rb') as f:
        data = f.read()

    magic = data[:8]
    if magic != b'ANDROID!':
        raise ValueError(f"Not an Android boot image: {path}")

    (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr,
     second_size, second_addr, tags_addr, pagesize) = struct.unpack_from('<IIIIIIII', data, 8)

    # dt_size at offset 40, unused 4 bytes at 44, name 16 bytes at 48
    # cmdline at offset 64, 512 bytes
    cmdline_raw = data[64:64+512]
    cmdline = cmdline_raw.split(b'\x00')[0].decode('ascii')

    # extra cmdline at offset 64+512+32 = 608, 1024 bytes
    extra_cmdline_raw = data[608:608+1024]
    extra_cmdline = extra_cmdline_raw.split(b'\x00')[0].decode('ascii')
    if extra_cmdline:
        cmdline = cmdline + ' ' + extra_cmdline

    # Extract kernel and ramdisk data
    kernel_offset = pagesize
    kernel_data = data[kernel_offset:kernel_offset + kernel_size]

    ramdisk_offset = kernel_offset + kernel_size
    if ramdisk_offset % pagesize:
        ramdisk_offset += pagesize - (ramdisk_offset % pagesize)
    ramdisk_data = data[ramdisk_offset:ramdisk_offset + ramdisk_size]

    return {
        'cmdline': cmdline,
        'kernel_data': kernel_data,
        'ramdisk_data': ramdisk_data,
        'kernel_addr': kernel_addr,
        'ramdisk_addr': ramdisk_addr,
        'second_addr': second_addr,
        'tags_addr': tags_addr,
        'pagesize': pagesize,
    }


def make_bootimg(kernel_data, ramdisk_data, cmdline,
                 kernel_addr, ramdisk_addr, second_addr, tags_addr, pagesize):
    """Create Android boot image with exact absolute addresses."""
    magic = b'ANDROID!'
    kernel_size = len(kernel_data)
    ramdisk_size = len(ramdisk_data)
    second_size = 0

    # Pad cmdline to 512 bytes
    cmdline_bytes = cmdline.encode('ascii')[:511]
    cmdline_padded = cmdline_bytes + b'\x00' * (512 - len(cmdline_bytes))

    # Build header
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
    # unused (dt_size)
    header += struct.pack('<I', 0)
    # unused
    header += b'\x00' * 4
    # name (16 bytes)
    header += b'\x00' * 16
    # cmdline (512 bytes)
    header += cmdline_padded
    # id/hash (32 bytes)
    header += b'\x00' * 32
    # extra cmdline (1024 bytes)
    header += b'\x00' * 1024

    # Pad header to page size
    if len(header) % pagesize:
        header += b'\x00' * (pagesize - (len(header) % pagesize))

    # Pad kernel to page boundary
    kernel_padded = kernel_data
    if kernel_data and len(kernel_data) % pagesize:
        kernel_padded += b'\x00' * (pagesize - (len(kernel_data) % pagesize))

    # Pad ramdisk to page boundary
    ramdisk_padded = ramdisk_data
    if ramdisk_data and len(ramdisk_data) % pagesize:
        ramdisk_padded += b'\x00' * (pagesize - (len(ramdisk_data) % pagesize))

    return header + kernel_padded + ramdisk_padded


def main():
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <boot.img> <kernel_out> <ramdisk_out>")
        sys.exit(1)

    bootimg_path = sys.argv[1]
    kernel_out = sys.argv[2]
    ramdisk_out = sys.argv[3]

    # Parse input boot.img
    img = parse_bootimg(bootimg_path)
    print(f"Input cmdline: {img['cmdline']}")

    # === KERNEL IMAGE ===
    # Use EXACT stock kernel partition addresses
    kernel_img = make_bootimg(
        kernel_data=img['kernel_data'],
        ramdisk_data=b'',  # no ramdisk in kernel partition
        cmdline=img['cmdline'],
        kernel_addr=0x00480000,
        ramdisk_addr=0x08000000,
        second_addr=0x01300000,
        tags_addr=0x07e00000,
        pagesize=img['pagesize']
    )
    with open(kernel_out, 'wb') as f:
        f.write(kernel_img)
    print(f'Kernel image: {kernel_out} ({len(kernel_img)/1024/1024:.1f}MB)')

    # === RAMDISK IMAGE ===
    # Use EXACT stock ramdisk partition addresses
    ramdisk_img = make_bootimg(
        kernel_data=b'',  # no kernel in ramdisk partition
        ramdisk_data=img['ramdisk_data'],
        cmdline='buildvariant=user',
        kernel_addr=0x10008000,
        ramdisk_addr=0x11000000,
        second_addr=0x10f00000,
        tags_addr=0x10000100,
        pagesize=img['pagesize']
    )
    with open(ramdisk_out, 'wb') as f:
        f.write(ramdisk_img)
    print(f'Ramdisk image: {ramdisk_out} ({len(ramdisk_img)/1024/1024:.1f}MB)')

    # Verify sizes fit partitions
    print(f'\nPartition fit check:')
    print(f'  kernel: {len(kernel_img)/1024/1024:.1f}MB / 24MB partition = {"OK" if len(kernel_img) < 24*1024*1024 else "TOO BIG"}')
    print(f'  ramdisk: {len(ramdisk_img)/1024/1024:.1f}MB / 16MB partition = {"OK" if len(ramdisk_img) < 16*1024*1024 else "TOO BIG"}')


if __name__ == '__main__':
    main()
