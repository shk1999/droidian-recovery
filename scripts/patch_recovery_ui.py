#!/usr/bin/env python3
"""Patch librecovery_ui.so for Droidian Recovery (LineageOS-style):
1. Replace Ubuntu orange (#E95420) in ScreenRecoveryUI::SetColor with LineageOS Teal (#167C80).
2. Replace "Run locale test" (RUN_LOCALE_TEST=12) with "Apply update" (APPLY_UPDATE=2)
   so "Apply from ADB" (adb sideload) is directly accessible in the recovery UI.
"""
import argparse
import struct
import sys


def encode_movz_w(reg: int, imm16: int) -> bytes:
    """Encode ARM64 `MOVZ W<reg>, #<imm16>`."""
    if not (0 <= reg <= 30) or not (0 <= imm16 <= 0xFFFF):
        raise ValueError(f"Invalid reg={reg} or imm16={imm16}")
    return struct.pack("<I", 0x52800000 | (imm16 << 5) | reg)


def parse_hex_color(value: str) -> tuple[int, int, int]:
    s = value.lstrip("#")
    if len(s) != 6:
        raise argparse.ArgumentTypeError(f"Expected RRGGBB hex color, got: {value}")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def patch_accent_color(data: bytearray, accent: tuple[int, int, int]) -> None:
    old_seq = (
        encode_movz_w(0, 0xE9)
        + encode_movz_w(1, 0x54)
        + encode_movz_w(2, 0x20)
        + encode_movz_w(3, 0xFF)
    )
    r, g, b = accent
    new_seq = (
        encode_movz_w(0, r)
        + encode_movz_w(1, g)
        + encode_movz_w(2, b)
        + encode_movz_w(3, 0xFF)
    )

    count = data.count(old_seq)
    if count == 0:
        if new_seq in data:
            print(f"Accent color already patched to #{r:02X}{g:02X}{b:02X}")
            return
        raise RuntimeError("Ubuntu orange SetColor sequence not found")

    idx = 0
    while True:
        pos = data.find(old_seq, idx)
        if pos == -1:
            break
        data[pos : pos + len(old_seq)] = new_seq
        idx = pos + len(new_seq)
    print(f"Patched SetColor accent ({count}x) -> #{r:02X}{g:02X}{b:02X}")


def patch_apply_update_menu(data: bytearray) -> None:
    old_str = b"Run locale test\x00"
    new_str = b"Apply update\x00\x00\x00\x00"
    if old_str in data:
        pos = data.index(old_str)
        data[pos : pos + len(old_str)] = new_str
        print("Patched menu label: 'Run locale test' -> 'Apply update'")
    elif b"Apply update\x00" in data:
        print("Menu label already patched to 'Apply update'")
    else:
        raise RuntimeError("Could not find 'Run locale test' string")

    # Patch SSO string length (15 << 1 = 0x1e -> 12 << 1 = 0x18) in device.cpp init:
    #   mov w9, #0x1e  (528003c9)
    #   ... followed shortly by mov w9, #0xc (52800189) for RUN_LOCALE_TEST
    old_len = encode_movz_w(9, 0x1E)
    new_len = encode_movz_w(9, 0x18)
    old_act = encode_movz_w(9, 0xC)
    new_act = encode_movz_w(9, 0x2)

    patched_action = False
    search_from = 0
    while True:
        len_pos = data.find(old_len, search_from)
        if len_pos == -1:
            break
        window = data[len_pos : len_pos + 96]
        act_rel = window.find(old_act)
        if act_rel != -1:
            data[len_pos : len_pos + 4] = new_len
            data[len_pos + act_rel : len_pos + act_rel + 4] = new_act
            patched_action = True
            print("Patched menu action: RUN_LOCALE_TEST (12) -> APPLY_UPDATE (2)")
            break
        search_from = len_pos + 4

    if not patched_action:
        print("Warning: RUN_LOCALE_TEST action pattern not found (already patched?)", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("lib_path", help="Path to librecovery_ui.so")
    ap.add_argument(
        "--accent",
        type=parse_hex_color,
        default=(0x16, 0x7C, 0x80),
        help="Accent RGB hex color (default: 167C80 LineageOS Teal)",
    )
    args = ap.parse_args()

    with open(args.lib_path, "rb") as f:
        data = bytearray(f.read())

    patch_accent_color(data, args.accent)
    patch_apply_update_menu(data)

    with open(args.lib_path, "wb") as f:
        f.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
