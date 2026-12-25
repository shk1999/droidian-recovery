#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="${WORK:-$HERE/work}"
OUT="${OUT:-$HERE/out}"
DOWNLOADS="${DOWNLOADS:-$HERE/downloads}"

VENDOR_BOOT_URL="${VENDOR_BOOT_URL:-https://github.com/shk1999/linux-android-daria-zahedan/releases/latest/download/vendor_boot.img}"
PREBUILT_VENDOR_BOOT="$HERE/prebuilt/vendor_boot-zahedan-base.img"
if [ -f "$PREBUILT_VENDOR_BOOT" ]; then
    BASE_VENDOR_BOOT="${BASE_VENDOR_BOOT:-$PREBUILT_VENDOR_BOOT}"
else
    BASE_VENDOR_BOOT="${BASE_VENDOR_BOOT:-$DOWNLOADS/vendor_boot-zahedan-base.img}"
fi
RECOVERY_RAMDISK="${1:-$OUT/ramdisk-recovery-droidian.img}"
OUT_VENDOR_BOOT="${2:-$OUT/vendor_boot-zahedan-droidian-recovery.img}"

MKBOOTIMG_DIR="$DOWNLOADS/mkbootimg"
AVB_DIR="$DOWNLOADS/avb"

if [ ! -f "$RECOVERY_RAMDISK" ]; then
    echo "Error: Recovery ramdisk not found at $RECOVERY_RAMDISK" >&2
    exit 1
fi

mkdir -p "$WORK" "$OUT" "$DOWNLOADS"

if [ ! -d "$MKBOOTIMG_DIR" ]; then
    git clone --depth=1 -b lineage-20.0 https://github.com/LineageOS/android_system_tools_mkbootimg "$MKBOOTIMG_DIR"
fi
if [ ! -d "$AVB_DIR" ]; then
    git clone --depth=1 -b android13-gsi https://android.googlesource.com/platform/external/avb "$AVB_DIR"
fi

if [ ! -f "$BASE_VENDOR_BOOT" ]; then
    echo "Checking zahedan base vendor_boot.img..."
    if ! curl -fL --retry 2 "$VENDOR_BOOT_URL" -o "$BASE_VENDOR_BOOT"; then
        echo "Note: $VENDOR_BOOT_URL is not published yet; skipping vendor_boot repack."
        rm -f "$BASE_VENDOR_BOOT"
        exit 0
    fi
fi

UNPACK_DIR="$WORK/vendor_boot_unpacked"
FRAG_DIR="$WORK/recovery-ramdisk-fragment"
rm -rf "$UNPACK_DIR" "$FRAG_DIR"
mkdir -p "$UNPACK_DIR" "$FRAG_DIR"

echo "Unpacking base zahedan vendor_boot.img..."
python3 "$MKBOOTIMG_DIR/unpack_bootimg.py" --boot_img "$BASE_VENDOR_BOOT" --out "$UNPACK_DIR"

# Wrap ramdisk-recovery-droidian.img as GKI v4 recovery fragment
cp "$RECOVERY_RAMDISK" "$FRAG_DIR/ramdisk-recovery.img"
(
    cd "$FRAG_DIR"
    find . | cpio -o -H newc --quiet | gzip -9 > "$WORK/ramdisk-recovery-fragment.img"
)

# Locate platform vendor ramdisk fragment (unpack_bootimg names it vendor_ramdisk00)
PLATFORM_RAMDISK="$UNPACK_DIR/vendor_ramdisk00"
if [ ! -f "$PLATFORM_RAMDISK" ]; then
    PLATFORM_RAMDISK="$UNPACK_DIR/vendor_ramdisk"
fi

echo "Repacking vendor_boot-zahedan-droidian-recovery.img..."
python3 "$MKBOOTIMG_DIR/mkbootimg.py" \
    --ramdisk_type platform \
    --ramdisk_name '' \
    --vendor_ramdisk_fragment "$PLATFORM_RAMDISK" \
    --ramdisk_type recovery \
    --ramdisk_name 'recovery' \
    --vendor_ramdisk_fragment "$WORK/ramdisk-recovery-fragment.img" \
    --dtb "$UNPACK_DIR/dtb" \
    --pagesize 4096 \
    --base 0x0 \
    --kernel_offset 0x40080000 \
    --ramdisk_offset 0x51100000 \
    --tags_offset 0x47c80000 \
    --dtb_offset 0x47c80000 \
    --vendor_cmdline "bootopt=64S3,32N2,64N2 androidboot.serialconsole=0 systempart=/dev/mapper/system" \
    --header_version 4 \
    --vendor_boot "$OUT_VENDOR_BOOT"

# Add AVB hash footer matching zahedan vendor_boot partition size (64 MiB)
PART_SIZE="$(stat -c %s "$BASE_VENDOR_BOOT")"
python3 "$AVB_DIR/avbtool.py" add_hash_footer \
    --image "$OUT_VENDOR_BOOT" \
    --partition_name vendor_boot \
    --partition_size "$PART_SIZE"

echo "Built: $OUT_VENDOR_BOOT ($(du -h "$OUT_VENDOR_BOOT" | cut -f1))"
