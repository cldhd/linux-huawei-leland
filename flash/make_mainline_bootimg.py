#!/usr/bin/env python3
"""Create Android boot images for mainline kernel on Huawei Honor 9 Lite.
Produces kernel-only image for p30 partition."""

import struct
import sys
import os

def make_bootimg(kernel_data, ramdisk_data, cmdline,
                 kernel_addr, ramdisk_addr, second_addr, tags_addr, pagesize):
    """Create Android boot image."""
    magic = b'ANDROID!'
    kernel_size = len(kernel_data)
    ramdisk_size = len(ramdisk_data)
    second_size = 0

    cmdline_bytes = cmdline.encode('ascii')[:511]
    cmdline_padded = cmdline_bytes + b'\x00' * (512 - len(cmdline_bytes))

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
    header += struct.pack('<I', 0)  # dt_size
    header += b'\x00' * 4          # unused
    header += b'\x00' * 16         # name
    header += cmdline_padded        # cmdline
    header += b'\x00' * 32         # id/hash
    header += b'\x00' * 1024       # extra cmdline

    if len(header) % pagesize:
        header += b'\x00' * (pagesize - (len(header) % pagesize))

    kernel_padded = kernel_data
    if kernel_data and len(kernel_data) % pagesize:
        kernel_padded += b'\x00' * (pagesize - (len(kernel_data) % pagesize))

    ramdisk_padded = ramdisk_data
    if ramdisk_data and len(ramdisk_data) % pagesize:
        ramdisk_padded += b'\x00' * (pagesize - (len(ramdisk_data) % pagesize))

    return header + kernel_padded + ramdisk_padded

def main():
    flash_dir = os.path.dirname(os.path.abspath(__file__))
    image_dtb = os.path.join(flash_dir, 'Image-dtb')

    with open(image_dtb, 'rb') as f:
        kernel_data = f.read()
    print(f'Kernel+DTB size: {len(kernel_data)/1024/1024:.1f}MB')

    # Load initramfs if present
    ramdisk_path = os.path.join(flash_dir, 'initramfs.cpio.gz')
    ramdisk_data = b''
    if os.path.exists(ramdisk_path):
        with open(ramdisk_path, 'rb') as f:
            ramdisk_data = f.read()
        print(f'Ramdisk size: {len(ramdisk_data)/1024:.1f}KB')

    # Cmdline for mainline boot
    cmdline = 'console=tty0 loglevel=8 root=LABEL=pmOS_root rootfstype=ext4 rw'

    kernel_img = make_bootimg(
        kernel_data=kernel_data,
        ramdisk_data=ramdisk_data,
        cmdline=cmdline,
        kernel_addr=0x00480000,
        ramdisk_addr=0x08000000,
        second_addr=0x01300000,
        tags_addr=0x07e00000,
        pagesize=2048
    )

    out = os.path.join(flash_dir, 'mainline-kernel.img')
    with open(out, 'wb') as f:
        f.write(kernel_img)
    print(f'Kernel image: {out} ({len(kernel_img)/1024/1024:.1f}MB)')
    print(f'Partition fit: {len(kernel_img)/1024/1024:.1f}MB / 24MB = {"OK" if len(kernel_img) < 24*1024*1024 else "TOO BIG"}')
    print(f'Cmdline: {cmdline}')

if __name__ == '__main__':
    main()
