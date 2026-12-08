#!/usr/bin/env python3
"""Verify or patch a clean PPSA04289 01.000.003 decrypted memory dump."""

import argparse
import os
from pathlib import Path
import shutil
import struct
import tempfile


HFR_REQUEST = (
    0x2BD4281,
    bytes.fromhex("41 8a 9e b9 05 00 00"),
    bytes.fromhex("b3 01 0f 1f 44 00 00"),  # mov bl, 1; nop
)

# Only use divisor 3 after the native request has succeeded. Otherwise use
# the game's desired divisor, with the original conversion to flip-rate 0–2.
FLIP_INTERVAL = (
    0x2BD42D4,
    bytes.fromhex(
        "41 8b 9e 50 03 00 00 41 39 9e 4c 03 00 00 74 77 8d 43 ff 83 fb 03 "
        "48 8d 4d d4 c7 45 d0 00 00 00 00 c7 45 d4 02 00 00 00 89 45 cc "
        "48 8d 45 cc 48 0f 4c c8 85 db 48 8d 45 d0 41 8b 7e 10 48 0f 4f c1 8b 30"
    ),
    b"".join(
        bytes.fromhex(instruction)
        for instruction in (
            "41 8b 9e 50 03 00 00",     # mov ebx, [r14+0x350]
            "41 80 be b7 05 00 00 01",  # cmp byte [r14+0x5b7], 1
            "75 05",                    # jne compare_divisors
            "bb 03 00 00 00",           # mov ebx, 3
            "41 39 9e 4c 03 00 00",     # compare_divisors: cmp [r14+0x34c], ebx
            "74 68",                    # je 0x2bd435b (unchanged epilogue)
            "31 f6",                    # xor esi, esi
            "8d 43 ff",                 # lea eax, [rbx-1]
            "b9 02 00 00 00",           # mov ecx, 2
            "83 fb 03",                 # cmp ebx, 3
            "0f 4d c1",                 # cmovge eax, ecx
            "85 db",                    # test ebx, ebx
            "0f 4f f0",                 # cmovg esi, eax
            "41 8b 7e 10",              # mov edi, [r14+0x10]
            "66 66 2e 0f 1f 84 00 00 00 00 00",  # nop before call at 0x2bd4317
        )
    ),
)

# Reapply the flip rate whenever a native HFR transition succeeds.
REFRESH_FLIP_INTERVAL = (
    0x2BD434B,
    bytes.fromhex("41 8b 9e 50 03 00 00 41 39 9e 4c 03 00 00 75 89"),
    bytes.fromhex(
        "41 c7 86 4c 03 00 00 ff ff ff ff "  # mov dword [r14+0x34c], -1
        "e9 79 ff ff ff"                    # jmp 0x2bd42d4
    ),
)


def executable_segments(source):
    header = source.read(64)
    if len(header) != 64 or header[:7] != b"\x7fELF\x02\x01\x01":
        raise ValueError("expected a little-endian ELF64 game dump")
    _, machine, _, _, phoff, _, _, _, entry_size, count, *_ = struct.unpack_from(
        "<HHIQQQIHHHHHH", header, 16
    )
    if machine != 62 or entry_size != 56 or not 1 <= count <= 128:
        raise ValueError("unexpected x86-64 ELF program headers")

    source.seek(phoff)
    for _ in range(count):
        segment = source.read(entry_size)
        if len(segment) != entry_size:
            raise ValueError("truncated ELF program headers")
        kind, flags, offset, address, _, size, _, _ = struct.unpack("<IIQQQQQQ", segment)
        if kind == 1 and flags & 1:
            yield offset, address, size


def verify(source, patches):
    segments = tuple(executable_segments(source))
    for address, original, replacement in patches:
        if len(original) != len(replacement):
            raise ValueError(f"{address:#x}: unequal patch lengths")
        if not any(
            offset == base and base <= address and address + len(original) <= base + size
            for offset, base, size in segments
        ):
            raise ValueError(f"{address:#x}: expected an executable segment in memory-dump layout")
        source.seek(address)
        found = source.read(len(original))
        if found != original:
            raise ValueError(f"{address:#x}: expected clean game bytes, found {found.hex(' ')}")


def write_copy(source, output, patches):
    with tempfile.NamedTemporaryFile(mode="w+b", dir=output.parent) as staged:
        source.seek(0)
        shutil.copyfileobj(source, staged)
        for address, original, replacement in patches:
            staged.seek(address)
            if staged.read(len(original)) != original:
                raise ValueError(f"{address:#x}: input changed during copy")
            staged.seek(address)
            staged.write(replacement)
        staged.flush()
        os.link(staged.name, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    parser.add_argument("--hfr-only", action="store_true", help="omit the flip-rate changes")
    parser.add_argument("--output", type=Path, help="write a separate ELF copy after verification")
    args = parser.parse_args()

    patches = (HFR_REQUEST,)
    if not args.hfr_only:
        patches += (FLIP_INTERVAL, REFRESH_FLIP_INTERVAL)

    try:
        with args.dump.open("rb") as source:
            verify(source, patches)
            if args.output is not None:
                write_copy(source, args.output, patches)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    for address, original, replacement in patches:
        print(f"{address:#x}  {original.hex(' ')} -> {replacement.hex(' ')}")
    if args.output is not None:
        print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
