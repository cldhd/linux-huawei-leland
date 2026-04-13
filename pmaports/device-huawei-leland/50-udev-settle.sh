#!/bin/sh
# Huawei Hi6250 devices have 56 eMMC partitions that take longer than
# usual to enumerate. Wait for udev to finish processing before
# looking for the root partition.
echo "[pmOS-rd] Waiting for udev to settle (Hi6250 eMMC)..."
udevadm settle --timeout=60
echo "[pmOS-rd] udev settled"
