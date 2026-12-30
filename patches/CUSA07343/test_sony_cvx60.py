"""Offline execution tests using externally supplied, pinned release/game inputs."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

import sony_cvx60
from inspect_cvx60 import ENTRY_ORIGINALS, parse


@unittest.skipUnless(os.environ.get('CVX_PAL_RAM') and os.environ.get('CVX60_PNACH'),
                     'Set CVX_PAL_RAM and CVX60_PNACH to external verified inputs')
class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = Path(os.environ['CVX_PAL_RAM']).read_bytes()
        cls.pnach = Path(os.environ['CVX60_PNACH']).read_bytes()
        cls.source, cls.report = sony_cvx60.generate(cls.image, cls.pnach)
        cls.rows = parse(cls.pnach.decode('utf-8-sig'))

    def run_lua(self, scenario):
        if not shutil.which('lua'):
            self.skipTest('Lua interpreter unavailable')
        data = sony_cvx60.plan(self.image, self.pnach)
        originals = [(0x100008, 0x3c020038), *ENTRY_ORIGINALS.items()]
        originals += [(int(e['address'], 16), int(e['original'], 16))
                      for e in data['integration']['heapReservation'] + data['quality']['aspect']['writes']]
        setup = 'local memory = {' + ','.join('[0x%X]=0x%X' % row for row in originals) + '}\n'
        setup += '''
local hooks, writes, last = {}, {}, {}
local vsync
local regs = {[3]=10, [5]=10}
function apiRequest(v) assert(v == 0.1) end
function getEmuObject() return {
 SetGsTitleFix=function() end, SetDisplayAspectWide=function() end,
 AddVsyncHook=function(callback) assert(not vsync); vsync=callback end,
 AddEntryPointHook=function(callback) assert(not hooks[0x100008]); hooks[0x100008]=callback end
} end
function eeInsnReplace(a, old, new) end -- loader registration; not runtime writes
local ee = {
 ReadMem16=function(a) return 0x50 end,
 ReadMem32=function(a) return memory[a] or 0 end,
 WriteMem32=function(a, v) memory[a]=v; writes[#writes+1]=a; last[a]=#writes end,
 GetGpr=function(r) return regs[r] or 0 end,
 SetGpr=function(r,v) regs[r]=v end,
 AddHook=function(a, old, callback) assert(not hooks[a]); hooks[a]=callback end
}
function getEEObject() return ee end
'''
        test = '''
assert(hooks[0x100008] and hooks[0x2e8b44] and hooks[0x2d1c2c])
hooks[0x100008]()
assert(memory[0x1e78000] == 0x3c0601e9)
assert(memory[0x100068] == 0x3c0401ea and memory[0x100070] == 0x2484d520)
assert(memory[0x12b430] == 0x0c79ed78)
assert(memory[0x1e7b83c] == 0 and memory[0x1e9d51c] == 0)
assert(last[0x1e7b838] < last[0x100068])
assert(last[0x1e9d51c] < last[0x100068])
assert(last[0x100070] < last[0x12b430])
vsync() -- widescreen must work without the gameplay-only clock hook
assert(memory[0x1140300] == 0x3f400000)
assert(memory[0x1e394c0] == 0x01aa0280 and memory[0x1e394c4] == 0x000c0000)
memory[0x1140300] = 123 -- an unknown third-party value must be preserved
vsync()
assert(memory[0x1140300] == 123)
local count = #writes
assert(not pcall(hooks[0x100008])) -- no unsafe in-process reset
assert(#writes == count)
'''
        if scenario == 'readback_failure':
            test = '''
local writer, injected = ee.WriteMem32, false
ee.WriteMem32 = function(a, v)
    if a == 0x12b430 and not injected then injected=true; writer(a, 123)
    else writer(a, v) end
end
assert(not pcall(hooks[0x100008]))
assert(memory[0x12b430] == 0x0c0b4abc)
assert(memory[0x137d10] == 0x0c0a1798 and memory[0x137d78] == 0x0c04e1ac)
assert(memory[0x12eb30] == 0x27bdffa0 and memory[0x12eb34] == 0x7fbf0050)
assert(memory[0x133fcc] == 0x0c0ad378)
assert(memory[0x100068] == 0x3c0401e4 and memory[0x100070] == 0x24844900)
'''
        elif scenario != 'normal':
            changes = {'cave': 'memory[0x1e90000]=123',
                       'entry': 'memory[0x12b430]=123',
                       'heap': 'memory[0x100070]=123'}
            test = changes[scenario] + '\nassert(not pcall(hooks[0x100008]))\nassert(#writes == 0)\n'
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / 'test.lua'
            script.write_text(setup + self.source + test)
            subprocess.run(['lua', str(script)], check=True, capture_output=True, text=True)

    def test_runtime_initialization_order_and_visual_guards(self):
        self.run_lua('normal')

    def test_conflicts_refuse_before_runtime_writes(self):
        for scenario in ('cave', 'entry', 'heap'):
            with self.subTest(scenario=scenario):
                self.run_lua(scenario)

    def test_failed_entry_readback_restores_all_entry_and_heap_words(self):
        self.run_lua('readback_failure')

    def test_changed_bootstrap_input_refused(self):
        image = bytearray(self.image)
        image[0x100008] ^= 1
        with self.assertRaises(ValueError):
            sony_cvx60.generate(bytes(image), self.pnach)

    def test_unknown_native_wait_refused(self):
        image = bytearray(self.image)
        image[0x2e8a40] ^= 1
        with self.assertRaises(ValueError):
            sony_cvx60.generate(bytes(image), self.pnach)

    def test_release_state_initializer_actual_mips(self):
        from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS64, UC_MODE_LITTLE_ENDIAN
        from unicorn.mips_const import UC_MIPS_REG_RA
        words = dict(self.rows)
        code = b''.join(struct.pack('<I', words[a]) for a in range(0x1e78000, 0x1e78060, 4))
        # The release uses DADDU; MIPS32 cannot execute that EE instruction.
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS64 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0x1e78000, 0x26000)
        cpu.mem_write(0x1e78000, code)
        cpu.mem_write(0x1e7b840, b'\xa5' * (0x1e9d524 - 0x1e7b840))
        cpu.reg_write(UC_MIPS_REG_RA, 0x1e78060)
        cpu.emu_start(0x1e78000, 0x1e78060, count=500000)
        state = bytes(cpu.mem_read(0x1e7b840, 0x1e9d520 - 0x1e7b840))
        expected = bytearray(len(state))
        struct.pack_into('<I', expected, 0x1e8c5e0 - 0x1e7b840, 0x99f69a2b)
        self.assertEqual(state, expected)
        self.assertEqual(bytes(cpu.mem_read(0x1e9d520, 4)), b'\xa5' * 4)
        self.assertEqual(bytes(cpu.mem_read(0x1e78000, len(code))), code)
        cpu.mem_write(0x1e7b840, b'\x11' * 4)
        cpu.emu_start(0x1e78000, 0x1e78060, count=100)
        self.assertEqual(bytes(cpu.mem_read(0x1e7b840, 4)), b'\x11' * 4)


if __name__ == '__main__':
    unittest.main()
