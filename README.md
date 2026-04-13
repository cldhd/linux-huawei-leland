# linux-huawei-leland

Mainline Linux port for the Huawei Honor 9 Lite (LLD-L31, codename **leland**), running postmarketOS.

Target: **Linux 6.19-rc7**, applied on top of [tildeknown/linux-hi6250](https://github.com/tildeknown/linux-hi6250) @ `898c98fd8f5a` (which in turn bases on torvalds/linux `v6.19-rc7` = `63804fed149a`).

## Hardware

- **SoC:** HiSilicon Kirin 659 (hi6250)
- **Board:** LELAND_L31_VB (HWLLD-H)
- **Screen:** 1080×2160 LCD
- **Storage:** eMMC mmcblk0 (58 GiB, 56 partitions — layout in `docs/partition-layout.txt`)
- **WiFi:** hi1102 (HiSilicon)
- **USB:** DWC2 OTG at `0xff100000`, AHBIF wrapper at `0xff200000`
- Full detail: `docs/device-info.txt`

## Status

| Subsystem | State |
|-----------|-------|
| Boot to Sxmo UI (simplefb) | ✅ working |
| eMMC (sdhci-arasan) | ✅ working |
| USB RNDIS gadget (SSH over USB, 172.16.42.1) | ✅ working |
| Touchscreen | ❌ not yet |
| Side buttons | ❌ not yet |
| WiFi | ❌ not yet |
| Display DSI (beyond simplefb) | ❌ not yet |

## Repo layout

```
patches/   — 6 patches on top of the base fork, one per subsystem
flash/     — Boot image build tooling (Python scripts — Huawei boot.img format)
pmaports/  — postmarketOS device / firmware / kernel packages for leland
docs/      — Device info, partition layout
```

## Rebuilding

### 1. Base tree

```bash
git clone https://github.com/tildeknown/linux-hi6250.git
cd linux-hi6250
git checkout 898c98fd8f5a
git am <path-to>/patches/*.patch
```

(Or clone torvalds/linux at `v6.19-rc7` and apply the base-fork commits plus these patches — the base fork already contains initial hi6250 support.)

### 2. Kernel config

postmarketOS provides a config via pmaports. For direct builds:

```bash
# a) Start from an existing .config (e.g. from a working mainline pmOS build), or
# b) arch/arm64/configs/defconfig + enable the hi6250-specific options
#    (see pmaports/linux-huawei-leland/config-huawei-leland.aarch64 for reference,
#     but note that config is for the DOWNSTREAM 4.4 kernel, not mainline).

make ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) Image dtbs
```

### 3. Build the Huawei boot image

```bash
cat arch/arm64/boot/Image \
    arch/arm64/boot/dts/hisilicon/hi6250-huawei-leland.dtb \
    > flash/Image-dtb
python3 flash/make_mainline_bootimg.py
# produces flash/mainline-kernel.img
```

### 4. Flash

Via TWRP (easier, device already booted to recovery):

```bash
adb push flash/mainline-kernel.img /tmp/
adb shell "dd if=/tmp/mainline-kernel.img of=/dev/block/bootdevice/by-name/kernel"
adb reboot
```

Or via fastboot:

```bash
adb reboot bootloader
fastboot flash kernel flash/mainline-kernel.img
fastboot reboot
```

## Patch overview

| # | Patch | Purpose |
|---|-------|---------|
| 1 | `0001-arm64-dts-hisilicon-add-Huawei-Honor-9-Lite-leland-s.patch` | DTS for Honor 9 Lite board + hi6250.dtsi plumbing for USB OTG wrapper |
| 2 | `0002-usb-dwc2-add-Hi6250-Kirin-659-USB2-OTG-wrapper-drive.patch` | SoC-specific USB OTG wrapper driver. **Directly writes PMU 0x43c bit 0** because `clk-hi6250.c` registers that gate with `CLK_GATE_BIG_ENDIAN` flag which makes the core framework silently no-op the write. |
| 3 | `0003-clk-hisilicon-hi6250-extend-clock-driver.patch` | Additional clocks on PMU/CRG |
| 4 | `0004-mmc-sdhci-of-arasan-Hi6250-orphan-clock-bring-up-dia.patch` | Diagnostics for orphan-clock tree at sdhci-arasan probe |
| 5 | `0005-video-fbdev-simplefb-Hi6250-Huawei-bootloader-quirks.patch` | Bootloader-handoff simplefb mode quirks |
| 6 | `0006-arm64-Huawei-bootloader-handoff-workarounds-Honor-9-.patch` | head.S / setup.c / Kconfig / init: KASLR-off, early-boot state dumps |

## Key lessons

- **ABB 19.2 MHz PHY reference clock:** this is the PMU register at `0x43c` bit 0. In `drivers/clk/hisilicon/clk-hi6250.c:88` it's registered with `gate_flags=9` = `CLK_GATE_SET_TO_DISABLE | CLK_GATE_BIG_ENDIAN`. The big-endian flag causes the clock framework to do `writel_be` on a little-endian register — write has no effect, `clk_prepare_enable()` reports success, hardware stays off. The UTMI+ PHY PLL never locks without its reference, so DWC2 appears dead. Workaround in the wrapper driver: direct `regmap_update_bits(pmuctrl, 0x43c, BIT(0), BIT(0))`. Proper fix: drop `BIT(3)` from `gate_flags=9` → `1` in `clk-hi6250.c`.
- **DWC2 needs HiSilicon-specific params:** DT compatible `"hisilicon,hi6220-usb", "snps,dwc2"` enables `dwc2_set_his_params` (`power_down=NONE`, UTMI+ 8-bit, INCR16 bursts, no HNP/SRP, explicit FIFO sizing). Without these, the controller binds and enumerates but never responds to SETUP — a classic "host sees device, then gives up" symptom.

## Backup images

Partition images to restore the working state are **not** in this repo (too large). They live in the private `backup/current-state/` directory:

- `kernel-p30.img` (23 MB) — Honor boot image flashed to kernel partition
- `pmOS_root-p51.img.gz` (357 MB) — full pmOS rootfs (ext4, gzipped)
- `sha256sums.txt`

## License

GPL-2.0-only (matching the Linux kernel).
