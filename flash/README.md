# flash/

Tooling for building the Huawei-format Android boot image that goes to the
`kernel` partition (p30) on the Honor 9 Lite.

## make_mainline_bootimg.py

Produces a minimal Android boot image containing `Image-dtb` (kernel + DTB
concatenated) as the kernel payload, an empty ramdisk, and the right
addresses/cmdline for the Huawei bootloader's handoff.

```bash
# Build Image-dtb from a fresh kernel+DTB
cat linux/arch/arm64/boot/Image \
    linux/arch/arm64/boot/dts/hisilicon/hi6250-huawei-leland.dtb \
    > flash/Image-dtb

# Wrap into mainline-kernel.img
python3 flash/make_mainline_bootimg.py
```

Output: `flash/mainline-kernel.img`, sized for the 24 MB `kernel` partition.

## split_bootimg.py / split_bootimg_v2.py

Parse existing Android boot images (dumped from the device) — useful for
extracting the original kernel / ramdisk / cmdline from stock partitions when
reverse-engineering the boot flow.

## Cmdline

The default cmdline baked in by `make_mainline_bootimg.py` is:

```
console=tty0 loglevel=8 root=LABEL=pmOS_root rootfstype=ext4 rw
```

- `console=tty0` routes kernel messages to the simplefb framebuffer.
- `root=LABEL=pmOS_root` mounts the ext4 partition labeled `pmOS_root` (our
  pmOS rootfs installed at mmcblk0p51).

## Boot image addresses

Derived from the stock Honor boot image (via `split_bootimg_v2.py` on the
original p30 dump):

- `kernel_addr` / `ramdisk_addr` / `second_addr` / `tags_addr` are set to the
  values expected by the Huawei bootloader.
- `pagesize` = 2048.

Don't change these without re-dumping the stock image and matching its
values — bootloader is picky.
