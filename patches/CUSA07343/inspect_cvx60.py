"""Audit the pinned public CVX60 PAL patch, without executing or deploying it."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from cvx_pal30 import manifest

PNACH_SHA256 = '6b0e9deaff76f7ef90542a682379d54043f77eeffcf87136230e5f7c3e82bb9e'
SECTION = '[CVX60\\60 FPS (interpolated)]'
ENTRY_ORIGINALS = {0x12B430: 0x0C0B4ABC, 0x137D10: 0x0C0A1798,
                   0x137D78: 0x0C04E1AC, 0x12EB30: 0x27BDFFA0,
                   0x12EB34: 0x7FBF0050, 0x133FCC: 0x0C0AD378}


def parse(text):
    group, rows = '', []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('['):
            group = line
        if group != SECTION or not line.startswith('patch='):
            continue
        match = re.fullmatch(r'patch=1,EE,([0-9A-Fa-f]{8}),word,([0-9A-Fa-f]{8})', line)
        if match is None:
            raise ValueError('Unsupported CVX60 operation')
        address, word = (int(v, 16) for v in match.groups())
        if address % 4 or (address not in ENTRY_ORIGINALS and not 0x1E78000 <= address <= 0x1E7B838):
            raise ValueError('Unexpected CVX60 write range')
        rows.append((address, word))
    if len(rows) != 3605 or len({a for a, _ in rows}) != len(rows):
        raise ValueError('Unexpected CVX60 write count or duplicates')
    if {a for a, _ in rows if a < 0x1000000} != set(ENTRY_ORIGINALS):
        raise ValueError('Unexpected CVX60 entry hooks')
    return rows


def audit(image, pnach):
    if len(image) != 0x2000000:
        raise ValueError('Expected full 32 MiB guest RAM capture')
    if hashlib.sha256(pnach).hexdigest() != PNACH_SHA256:
        raise ValueError('Patch is not the inspected CVX60 v2.0 PAL release')
    rows = parse(pnach.decode('utf-8-sig'))
    for address, _ in rows:
        expected = ENTRY_ORIGINALS.get(address, 0)
        current = struct.unpack_from('<I', image, address)[0]
        if current != expected:
            raise ValueError(f'{address:08X}: expected {expected:08X}, found {current:08X}')
    own = {int(e['address'], 16) for e in manifest()['edits'] + manifest()['hooks']}
    if own.intersection(a for a, _ in rows):
        raise ValueError('CVX60 overlaps base mode/clock hook sites')
    return {'status': 'port-audit-only-not-deployed', 'cvx60Version': 'v2.0',
            'pnachSha256': PNACH_SHA256, 'writeWords': len(rows),
            'verifiedOriginalEntryWords': len(ENTRY_ORIGINALS),
            'zeroBaselinePayloadWords': len(rows) - len(ENTRY_ORIGINALS),
            'payloadStart': '01E78000', 'payloadEndExclusive': '01E7B83C',
            'overlapsBasePatch': False, 'sonyEmulatorTested': False,
            'remainingChecks': ['prove code/BSS allocation stays unused',
                                'load payload before installing entry hooks',
                                'verify JIT replacement and API support at cold boot',
                                'measure real cadence and check timer/audio behavior']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ram', type=Path)
    parser.add_argument('pnach', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = audit(args.ram.read_bytes(), args.pnach.read_bytes())
    if args.output:
        with args.output.open('x') as stream:
            stream.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
