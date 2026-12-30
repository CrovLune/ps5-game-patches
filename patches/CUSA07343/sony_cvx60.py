"""Build an experimental Sony boot Lua from a verified RAM capture and CVX60 release.

No console access. Input game bytes and the third-party release stay outside Git.
"""
import argparse
import json
from pathlib import Path
import struct

from cvx_pal30 import ROOT, lua_text, verify
from inspect_cvx60 import ENTRY_ORIGINALS, audit, parse


def plan(image, pnach):
    base, _ = verify(image)
    core = audit(image, pnach)
    integration = json.loads((ROOT / 'sony-integration.json').read_text())
    quality = json.loads((ROOT / 'quality-profile.json').read_text())
    timing_fix = json.loads((ROOT / 'cvx60-pacing-fix.json').read_text())
    for item in timing_fix['nativeOriginals']:
        address = int(item['address'], 16)
        if struct.unpack_from('<I', image, address)[0] != int(item['original'], 16):
            raise ValueError(f'Native late-frame wait mismatch at {address:08X}')
    extra = [integration['bootstrap'], *integration['heapReservation'],
             *quality['aspect']['writes'], quality['motionBlur']]
    for edit in extra:
        address = int(edit['address'], 16)
        if struct.unpack_from('<I', image, address)[0] != int(edit['original'], 16):
            raise ValueError(f'Additional original mismatch at {address:08X}')
    lo = int(integration['payload']['start'], 16)
    hi = int(integration['bss']['endExclusive'], 16)
    if any(image[lo:hi]):
        raise ValueError('CVX60 allocation is not empty in this baseline')
    return {'status': 'generated-not-deployed-by-this-tool',
            'referenceLiveReport': 'sony-live-verification.json', 'base': base, 'core': core,
            'integration': integration, 'quality': quality, 'timingFix': timing_fix}


def generate(image, pnach, renderer='cvx60', widescreen=True, blur='low'):
    report = plan(image, pnach)  # Validate the complete combined input first.
    if renderer not in ('base30', 'cvx60') or blur not in ('stock', 'medium', 'low', 'off'):
        raise ValueError('Unsupported profile')
    quality = report['quality']
    source = lua_text().replace('-- EXPERIMENTAL, UNAPPLIED:', '-- EXPERIMENTAL SONY BOOT INTEGRATION:')
    header = '''
-- This output requires a cold boot and confirmed Sony APIs. Never run mid-game.
local function log(message)
    print("CVX_SONY " .. message)
    if type(io) == "table" and type(io.open) == "function" then
        local ok, f = pcall(io.open, "/data/cvx-graphics/runtime.log", "a")
        if ok and f then f:write(message .. "\\n"); f:close() end
    end
end
assert(type(ee.ReadMem32) == "function" and type(ee.WriteMem32) == "function", "32-bit memory API unavailable")
'''
    header += 'log("emu.AddEntryPointHook=" .. type(emu.AddEntryPointHook))\n'
    if renderer == 'cvx60':
        header += 'assert(type(emu.AddEntryPointHook) == "function", "entry-point API unavailable")\n'
    if widescreen:
        header += 'assert(type(emu.SetDisplayAspectWide) == "function" and type(emu.AddVsyncHook) == "function", "host aspect/vsync API unavailable")\nemu.SetDisplayAspectWide()\n'
    # Check extra APIs before registering the base edits.
    source = source.replace('\neeInsnReplace(', header + '\neeInsnReplace(', 1)
    if blur != 'stock':
        site = quality['motionBlur']
        source += '\neeInsnReplace(0x%s, 0x%s, 0x%s)\n' % (
            site['address'], site['original'], site['variants'][blur])
    visual = 'local function updateVisuals()\n'
    if widescreen:
        for item in quality['aspect']['writes']:
            visual += ('    if ee.ReadMem32(0x%s) == 0x%s then ee.WriteMem32(0x%s, 0x%s) end\n' %
                       (item['address'], item['original'], item['address'], item['replacement']))
    visual += 'end\n'
    if widescreen:
        # Unlike the play clock, this also runs in menus and startup FMVs.
        visual += 'emu.AddVsyncHook(updateVisuals)\n'
    source = source.replace('-- 60 vblanks/s', visual + '-- 60 vblanks/s', 1)
    if renderer == 'cvx60':
        integration = report['integration']
        rows = parse(pnach.decode('utf-8-sig'))
        timing_fix = report['timingFix']
        site = int(timing_fix['payloadAddress'], 16)
        words = dict(rows)
        if (words.get(site) != int(timing_fix['original'], 16)
                or words.get(int(timing_fix['delaySlotAddress'], 16)) != int(timing_fix['delaySlotOriginal'], 16)):
            raise ValueError('CVX60 late-frame tail-jump mismatch')
        payload = sorted((a, int(timing_fix['replacement'], 16) if a == site else w)
                         for a, w in rows if a not in ENTRY_ORIGINALS)
        entries = [(a, ENTRY_ORIGINALS[a], w) for a, w in rows if a in ENTRY_ORIGINALS]
        heap = [(int(e['address'], 16), int(e['original'], 16), int(e['replacement'], 16))
                for e in integration['heapReservation']]
        source += '\nlocal payload = {\n' + '\n'.join('    0x%08X,' % w for _, w in payload) + '\n}\n'
        source += 'local entries = {\n' + '\n'.join('    {0x%08X, 0x%08X, 0x%08X},' % row for row in entries) + '\n}\n'
        source += 'local heap = {\n' + '\n'.join('    {0x%08X, 0x%08X, 0x%08X},' % row for row in heap) + '\n}\n'
        source += '''
local booted = false
emu.AddEntryPointHook(function()
    if booted then error("CVX60 requires a new process; guest reboot unsupported") end
    -- This callback runs before the CRT clears game BSS or initializes its heap.
    -- Preflight everything before the first memory write.
    assert(ee.ReadMem32(0x00100008) == 0x3C020038, "CRT entry mismatch")
    for _, row in ipairs(entries) do
        assert(ee.ReadMem32(row[1]) == row[2], "CVX60 entry mismatch")
    end
    for _, row in ipairs(heap) do
        assert(ee.ReadMem32(row[1]) == row[2], "CRT heap mismatch")
    end
    for address = 0x01E78000, 0x01E9D51C, 4 do
        assert(ee.ReadMem32(address) == 0, "CVX60 allocation is occupied")
    end
    local function initialize()
        for i, word in ipairs(payload) do ee.WriteMem32(0x01E78000 + (i - 1) * 4, word) end
        -- Includes the alignment gap and all mutable state, not just emitted PNACH words.
        for address = 0x01E7B83C, 0x01E9D51C, 4 do ee.WriteMem32(address, 0) end
        for i, word in ipairs(payload) do
            assert(ee.ReadMem32(0x01E78000 + (i - 1) * 4) == word, "CVX60 payload readback failed")
        end
        for _, row in ipairs(heap) do
            ee.WriteMem32(row[1], row[3])
            assert(ee.ReadMem32(row[1]) == row[3], "heap reservation readback failed")
        end
        -- Future code blocks have not executed/compiled yet. Install branches last.
        for _, row in ipairs(entries) do
            ee.WriteMem32(row[1], row[3])
            assert(ee.ReadMem32(row[1]) == row[3], "CVX60 entry readback failed")
        end
    end
    local ok, message = pcall(initialize)
    if not ok then
        -- Still in the startup callback: no entry target can have executed yet.
        for _, row in ipairs(entries) do ee.WriteMem32(row[1], row[2]) end
        for _, row in ipairs(heap) do ee.WriteMem32(row[1], row[2]) end
        log("initialization failed: " .. tostring(message))
        error(message)
    end
    booted = true
    log("CVX60 initialized; heap begins at 01E9D520; late-frame pacing fix 1; live pacing unverified")
end)
'''
    source += 'log("profile registered: %s; widescreen=%s; blur=%s")\n' % (renderer, str(widescreen).lower(), blur)
    report['profile'] = {'renderer': renderer, 'widescreen': widescreen, 'blur': blur,
                         'lateFrameFix': renderer == 'cvx60'}
    return source, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ram', type=Path)
    parser.add_argument('pnach', type=Path)
    parser.add_argument('--renderer', choices=('base30', 'cvx60'), default='cvx60')
    parser.add_argument('--four-three', action='store_true')
    parser.add_argument('--blur', choices=('stock', 'medium', 'low', 'off'), default='low')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, report = generate(args.ram.read_bytes(), args.pnach.read_bytes(), args.renderer,
                              not args.four_three, args.blur)
    # A fresh directory makes partial or accidental overwrites impossible.
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'SLES-50306_config.lua').write_text(source)
    (args.output / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'profile': report['profile'], 'output': str(args.output)}))


if __name__ == '__main__':
    main()
