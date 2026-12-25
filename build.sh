#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${WORK:-$HERE/work}"
OUT="${OUT:-$HERE/out}"
DOWNLOADS="${DOWNLOADS:-$HERE/downloads}"
BASE_URL="${BASE_URL:-https://volla.tech/filedump/ramdisk-recovery-abm.img}"
BASE_RAMDISK="${BASE_RAMDISK:-$DOWNLOADS/ramdisk-recovery-base.img}"
ACCENT_COLOR="${ACCENT_COLOR:-167C80}"
BUILD_ZAHEDAN="${BUILD_ZAHEDAN:-1}"

mkdir -p "$WORK" "$OUT" "$DOWNLOADS"

if [ ! -f "$BASE_RAMDISK" ]; then
    echo "Downloading base LineageOS/Halium recovery ramdisk..."
    curl -fL --retry 3 "$BASE_URL" -o "$BASE_RAMDISK"
fi

echo "Generating Droidian Recovery branding..."
python3 "$HERE/scripts/generate_branding.py" "$HERE/overlay/res/images/logo_image.png"

ROOTFS_DIR="$WORK/ramdisk-recovery"
rm -rf "$ROOTFS_DIR"
mkdir -p "$ROOTFS_DIR"

echo "Extracting and customizing recovery ramdisk..."
fakeroot -- bash -euo pipefail -c "
    cd '$ROOTFS_DIR'
    gzip -dc '$BASE_RAMDISK' | cpio -idmu --quiet

    # Apply Droidian overlay (logo, helper binaries, zahedan fstab/init, etc.)
    cp -a '$HERE/overlay/'* '$ROOTFS_DIR/'
    chmod 0755 '$ROOTFS_DIR'/system/bin/droidian-*

    # Patch librecovery_ui.so: LineageOS Teal (#167C80) + Apply update (adb sideload)
    python3 '$HERE/scripts/patch_recovery_ui.py' '$ROOTFS_DIR/system/lib64/librecovery_ui.so' --accent '$ACCENT_COLOR'

    # Clean up UBports-specific updater files
    rm -rf '$ROOTFS_DIR/system/etc/system-image' \
           '$ROOTFS_DIR/system/bin/system-image-upgrader'

    # Update init.rc to advertise Droidian recovery
    if [ -f '$ROOTFS_DIR/system/etc/init/hw/init.rc' ]; then
        sed -i 's/setprop ro.ubuntu.recovery true/setprop ro.droidian.recovery true/' '$ROOTFS_DIR/system/etc/init/hw/init.rc'
    fi

    # Update prop.default with Droidian recovery identity
    sed -i \
        -e 's/^ro\.product\.system\.name=.*/ro.product.system.name=droidian_arm64/' \
        -e 's/^ro\.product\.vendor\.name=.*/ro.product.vendor.name=droidian_arm64/' \
        -e 's/^ro\.build\.display\.id=.*/ro.build.display.id=droidian_recovery_arm64-userdebug/' \
        '$ROOTFS_DIR/prop.default'

    if ! grep -q '^ro\.droidian\.recovery=' '$ROOTFS_DIR/prop.default'; then
        printf '\n# Droidian Recovery\nro.droidian.recovery=true\n' >> '$ROOTFS_DIR/prop.default'
    fi

    find . | cpio -o -H newc --quiet | gzip -9 > '$OUT/ramdisk-recovery-droidian.img'
"

if [ "$BUILD_ZAHEDAN" = "1" ]; then
    "$HERE/scripts/repack_vendor_boot.sh" \
        "$OUT/ramdisk-recovery-droidian.img" \
        "$OUT/vendor_boot-zahedan-droidian-recovery.img"
fi

(
    cd "$OUT"
    sha256sum *.img > SHA256SUMS
)

echo "Build complete:"
ls -lh "$OUT"
