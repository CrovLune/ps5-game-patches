"""Offline PAL 60 Hz / 30 FPS candidate builder. No console access or deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent


def manifest():
    data = json.loads((ROOT / 'candidate.json').read_text())
    edits = data['edits']
    assert len(edits) == 57 and len(data['hooks']) == 2
    addresses = [int(e['address'], 16) for e in edits + data['hooks']]
    assert len(set(addresses)) == len(addresses)
    assert all(0x100000 <= a < 0x2000000 and a % 4 == 0 for a in addresses)
    return data


def file_offset(image, address, layout):
    if layout == 'ram':
        if len(image) != 0x2000000:
            raise ValueError('RAM input must be the full 32 MiB guest image')
        return address
    if len(image) < 52 or image[:6] != b'\x7fELF\x01\x01':
        raise ValueError('Expected readable little-endian ELF32, not a SELF/container')
    if struct.unpack_from('<H', image, 18)[0] != 8:
        raise ValueError('Expected MIPS ELF')
    start = struct.unpack_from('<I', image, 28)[0]
    stride, count = struct.unpack_from('<HH', image, 42)
    if stride != 32 or not count or start + stride * count > len(image):
        raise ValueError('Invalid ELF program headers')
    matches = []
    for i in range(count):
        kind, offset, virtual, _, size, _, flags, _ = struct.unpack_from('<8I', image, start + i * stride)
        if kind == 1 and virtual <= address and address + 4 <= virtual + size:
            if not flags & 1 or offset + size > len(image):
                raise ValueError('Edit is not in a complete executable file-backed segment')
            matches.append(offset + address - virtual)
    if len(matches) != 1:
        raise ValueError('Address is not in exactly one executable file-backed segment')
    return matches[0]


def verify(image, layout='ram'):
    data = manifest()
    planned = []
    for item in data['edits'] + data['hooks']:
        address = int(item['address'], 16)
        offset = file_offset(image, address, layout)
        current = struct.unpack_from('<I', image, offset)[0]
        expected = int(item['original'], 16)
        if current != expected:
            raise ValueError(f'{address:08X}: expected {expected:08X}, found {current:08X}')
        if 'replacement' in item:
            planned.append((offset, int(item['replacement'], 16)))
    return {'status': data['status'], 'checkedOriginalWords': 59,
            'staticEdits': len(planned), 'runtimeClockHooks': 2,
            'inputSha256': hashlib.sha256(image).hexdigest(),
            'layout': layout, 'liveTested': False}, planned


def patch_copy(source, destination, layout='ram'):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve() or destination.exists():
        raise ValueError('Output must be a new separate file')
    image = source.read_bytes()
    report, writes = verify(image, layout)  # Validate every site before opening output.
    modified = bytearray(image)
    for offset, word in writes:
        struct.pack_into('<I', modified, offset, word)
    allowed = {o + n for o, _ in writes for n in range(4)}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(image, modified))):
        raise ValueError('Unexpected output differences')
    stream = destination.open('xb')
    try:
        with stream:
            stream.write(modified)
    except BaseException:
        destination.unlink(missing_ok=True)  # Only the output we exclusively created.
        raise
    report['outputSha256'] = hashlib.sha256(modified).hexdigest()
    report['outputKind'] = 'offline static analysis copy; Lua timer callbacks are not embedded'
    return report


def lua_text():
    data = manifest()
    # Preserve the title-specific setting observed in the stock API-0.1 config.
    lines = [
        '-- EXPERIMENTAL, UNAPPLIED: CUSA07343 01.00 / SLES-50306 only.',
        '-- Candidate boot config. Not a PS Patch System XML or a mid-game cheat.',
        '-- Credits and original words: candidate.json / README.md.',
        'apiRequest(0.1)',
        'assert(type(eeInsnReplace) == "function", "eeInsnReplace unavailable")',
        'assert(type(getEEObject) == "function", "EE API unavailable")',
        'local ee = getEEObject()',
        'local getRegister = ee.GetGpr or ee.GetGPR',
        'local setRegister = ee.SetGpr or ee.SetGPR',
        'assert(type(getRegister) == "function" and type(setRegister) == "function", "GPR API unavailable")',
        'assert(type(ee.ReadMem16) == "function" and type(ee.AddHook) == "function", "clock hook API unavailable")',
        'local emu = getEmuObject()',
        'emu.SetGsTitleFix("clipScissors", "reserved", {alpha = 0, frameW = 4, psm = 0})',
        '',
    ]
    for edit in data['edits']:
        lines.append('eeInsnReplace(0x%s, 0x%s, 0x%s)' %
                     (edit['address'], edit['original'], edit['replacement']))
    lines.extend([
        '', '-- Host Lua state: no guest code cave and no writes to native RX memory.',
        'local timePhase, eventPhase = 0, 0',
        'local function activeMode()',
        '    return ee.ReadMem16(0x0030A392) == 0x50',
        'end',
        '-- 60 vblanks/s -> 50 PAL clock units/s; original ADDIU still runs.',
        'ee.AddHook(0x002E8B44, 0x24630001, function()',
        '    if not activeMode() then timePhase = 0; return end',
        '    timePhase = (timePhase + 1) % 6',
        '    if timePhase == 0 then setRegister(3, getRegister(3) - 1) end',
        'end)',
        '-- 30 logic ticks/s -> 50 countdown units/s; preserve a1/a2 and clamp at zero.',
        'ee.AddHook(0x002D1C2C, 0xACC30000, function()',
        '    if not activeMode() then eventPhase = 0; return end',
        '    eventPhase = (eventPhase + 1) % 6',
        '    local step = (eventPhase == 0 or eventPhase == 5) and 1 or 2',
        '    setRegister(3, math.max(getRegister(5) - step, 0))',
        'end)',
    ])
    return '\n'.join(lines) + '\n'


def build(source, output, layout='ram'):
    report, _ = verify(Path(source).read_bytes(), layout)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    artifacts = {'SLES-50306_30fps_candidate.lua': lua_text(),
                 'verification.json': json.dumps(report, indent=2) + '\n'}
    if any((output / name).exists() for name in artifacts):
        raise ValueError('Refusing to overwrite an existing artifact')
    for name, text in artifacts.items():
        with (output / name).open('x') as stream:
            stream.write(text)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['verify', 'build', 'patch-copy'])
    parser.add_argument('input', type=Path)
    parser.add_argument('--layout', choices=['ram', 'elf'], default='ram')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.mode == 'verify':
        result, _ = verify(args.input.read_bytes(), args.layout)
    else:
        if args.output is None:
            parser.error('--output is required')
        result = (build if args.mode == 'build' else patch_copy)(args.input, args.output, args.layout)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
