# Droidian Recovery for quintus/zahedan

A **LineageOS-style Recovery** tailored for **Droidian (Halium 16.0)** on **Daria Bond I (`zahedan`) / Volla Phone Quintus (`algiz`)** (MediaTek Dimensity 7050 / `mt6877`, GKI v4).

## Features

- **LineageOS Recovery UI**: Familiar touch + volume/power button navigation (`Reboot system now`, `Factory reset`, `Advanced` -> `Apply update` / `Apply from ADB`, `Enter fastboot`, `Reboot to bootloader`, `Reboot to recovery`, `Mount/unmount system`, `View recovery logs`, `Enable ADB`, `Power off`).
- **Droidian Branding**: Custom `Droidian Recovery` splash/logo and LineageOS Teal (`#167C80`) UI accent.
- **ADB Sideload Ready**: `Apply update` -> `Apply from ADB` (`adb sideload <zip>`) enabled directly in the UI.
- **Droidian Rescue Tools** (available via `adb shell`):
  - `droidian-info`: Inspect device, active slot, dynamic partitions, LVM volumes, and `/data/rootfs.img`.
  - `droidian-resize-rootfs [size]`: Run `e2fsck -fy` and `resize2fs` on Droidian's LVM rootfs or `/data/rootfs.img`.
  - `droidian-chroot [cmd...]`: Mount Droidian's rootfs and chroot into it for debugging/repair.

## Flashing on `zahedan` / `algiz` (GKI v4)

Because `zahedan` uses a GKI v4 `vendor_boot` layout (no dedicated `recovery` partition), flash `vendor_boot-zahedan-droidian-recovery.img` from the [latest GitHub Release](https://github.com/shk1999/droidian-recovery/releases/latest):

```sh
fastboot flash vendor_boot_a vendor_boot-zahedan-droidian-recovery.img
fastboot reboot recovery
```

## Integration with `linux-android-daria-zahedan` (`deviceinfo`)

```sh
deviceinfo_prebuilt_recovery_ramdisk_source="https://github.com/shk1999/droidian-recovery/releases/latest/download/ramdisk-recovery-droidian.img"
deviceinfo_unified_recovery_ui_density=""
```
