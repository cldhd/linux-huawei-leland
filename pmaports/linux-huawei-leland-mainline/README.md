# linux-huawei-leland-mainline

Modules-only "kernel package" for the Huawei Honor 9 Lite. This APKBUILD
**does not build a kernel** — the actual mainline 7.0 vmlinuz and DTB
live in `/linux-7.0/` at the top of this repo and get flashed straight to
the device's `ramdisk` partition (p31) via `flash/make_ramdisk_kernel_img.py`.

What this pmaport ships is just enough to keep `pmbootstrap install`
happy:

* `/lib/modules/<KVER>/` — the kernel modules from `make modules`. Lets
  pmbootstrap's `mkinitfs` find a kernel flavor and lets runtime
  `modprobe` resolve the few `=m` drivers in our defconfig (most of the
  hi6250 stack is `=y`).
* `/usr/share/kernel/<flavor>/kernel.release` — a one-line file
  containing `<KVER>`, which is what mkinitfs greps to enumerate
  flavors. Without this it fails with
  `only one kernel release/flavor is supported, found: []`.
* `/boot/vmlinuz-huawei-leland-mainline` — the same Image we flash to
  p31. Only here so `boot-deploy` (called by mkinitfs) doesn't refuse
  to run with `No kernel found in /boot`. The resulting boot.img is
  not used on this device — the BL pulls Image-dtb from p31 directly.

## Regenerating the binary artifacts

Before `pmbootstrap install`, populate two files this directory expects:

```sh
cd /media/.../PMOS/linux-7.0
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) \
     Image modules
make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- \
     INSTALL_MOD_PATH=/tmp/mainline_modules modules_install

KVER=$(ls /tmp/mainline_modules/lib/modules/)
( cd /tmp/mainline_modules/lib/modules &&
  tar czf /tmp/linux-mainline-modules.tar.gz "$KVER" )

cp /tmp/linux-mainline-modules.tar.gz \
   /media/.../PMOS/pmaports/device/testing/linux-huawei-leland-mainline/
cp /media/.../PMOS/linux-7.0/arch/arm64/boot/Image \
   /media/.../PMOS/pmaports/device/testing/linux-huawei-leland-mainline/vmlinuz

pmbootstrap checksum linux-huawei-leland-mainline
```

Then update the `_kver=` line near the top of `APKBUILD` to match
the new `$KVER`, bump `pkgver` (it's the date on the build), and run
`pmbootstrap install --split` as usual.

## Why not just build the kernel here

We have a custom DTS and bootimg packaging logic already living in
`/linux-7.0/` and `/flash/` — turning that into a clean
in-pmaport build would mean rewriting ~6 patches and a custom
ramdisk-kernel.img generator that pmbootstrap doesn't have a hook
for. Easier to keep the in-tree build authoritative and have this
pmaport pick up its outputs.
