# pmaports/

postmarketOS package build sources for the Honor 9 Lite (leland), extracted
from a local `pmaports.git` working tree. Upstream is
https://gitlab.postmarketos.org/postmarketOS/pmaports.

Directories:

- **device-huawei-leland/** — `deviceinfo`, kernel cmdline, udev rules
- **firmware-huawei-leland/** — firmware package skeleton (blobs fetched
  separately per the APKBUILD)
- **linux-huawei-leland/** — **downstream 4.4 kernel** APKBUILD and patches
  (labyrinth_kernel_prague fork). Kept for reference; the mainline kernel
  port in this repo does **not** use this APKBUILD.

## Mainline kernel

There is no `linux-huawei-leland-mainline` APKBUILD in this preservation
snapshot — the kernel was built out-of-tree and flashed manually via
`flash/make_mainline_bootimg.py`. A pmaports-integrated mainline APKBUILD
would source from a published kernel tree (this repo's base fork plus
`patches/*.patch`).
