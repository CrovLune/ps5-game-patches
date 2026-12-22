"""Offline behavior/guard checks. Never connects to a console."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

import cvx_pal30 as candidate


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = candidate.manifest()
        image = bytearray(0x2000000)
        for item in cls.data['edits'] + cls.data['hooks']:
            struct.pack_into('<I', image, int(item['address'], 16), int(item['original'], 16))
        cls.image = bytes(image)

    def test_all_originals_and_full_word_edits(self):
        report, writes = candidate.verify(self.image)
        self.assertEqual((report['checkedOriginalWords'], len(writes)), (59, 57))
        values = {int(e['address'], 16): int(e['replacement'], 16) for e in self.data['edits']}
        self.assertEqual(values[0x100370], 0x26450023)
        self.assertEqual(values[0x10030C], 0x260202D0)
        self.assertEqual(values[0x2D25D4], 0x24060050)

    def test_float_low_halves_are_not_left_as_pal(self):
        edits = {int(e['address'], 16): int(e['replacement'], 16) for e in self.data['edits']}
        for address, expected in [(0x2CB690, 900.0), (0x2C8328, 9000.0)]:
            bits = ((edits[address] & 65535) << 16) | (edits[address + 4] & 65535)
            self.assertEqual(struct.unpack('<f', struct.pack('<I', bits))[0], expected)

    def test_elf_mapping_uses_program_header(self):
        image = bytearray(0x200100)
        image[:6] = b'\x7fELF\x01\x01'
        struct.pack_into('<H', image, 18, 8)
        struct.pack_into('<I', image, 28, 52)
        struct.pack_into('<HH', image, 42, 32, 1)
        struct.pack_into('<8I', image, 52, 1, 0x100, 0x100000, 0x100000, 0x200000, 0x200000, 5, 0x100)
        for item in self.data['edits'] + self.data['hooks']:
            offset = int(item['address'], 16) - 0x100000 + 0x100
            struct.pack_into('<I', image, offset, int(item['original'], 16))
        report, writes = candidate.verify(bytes(image), 'elf')
        self.assertEqual(report['checkedOriginalWords'], 59)
        self.assertEqual(writes[0][0], int(self.data['edits'][0]['address'], 16) - 0x100000 + 0x100)
        struct.pack_into('<I', image, 52 + 24, 6)  # RW, not executable
        with self.assertRaises(ValueError):
            candidate.verify(bytes(image), 'elf')

    def test_mismatch_refuses_before_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'source.bin', Path(directory) / 'output.bin'
            image = bytearray(self.image)
            image[int(self.data['edits'][-1]['address'], 16)] ^= 1
            source.write_bytes(image)
            with self.assertRaises(ValueError):
                candidate.patch_copy(source, output)
            self.assertFalse(output.exists())
            self.assertEqual(source.read_bytes(), image)

    def test_copy_changes_only_declared_words_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / 'source.bin', Path(directory) / 'output.bin'
            source.write_bytes(self.image)
            candidate.patch_copy(source, output)
            expected = bytearray(self.image)
            for item in self.data['edits']:
                struct.pack_into('<I', expected, int(item['address'], 16), int(item['replacement'], 16))
            self.assertEqual(output.read_bytes(), expected)
            self.assertEqual(source.read_bytes(), self.image)
            with self.assertRaises(ValueError):
                candidate.patch_copy(source, output)
            with self.assertRaises(ValueError):
                candidate.patch_copy(source, source)

    def test_fade_arithmetic_actual_mips(self):
        from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_LITTLE_ENDIAN
        from unicorn import mips_const
        edits = {int(e['address'], 16): int(e['replacement'], 16) for e in self.data['edits']}
        registers = {2: mips_const.UC_MIPS_REG_V0, 3: mips_const.UC_MIPS_REG_V1,
                     4: mips_const.UC_MIPS_REG_A0, 6: mips_const.UC_MIPS_REG_A2}
        for address, source, output in [(0x294C20, 6, 4), (0x294E20, 6, 4),
                                       (0x296DE4, 6, 4), (0x29B9B4, 4, 3), (0x2C7A3C, 3, 2)]:
            code = struct.pack('<4I', *(edits[address + 4 * i] for i in range(4)))
            for number in [0, 1, 2, 25, 100, 1000, 0x7FFFFFFF, 0xFFFFFFFF]:
                cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_LITTLE_ENDIAN)
                cpu.mem_map(address & ~0xFFF, 0x1000)
                cpu.mem_write(address, code)
                cpu.reg_write(registers[source], number)
                cpu.emu_start(address, address + 16, count=4)
                self.assertEqual(cpu.reg_read(registers[output]) & 0xFFFFFFFF, (number * 30) & 0xFFFFFFFF)

    def test_lua_callbacks_with_mock_api(self):
        if not shutil.which('lua'):
            self.skipTest('Lua interpreter unavailable')
        original_table = ','.join('[0x%s]=0x%s' % (e['address'], e['original'])
                                  for e in self.data['edits'] + self.data['hooks'])
        harness = '''
local originals = {ORIGINALS}
local regs, hooks, replacements = {}, {}, {}
local mode, titleFix = 0x50, false
function apiRequest(v) assert(v == 0.1) end
function getEmuObject() return {SetGsTitleFix=function(k, _, t) assert(k == "clipScissors" and t.frameW == 4); titleFix=true end} end
function getEEObject() return {
 GetGpr=function(r) return regs[r] or 0 end,
 SetGpr=function(r,v) regs[r]=v end,
 ReadMem16=function(a) assert(a==0x30a392); return mode end,
 AddHook=function(a,o,f) assert(originals[a]==o); hooks[a]=f end
} end
function eeInsnReplace(a,o,n) assert(originals[a]==o); replacements[a]=n end
dofile(arg[1])
local count=0; for _ in pairs(replacements) do count=count+1 end
assert(count==57 and titleFix and hooks[0x2e8b44] and hooks[0x2d1c2c])
local time=0
for _=1,600 do regs[3]=time; hooks[0x2e8b44](); time=regs[3]+1 end
assert(time==500, "clock must remain 50 PAL units/s")
local remaining=10000
for _=1,300 do
 regs[5]=remaining; regs[6]=0x1234; regs[3]=remaining-2
 hooks[0x2d1c2c](); assert(regs[5]==remaining and regs[6]==0x1234)
 remaining=regs[3]
end
assert(remaining==9500, "countdown must lose 50 PAL units/s")
for _=1,12 do regs[5]=1; regs[3]=-1; hooks[0x2d1c2c](); assert(regs[3]==0) end
mode=3; regs[3]=123; hooks[0x2e8b44](); assert(regs[3]==123)
regs[3]=-1; regs[5]=1; hooks[0x2d1c2c](); assert(regs[3]==-1, "PAL fallback must keep original operation")
print("Lua mock: 600 vblanks, 300 ticks, clamping, PAL fallback, original title fix passed")
'''.replace('ORIGINALS', original_table)
        with tempfile.TemporaryDirectory() as directory:
            script, runner = Path(directory) / 'candidate.lua', Path(directory) / 'harness.lua'
            script.write_text(candidate.lua_text())
            runner.write_text(harness)
            if shutil.which('luac'):
                subprocess.run(['luac', '-p', str(script)], check=True)
            subprocess.run(['lua', str(runner), str(script)], check=True)

    def test_cvx60_parser_is_pinned_to_expected_ranges(self):
        import inspect_cvx60
        rows = [f'patch=1,EE,{a:08X},word,00000000' for a in inspect_cvx60.ENTRY_ORIGINALS]
        rows += [f'patch=1,EE,{0x1E78000 + i * 4:08X},word,00000000' for i in range(3599)]
        text = inspect_cvx60.SECTION + '\n' + '\n'.join(rows)
        self.assertEqual(len(inspect_cvx60.parse(text)), 3605)
        with self.assertRaises(ValueError):
            inspect_cvx60.parse(text.replace('01E78000', '10000000'))
        with self.assertRaises(ValueError):
            inspect_cvx60.parse(text.replace('patch=1', 'patch=0', 1))
        with self.assertRaises(ValueError):
            inspect_cvx60.parse(text + '\n' + rows[0])


if __name__ == '__main__':
    unittest.main()
