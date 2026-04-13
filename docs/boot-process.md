# Boot process — Honor 9 Lite mainline

## Stages

```
   Huawei SoC ROM
        │
        ▼
   xloader / fastboot      (mmcblk0p5, proprietary)
        │
        ▼
   TWRP eRecovery          (mmcblk0p27 = erecovery_kernel, custom TWRP)
        │
        ▼  (reboot or normal boot)
   kernel partition        (mmcblk0p30)
   = Android boot.img wrapping Image-dtb
        │
        ▼
   Linux 6.19-rc7 mainline (this repo's patches)
        │
        ▼
   simplefb + early console
        │
        ▼
   initramfs → root=LABEL=pmOS_root
        │
        ▼
   postmarketOS + Sxmo
```

## Reboot-to-recovery trap

The Honor 9 Lite bootloader has an "eRecovery" override persisted in the
`misc` partition (`mmcblk0p20`) and in a TWRP checkbox. If either is set,
the device boots into TWRP/eRecovery *regardless* of what is on p30.

If you get stuck in a bootloop into TWRP:

1. In TWRP UI, uncheck the "Always reboot into eRecovery" checkbox.
2. Clear the misc/boot-override:
   ```
   adb shell "dd if=/dev/zero of=/dev/block/mmcblk0p20 bs=32 count=1"
   ```
3. Reboot.

If the mainline boot succeeded previously, you can skip the dance —
just reboot.

## USB enumeration

On the device (mainline running), the DWC2 controller comes up as a
postmarketOS RNDIS gadget. Host sees:

```
usb 1-1: new high-speed USB device ...
usb 1-1: Product: Honor 9 Lite
rndis_host ... enxaabbccddeef1: renamed from usb0
```

Device side of the gadget is `172.16.42.1/24` (pmOS convention). Host
should assign itself `172.16.42.2/24`:

```
sudo ip addr add 172.16.42.2/24 dev enxaabbccddeef1
ssh user@172.16.42.1
```
